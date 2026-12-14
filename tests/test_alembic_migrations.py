"""Тесты версионных миграций Alembic (задания 8 и 9 ЛР3).

Каждый тест работает со своей временной SQLite-базой: рабочая и тестовая базы
приложения не затрагиваются.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

from scripts.migration_check import check_migrations

PROJECT_ROOT = Path(__file__).resolve().parent.parent

TABLES = {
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
    config = Config(str(PROJECT_ROOT / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    # Журналирование приложения не перестраиваем в процессе тестов.
    config.attributes["configure_logger"] = False
    return config


def _url(tmp_path: Path) -> str:
    return f"sqlite+pysqlite:///{(tmp_path / 'test_migrations.db').as_posix()}"


def _version(engine) -> str:  # noqa: ANN001
    with engine.connect() as connection:
        return connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()


def test_upgrade_head_creates_full_schema(tmp_path: Path) -> None:
    """Пустая база: alembic upgrade head создаёт всю схему и новые объекты."""
    url = _url(tmp_path)
    command.upgrade(_config(url), "head")

    engine = create_engine(url)
    try:
        inspector = inspect(engine)
        assert set(inspector.get_table_names()) - {"alembic_version"} == TABLES
        assert _version(engine) == "0003"

        conference_columns = {column["name"] for column in inspector.get_columns("conferences")}
        assert "registration_deadline" in conference_columns

        application_indexes = {index["name"] for index in inspector.get_indexes("applications")}
        assert "ix_applications_conference_status" in application_indexes
    finally:
        engine.dispose()


def test_upgrade_keeps_data_from_baseline_revision(tmp_path: Path) -> None:
    """База с данными на 0001: данные сохраняются после обновления до head."""
    url = _url(tmp_path)
    config = _config(url)
    command.upgrade(config, "0001")

    engine = create_engine(url)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO conferences "
                    "(title, slug, starts_on, ends_on, location, fee_amount, is_active, created_at) "
                    "VALUES ('Старая конференция', 'legacy-conf', '2026-06-01', '2026-06-03', "
                    "'Москва', 1000, 1, '2026-01-01 00:00:00')"
                )
            )
    finally:
        engine.dispose()

    command.upgrade(config, "head")

    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            row = connection.execute(
                text("SELECT title, registration_deadline FROM conferences WHERE slug = 'legacy-conf'")
            ).one()
        assert row.title == "Старая конференция"
        assert row.registration_deadline is None
        assert _version(engine) == "0003"
    finally:
        engine.dispose()


def test_upgrade_is_repeatable(tmp_path: Path) -> None:
    """Повторный upgrade head на актуальной базе ничего не меняет."""
    url = _url(tmp_path)
    config = _config(url)
    command.upgrade(config, "head")
    command.upgrade(config, "head")

    engine = create_engine(url)
    try:
        assert _version(engine) == "0003"
    finally:
        engine.dispose()


def test_downgrade_removes_new_objects_and_keeps_data(tmp_path: Path) -> None:
    """Откат до 0001 убирает срок приёма и индекс, данные конференции остаются."""
    url = _url(tmp_path)
    config = _config(url)
    command.upgrade(config, "head")

    engine = create_engine(url)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO conferences "
                    "(title, slug, starts_on, ends_on, location, fee_amount, is_active, "
                    "created_at, registration_deadline) "
                    "VALUES ('Конференция', 'conf', '2026-06-01', '2026-06-03', 'Москва', 1000, 1, "
                    "'2026-01-01 00:00:00', '2026-05-20')"
                )
            )
    finally:
        engine.dispose()

    command.downgrade(config, "0001")

    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            count = connection.execute(text("SELECT count(*) FROM conferences")).scalar_one()
        assert count == 1
        inspector = inspect(engine)
        assert "registration_deadline" not in {
            column["name"] for column in inspector.get_columns("conferences")
        }
        assert "ix_applications_conference_status" not in {
            index["name"] for index in inspector.get_indexes("applications")
        }
        assert _version(engine) == "0001"
    finally:
        engine.dispose()


def test_check_constraint_blocks_deadline_after_start(tmp_path: Path) -> None:
    """Ограничение CHECK не даёт сохранить срок приёма позже начала конференции."""
    url = _url(tmp_path)
    command.upgrade(_config(url), "head")

    engine = create_engine(url)
    try:
        with pytest.raises(IntegrityError), engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO conferences "
                    "(title, slug, starts_on, ends_on, location, fee_amount, is_active, "
                    "created_at, registration_deadline) "
                    "VALUES ('Плохой срок', 'bad-deadline', '2026-06-01', '2026-06-03', 'Москва', 1000, 1, "
                    "'2026-01-01 00:00:00', '2026-06-02')"
                )
            )
    finally:
        engine.dispose()


def test_safe_migration_check_passes() -> None:
    """Проверка, которую запускает make verify, не находит ошибок."""
    assert check_migrations() == []
