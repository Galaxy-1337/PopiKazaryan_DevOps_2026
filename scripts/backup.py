"""Create a database backup.

* SQLite - the database file is copied.
* PostgreSQL - ``pg_dump`` is called (plain SQL).

Backups are stored in the ``backups/`` directory, which is excluded from Git.

The functions accept an explicit database URL and backup directory, so the same
code is used by the command line and by the safe check ``scripts.backup_check``.

Console output is ASCII-only: Windows consoles decode program output using the
system code page, so non-ASCII text would be displayed as garbage.

Run:
    python -m scripts.backup
"""

from __future__ import annotations

import shutil
import subprocess  # noqa: S404 - pg_dump invocation is intentional
import sys
from datetime import datetime
from pathlib import Path

from app.config import get_settings

BACKUP_DIR = Path("backups")


def _timestamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def _sqlite_path(database_url: str) -> Path:
    return Path(database_url.split("///", 1)[-1])


def backup_sqlite(database_url: str, backup_dir: Path = BACKUP_DIR) -> Path:
    """Скопировать файл базы SQLite."""
    source = _sqlite_path(database_url)
    if not source.exists():
        raise FileNotFoundError(f"Database file not found: {source}")

    backup_dir.mkdir(parents=True, exist_ok=True)
    target = backup_dir / f"conference-{_timestamp()}.db"
    shutil.copy2(source, target)
    return target


def backup_postgres(database_url: str, backup_dir: Path = BACKUP_DIR) -> Path:
    """Выгрузить базу PostgreSQL командой pg_dump."""
    backup_dir.mkdir(parents=True, exist_ok=True)
    target = backup_dir / f"conference-{_timestamp()}.sql"

    # postgresql+psycopg2://user:password@host:port/dbname
    credentials, hostpart = database_url.split("://", 1)[1].split("@", 1)
    user, _, password = credentials.partition(":")
    hostport, _, dbname = hostpart.partition("/")
    host, _, port = hostport.partition(":")

    command = [
        "pg_dump",
        "--no-owner",
        "--no-privileges",
        "-h",
        host or "127.0.0.1",
        "-p",
        port or "5432",
        "-U",
        user,
        "-d",
        dbname,
        "-f",
        str(target),
    ]
    result = subprocess.run(command, env={"PGPASSWORD": password}, check=False)  # noqa: S603
    if result.returncode != 0:
        raise RuntimeError("pg_dump failed")
    return target


def backup_database(database_url: str, backup_dir: Path = BACKUP_DIR) -> Path:
    """Создать резервную копию базы по её адресу."""
    if database_url.startswith("sqlite"):
        return backup_sqlite(database_url, backup_dir)
    return backup_postgres(database_url, backup_dir)


def main() -> int:
    settings = get_settings()
    target = backup_database(settings.database_url)
    size_kb = target.stat().st_size / 1024
    print(f"Backup created: {target} ({size_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
