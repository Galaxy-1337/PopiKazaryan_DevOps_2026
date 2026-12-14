# ЛР3. Команды проекта

## Единая точка входа

Linux, macOS, Windows с `make`:

```bash
make help
```

Windows без `make`:

```powershell
.\scripts\dev.ps1 help
```

Обе обёртки выполняют одни и те же операции. `make setup` вызывает `scripts/setup.py`,
`make run` запускает uvicorn, остальные цели вызывают существующие модули `scripts.*`.

## Команды

| Команда | Что делает | Пример |
|---|---|---|
| `make setup` | создаёт `.venv`, устанавливает зависимости, готовит `.env`, применяет схему | `make setup` |
| `make run` | запускает приложение на `127.0.0.1:8000` | `make run` |
| `make test` | запускает pytest | `make test` |
| `make coverage` | тесты с покрытием, порог 60%, XML/HTML-отчёты | `make coverage` |
| `make mutate` | проверяет, что тесты ловят изменение условий | `make mutate` |
| `make quality` | проверяет форматирование и линтер | `make quality` |
| `make lint` | только `ruff check` | `make lint` |
| `make sast` | статический анализ безопасности (`bandit`) | `make sast` |
| `make format` | форматирует код | `make format` |
| `make migrate` | применяет схему БД через `scripts.migrate` | `make migrate` |
| `make backup` | создаёт резервную копию | `make backup` |
| `make restore FILE=...` | восстанавливает БД из копии | `make restore FILE=backups/conference-20261214-235136.db` |
| `make verify` | полный локальный контроль | `make verify` |

## `make verify`

Сейчас выполняет:

1. `ruff format --check`;
2. `ruff check`;
3. `pytest`;
4. `python -m scripts.smoke`.

В следующих заданиях ЛР3 в `verify` будут добавлены SAST, покрытие, миграции и проверка
backup/restore.

## Windows-обёртка

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\dev.ps1 setup
powershell -ExecutionPolicy Bypass -File .\scripts\dev.ps1 verify
```

Флаг `-ExecutionPolicy Bypass` нужен, если PowerShell блокирует локальный скрипт.
