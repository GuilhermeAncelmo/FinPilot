from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(trim_whitespace=False, write_only=True)


def csrf_failure(request, reason=""):
    return JsonResponse({"detail": "Falha na verificação CSRF."}, status=403)


class CsrfView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response({"csrfToken": get_token(request)})


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        fields = LoginSerializer(data=request.data)
        fields.is_valid(raise_exception=True)
        user = authenticate(request=request, **fields.validated_data)
        if user is None:
            return Response({"detail": "Usuário ou senha inválidos."}, status=400)

        login(request, user)
        return Response({"csrfToken": get_token(request)})


class SessionView(APIView):
    def get(self, request):
        return Response({"id": request.user.pk, "username": request.user.first_name or request.user.get_username()})


class LogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)
