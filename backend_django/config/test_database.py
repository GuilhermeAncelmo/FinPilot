import unittest
from unittest.mock import patch

from .database import database_settings


class DatabaseSettingsTests(unittest.TestCase):
    def test_neon_url_uses_tls_and_decodes_credentials(self):
        with patch.dict("os.environ", {
            "DATABASE_URL": "postgresql://user:p%40ss@db-pooler.example.net/finpilot?sslmode=verify-full&channel_binding=require",
        }, clear=True):
            config = database_settings()

        self.assertEqual(config["USER"], "user")
        self.assertEqual(config["PASSWORD"], "p@ss")
        self.assertEqual(config["HOST"], "db-pooler.example.net")
        self.assertEqual(config["NAME"], "finpilot")
        self.assertEqual(config["PORT"], "5432")
        self.assertEqual(config["OPTIONS"]["sslmode"], "verify-full")
        self.assertEqual(config["OPTIONS"]["channel_binding"], "require")

    def test_existing_compose_variables_remain_supported(self):
        with patch.dict("os.environ", {
            "POSTGRES_HOST": "db", "POSTGRES_PASSWORD": "secret",
        }, clear=True):
            config = database_settings()

        self.assertEqual(config["HOST"], "db")
        self.assertEqual(config["PASSWORD"], "secret")
        self.assertNotIn("sslmode", config["OPTIONS"])

    def test_rejects_incomplete_url(self):
        with patch.dict("os.environ", {"DATABASE_URL": "postgresql://db.example.net/finpilot"}, clear=True):
            with self.assertRaises(ValueError):
                database_settings()
