# ЛР4. Команды Docker, Compose и container-check

## Docker Compose

```bash
docker compose up --build -d        # собрать образ и запустить app + db
docker compose ps                   # состояние и healthcheck контейнеров
docker compose logs -f app          # журнал приложения
docker compose logs -f db           # журнал базы данных
docker compose restart app          # перезапуск приложения
docker compose down                 # остановить и удалить контейнеры (volume сохраняется)
docker compose down -v              # удалить контейнеры и volume (данные пропадут)
```

## Make и PowerShell

```bash
make up                 # docker compose up --build -d
make down               # docker compose down
make container-check    # полная проверка контейнерного окружения
```

```powershell
.\scripts\dev.ps1 up
.\scripts\dev.ps1 down
.\scripts\dev.ps1 container-check
```

## container-check

`make container-check` вызывает `python -m scripts.container_check`, который проверяет:

1. контейнеры `conference-app` и `conference-db` запущены;
2. приложение отвечает на `/internal/health` (`{"status": "ok"}`);
3. база данных доступна из контейнера приложения (подключение через `app.config`);
4. процесс приложения работает не от root (`id -u` не равен 0);
5. порт 5432 не опубликован на хост.

Переменные окружения проверки:

| Переменная | Назначение | По умолчанию |
|---|---|---|
| `APP_BASE_URL` | адрес приложения на хосте | `http://127.0.0.1:8000` |
| `APP_CONTAINER` | имя контейнера приложения | `conference-app` |
| `DB_CONTAINER` | имя контейнера БД; пустое значение пропускает проверки БД | `conference-db` |
| `CONTAINER_CHECK_SKIP_DOCKER=1` | пропустить docker-проверки (внешний запуск) | не задано |

В CI контейнер называется `conference-ci` и база не запускается, поэтому задаются
`APP_CONTAINER=conference-ci` и `DB_CONTAINER=""`.

## Миграции в контейнере

```bash
docker compose up -d --build
docker compose run --rm app python -m scripts.migrate
docker compose up -d --force-recreate
make container-check
```

## Резервное копирование и восстановление PostgreSQL

Клиента PostgreSQL в образе приложения нет: backup и restore выполняются через
контейнер базы, где есть `pg_dump` и `psql`.

```bash
# Дамп
docker compose exec -T db pg_dump -U conference -d conference -f /tmp/conference-backup.sql
docker cp conference-db:/tmp/conference-backup.sql backups/conference-backup.sql

# Восстановление в существующую базу
docker cp backups/conference-backup.sql conference-db:/tmp/restore.sql
docker compose exec -T db psql -U conference -d conference -f /tmp/restore.sql

# Восстановление в новый volume
docker compose down -v
docker compose up -d db
docker cp backups/conference-backup.sql conference-db:/tmp/restore.sql
docker compose exec -T db psql -U conference -d conference -f /tmp/restore.sql
docker compose up -d
make container-check
```

Сценарий сохранности данных и обоснование лимитов — в [PERSISTENCE.md](PERSISTENCE.md).

## Проверка качества до/после изменения

```bash
make verify             # локальный набор проверок приложения
make container-check    # проверка контейнерного окружения
```

## Сборка образа

```bash
docker compose build
docker build -t conference-app:local .
docker image inspect conference-app:local --format '{{.Id}} {{.Size}}'
```

Базовые образы закреплены:

- приложение: `python:3.12.16-slim-bookworm@sha256:44cf1793…`;
- база: `postgres:16.16-alpine3.25@sha256:38fc304a…`.
