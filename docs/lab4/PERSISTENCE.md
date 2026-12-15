# ЛР4. Сохранность данных, миграции и резервные копии в контейнерах

## Volume базы данных

Данные PostgreSQL хранятся в именованном volume `conference_db-data`
(объявлен в `docker-compose.yml` как `db-data`). Volume не удаляется командами
`docker compose down`, `docker compose stop`, `docker compose restart` и при
пересборке образа. Данные удаляются только явной командой `docker compose down -v`
или `docker volume rm conference_db-data`.

## Сценарий сохранности данных (задание 9)

Выполняет Ваня на Linux-ВМ:

```bash
# 1. Запуск окружения
docker compose up --build -d
docker compose ps

# 2. Создание тестовых данных: вход администратором и создание конференции
curl -c cookies.txt -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"organizer@example.com","password":"Conference2026"}'
curl -b cookies.txt -X POST http://127.0.0.1:8000/api/v1/conferences \
  -H 'Content-Type: application/json' \
  -d '{"title":"Проверка сохранности","slug":"persistence-check","starts_on":"2026-09-01","ends_on":"2026-09-02"}'

# 3. Пересоздание контейнеров без удаления volume
docker compose down
docker compose up -d
docker compose ps

# 4. Проверка данных
curl -b cookies.txt "http://127.0.0.1:8000/api/v1/conferences?limit=200"

# 5. Обновление образа и повторная проверка
docker compose build
docker compose up -d --force-recreate
curl -b cookies.txt "http://127.0.0.1:8000/api/v1/conferences?limit=200"
```

Ожидаемый результат: конференция `persistence-check` присутствует после шагов 4 и 5.

### Результат локальной проверки (Docker Desktop)

| Шаг | Результат |
|---|---|
| создание конференции | HTTP 201 |
| `docker compose down` + `docker compose up -d` | конференция найдена, всего 2 |
| `docker compose build` + `docker compose up -d --force-recreate` | конференция найдена, всего 2 |
| удаление тестовой конференции после проверки | HTTP 204 |

## Миграции в контейнере (задание 10)

Приложение при старте создаёт отсутствующие таблицы, но не изменяет существующие.
После обновления образа к уже существующей базе применяются миграции Alembic:

```bash
docker compose up -d --build
docker compose ps                       # дождаться healthy у conference-db
docker compose run --rm app python -m scripts.migrate
docker compose up -d --force-recreate   # перезапуск приложения
make container-check
```

Команда `docker compose run --rm app python -m scripts.migrate` запускает одноразовый
контейнер с тем же образом и окружением, применяет `alembic upgrade head` и удаляется.
Для базы, созданной до подключения Alembic, `scripts.migrate` выставит базовую
ревизию и применит только недостающие изменения.

Проверено локально: база в volume была старой схемы, миграция прошла
`stamp 0001 → 0002 → 0003`, после перезапуска приложение стало healthy.

## Резервное копирование PostgreSQL (задание 10)

В образе приложения клиента PostgreSQL (`pg_dump`, `psql`) нет: это уменьшает образ.
Выбранный вариант — выполнять backup и restore через контейнер базы
`postgres:16.16-alpine3.25`, в котором эти утилиты есть.

```bash
# Резервная копия
docker compose exec -T db pg_dump -U conference -d conference -f /tmp/conference-backup.sql
docker cp conference-db:/tmp/conference-backup.sql backups/conference-backup.sql
```

Если `docker cp` в путь с не-ASCII символами не срабатывает, копируйте через
временный ASCII-путь.

## Восстановление PostgreSQL (задание 10)

Восстановление в существующую базу (схема уже создана):

```bash
docker cp backups/conference-backup.sql conference-db:/tmp/restore.sql
docker compose exec -T db psql -U conference -d conference -f /tmp/restore.sql
```

Восстановление в новый volume (сценарий «авария»):

```bash
docker compose down -v                      # volume удаляется
docker compose up -d db                     # чистая база, дождаться healthy
docker cp backups/conference-backup.sql conference-db:/tmp/restore.sql
docker compose exec -T db psql -U conference -d conference -f /tmp/restore.sql
docker compose up -d                        # приложение
make container-check
```

### Результат локальной проверки

| Шаг | Результат |
|---|---|
| `pg_dump` в контейнере БД | дамп 36 КБ |
| `docker compose down -v` и `up -d db` | чистый volume, БД healthy |
| `psql -f /tmp/restore.sql` | ошибок нет |
| данные | `conferences=1`, `devops-conf-2026` |
| приложение после восстановления | healthy |

## Ограничения ресурсов (задание 11)

В `docker-compose.yml` заданы лимиты и резерв:

| Сервис | CPU limit | Память limit | CPU reserved | Память reserved |
|---|---|---|---|---|
| `app` | 0,5 | 512 MB | 0,25 | 128 MB |
| `db` | 0,5 | 512 MB | 0,25 | 128 MB |

Обоснование:

- приложение — один процесс uvicorn с небольшой нагрузкой учебного стенда; 0,5 CPU
  достаточно, 512 MB покрывает Python, SQLAlchemy и обработку запросов с запасом;
- PostgreSQL 16 — при малом объёме учебных данных хватает 512 MB, а 0,5 CPU не
  допускает избыточного потребления при фоновых задачах; резерв 128 MB оставляет
  сервисам гарантированный минимум;
- лимиты не нулевые и не бесконечные, значение можно изменить в `docker-compose.yml`,
  обоснование при изменении фиксируется в этом документе.

## Связанные документы

- [CHECKLIST.md](CHECKLIST.md) – статусы заданий;
- [CONTAINER_POLICY.md](CONTAINER_POLICY.md) – запреты и обязательные проверки;
- [COMMANDS.md](COMMANDS.md) – команды Docker, Compose и `container-check`.
