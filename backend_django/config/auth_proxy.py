import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt


@csrf_exempt
def auth_proxy(request, path):
    base = os.environ.get("NEON_AUTH_BASE_URL", "").rstrip("/")
    if not base or path not in {"get-session", "sign-up/email", "sign-in/email", "sign-out", "token"}:
        return JsonResponse({"detail": "Rota indisponível."}, status=404)
    headers = {name: request.headers[name] for name in ("Content-Type", "Cookie", "Origin") if name in request.headers}
    upstream = Request(f"{base}/{path}", data=request.body or None, headers=headers, method=request.method)
    try:
        result = urlopen(upstream, timeout=15)
    except HTTPError as error:
        result = error
    except URLError:
        return JsonResponse({"detail": "Auth indisponível."}, status=502)
    with result:
        response = HttpResponse(result.read(), status=result.status, content_type=result.headers.get("Content-Type", "application/json"))
        for cookie in result.headers.get_all("Set-Cookie", []):
            response.cookies.load(cookie)
        response["Cache-Control"] = "no-store"
        return response
