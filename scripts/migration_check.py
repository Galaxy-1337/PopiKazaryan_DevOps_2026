"""Проверка версионных миграций Alembic на отдельной временной базе.

Рабочая и тестовая базы приложения не затрагиваются: создаётся временный файл
SQLite, к нему применяются миграции, проверяются таблицы, новые объекты и
сохранение данных при обновлении с базовой ревизии.

Console output is ASCII-only.

Run:
    python -m scripts.migration_check
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, text

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"
BASE_REVISION = "0001"

EXPECTED_TABLES = {
    "applications",
    "audit_log",
    "conferences",
    "fees",
    "hotel_bookings",
    "invitations",
    "participants",
    "sections",
    "sessions",
    "theses",
    "users",
}


def _config(url: str) -> Config:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    # Журналирование приложения не перестраиваем: проверка может запускаться
    # в том же процессе, что и тесты.
    config.attributes["configure_logger"] = False
    return config


def _revision(engine) -> str:  # noqa: ANN001
    with engine.connect() as connection:
        return connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()


def check_migrations() -> list[str]:
    """Выполнить проверки и вернуть список ошибок (пустой список — успех)."""
    errors: list[str] = []
    with tempfile.TemporaryDirectory(prefix="lab3-migrations-") as tmp:
        url = f"sqlite+pysqlite:///{(Path(tmp) / 'verify_migrations.db').as_posix()}"
        config = _config(url)
        head = ScriptDirectory.from_config(config).get_current_head()

        # 1. Пустая база: миграции до head создают полную схему.
        command.upgrade(config, head)
        engine = create_engine(url)
        try:
            inspector = inspect(engine)
            tables = set(inspector.get_table_names()) - {"alembic_version"}
            missing = EXPECTED_TABLES - tables
            if missing:
                errors.append(f"missing tables: {sorted(missing)}")
            if _revision(engine) != head:
                errors.append(f"revision is {_revision(engine)}, expected {head}")

            columns = {column["name"] for column in inspector.get_columns("conferences")}
            if "registration_deadline" not in columns:
                errors.append("conferences.registration_deadline is missing")

            indexes = {index["name"] for index in inspector.get_indexes("applications")}
            if "ix_applications_conference_status" not in indexes:
                errors.append("ix_applications_conference_status is missing")

            checks = {check["name"] for check in inspector.get_check_constraints("conferences")}
            if "ck_conference_registration_deadline" not in checks:
                errors.append("ck_conference_registration_deadline is missing")

            # 2. Данные на базовой ревизии переживают обновление до head.
            command.downgrade(config, BASE_REVISION)
            with engine.begin() as connection:
                connection.execute(
                    text(
                        "INSERT INTO conferences "
                        "(title, slug, starts_on, ends_on, location, fee_amount, is_active, created_at) "
                        "VALUES ('Migration check', 'migration-check', '2026-06-01', '2026-06-03', "
                        "'Moscow', 0, 1, '2026-01-01 00:00:00')"
                    )
                )
            command.upgrade(config, head)
            with engine.connect() as connection:
                count = connection.execute(
                    text("SELECT count(*) FROM conferences WHERE slug = 'migration-check'")
                ).scalar_one()
            if count != 1:
                errors.append("data was lost after upgrade from the baseline revision")
        finally:
            engine.dispose()

    return errors


def main() -> int:
    errors = check_migrations()
    if errors:
        for error in errors:
            print(f"FAIL {error}")
        return 1
    print("Migration check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
