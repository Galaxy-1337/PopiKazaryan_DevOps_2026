# CD-окружение preprod

Цель `conference-cd` — отдельное тестовое/предэксплуатационное окружение на Linux-ВМ. Оно не использует каталог и данные Lab4: свой Compose-проект, сеть, volume и порт `18000`.

## Что развёрнуто

- `conference-cd-db` — PostgreSQL;
- `conference-cd-app` — образ из GHCR `ghcr.io/galaxy-1337/popikazaryan_devops_2026:<commit_sha>`;
- каталог на целевом сервере: `/opt/conference-cd`;
- deploy-пользователь: `deploy`, доступ по отдельному SSH-ключу.

На целевом сервере нет `docker build`: образ только скачивается из registry.

## Подготовка целевого сервера

1. Создать пользователя и дать доступ к Docker:

```bash
sudo useradd -m -s /bin/bash deploy
sudo usermod -aG docker deploy
```

2. Создать каталог и `.env`:

```bash
sudo mkdir -p /opt/conference-cd
sudo chown deploy:deploy /opt/conference-cd
sudo cp deploy/cd.env.example /opt/conference-cd/.env
sudo chmod 640 /opt/conference-cd/.env
```

3. Заполнить `/opt/conference-cd/.env` реальными значениями.

4. Добавить публичный ключ deploy-пользователю. Приватный ключ хранится только в GitHub Actions secret `CD_DEPLOY_SSH_KEY`.

## GitHub secrets

- `CD_DEPLOY_HOST` — адрес целевого сервера;
- `CD_DEPLOY_USER` — `deploy`;
- `CD_DEPLOY_PORT` — SSH-порт (обычно `22`);
- `CD_DEPLOY_SSH_KEY` — приватный ключ deploy-пользователя.

Пакет образа в GHCR публичный, поэтому target скачивает его без отдельного registry-токена. При переводе пакета в private понадобится добавить в deploy-скрипт login с отдельным read-only токеном.

## Ручной запуск

Workflow `CD`:

- автоматически запускается после успешного CI по push в `main`;
- вручную через `workflow_dispatch`:
  - `image_tag` — полный commit SHA для развёртывания конкретной версии;
  - `rollback=true` — вернуть предыдущую версию из `.previous_tag`.

Одновременные конфликтующие запуски ограничены `concurrency: cd-preprod` с `cancel-in-progress: false`.
