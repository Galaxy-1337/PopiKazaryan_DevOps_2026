# ЛР7. Управление конфигурацией и воспроизводимая инфраструктура

## Средство

Выбран **Ansible**. Он подключается по SSH, не требует агента на целевом узле, использует декларативные модули и поддерживает идемпотентность, шаблоны, Vault и check-mode.

- control-узел: `conference-db` (там же self-hosted GitHub Actions runner);
- целевой узел: `conference-app` (preprod);
- подключение: пользователь `ansible`, отдельный SSH-ключ, sudo без пароля.

## Структура

```text
ansible/
  ansible.cfg
  site.yml
  inventories/
    preprod/
      hosts.yml
      group_vars/all.yml
      host_vars/conference-app.yml
      host_vars/conference-db.yml
    dev/
      hosts.yml
      group_vars/all.yml
      host_vars/conference-app.yml
      host_vars/conference-db.yml
  group_vars/all/
    common.yml      # общие параметры
    vault.yml       # зашифрованные секреты
  roles/
    base/           # пакеты, пользователи, SSH, sudo, каталоги, шаблоны
    docker/         # Docker и compose
    conference/     # каталог, .env, compose и скрипты
    firewall/       # разрешённые порты и политика DROP
```

Параметры разделены на уровни:

- общие — `ansible/group_vars/all/common.yml`;
- окруженческие — `ansible/inventories/<env>/group_vars/all.yml`;
- узловые — `ansible/inventories/<env>/host_vars/*.yml`;
- секретные — `ansible/group_vars/all/vault.yml` (Ansible Vault).

## Роли

### base

- устанавливает пакеты `ca-certificates`, `curl`, `python3`, `python3-apt`, `python3-venv`, `iptables`, `sudo`, `tzdata`;
- задаёт часовой пояс;
- создаёт/поддерживает пользователей `ansible` и `deploy`, добавляет в группу `docker`;
- управляет authorized_keys, sudoers для `ansible`;
- создаёт `/etc/conference` и управляемый маркер образа окружения;
- шаблонизирует hardening SSH (`PermitRootLogin no`, `PasswordAuthentication no`, `PubkeyAuthentication yes`, `MaxAuthTries 4`) с проверкой `sshd -t` и handler перезапуска.

### docker

- устанавливает `docker.io` и `docker-compose`;
- включает и запускает `docker`;
- гарантирует членство `deploy` в группе `docker`.

### conference

- создаёт `/opt/conference-cd`;
- рендерит `.env` из зашифрованных переменных Vault;
- копирует `docker-compose.cd.yml`, deploy/rollback-скрипты и post-deploy проверку;
- выставляет владельца `deploy` и минимальные права.

### firewall

- разрешает loopback, established/related, ICMP;
- разрешает TCP 22 и 18000 только из `192.168.56.0/24`;
- удаляет устаревшее правило для 8000;
- политика INPUT по умолчанию — DROP.

## Два окружения

- `preprod`: порт 18000, каталог `/opt/conference-cd`, `app_env=preprod`;
- `dev`: порт 18001, каталог `/opt/conference-dev`, `app_env=dev`, проверка приложения выключена.

Итоговый запуск на защите выполняется для `preprod`:

```bash
ansible-playbook -i inventories/preprod/hosts.yml site.yml \
  --private-key ~/.ssh/lab7_ansible_key \
  --vault-password-file ~/.ansible/lab7_vault_password
```

## Идемпотентность и дрейф

- первый прогон на target: `changed=5`;
- повторный прогон: `changed=0`;
- ручное изменение `/etc/conference/preprod.conf` (`app_port=9999`);
- следующий прогон: `changed=1`, значение снова `app_port=18000`;
- следующий прогон: `changed=0`.

## Проверка на чистой VM

Дополнительно поднята отдельная чистая Ubuntu 24.04 VM без Docker и приложения. На ней тем же playbook (с `app_verify=false`, так как приложение на clean-ноде не разворачивалось) выполнена подготовка:

- первый прогон: `changed=20`, установлены Docker и Compose, созданы пользователи, каталоги, `.env`, конфигурация и firewall;
- повторный прогон: `changed=0`;
- открыты только 22 и 18000;
- `/etc/conference/clean.conf` создан из шаблона.

По результатам clean-проверки добавлены две правки: группа `docker` создаётся до добавления пользователей и пакет Compose вынесен в `docker_compose_package` (Ubuntu 24.04 использует `docker-compose-v2`).

## Секреты

Пароли БД и демонстрационных учётных записей лежат в `group_vars/all/vault.yml`, зашифрованном Ansible Vault. Пароль Vault не хранится в репозитории: он передаётся через GitHub Actions secret `ANSIBLE_VAULT_PASSWORD`. SSH-ключ Ansible также хранится только в GitHub Actions secret `ANSIBLE_SSH_KEY`.

## Pipeline

Workflow `Infrastructure` (`.github/workflows/infra.yml`):

- запускается при push в `main` по путям `ansible/**`, `deploy/**` или вручную;
- выполняется на self-hosted runner `conference-db`;
- пишет SSH-ключ и vault-пароль из GitHub Actions secrets во временные файлы;
- запускает `ansible-playbook`;
- поддерживает ручной `check_mode` (`--check --diff`);
- ограничен `concurrency: infra-preprod`.

После применения playbook проверяет `http://127.0.0.1:18000/internal/health`.

## Требования к инфраструктурному коду

- нет лишних открытых портов: разрешены 22 и 18000;
- минимальные права: отдельный `ansible` с sudo, отдельный `deploy` только для Docker/деплоя;
- нет `command`/`shell`-задач с непонятными командами: используются модули Ansible;
- повторяемость: роли идемпотентны, изменения откатываются повторным запуском;
- критичные роли, шаблоны и `vault.yml` защищены CODEOWNERS и branch protection.

## Проверка на защите

- `ansible-playbook ... --check --diff` — план без изменений;
- повторный запуск — `changed=0`;
- изменить `app_port` в `/etc/conference/preprod.conf` и повторить — значение восстановлено;
- `uri`-проверка `/internal/health` — 200;
- `ansible-vault view`/grep по репозиторию — незашифрованных секретов нет;
- `ansible-lint`/ревью — роли не содержат лишних shell-команд.
