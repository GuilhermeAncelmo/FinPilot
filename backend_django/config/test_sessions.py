from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient


@override_settings(CACHES={"default": {
    "BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "session-tests",
}})
class SessionTests(TestCase):
    password = " valid test password "

    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.first = users.create_user(username="primeiro", password=cls.password)
        cls.second = users.create_user(username="segundo", password=cls.password)
        users.create_user(username="inativo", password=cls.password, is_active=False)

    def setUp(self):
        cache.clear()
        self.client = APIClient(enforce_csrf_checks=True)

    def csrf(self, client):
        return client.get(reverse("auth-csrf")).json()["csrfToken"]

    def sign_in(self, client, username, password):
        return client.post(reverse("auth-login"), {"username": username, "password": password},
                           format="json", HTTP_X_CSRFTOKEN=self.csrf(client))

    def test_anonymous_permissions_and_public_health(self):
        self.assertEqual(self.client.get(reverse("health")).status_code, 200)
        self.assertEqual(self.client.get(reverse("auth-me")).status_code, 403)
        self.assertEqual(self.client.post(reverse("auth-logout")).status_code, 403)

    def test_login_requires_csrf_before_a_session_exists(self):
        self.csrf(self.client)
        response = self.client.post(reverse("auth-login"), {
            "username": self.first.username, "password": self.password,
        }, format="json")
        self.assertEqual(response.status_code, 403)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, self.client.cookies)

    def test_session_lifecycle_and_logout_csrf(self):
        self.assertContains(self.client.get(reverse("session-page")), "Entrar")
        old_csrf_cookie = self.client.cookies[settings.CSRF_COOKIE_NAME].value
        response = self.sign_in(self.client, self.first.username, self.password)
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(old_csrf_cookie, self.client.cookies[settings.CSRF_COOKIE_NAME].value)
        session_key = self.client.cookies[settings.SESSION_COOKIE_NAME].value
        self.assertTrue(Session.objects.filter(pk=session_key).exists())
        page = self.client.get(reverse("session-page"))
        self.assertContains(page, "Sair")
        self.assertContains(page, self.first.username)
        self.assertEqual(self.client.post(reverse("auth-logout")).status_code, 403)
        self.assertEqual(self.client.get(reverse("auth-logout")).status_code, 405)
        self.assertEqual(self.client.get(reverse("auth-me")).json()["id"], self.first.pk)
        result = self.client.post(reverse("auth-logout"), HTTP_X_CSRFTOKEN=response.json()["csrfToken"])
        self.assertEqual(result.status_code, 204)
        self.assertFalse(Session.objects.filter(pk=session_key).exists())
        self.assertEqual(self.client.get(reverse("auth-me")).status_code, 403)

    def test_sessions_only_show_the_signed_in_identity(self):
        other = APIClient(enforce_csrf_checks=True)
        for client, user in [(self.client, self.first), (other, self.second)]:
            self.assertEqual(self.sign_in(client, user.username, self.password).status_code, 200)
        for client, user in [(self.client, self.first), (other, self.second)]:
            response = client.get(reverse("auth-me"), {"id": self.second.pk})
            self.assertEqual(response.json(), {"id": user.pk, "username": user.username})
            self.assertIn("no-store", response["Cache-Control"])

    def test_form_posts_use_the_rendered_csrf_token(self):
        page = self.client.get(reverse("session-page"))
        response = self.client.post(reverse("auth-login"), {
            "csrfmiddlewaretoken": str(page.context["csrf_token"]),
            "username": self.first.username,
            "password": self.password,
        }, format="multipart")
        self.assertEqual(response.status_code, 200)

        page = self.client.get(reverse("session-page"))
        response = self.client.post(reverse("auth-logout"), {
            "csrfmiddlewaretoken": str(page.context["csrf_token"]),
        }, format="multipart")
        self.assertEqual(response.status_code, 204)
        self.assertContains(self.client.get(reverse("session-page")), "Entrar")

    def test_invalid_credentials_have_one_generic_response(self):
        for name, password in [("ausente", self.password), ("inativo", self.password),
                               (self.first.username, "incorreta")]:
            response = self.sign_in(self.client, name, password)
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.json(), {"detail": "Usuário ou senha inválidos."})
        self.assertEqual(self.client.get(reverse("auth-me")).status_code, 403)

    def test_login_attempts_are_limited(self):
        token = self.csrf(self.client)
        for _ in range(10):
            response = self.client.post(reverse("auth-login"), {}, format="json", HTTP_X_CSRFTOKEN=token)
            self.assertEqual(response.status_code, 400)
        response = self.client.post(reverse("auth-login"), {}, format="json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 429)
