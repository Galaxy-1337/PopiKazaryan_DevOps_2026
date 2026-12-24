# ЛР5. Заметки для отчёта

## Выбор CI

Выбрана GitHub Actions как «другая система» из условия. Репозиторий уже находится на GitHub, поэтому не требуется разворачивать GitLab или Jenkins. Используются Linux-раннеры GitHub, Docker-in-Docker, GHCR для публикации образа и встроенные секреты.

## Pipeline

Workflow `.github/workflows/ci.yml` запускается на push, pull request в `main` и вручную. Jobs разделены на:

- Style;
- Tests;
- Migrations;
- Backup and restore;
- Security;
- Container check;
- Build and scan image;
- Publish image.

Каждый job использует сервис `docker:27.1.1-dind`. Проверки выполняются в контейнерах, а Compose, сборка образа и Trivy работают через Docker-демон DinD. Перед проверками job ждёт готовности `docker info`.

## Локальные и серверные проверки

В CI используются те же команды, что и локально:

- `ruff format --check .`, `ruff check .`;
- `pytest --cov=app --cov-fail-under=60`;
- `python -m scripts.migrate`, `python -m scripts.migration_check`;
- `python -m scripts.backup_check`;
- `bandit`, `scripts.secret_scan`, `pip-audit`;
- `make container-check`.

Это важно, потому что локальная проверка и CI проверяют один и тот же контракт качества. CI не заменяет тесты другой логикой.

## Тестовая БД и отчёты

Tests используют `data/ci.db`, migrations — `data/ci-migrations.db`, smoke — `data/smoke.db`. Рабочая база не затрагивается. Сохраняются:

- `coverage.xml`, `htmlcov/`, `junit.xml`;
- `bandit.txt`, `pip-audit.txt`, `secret-scan.txt`;
- `trivy.txt`;
- `conference-image.tar.gz`.

## Безопасность

Bandit ищет опасные конструкции в Python-коде. `pip-audit` проверяет зависимости по базе уязвимостей. `scripts.secret_scan` ищет токены, ключи и пароли в исходниках и workflow. Trivy сканирует готовый образ с порогами HIGH и CRITICAL.

В workflow нет открытых паролей: демонстрационные пароли и пароль PostgreSQL передаются через GitHub Actions secrets. Для GHCR используется `secrets.GITHUB_TOKEN`.

## Публикация

Образ собирается с тегом `conference:<GITHUB_SHA>`. Trivy проверяет его до сохранения. Job `publish` запускается только после `build` и только при push в `main`. Образ публикуется в:

```text
ghcr.io/galaxy-1337/popikazaryan_devops_2026:<commit_sha>
```

Тег `latest` не используется. Если падает любая обязательная проверка, `build` не запускается, `publish` пропускается.

## Защита критических файлов

`.github/CODEOWNERS` назначает владельцев на `tests/`, `Makefile`, `pyproject.toml`, `requirements*.txt`, `.github/`, `Dockerfile`, `docker-compose.yml` и скрипты проверок. В `main` включаются обязательные проверки, PR и review code owners. Удалить тест или ослабить проверку без согласования владельца нельзя.

## Демонстрация

- Успешный run: все jobs зелёные, publish создаёт образ с SHA.
- Дефектное изменение в тесте или миграции: соответствующий job падает, build и publish не выполняются.
- Тестовый секрет: job Security находит его и завершается ошибкой.
- Защита файлов: PR с изменением `tests/` требует review code owner; прямой push в `main` запрещён.

## Кэширование

`actions/cache` сохраняет `.pip-cache`, а контейнеры проверок используют его через `PIP_CACHE_DIR=/src/.pip-cache`. Ключ кэша зависит от `requirements.txt` и `requirements-dev.txt`.
