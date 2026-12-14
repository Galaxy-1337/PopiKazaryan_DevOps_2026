"""Проверка тестовой конфигурации и изоляции тестовой базы."""

from __future__ import annotations

import os


def test_dotenv_is_disabled_for_tests() -> None:
    assert os.environ.get("CONFERENCE_SKIP_DOTENV") == "1"


def test_tests_use_isolated_sqlite_database() -> None:
    from app.database import engine

    assert engine.url.get_backend_name() == "sqlite"
    assert "test" in (engine.url.database or "").lower()
