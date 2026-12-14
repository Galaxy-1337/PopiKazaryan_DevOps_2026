"""Тесты резервного копирования и восстановления (задания 11 и 12 ЛР3).

Проверки идут на временных базах SQLite: рабочая база не затрагивается.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import create_engine, text

from app import models  # noqa: F401  (регистрация моделей в metadata)
from app.database import Base
from scripts.backup import backup_database
from scripts.backup_check import check_backup_restore
from scripts.restore import list_backups, restore_database


def _create_db(db_path: Path) -> str:
    url = f"sqlite+pysqlite:///{db_path.as_posix()}"
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO conferences "
                "(title, slug, starts_on, ends_on, location, fee_amount, is_active, created_at) "
                "VALUES ('Конференция', 'backup-conf', '2026-06-01', '2026-06-03', "
                "'Москва', 0, 1, '2026-01-01 00:00:00')"
            )
        )
    engine.dispose()
    return url


def test_backup_and_restore_sqlite(tmp_path: Path) -> None:
    """Сценарий: копия → удаление данных → восстановление → данные вернулись."""
    db_path = tmp_path / "test_backup.db"
    url = _create_db(db_path)

    archive = backup_database(url, tmp_path / "backups")
    assert archive.exists()

    engine = create_engine(url)
    try:
        with engine.begin() as connection:
            connection.execute(text("DELETE FROM conferences"))
    finally:
        engine.dispose()

    restore_database(archive, url)

    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            count = connection.execute(text("SELECT count(*) FROM conferences")).scalar_one()
    finally:
        engine.dispose()

    assert count == 1
    assert db_path.with_suffix(db_path.suffix + ".before-restore").exists()


def test_backup_fails_when_database_file_is_missing(tmp_path: Path) -> None:
    url = f"sqlite+pysqlite:///{(tmp_path / 'missing.db').as_posix()}"
    with pytest.raises(FileNotFoundError):
        backup_database(url, tmp_path / "backups")


def test_restore_fails_when_archive_is_missing(tmp_path: Path) -> None:
    url = _create_db(tmp_path / "test_restore.db")
    with pytest.raises(FileNotFoundError):
        restore_database(tmp_path / "missing-backup.db", url)


def test_list_backups_reports_files(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    backups = tmp_path / "backups"
    assert list_backups(backups) == 0
    backups.mkdir()
    (backups / "conference-20260101-120000.db").write_bytes(b"x")
    assert list_backups(backups) == 0
    assert "conference-20260101-120000.db" in capsys.readouterr().out


def test_safe_backup_check_passes() -> None:
    """Проверка, которую запускает make verify, не находит ошибок."""
    assert check_backup_restore() == []
