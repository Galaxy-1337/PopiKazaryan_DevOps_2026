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
| `make migrate` | применяет миграции Alembic (`alembic upgrade head`) | `make migrate` |
| `make migrate-check` | проверяет миграции на временной базе | `make migrate-check` |
| `make backup` | создаёт резервную копию | `make backup` |
| `make backup-check` | безопасная проверка backup/restore на временной базе | `make backup-check` |
| `make restore FILE=...` | восстанавливает базу из копии | `make restore FILE=backups/conference-20261215-020019.db` |
| `make verify` | полный локальный контроль | `make verify` |

## `make verify`

Выполняет по порядку:

1. `ruff format --check`;
2. `ruff check`;
3. `bandit -r app`;
4. `pytest` с покрытием и порогом 60%;
5. `python -m scripts.smoke`;
6. `python -m scripts.migration_check` – миграции на временной базе;
7. `python -m scripts.backup_check` – backup/restore на временной базе.

Команда завершается кодом 0, только если пройдены все шаги. Тот же набор шагов
выполняют `scripts\dev.ps1 verify` и CI.

## Миграции

```bash
make migrate            # применить все миграции
make migrate-check      # проверить цепочку миграций на временной базе
alembic upgrade head    # то же для пустой базы
alembic current         # текущая ревизия
alembic history         # список ревизий
alembic downgrade 0001  # откат до ревизии
```

Подробнее — [MIGRATIONS.md](MIGRATIONS.md).

## Резервное копирование

```bash
make backup
make restore FILE=backups/conference-20261215-020019.db
make backup-check
```

Подробнее — [BACKUP_RESTORE.md](BACKUP_RESTORE.md).

## Windows-обёртка

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\dev.ps1 setup
powershell -ExecutionPolicy Bypass -File .\scripts\dev.ps1 verify
```

Флаг `-ExecutionPolicy Bypass` нужен, если PowerShell блокирует локальный скрипт.
