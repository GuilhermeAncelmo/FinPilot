import json
import os
import ssl
import sys
from http.cookiejar import CookieJar
from urllib.request import HTTPSHandler, HTTPCookieProcessor, Request, build_opener


origin = "https://localhost"
cookies = CookieJar()
client = build_opener(
    HTTPSHandler(context=ssl.create_default_context(cafile=sys.argv[1])),
    HTTPCookieProcessor(cookies),
)


def read_json(path, payload=None, csrf=None):
    headers = {"Accept": "application/json"}
    body = None
    if payload is not None:
        body = json.dumps(payload).encode()
        headers.update({"Content-Type": "application/json", "Origin": origin, "X-CSRFToken": csrf})
    with client.open(Request(origin + path, data=body, headers=headers), timeout=10) as response:
        return json.load(response)


with client.open("http://localhost/planner", timeout=10) as page:
    assert page.url == origin + "/planner", page.url
    assert b'id="root"' in page.read()
    assert page.headers.get("Strict-Transport-Security") == "max-age=3600"

assert read_json("/api/v1/health/") == {"status": "ok"}
csrf = read_json("/api/v1/auth/csrf/")["csrfToken"]
read_json(
    "/api/v1/auth/login/",
    {"username": "e2e-proxy", "password": os.environ["FINPILOT_SMOKE_PASSWORD"]},
    csrf,
)
assert {cookie.name for cookie in cookies if cookie.secure} >= {"sessionid", "csrftoken"}
assert read_json("/api/v1/auth/me/")["username"] == "e2e-proxy"
assert read_json("/api/v1/planner/") == {"months": []}
print("Redirecionamento HTTPS, SPA, saúde e login verificados com a CA local.")
