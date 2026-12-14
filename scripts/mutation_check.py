"""Проверка, что тесты обнаруживают изменения условий.

Скрипт по очереди меняет одно условие в исходном коде, запускает
соответствующий тест и восстанавливает файл. Если тест падает, мутант
считается убитым. Если тест проходит, мутант выжил и проверка неуспешна.

Запуск:
    make mutate
    python -m scripts.mutation_check
"""

from __future__ import annotations

import subprocess  # noqa: S404 - запуск pytest является целью скрипта
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

MUTANTS = [
    {
        "file": "app/services.py",
        "old": "if taken >= section.capacity:",
        "new": "if taken > section.capacity:",
        "test": "tests/test_applications.py::test_section_capacity_is_enforced",
        "description": "section capacity: >= changed to >",
    },
    {
        "file": "app/services.py",
        "old": "score >= 6",
        "new": "score > 6",
        "test": "tests/test_workflow.py::test_thesis_score_six_is_accepted",
        "description": "thesis score: >= changed to >",
    },
    {
        "file": "app/schemas.py",
        "old": "if starts_on is not None and value < starts_on:",
        "new": "if starts_on is not None and value <= starts_on:",
        "test": "tests/test_conferences.py::test_conference_single_day_is_allowed",
        "description": "conference dates: < changed to <=",
    },
]


def main() -> int:
    survived = 0
    for mutant in MUTANTS:
        path = ROOT / mutant["file"]
        original = path.read_text(encoding="utf-8")
        if original.count(mutant["old"]) != 1:
            print(f"SKIP: pattern not unique in {mutant['file']}")
            survived += 1
            continue
        try:
            path.write_text(original.replace(mutant["old"], mutant["new"], 1), encoding="utf-8")
            result = subprocess.run(  # noqa: S603 - команда фиксированная
                [sys.executable, "-m", "pytest", "-q", mutant["test"]],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
        finally:
            path.write_text(original, encoding="utf-8")

        if result.returncode == 0:
            print(f"SURVIVED: {mutant['description']}")
            survived += 1
        else:
            print(f"KILLED: {mutant['description']}")

    if survived:
        print(f"Mutation check failed: {survived} mutant(s) survived")
        return 1
    print("Mutation check passed: all mutants killed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
