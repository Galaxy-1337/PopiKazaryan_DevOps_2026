# ЛР4. Чек-лист требований

Ветка: `feature/lab4-containers`, PR #29 (черновик).

Статусы: «выполнено» — изменения слиты в `develop` и подтверждены; «на ревью» — PR
открыт, локальные проверки пройдены; «материалы готовы» — подготовлены команды и
документация, финальная проверка на Linux-ВМ за Ваней; «не начато».

| № | Требование | Статус | Подтверждение |
|---|---|---|---|
| 1 | Dockerfile и `.dockerignore` | на ревью | точный базовый образ с digest, отдельный слой зависимостей, `USER appuser`, `HEALTHCHECK`, exec-форма, без лишних пакетов; `.dockerignore`: `.git`, `.venv`, `data`, `backups`, `.env`, `evidence`, кэши и отчёты |
| 2 | Воспроизводимая сборка | на ревью | `python:3.12.16-slim-bookworm@sha256:44cf1793…`, `postgres:16.16-alpine3.25@sha256:38fc304a…`, версии зависимостей закреплены, `pip install --upgrade pip` убран; две сборки с `--no-cache` собраны и сравнены |
| 3 | Непривилегированный пользователь | на ревью | `useradd --uid 1001 appuser`, `USER appuser`, `/app` принадлежит `appuser`; процесс в контейнере работает как `appuser` (uid 1001) |
| 4 | Настройки через переменные окружения | на ревью | compose передаёт настройки через `environment`, `.env` в образ не копируется и исключён `.dockerignore`; пароли по умолчанию описаны как демонстрационные |
| 5 | Корректное завершение | на ревью | `CMD` в exec-форме, `stop_grace_period: 15s`; `docker stop` завершает контейнер за 1,4 с с кодом 0, SIGTERM обработан приложением |
| 6 | Compose для приложения и БД | на ревью | сервисы `app` и `db`, PostgreSQL с фиксированной версией, приложение собирается из Dockerfile, без `latest` |
| 7 | Сеть, volume, healthcheck, порядок запуска | на ревью | сеть `conference-net`, volume `db-data`, healthcheck у БД и приложения, `depends_on: condition: service_healthy`, подключение к `db:5432` |
| 8 | Порт БД | на ревью | публикация `5432:5432` убрана, оставлен только `expose`; с хоста порт 5432 недоступен |
| 9 | Сохранность данных | материалы готовы | сценарий в [PERSISTENCE.md](PERSISTENCE.md); локально проверено: данные пережили пересоздание контейнеров и обновление образа |
| 10 | Миграции, backup/restore в контейнерах | материалы готовы | команды в [COMMANDS.md](COMMANDS.md) и [PERSISTENCE.md](PERSISTENCE.md); локально проверены `scripts.migrate` и `pg_dump`/`psql` через контейнер БД, восстановление в новый volume |
| 11 | Ограничения ресурсов | на ревью | `deploy.resources.limits`: 0,5 CPU и 512 MB для приложения и БД; обоснование в [PERSISTENCE.md](PERSISTENCE.md) |
| 12 | `make container-check` | на ревью | цель в `Makefile`, `scripts/container_check.py` проверяет контейнеры, health, доступность БД из приложения, пользователя процесса и отсутствие публикации порта БД |
| 13 | Запреты | на ревью | [CONTAINER_POLICY.md](CONTAINER_POLICY.md): запрет `latest`, запуска от root, секретов в образе, отключения healthcheck, лишних портов, изменения окружения без `make container-check` |
| 14 | Изменение через проверку | материалы готовы | правило зафиксировано в [CONTAINER_POLICY.md](CONTAINER_POLICY.md); демонстрацию изменения и `make container-check` выполняет Ваня на Linux-ВМ |

## Локальные проверки (Docker Desktop)

| Проверка | Результат |
|---|---|
| `docker compose build` | образ собран |
| `docker compose up -d` | `conference-app` и `conference-db` healthy |
| `python -m scripts.container_check` | все 6 проверок пройдены |
| `docker stop conference-app` | завершение за 1,4 с, код 0 |
| порт 5432 с хоста | недоступен |
| `docker compose down && docker compose up -d` | данные сохранились |
| пересборка образа и пересоздание | данные сохранились |
| `scripts.migrate` в контейнере | 0001 → 0002 → 0003 |
| `pg_dump` и восстановление в новый volume | данные восстановлены |

Финальная сборка и проверка — на Linux-ВМ (Ваня). DOCX-отчёты и папка `evidence`
не изменялись.

## Связанные документы

- [CONTAINER_POLICY.md](CONTAINER_POLICY.md) – запреты и обязательные проверки;
- [PERSISTENCE.md](PERSISTENCE.md) – сохранность данных, миграции, backup/restore;
- [COMMANDS.md](COMMANDS.md) – команды Docker, Compose и `container-check`;
- [REPORT_NOTES.md](REPORT_NOTES.md) – тексты для отчёта.
