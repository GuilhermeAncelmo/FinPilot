import sqlite3
import uuid
from contextlib import closing
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from config.models import Goal, Transaction


def money(value):
    try:
        result = Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"Valor monetário inválido: {value!r}") from exc
    if not result.is_finite():
        raise ValueError(f"Valor monetário inválido: {value!r}")
    return result


def legacy_date(value):
    try:
        return date.fromisoformat(value[:10])
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Data inválida: {value!r}") from exc


def read_legacy(path):
    if not path.is_file():
        raise ValueError(f"Arquivo SQLite não encontrado: {path}")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as source:
        source.row_factory = sqlite3.Row
        categories = {row["id"]: row["name"] for row in source.execute("SELECT id, name FROM Category")}
        goals = [dict(row) for row in source.execute("SELECT * FROM Goal ORDER BY id")]
        entries = [dict(row) for row in source.execute("SELECT * FROM [Transaction] ORDER BY id")]
    return categories, goals, entries


def prepare(owner, categories, goals, entries):
    prepared_goals = []
    prepared_entries = []
    for row in goals:
        if row["deadline"] is not None:
            raise ValueError(f"Meta {row['id']} tem prazo, campo ausente no modelo Django")
        item = Goal(
            id=uuid.UUID(row["id"]), owner=owner, name=row["name"],
            target=money(row["targetAmount"]), current=money(row["currentAmount"]),
        )
        item.full_clean(validate_unique=False)
        prepared_goals.append(item)
    for row in entries:
        category_id = row["categoryId"]
        if category_id is not None and category_id not in categories:
            raise ValueError(f"Categoria ausente no lançamento {row['id']}")
        item = Transaction(
            id=uuid.UUID(row["id"]), owner=owner, description=row["description"],
            amount=money(row["amount"]), date=legacy_date(row["date"]),
            type=row["type"], fixed=bool(row["fixed"]),
            category=categories.get(category_id, ""),
        )
        item.full_clean(validate_unique=False)
        prepared_entries.append(item)
    return prepared_goals, prepared_entries


def import_items(owner, goals, entries, apply):
    counts = {"goals_new": 0, "transactions_new": 0, "already_imported": 0}
    with transaction.atomic():
        for label, model, items in (
            ("goals_new", Goal, goals), ("transactions_new", Transaction, entries),
        ):
            for item in items:
                existing = model.objects.select_for_update().filter(pk=item.pk).first()
                if existing:
                    fields = ("owner_id", "name", "target", "current") if model is Goal else (
                        "owner_id", "description", "amount", "date", "type", "fixed", "category"
                    )
                    if any(getattr(existing, field) != getattr(item, field) for field in fields):
                        raise ValueError(f"ID {item.pk} já existe com dados diferentes")
                    counts["already_imported"] += 1
                else:
                    counts[label] += 1
                    if apply:
                        item.save(force_insert=True)
        if not apply:
            transaction.set_rollback(True)
    return counts


class Command(BaseCommand):
    help = "Importa metas e lançamentos do SQLite legado para um usuário Django. Prévia por padrão."

    def add_arguments(self, parser):
        parser.add_argument("source", type=Path, help="Caminho para dev.db do backend antigo")
        parser.add_argument("--username", required=True, help="Usuário Django proprietário dos dados")
        parser.add_argument("--apply", action="store_true", help="Grava a importação após a prévia")

    def handle(self, *args, **options):
        try:
            owner = get_user_model().objects.get(username=options["username"], is_active=True)
            categories, goals, entries = read_legacy(options["source"].resolve())
            prepared_goals, prepared_entries = prepare(owner, categories, goals, entries)
            counts = import_items(owner, prepared_goals, prepared_entries, options["apply"])
        except get_user_model().DoesNotExist as exc:
            raise CommandError("Usuário Django ativo não encontrado") from exc
        except (sqlite3.Error, ValueError, ValidationError) as exc:
            raise CommandError(str(exc)) from exc
        mode = "Importados" if options["apply"] else "Prévia"
        self.stdout.write(
            f"{mode}: {counts['goals_new']} metas, {counts['transactions_new']} lançamentos; "
            f"{counts['already_imported']} já importados."
        )
