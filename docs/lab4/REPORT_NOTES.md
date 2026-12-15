# ЛР4. Материалы для отчёта

## 1. Dockerfile и `.dockerignore`

Задание: проверить и доработать Dockerfile и `.dockerignore`.

Сделано: базовый образ закреплён точной версией и digest
(`python:3.12.16-slim-bookworm@sha256:44cf1793…`); зависимости устанавливаются
отдельным слоем после копирования только `requirements.txt`; создан пользователь
`appuser` (uid 1001), `USER appuser`, каталог `/app` принадлежит ему; `HEALTHCHECK`
выполняется стандартной библиотекой Python, поэтому дополнительные пакеты не
устанавливаются; команда запуска в exec-форме. `.dockerignore` исключает `.git`,
`.venv`, `data`, `backups`, `.env`, `evidence`, `docs`, отчёты и кэши.

## 2. Воспроизводимая сборка

Задание: зафиксировать версии, не использовать `latest`, проверить сборку дважды.

Сделано: базовые образы закреплены версией и digest, версии зависимостей
зафиксированы в `requirements.txt`, `pip install --upgrade pip` убран (версия pip
определяется закреплённым базовым образом — pip 25.0.1). Образ собран дважды с
`--no-cache`: обе сборки успешны, образы функционально идентичны, размеры отличаются
на 156 байт, потому что слои содержат отметки времени; побайтовая воспроизводимость
Docker-слоёв не гарантируется, но версии базового образа и зависимостей
зафиксированы.

## 3. Непривилегированный пользователь

Задание: создать пользователя и проверить запуск не от root.

Сделано: `useradd --create-home --uid 1001 appuser`, `USER appuser`. Проверено:
`docker exec conference-app id -u` возвращает `1001`, проверка `container-check`
подтверждает запуск от `appuser`.

## 4. Настройки через переменные окружения

Задание: настройки и секреты передавать через окружение, не копировать `.env`.

Сделано: compose передаёт настройки через `environment`; `.env` исключён
`.dockerignore` и не попадает в образ; пароль БД не зашит в образ, а задаётся
через переменные окружения; значения по умолчанию в compose демонстрационные и
описаны в документации.

## 5. Корректное завершение

Задание: exec-форма запуска, обработка SIGTERM, завершение без принудительного kill.

Сделано: `CMD` в exec-форме, `stop_grace_period: 15s`. Проверено: `docker stop
conference-app` завершает контейнер за 1,4 секунды с кодом 0, в журнале —
«Остановка приложения», «Shutting down», «Application shutdown complete».

## 6. Compose для приложения и БД

Задание: сервисы app и db, PostgreSQL с фиксированной версией, без `latest`.

Сделано: `docker-compose.yml` содержит сервисы `app` (сборка из Dockerfile) и `db`
(`postgres:16.16-alpine3.25@sha256:38fc304a…`); тег `latest` не используется.

## 7. Сеть, volume, healthcheck и порядок запуска

Задание: явная сеть, volume, healthcheck, `depends_on: condition: service_healthy`,
подключение по имени `db`.

Сделано: объявлена сеть `conference-net` и volume `db-data`; healthcheck есть у БД
(`pg_isready`) и у приложения (в образе); `app` зависит от `db` с условием
`service_healthy`; `DATABASE_URL` указывает на `db:5432`.

## 8. Порт БД

Задание: убрать публикацию 5432 на хост.

Сделано: `ports` у `db` удалён, оставлен `expose: 5432`. Проверено: с хоста порт
5432 недоступен (`Test-NetConnection` — False), при этом приложение подключается к
базе внутри сети.

## 9. Сохранность данных

Задание: сценарий проверки данных при пересоздании контейнеров и обновлении образа.

Материалы готовы: сценарий описан в `docs/lab4/PERSISTENCE.md`. Локально проверено:
конференция `persistence-check` сохранилась после `docker compose down` и
`docker compose up -d`, а также после пересборки образа и `--force-recreate`.

## 10. Миграции, backup/restore в контейнерах

Задание: команды и документация для миграций, backup, restore и восстановления в
новый volume.

Материалы готовы: команды в `docs/lab4/COMMANDS.md` и `docs/lab4/PERSISTENCE.md`.
Клиента PostgreSQL в образе приложения нет, поэтому backup и restore выполняются
через контейнер БД (`pg_dump`/`psql`). Локально проверено: `python -m scripts.migrate`
в контейнере (stamp 0001 → 0002 → 0003), `pg_dump` (дамп 36 КБ), восстановление в
новый volume после `docker compose down -v` (конференция `devops-conf-2026` вернулась).

## 11. Ограничения ресурсов

Задание: задать разумные лимиты и обосновать.

Сделано: `deploy.resources.limits` — 0,5 CPU и 512 MB для приложения и БД,
резерв — 0,25 CPU и 128 MB; лимиты не нулевые и не бесконечные. Обоснование — в
`docs/lab4/PERSISTENCE.md`.

## 12. `make container-check`

Задание: цель Makefile, проверяющая контейнеры, health, доступность БД из
приложения, пользователя процесса и отсутствие публикации порта БД.

Сделано: цель `container-check` в `Makefile`; `scripts/container_check.py` расширен
проверками контейнеров, пользователя, доступности базы из приложения и публикации
порта 5432. Все 6 проверок локально пройдены.

## 13. Запреты

Задание: зафиксировать запреты контейнерного окружения.

Сделано: `docs/lab4/CONTAINER_POLICY.md` — запрет `latest`, запуска от root,
секретов в образе, отключения healthcheck, лишних портов, изменения окружения без
`make container-check`.

## 14. Изменение через проверку

Правило зафиксировано в `docs/lab4/CONTAINER_POLICY.md`; демонстрацию изменения и
`make container-check` на Linux-ВМ выполняет Ваня.

## Локальные проверки (Docker Desktop)

```
docker compose build        -> образ собран
docker compose up -d        -> conference-app (healthy), conference-db (healthy)
make container-check        -> Container check passed
docker stop conference-app  -> 1.4 s, exit code 0
docker compose down/up      -> данные сохранились
docker compose build + recreate -> данные сохранились
scripts.migrate в контейнере -> 0001 -> 0002 -> 0003
pg_dump + restore в новый volume -> conferences=1, devops-conf-2026
```

DOCX-отчёты и папка `evidence` не изменялись.
