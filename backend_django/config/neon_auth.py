import hashlib
import os
from urllib.parse import urlsplit

import jwt
from django.contrib.auth import get_user_model, login
from jwt import PyJWKClient
from jwt.exceptions import PyJWKClientConnectionError, PyJWTError
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class NeonSessionView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        base_url = os.environ.get("NEON_AUTH_BASE_URL", "").rstrip("/")
        jwks_url = os.environ.get("NEON_AUTH_JWKS_URL", "")
        if not base_url or not jwks_url:
            return Response({"detail": "Neon Auth não configurado."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        authorization = request.headers.get("Authorization", "")
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token:
            return Response({"detail": "Token ausente."}, status=status.HTTP_401_UNAUTHORIZED)

        parsed = urlsplit(base_url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        try:
            signing_key = PyJWKClient(jwks_url, timeout=5).get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token, signing_key.key, algorithms=["EdDSA"],
                issuer=origin, audience=origin, leeway=10,
                options={"require": ["exp", "iat", "iss", "aud", "sub"]},
            )
        except PyJWKClientConnectionError:
            return Response({"detail": "Neon Auth indisponível."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except PyJWTError:
            return Response({"detail": "Token inválido."}, status=status.HTTP_401_UNAUTHORIZED)

        subject = claims["sub"]
        if not isinstance(subject, str) or not subject or claims.get("role") != "authenticated" or claims.get("banned"):
            return Response({"detail": "Usuário não autorizado."}, status=status.HTTP_403_FORBIDDEN)

        username = "neon_" + hashlib.sha256(subject.encode()).hexdigest()
        user, created = get_user_model().objects.get_or_create(username=username)
        if created:
            user.set_unusable_password()
            user.first_name = str(claims.get("name") or "")[:150]
            user.email = str(claims.get("email") or "")[:254]
            user.save(update_fields=["password", "first_name", "email"])
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        return Response({"id": user.pk, "username": user.first_name or user.get_username()})
