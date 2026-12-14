"""Restore the database from a backup.

The functions accept an explicit database URL, so the same code is used by the
command line and by the safe check ``scripts.backup_check``.

Console output is ASCII-only: Windows consoles decode program output using the
system code page, so non-ASCII text would be displayed as garbage.

Run:
    python -m scripts.restore backups/conference-20260101-120000.db
    python -m scripts.restore --list
"""

from __future__ import annotations

import shutil
import subprocess  # noqa: S404
import sys
from pathlib import Path

from app.config import get_settings

BACKUP_DIR = Path("backups")


def list_backups(backup_dir: Path = BACKUP_DIR) -> int:
    if not backup_dir.exists():
        print("Directory backups/ does not exist - no backups found")
        return 0
    files = sorted(backup_dir.iterdir())
    if not files:
        print("No backups found")
        return 0
    print("Available backups:")
    for item in files:
        print(f"  {item}  ({item.stat().st_size / 1024:.1f} KB)")
    return 0


def restore_sqlite(archive: Path, database_url: str) -> None:
    """Восстановить файл базы SQLite из копии."""
    target = Path(database_url.split("///", 1)[-1])
    if not archive.exists():
        raise FileNotFoundError(f"Backup not found: {archive}")
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        safety = target.with_suffix(target.suffix + ".before-restore")
        shutil.copy2(target, safety)
        print(f"Current database saved as {safety}")
    shutil.copy2(archive, target)
    print(f"Database restored from {archive} -> {target}")


def restore_postgres(archive: Path, database_url: str) -> None:
    """Восстановить базу PostgreSQL командой psql."""
    # postgresql+psycopg2://user:password@host:port/dbname
    credentials, hostpart = database_url.split("://", 1)[1].split("@", 1)
    user, _, password = credentials.partition(":")
    hostport, _, dbname = hostpart.partition("/")
    host, _, port = hostport.partition(":")

    command = [
        "psql",
        "-h",
        host or "127.0.0.1",
        "-p",
        port or "5432",
        "-U",
        user,
        "-d",
        dbname,
        "-f",
        str(archive),
    ]
    result = subprocess.run(command, env={"PGPASSWORD": password}, check=False)  # noqa: S603
    if result.returncode != 0:
        raise RuntimeError("psql failed")
    print(f"Database restored from {archive}")


def restore_database(archive: Path, database_url: str) -> None:
    """Восстановить базу по её адресу."""
    if database_url.startswith("sqlite"):
        restore_sqlite(archive, database_url)
    else:
        restore_postgres(archive, database_url)


def main(argv: list[str]) -> int:
    if not argv or argv[0] in {"--list", "-l"}:
        return list_backups()

    archive = Path(argv[0])
    restore_database(archive, get_settings().database_url)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
