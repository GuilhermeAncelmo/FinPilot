from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import OperationalError, connection
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from rest_framework.test import APIClient


class DatabaseFoundationTests(TestCase):
    def test_health_connects_to_postgresql_and_is_public(self):
        self.assertEqual(connection.vendor, "postgresql")

        response = APIClient().get(reverse("health"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_auth_migrations_persist_a_hashed_password(self):
        user_model = get_user_model()
        password = "test-password-for-finpilot"
        user = user_model.objects.create_user(username="foundation-test", password=password)

        saved_user = user_model.objects.get(pk=user.pk)

        self.assertNotEqual(saved_user.password, password)
        self.assertTrue(saved_user.check_password(password))


class HealthFailureTests(SimpleTestCase):
    @patch("config.views.connection")
    def test_database_failure_returns_503_without_details(self, database):
        database.cursor.side_effect = OperationalError("internal database details")

        response = APIClient().get(reverse("health"))

        database.cursor.assert_called_once()
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "unavailable"})
