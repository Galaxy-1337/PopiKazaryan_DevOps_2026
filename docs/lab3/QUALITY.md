# ЛР3. Качество кода, SAST и отчёты

## Линтер и форматирование

```bash
make quality
```

Выполняет:

- `ruff format --check .`;
- `ruff check .`.

## SAST

```bash
make sast
```

Запускает `bandit -r app -f txt -o bandit.txt`. На текущем коде замечаний нет:
0 High, 0 Medium, 0 Low.

Отчёт сохраняется в `bandit.txt`.

## Отчёты тестов и покрытия

```bash
make coverage
```

Формирует:

- `coverage.xml`;
- `htmlcov/index.html`;
- `junit.xml`;
- вывод pytest в консоль.

Порог покрытия — 60%, фактическое значение — 91,81%.

## CI

CI выполняет:

1. `ruff format --check`;
2. `ruff check`;
3. `bandit`;
4. `pytest` с coverage и JUnit;
5. smoke;
6. миграцию схемы.

Отчёты `coverage.xml`, `htmlcov/`, `junit.xml`, `bandit.txt` загружаются как артефакты.
