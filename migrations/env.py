"""Окружение Alembic для проекта «Конференция».

Адрес базы берётся из настроек приложения (``DATABASE_URL``), если в
``alembic.ini`` не задан явный адрес. Метаданные — модели приложения.
В SQLite включён режим ``render_as_batch``: он позволяет менять колонки и
ограничения через пересборку таблицы.
"""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app import models  # noqa: F401  (регистрация моделей в metadata)
from app.config import get_settings
from app.database import Base

config = context.config

if config.config_file_name is not None and config.attributes.get("configure_logger", True):
    # disable_existing_loggers=False сохраняет логгеры приложения (например,
    # журнал «conference»), иначе после запуска Alembic они перестают писать.
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def _database_url() -> str:
    """Адрес базы: из alembic.ini или из настроек приложения."""
    url = config.get_main_option("sqlalchemy.url") or ""
    if not url or url.startswith("driver://"):
        url = get_settings().database_url
    return url


def run_migrations_offline() -> None:
    """Режим без подключения к базе (вывод SQL)."""
    url = _database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        render_as_batch=url.startswith("sqlite"),
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Обычный режим: подключение к базе и применение миграций."""
    section = config.get_section(config.config_ini_section, {})
    section["sqlalchemy.url"] = _database_url()
    connectable = engine_from_config(section, prefix="sqlalchemy.", poolclass=pool.NullPool)

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            render_as_batch=connection.dialect.name == "sqlite",
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
