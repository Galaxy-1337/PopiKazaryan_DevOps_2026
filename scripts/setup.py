"""Единый сценарий первоначальной настройки проекта.

Скрипт работает на Windows и Linux, использует только стандартную библиотеку.
Он создаёт виртуальное окружение, устанавливает зависимости, копирует пример
конфигурации (не перезаписывая существующий .env) и применяет схему БД.

Запуск:
    make setup
    python -m scripts.setup
"""

from __future__ import annotations

import os
import shutil
import subprocess  # noqa: S404 - запуск venv/pip/migrate является целью скрипта
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _venv_python(venv: Path) -> Path:
    if os.name == "nt":
        return venv / "Scripts" / "python.exe"
    return venv / "bin" / "python"


def _base_python() -> str:
    """Вернуть системный Python, даже если скрипт запущен из .venv."""
    if sys.prefix == sys.base_prefix:
        return sys.executable
    name = "Scripts/python.exe" if os.name == "nt" else "bin/python3"
    candidate = Path(sys.base_prefix) / name
    return str(candidate) if candidate.exists() else sys.executable


def _run(command: list[str]) -> None:
    print("+", " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)  # noqa: S603 - команды фиксированные


def main() -> int:
    if sys.version_info < (3, 11):  # noqa: UP036 - понятная ошибка до создания venv
        print("Python 3.11+ is required", file=sys.stderr)
        return 1

    venv = ROOT / ".venv"
    if not venv.exists():
        print("[setup] creating .venv")
        _run([_base_python(), "-m", "venv", str(venv)])

    python = _venv_python(venv)
    if not python.exists():
        print(f"Virtual environment is broken: {python} not found", file=sys.stderr)
        return 1

    print("[setup] installing dependencies")
    _run([str(python), "-m", "pip", "install", "--disable-pip-version-check", "-r", "requirements-dev.txt"])

    env_file = ROOT / ".env"
    if not env_file.exists():
        shutil.copyfile(ROOT / ".env.example", env_file)
        print("[setup] .env created from .env.example")
    else:
        print("[setup] existing .env kept")

    (ROOT / "data").mkdir(exist_ok=True)

    print("[setup] applying database schema")
    _run([str(python), "-m", "scripts.migrate"])

    print("[setup] done")
    print("[setup] next: make run")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
