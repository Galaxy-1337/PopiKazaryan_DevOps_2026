# ЛР5. CI/CD в GitHub Actions

## Выбор системы

Выбрана **GitHub Actions** — это «другая система» из условия ЛР5. Репозиторий уже размещён на GitHub, поэтому не нужно отдельно поднимать GitLab или Jenkins и выделять сервер. GitHub Actions поддерживает:

- запуск на push, pull request и изменениях основной ветки;
- несколько независимых jobs;
- Docker-in-Docker;
- секреты, кэш, артефакты и обязательные проверки;
- публикацию образа в GHCR.

## Триггеры

```yaml
on:
  push:
    branches: ["**"]
  pull_request:
    branches: [main]
  workflow_dispatch:
```

Каждый push в любую ветку и каждый PR в `main` запускают pipeline. Изменение основной ветки приходит через push в `main`.

## Jobs

| Job | Что делает |
|---|---|
| Style | `ruff format --check` и `ruff check` |
| Tests | pytest с покрытием, XML/HTML и junit-отчётами; smoke-проверка приложения |
| Migrations | `scripts.migrate` и `scripts.migration_check` на отдельной CI-базе |
| Backup and restore | `scripts.backup_check` на временной базе |
| Security | Bandit, `pip-audit`, `scripts.secret_scan` |
| Container check | Compose в DinD, затем `make container-check` |
| Build and scan image | сборка образа приложения, Trivy, сохранение образа |
| Publish image | загрузка образа и публикация в GHCR с тегом commit SHA |

`build` зависит от всех проверок. `publish` зависит от `build` и выполняется только для push в `main`. Если любая проверка упала, build не запускается, publish пропускается, образ не публикуется.

## Docker-in-Docker

Во всех jobs используется сервис:

```yaml
services:
  docker:
    image: docker:27.1.1-dind
    options: --privileged
    ports:
      - "2375:2375"
```

`DOCKER_HOST=tcp://127.0.0.1:2375`. Сервис DinD — отдельный Docker-демон внутри job. Проверочные контейнеры, Compose, сборка и Trivy запускаются через этот демон.

Рабочая копия репозитория монтируется в DinD-сервис, поэтому контейнеры проверок получают доступ к файлам проекта. Перед запуском проверок job ждёт готовности Docker-демона.

## Кэширование зависимостей

Перед проверками выполняется `actions/cache@v4` по пути `.pip-cache`. `PIP_CACHE_DIR=/src/.pip-cache` передаётся внутрь контейнеров. Ключ кэша зависит от `requirements.txt` и `requirements-dev.txt`.

Локально и в CI используются одни и те же команды:

- `ruff format --check .`, `ruff check .`;
- `pytest --cov=app ... --cov-fail-under=60`;
- `python -m scripts.migrate`, `python -m scripts.migration_check`;
- `python -m scripts.backup_check`;
- `bandit -r app -f txt -o bandit.txt`;
- `make container-check`.

## Отдельная тестовая база

Tests используют отдельную SQLite-базу `data/ci.db`. Migrations — `data/ci-migrations.db`. Тестовая конфигурация уже изолирует тесты от рабочей базы; в CI дополнительно задаются явные `DATABASE_URL` и `SEED_DEMO_DATA`.

## Отчёты

- Tests: `coverage.xml`, `htmlcov/`, `junit.xml` — артефакт `test-reports`.
- Security: `bandit.txt`, `pip-audit.txt`, `secret-scan.txt` — артефакт `security-reports`.
- Build: `trivy.txt` — артефакт `trivy-report`.
- Build: `conference-image.tar.gz` — артефакт `conference-image`.

## Образ и публикация

Образ собирается как `conference:${GITHUB_SHA}`. Trivy проверяет его с порогами `HIGH,CRITICAL` и `--ignore-unfixed`; при находках job завершается ошибкой.

Публикация:

```text
ghcr.io/galaxy-1337/popikazaryan_devops_2026:<commit_sha>
```

Тег `latest` не используется. Публикация идёт только после успешных проверок и только из `main`.

## Секреты

`GITHUB_TOKEN` используется для входа в GHCR и передаётся через `secrets.GITHUB_TOKEN`, а не в открытом виде. Пароли демонстрационных учётных записей и PostgreSQL в CI передаются через GitHub Actions secrets:

- `CI_ADMIN_PASSWORD`;
- `CI_DEMO_PASSWORD`;
- `CI_PARTICIPANT_PASSWORD`;
- `CI_POSTGRES_PASSWORD`.

В workflow нет этих значений в открытом виде. В `.env` и Git секреты не коммитятся.

## Защита критических файлов

`.github/CODEOWNERS` назначает владельцев на:

- `tests/`;
- `Makefile`;
- `pyproject.toml`;
- `requirements*.txt`;
- `.github/`;
- `scripts/mutation_check.py`, `scripts/secret_scan.py`;
- `Dockerfile`, `docker-compose.yml`.

В настройках репозитория включаются:

- обязательный PR перед merge в `main`;
- обязательные проверки CI;
- требование review от code owners;
- запрет прямого push в `main`.

Попытка удалить тест, изменить порог или отключить проверку требует изменения защищённого файла и review владельца.

## Демонстрация на защите

1. Сломать тест или миграцию в отдельной ветке — job Tests/Migrations падает, Build и Publish не запускаются.
2. Добавить тестовый секрет в ветку — job Security должен найти его.
3. Показать, что после падения проверки образ не появился в GHCR.
4. Показать CODEOWNERS и правила ветки.
5. Объяснить, что локальные команды и CI проверяют один и тот же набор требований.
