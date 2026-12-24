"""Поиск секретов в исходниках проекта.

Сканирует только текстовые файлы, которые могут содержать рабочие секреты:
исходники приложения, скрипты, workflow, конфигурацию. Тесты и документация
исключаются, чтобы демонстрационные пароли не давали ложных срабатываний.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("private key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b")),
    ("GitHub fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{30,}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b")),
    ("Stripe secret key", re.compile(r"\bsk_live_[0-9A-Za-z]{20,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    (
        "hardcoded credential",
        re.compile(r"(?i)\b(?:password|passwd|secret|token|api[_-]?key)\s*[:=]\s*['\"]([^'\"\n]{16,})['\"]"),
    ),
]

SCAN_ROOTS = ("app", "scripts", ".github")
ROOT_FILES = (
    ".env.example",
    "Dockerfile",
    "docker-compose.yml",
    "Makefile",
    "pyproject.toml",
    "requirements.txt",
    "requirements-dev.txt",
)
SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    "data",
    "backups",
    "htmlcov",
    "docs",
    "evidence",
    "tests",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
}
TEXT_SUFFIXES = {".py", ".yml", ".yaml", ".toml", ".ini", ".cfg", ".env", ".sh", ".ps1"}


def iter_files() -> list[Path]:
    files: list[Path] = []
    for root in SCAN_ROOTS:
        directory = ROOT / root
        if not directory.exists():
            continue
        for path in directory.rglob("*"):
            if not path.is_file():
                continue
            if any(part in SKIP_DIRS for part in path.parts):
                continue
            if path.suffix.lower() not in TEXT_SUFFIXES and path.name != "Dockerfile":
                continue
            files.append(path)
    for name in ROOT_FILES:
        path = ROOT / name
        if path.is_file():
            files.append(path)
    return sorted(set(files))


def scan_file(path: Path) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []
    findings: list[str] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(line):
                findings.append(f"{path.relative_to(ROOT)}:{line_number}: {label}")
    return findings


def main() -> int:
    global ROOT
    parser = argparse.ArgumentParser(description="Поиск секретов в репозитории")
    parser.add_argument("--root", type=Path, default=ROOT, help="корень репозитория")
    args = parser.parse_args()
    ROOT = args.root.resolve()
    findings: list[str] = []
    for path in iter_files():
        findings.extend(scan_file(path))
    if findings:
        print("SECRETS FOUND:")
        for finding in findings:
            print(f"  {finding}")
        return 1
    print(f"Secret scan passed: checked {len(iter_files())} files, no secrets found")
    return 0


if __name__ == "__main__":
    sys.exit(main())
