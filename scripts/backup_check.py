"""Безопасная проверка backup/restore на отдельной временной базе SQLite.

Сценарий: создать временную базу с данными, сделать резервную копию, удалить
запись, восстановить из копии и убедиться, что данные вернулись. Рабочая база
``data/conference.db`` не затрагивается.

Console output is ASCII-only.

Run:
    python -m scripts.backup_check
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from sqlalchemy import create_engine, text

from app import models  # noqa: F401  (регистрация моделей в metadata)
from app.database import Base
from scripts.backup import backup_database
from scripts.restore import restore_database


def check_backup_restore() -> list[str]:
    """Выполнить сценарий backup/restore и вернуть список ошибок."""
    errors: list[str] = []
    with tempfile.TemporaryDirectory(prefix="lab3-backup-") as tmp:
        work_dir = Path(tmp)
        db_path = work_dir / "verify_backup.db"
        url = f"sqlite+pysqlite:///{db_path.as_posix()}"

        engine = create_engine(url)
        try:
            Base.metadata.create_all(engine)
            with engine.begin() as connection:
                connection.execute(
                    text(
                        "INSERT INTO conferences "
                        "(title, slug, starts_on, ends_on, location, fee_amount, is_active, created_at) "
                        "VALUES ('Backup check', 'backup-check', '2026-06-01', '2026-06-03', "
                        "'Moscow', 0, 1, '2026-01-01 00:00:00')"
                    )
                )
        finally:
            engine.dispose()

        archive = backup_database(url, work_dir / "backups")
        if not archive.exists():
            errors.append("backup file was not created")
            return errors

        # Имитируем порчу данных: удаляем запись.
        engine = create_engine(url)
        try:
            with engine.begin() as connection:
                connection.execute(text("DELETE FROM conferences"))
                conferences = connection.execute(text("SELECT count(*) FROM conferences")).scalar_one()
        finally:
            engine.dispose()
        if conferences != 0:
            errors.append("test data was not damaged as expected")

        restore_database(archive, url)

        engine = create_engine(url)
        try:
            with engine.connect() as connection:
                restored = connection.execute(
                    text("SELECT title FROM conferences WHERE slug = 'backup-check'")
                ).scalar_one_or_none()
        finally:
            engine.dispose()

        if restored != "Backup check":
            errors.append("conference row was not restored")

    return errors


def main() -> int:
    errors = check_backup_restore()
    if errors:
        for error in errors:
            print(f"FAIL {error}")
        return 1
    print("Backup/restore check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
