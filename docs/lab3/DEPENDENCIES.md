# ЛР3. Версии зависимостей

## Основные зависимости

`requirements.txt` содержит точные версии основных библиотек:

- FastAPI;
- Uvicorn;
- SQLAlchemy;
- Pydantic и pydantic-settings;
- email-validator;
- Jinja2;
- python-multipart;
- psycopg2-binary;
- alembic (миграции схемы).

## Зависимости разработки

`requirements-dev.txt` содержит точные версии:

- pytest;
- pytest-cov;
- coverage;
- httpx;
- ruff;
- bandit.

Файл подключает `requirements.txt`, поэтому установка `requirements-dev.txt` задаёт и runtime-зависимости.

## Где ещё зафиксировано

Те же версии указаны в `pyproject.toml`:

- `[project].dependencies`;
- `[project.optional-dependencies].dev`.

## Как проверяется

```bash
python -m pip install -r requirements-dev.txt
python -m pip check
```

`pip check` не должен сообщать о конфликтах.

## Правило изменений

Новую зависимость добавляют:

1. в `requirements.txt` или `requirements-dev.txt` с точной версией;
2. в `pyproject.toml`;
3. в `docs/lab3/DEPENDENCIES.md`;
4. затем запускают `make verify`.
