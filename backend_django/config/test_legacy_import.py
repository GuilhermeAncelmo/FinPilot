import sqlite3
import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from .models import Goal, Transaction


class LegacyImportTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="import-owner")
        self.other = get_user_model().objects.create_user(username="other")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.source = Path(self.temp.name) / "legacy.db"
        with sqlite3.connect(self.source) as db:
            db.executescript("""
                CREATE TABLE Category (id TEXT PRIMARY KEY, name TEXT NOT NULL);
                CREATE TABLE Goal (id TEXT PRIMARY KEY, name TEXT NOT NULL,
                    targetAmount REAL NOT NULL, currentAmount REAL NOT NULL, deadline TEXT);
                CREATE TABLE [Transaction] (id TEXT PRIMARY KEY, description TEXT NOT NULL,
                    amount REAL NOT NULL, date TEXT NOT NULL, type TEXT NOT NULL,
                    fixed INTEGER NOT NULL, categoryId TEXT);
                INSERT INTO Category VALUES ('cat-1', 'Mercado');
                INSERT INTO Goal VALUES ('11111111-1111-4111-8111-111111111111', 'Reserva', 100.10, 12.50, NULL);
                INSERT INTO [Transaction] VALUES
                    ('22222222-2222-4222-8222-222222222222', 'Compra', 20.35,
                     '2026-01-31T12:00:00.000Z', 'EXPENSE', 1, 'cat-1');
            """)

    def test_preview_import_and_reimport(self):
        call_command("import_legacy_sqlite", self.source, username=self.owner.username)
        self.assertEqual(Goal.objects.count(), 0)
        self.assertEqual(Transaction.objects.count(), 0)

        call_command("import_legacy_sqlite", self.source, username=self.owner.username, apply=True)
        goal = Goal.objects.get()
        entry = Transaction.objects.get()
        self.assertEqual((goal.owner, str(goal.target), str(goal.current)), (self.owner, "100.10", "12.50"))
        self.assertEqual((entry.owner, str(entry.amount), entry.category, entry.fixed),
                         (self.owner, "20.35", "Mercado", True))
        call_command("import_legacy_sqlite", self.source, username=self.owner.username, apply=True)
        self.assertEqual((Goal.objects.count(), Transaction.objects.count()), (1, 1))

        with self.assertRaisesMessage(CommandError, "dados diferentes"):
            call_command("import_legacy_sqlite", self.source, username=self.other.username, apply=True)
        self.assertEqual(Goal.objects.get().owner, self.owner)

    def test_rejects_unmapped_deadline_without_writing(self):
        with sqlite3.connect(self.source) as db:
            db.execute("UPDATE Goal SET deadline = '2027-01-01'")
        with self.assertRaisesMessage(CommandError, "tem prazo"):
            call_command("import_legacy_sqlite", self.source, username=self.owner.username, apply=True)
        self.assertEqual((Goal.objects.count(), Transaction.objects.count()), (0, 0))
