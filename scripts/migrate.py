"""Apply database migrations with Alembic.

The schema is described by the versioned migrations in the ``migrations``
directory. A database created before Alembic was connected (the schema exists,
but ``alembic_version`` does not) gets the baseline revision stamped first and
is then upgraded without losing data.

Console output is ASCII-only: Windows consoles decode program output using the
system code page, so non-ASCII text would be displayed as garbage.

Run:
    python -m scripts.migrate
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text

from app.config import get_settings
from app.database import engine, migrate_legacy_schema

logger = logging.getLogger("migrate")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"
BASE_REVISION = "0001"


def _alembic_config() -> Config:
    """Конфигурация Alembic с адресом базы из настроек приложения."""
    config = Config(str(ALEMBIC_INI))
    # Знак процента в значении настроек configparser воспринимает как
    # подстановку, поэтому экранируем его.
    config.set_main_option("sqlalchemy.url", get_settings().database_url.replace("%", "%%"))
    return config


def _stamp_existing_schema(config: Config) -> None:
    """Отметить базовую ревизию для базы, созданной до подключения Alembic.

    Если таблицы уже есть, а ``alembic_version`` нет, применяется обновление
    прежней схемы и база отмечается базовой ревизией; дальше обычный
    ``upgrade head`` добавит только новые изменения.
    """
    tables = set(inspect(engine).get_table_names())
    if "alembic_version" in tables or "conferences" not in tables:
        return

    migrate_legacy_schema()
    columns = {column["name"] for column in inspect(engine).get_columns("conferences")}
    revision = BASE_REVISION if "registration_deadline" not in columns else "head"
    command.stamp(config, revision)
    logger.info("Existing schema stamped as revision %s", revision)


def _current_revision() -> str | None:
    with engine.connect() as connection:
        return connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one_or_none()


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    settings = get_settings()
    logger.info("Applying migrations to database: %s", settings.safe_database_url)

    config = _alembic_config()
    _stamp_existing_schema(config)
    command.upgrade(config, "head")

    logger.info("Database revision: %s", _current_revision())
    return 0


if __name__ == "__main__":
    sys.exit(main())
