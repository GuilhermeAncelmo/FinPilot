import json
from pathlib import Path
import subprocess
import tempfile


def compose(*args):
    return subprocess.check_output(["docker", "compose", *args], text=True).strip()


config = json.loads(compose("config", "--format", "json"))
database = config["services"]["db"]["environment"]
user = database["POSTGRES_USER"]
source = database["POSTGRES_DB"]
restored = "finpilot_restore_check"

# Runs in an isolated CI project after the HTTPS login test has created data.
compose(
    "exec", "-T", "api", "python", "manage.py", "shell", "-c",
    "from uuid import uuid4; from django.contrib.auth import get_user_model; "
    "from config.models import Goal, MonthlyRecurrence, Transaction; "
    "owner = get_user_model().objects.get(username='e2e-proxy'); "
    "series = MonthlyRecurrence.objects.create(owner=owner, request_id=uuid4(), payload={'test': True}); "
    "Transaction.objects.create(owner=owner, monthly_recurrence=series, description='Backup test', "
    "date='2026-12-10', type='EXPENSE', amount='12.34'); "
    "Goal.objects.create(owner=owner, name='Backup test', target='100.00', current='25.00')",
)
compose(
    "exec", "-T", "backup", "python3", "-c",
    "from pathlib import Path; import os, time; "
    "file = Path('/backups/finpilot-20000101T000000000000Z.dump'); "
    "file.write_bytes(b'expired'); os.utime(file, (0, 0))",
)
compose("exec", "-T", "backup", "python3", "/opt/backup.py", "once")
filename = compose(
    "exec", "-T", "backup", "python3", "-c",
    "from pathlib import Path; import hashlib; "
    "assert not Path('/backups/finpilot-20000101T000000000000Z.dump').exists(); "
    "file = sorted(Path('/backups').glob('finpilot-*.dump'))[-1]; "
    "assert hashlib.sha256(file.read_bytes()).hexdigest() == file.with_suffix('.sha256').read_text().strip(); "
    "print(file.name)",
)
with tempfile.TemporaryDirectory() as directory:
    archive = str(Path(directory) / "restore.dump")
    compose("cp", f"backup:/backups/{filename}", archive)
    compose("cp", archive, "db:/tmp/restore.dump")
    compose("exec", "-T", "db", "createdb", "-U", user, restored)
    try:
        compose(
            "exec", "-T", "db", "pg_restore", "-U", user, "-d", restored,
            "--exit-on-error", "--no-owner", "/tmp/restore.dump",
        )
        # Compare complete rows, including session data, accounts and recurrence metadata.
        for table in ("auth_user", "config_transaction", "config_monthlyrecurrence", "config_goal", "django_session"):
            query = f"SELECT count(*), md5(string_agg(row_to_json(t)::text, ',' ORDER BY row_to_json(t)::text)) FROM {table} t"
            original = compose("exec", "-T", "db", "psql", "-U", user, "-d", source, "-At", "-c", query)
            recovered = compose("exec", "-T", "db", "psql", "-U", user, "-d", restored, "-At", "-c", query)
            assert original == recovered, table
    finally:
        compose("exec", "-T", "db", "dropdb", "-U", user, restored)

compose("exec", "-T", "backup", "python3", "/opt/backup.py", "health")
print("Backup restaurado com igualdade de registros nas cinco tabelas verificadas.")
