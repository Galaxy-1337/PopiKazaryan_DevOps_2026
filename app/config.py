"""Конфигурация приложения.

Все параметры читаются из переменных окружения (файл ``.env`` при локальном
запуске). Секреты в коде не хранятся — только безопасные значения по умолчанию,
пригодные исключительно для локальной разработки.
"""

from __future__ import annotations

import os
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Настройки приложения, собираемые из переменных окружения."""

    model_config = SettingsConfigDict(
        # Файл .env читается при обычном запуске. В тестах и в CI он отключён
        # переменной CONFERENCE_SKIP_DOTENV: иначе локальные настройки
        # разработчика влияли бы на результаты автоматических тестов.
        env_file=None if os.environ.get("CONFERENCE_SKIP_DOTENV") else ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Приложение ---------------------------------------------------
    app_name: str = Field(default="Конференция")
    app_env: str = Field(default="local")
    app_debug: bool = Field(default=True)
    app_host: str = Field(default="127.0.0.1")
    app_port: int = Field(default=8000)
    image_tag: str = Field(default="unknown")

    # --- Журналирование --------------------------------------------------
    # Уровень и формат журнала. JSON-формат нужен, чтобы записи можно было
    # разбирать автоматически; текст — чтобы читать глазами при разработке.
    log_level: str = Field(default="INFO")
    log_format: str = Field(default="text", pattern="^(text|json)$")

    # --- База данных ---------------------------------------------------
    database_url: str = Field(default="sqlite+pysqlite:///./data/conference.db")

    # --- Администратор -------------------------------------------------
    # Внимание: адрес должен быть синтаксически корректным. Служебные зоны
    # (.local, .internal, .localhost) не проходят проверку EmailStr, поэтому
    # используется домен example.com из RFC 2606. Значение по умолчанию
    # совпадает с тем, что описано в документации и в .env.example.
    admin_email: str = Field(default="organizer@example.com")
    admin_password: str = Field(default="ChangeMe_12345")
    admin_full_name: str = Field(default="Администратор программы")

    # --- Демонстрационные данные ---------------------------------------
    seed_demo_data: bool = Field(default=True)

    # --- Учётные записи -------------------------------------------------
    # Единый пароль для демонстрационных учётных записей. Пароль используется
    # только при наполнении базы и подлежит замене в эксплуатации.
    demo_password: str = Field(default="Conference2026")

    # Учётная запись участника — универсальная (одна на всех): ФИО и почту
    # участник указывает в каждой заявке, поэтому учётная запись не привязана ни
    # к кому персонально. Если пароль не задан, используется DEMO_PASSWORD.
    participant_email: str = Field(default="polzovatel@example.ru")
    participant_password: str = Field(default="")
    participant_full_name: str = Field(default="Пользователь")

    # --- Правила предметной области ------------------------------------
    section_capacity: int = Field(default=3, ge=1)
    hotel_confirmation_hours: int = Field(default=48, ge=1)
    abstract_max_size_kb: int = Field(default=512, ge=1)

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def effective_admin_password(self) -> str:
        """Пароль администратора с учётом демонстрационного режима.

        Если ``ADMIN_PASSWORD`` оставлен значением по умолчанию, используется
        общий пароль демонстрационных учётных записей (``DEMO_PASSWORD``) —
        так на защите достаточно помнить один пароль. Явно заданный
        ``ADMIN_PASSWORD`` всегда имеет приоритет: это важно для эксплуатации,
        тестов и автоматических проверок.
        """
        if self.admin_password != Settings.model_fields["admin_password"].default:
            return self.admin_password
        return self.demo_password or self.admin_password

    @property
    def effective_participant_password(self) -> str:
        """Пароль демонстрационного участника.

        Берётся из ``PARTICIPANT_PASSWORD``, а если он не задан — из
        ``DEMO_PASSWORD``: на защите достаточно помнить один пароль.
        """
        return self.participant_password or self.demo_password or self.admin_password

    @property
    def safe_database_url(self) -> str:
        """URL базы данных без пароля — для логов и служебных ответов."""
        url = self.database_url
        if "@" not in url or "://" not in url:
            return url
        scheme, rest = url.split("://", 1)
        creds, host = rest.split("@", 1)
        user = creds.split(":", 1)[0]
        return f"{scheme}://{user}:***@{host}"


@lru_cache
def get_settings() -> Settings:
    """Вернуть singleton-настройки приложения."""
    return Settings()
