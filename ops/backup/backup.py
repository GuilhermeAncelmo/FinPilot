import fcntl
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import time
from datetime import datetime, timezone


directory = Path("/backups")
interval = int(os.environ.get("BACKUP_INTERVAL_SECONDS", "86400"))
retention_days = int(os.environ.get("BACKUP_RETENTION_DAYS", "14"))
if interval < 60 or retention_days < 1:
    raise ValueError("Backup interval must be >= 60 seconds and retention >= 1 day.")


def run_backup():
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (directory / ".lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        final = directory / f"finpilot-{stamp}.dump"
        partial = final.with_suffix(".partial")
        try:
            subprocess.run(
                ["pg_dump", "--format=custom", "--no-owner", "--file", str(partial)],
                check=True, timeout=3600,
            )
            subprocess.run(
                ["pg_restore", "--list", str(partial)], stdout=subprocess.DEVNULL,
                check=True, timeout=60,
            )
            with partial.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
                os.fsync(stream.fileno())
            final.with_suffix(".sha256").write_text(digest + "\n", encoding="ascii")
            partial.replace(final)
            status = directory / ".last-success.tmp"
            status.write_text(str(time.time()), encoding="ascii")
            status.replace(directory / ".last-success")
        finally:
            partial.unlink(missing_ok=True)

        cutoff = time.time() - retention_days * 86400
        for old in directory.glob("finpilot-*.dump"):
            if old != final and old.stat().st_mtime < cutoff:
                old.unlink()
                old.with_suffix(".sha256").unlink(missing_ok=True)
        print(f"Backup completed: {final.name}", flush=True)


def healthy():
    try:
        last = float((directory / ".last-success").read_text(encoding="ascii"))
        return time.time() - last < interval + 7200
    except (OSError, ValueError):
        return False


if __name__ == "__main__":
    os.umask(0o077)
    mode = sys.argv[1] if len(sys.argv) > 1 else "loop"
    if mode == "health":
        sys.exit(0 if healthy() else 1)
    if mode == "once":
        run_backup()
    elif mode == "loop":
        while True:
            try:
                run_backup()
            except (OSError, subprocess.SubprocessError) as error:
                print(f"Backup failed: {error}", file=sys.stderr, flush=True)
                time.sleep(300)
            else:
                time.sleep(interval)
    else:
        raise ValueError("Expected loop, once or health.")
