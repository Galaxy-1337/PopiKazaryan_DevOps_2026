# ЛР6. Continuous Delivery и проверка работающего релиза

## Цель

CI собирает и публикует образ, но не считает релиз успешным. CD разворачивает уже проверенный образ в отдельном тестовом/предэксплуатационном окружении и принимает версию только после пост-деплой проверок.

Цепочка:

```text
задача → ветка → локальные проверки → PR → CI → образ в GHCR → CD → проверка релиза
```

## Окружение

- Целевая ВМ: `conference-app`, отдельное окружение `preprod`.
- Каталог: `/opt/conference-cd`.
- Compose-проект: `conference-cd`, свои контейнеры, сеть и volume.
- Приложение доступно на порту `18000`.
- Пользователь для деплоя: `deploy`, отдельный SSH-ключ.
- Образ: `ghcr.io/galaxy-1337/popikazaryan_devops_2026:<commit_sha>`.

На целевом сервере не выполняется `docker build`: CD только скачивает образ из registry.

## CI и CD

CI workflow после успешных проверок публикует образ в GHCR. CD workflow `CD` запускается через `workflow_run` после успешного CI по push в `main`.

Дополнительно CD можно запустить вручную:

- `image_tag` — полный commit SHA для развёртывания конкретной версии;
- `rollback=true` — вернуть предыдущую версию.

Ограничения:

- деплой только для `main`;
- ручной запуск только из `main`;
- одновременные запуски ограничены `concurrency: cd-preprod`;
- deploy job выполняется на self-hosted runner `lab6-cd-runner` (ВМ `conference-db`), потому что GitHub-hosted runner не имеет доступа к локальной сети VirtualBox.

## Конфигурация отдельно от образа

Файл `/opt/conference-cd/.env` содержит параметры окружения и не входит в образ. В нём заданы:

- `POSTGRES_PASSWORD` и параметры БД;
- `APP_ENV=preprod`;
- `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `DEMO_PASSWORD`;
- `PARTICIPANT_EMAIL`, `PARTICIPANT_PASSWORD`.

В образ передаётся только `IMAGE_TAG` и обычные переменные окружения. Пароли не попадают в Git.

## Деплой

`deploy/cd-deploy.sh`:

1. проверяет формат `IMAGE_TAG`;
2. проверяет наличие обязательных переменных в `.env`;
3. скачивает образ из GHCR;
4. сохраняет предыдущий тег в `.previous_tag`;
5. запускает Compose без сборки: `docker compose up -d --no-build`;
6. ждёт `running/healthy` для `conference-cd-app` и `conference-cd-db` через `docker inspect`;
7. запускает пост-деплой проверку.

## Пост-деплой проверка

`deploy/cd-post-deploy.py` проверяет:

- `GET /internal/health`;
- вход администратора;
- `GET /version` и совпадение `image_tag` с развёрнутым тегом;
- основной сценарий: создание конференции через API.

`/version` теперь возвращает `image_tag`; версия читается из переменной `IMAGE_TAG`, которую передаёт Compose.

Если проверка падает, релиз считается неуспешным; если есть `.previous_tag`, автоматически выполняется rollback.

## Rollback

`deploy/cd-rollback.sh` читает `.previous_tag`, проверяет тег и повторно деплоит предыдущую версию через `cd-deploy.sh` с `SKIP_HISTORY=1`.

Ручной возврат:

```text
CD → Run workflow → rollback=true
```

## Проверка на защите

| Сценарий | Ожидаемое поведение |
|---|---|
| Неверный тег | deploy падает до замены работающей версии |
| Отсутствующая переменная | скрипт `cd-deploy.sh` останавливается до pull |
| Неуспешный healthcheck | пост-деплой проверка падает, выполняется rollback |
| Приложение запущено, но сценарий не работает | создание конференции в пост-деплой проверке падает |
| Недоступный registry | `docker pull` падает, старый контейнер остаётся |
| Возврат предыдущей версии | `rollback=true` разворачивает `.previous_tag` и проверяет его |

## Секреты и доступ

GitHub Actions secrets:

- `CD_DEPLOY_HOST`;
- `CD_DEPLOY_USER`;
- `CD_DEPLOY_PORT`;
- `CD_DEPLOY_SSH_KEY`.

GHCR-пакет образа публичный, поэтому target скачивает его без registry-токена. Для публикации образа используется `GITHUB_TOKEN` из CI.

## Self-hosted runner

Runner установлен на `conference-db` как systemd-сервис:

```bash
cd /home/devops/actions-runner
sudo ./svc.sh start
```

Метки: `self-hosted`, `Linux`, `X64`, `cd`. CD job требует `[self-hosted, Linux, cd]`.
