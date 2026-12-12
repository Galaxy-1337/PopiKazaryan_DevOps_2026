# ЛР2. Развёртывание приложения «Конференция» в Linux-среде

Документ описывает стенд лабораторной работы №2: две машины Debian без графического
интерфейса, приложение развёрнуто без контейнеров и работает как служба systemd.
Пароли и приватные ключи в документе не приводятся, вместо них используется
`<DB_PASSWORD>`.

## 1. Состав виртуальных машин

| Машина | Адрес host-only | Роль |
|---|---|---|
| `conference-app` | `192.168.56.10/24` | сервер приложения |
| `conference-db` | `192.168.56.20/24` | сервер базы данных |
| хост | `192.168.56.1/24` | администрирование и проверки |

Параметры каждой машины: Debian GNU/Linux 13 (trixie), 2 vCPU, 2048 МБ RAM, диск 20 ГБ,
VirtualBox 7.2.6. Графический интерфейс отсутствует: `multi-user.target`, пакеты рабочего
стола не установлены.

Сеть: первый адаптер `enp0s3` – NAT для доступа в интернет, второй – host-only.
Постоянные адреса заданы в `/etc/network/interfaces.d/lab2`.

## 2. SSH и пользователи

| Пользователь | Машина | Назначение |
|---|---|---|
| `devops` | обе | администрирование, входит в группу `sudo`, sudo без пароля |
| `conference` | `conference-app` | запуск приложения, оболочка `/usr/sbin/nologin` |

- вход только по ключам ed25519: `PasswordAuthentication no`,
  `KbdInteractiveAuthentication no`;
- вход под root запрещён: `/etc/ssh/sshd_config.d/20-root.conf` содержит `PermitRootLogin no`,
  проверка `sshd -T` подтверждает значение;
- подключение: `ssh -i lab2_ed25519 devops@192.168.56.10`;
- права служебных файлов: `/home/devops/.ssh` – 700, `authorized_keys` – 600,
  `/etc/sudoers.d/90-devops` – 440 `root:root`, конфигурации sshd – 644 `root:root`.

## 3. PostgreSQL

Сервер `conference-db`: PostgreSQL 17.12, кластер `17/main`, порт 5432.

| Объект | Значение |
|---|---|
| база данных | `conference` |
| владелец базы | `conference_app` |
| роль приложения | `conference_app`, `LOGIN`, `NOSUPERUSER`, `NOCREATEDB`, `NOCREATEROLE`, `NOINHERIT` |
| доступ | `CONNECT` для `PUBLIC` отозван |

В `pg_hba.conf` разрешено подключение роли `conference_app` к базе `conference` только с
адреса сервера приложения:

```
host    conference    conference_app    192.168.56.10/32    scram-sha-256
```

## 4. Приложение

| Что | Путь |
|---|---|
| релизы | `/opt/conference/releases` (текущий `20261212-1830`) |
| виртуальное окружение | `/opt/conference/venv` |
| конфигурация | `/opt/conference/config/app.env` |
| секреты | `/opt/conference/config/secret.env` – 600 |
| запуск | `/opt/conference/bin/start-app.sh` |
| журналы | `/opt/conference/logs/app.log` |

- владелец каталогов – `conference:conference`, каталоги 750, обычные файлы 640,
  `secret.env` 600, для новых файлов задан `umask 027`;
- Python 3.13.5, pip 26.3.1, зависимости установлены в `/opt/conference/venv`;
- строка подключения к базе:
  `postgresql+psycopg2://conference_app:<DB_PASSWORD>@192.168.56.20:5432/conference`;
- приложение слушает `0.0.0.0:8000`, версия 0.1.2;
- при старте создаются 11 таблиц, демонстрационные данные загружаются автоматически.

## 5. systemd

Служба `conference.service` запускает `/opt/conference/bin/start-app.sh` от пользователя
`conference`, перезапускается при аварийном завершении и включена в автозапуск.

```ini
[Unit]
Description=Conference web application
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=conference
Group=conference
WorkingDirectory=/opt/conference
EnvironmentFile=/opt/conference/config/app.env
ExecStart=/opt/conference/bin/start-app.sh
Restart=on-failure
RestartSec=3

[Install]
WantedBy=multi-user.target
```

| Команда | Назначение |
|---|---|
| `sudo systemctl start conference` | запуск |
| `sudo systemctl stop conference` | остановка |
| `sudo systemctl restart conference` | перезапуск |
| `systemctl status conference` | состояние службы |
| `sudo systemctl enable conference` | автозапуск при загрузке |

Проверка автоматического перезапуска: после `sudo kill -9 $(systemctl show -p MainPID --value conference)`
счётчик `NRestarts` увеличивается, служба снова `active`, `/internal/health` отвечает 200.

## 6. iptables

Политика `INPUT DROP`, разрешены `lo`, установленные соединения и ICMP.

Сервер приложения `conference-app`:

```
-A INPUT -s 192.168.56.0/24 -p tcp --dport 22 -j ACCEPT
-A INPUT -s 192.168.56.0/24 -p tcp --dport 8000 -j ACCEPT
```

Сервер базы данных `conference-db`:

```
-A INPUT -s 192.168.56.0/24 -p tcp --dport 22 -j ACCEPT
-A INPUT -s 192.168.56.10/32 -p tcp --dport 5432 -j ACCEPT
```

Итог: клиент обращается к приложению на порт 8000, база данных принимает подключения
только с адреса сервера приложения. Чтобы правила действовали после перезагрузки,
они сохраняются в `/etc/iptables/rules.v4` через `iptables-save`, а восстанавливаются
при загрузке службой `netfilter-persistent`.

## 7. Проверка

```bash
# приложение
curl -fsS http://192.168.56.10:8000/internal/health
curl -s -o /dev/null -w '%{http_code}\n' http://192.168.56.10:8000/login

# база данных
sudo -u postgres psql -d conference -c '\dt'
sudo -u postgres psql -d conference -c 'select count(*) from conferences;'

# подключение приложения к базе
psql -h 192.168.56.20 -U conference_app -d conference -c 'select current_user, current_database();'

# сетевая изоляция
nc -z 192.168.56.20 5432     # с conference-app – успех
nc -z 192.168.56.20 5432     # с хоста – отказ, порт недоступен
```

Ожидаемые результаты: `/internal/health` возвращает `{"status":"ok"}`, `/login` – 200,
`\dt` показывает 11 таблиц, `current_user` – `conference_app`, `current_database` – `conference`.

## 8. Обновление и откат

Обновление:

1. проверить свободное место и при изменении схемы сделать дамп базы:
   `sudo -u postgres pg_dump conference > /tmp/conference-$(date +%F).sql`;
2. распаковать новый релиз в `/opt/conference/releases/<release>`;
3. переключить `start-app.sh` на новый релиз, при необходимости обновить
   `/opt/conference/config/app.env`;
4. `sudo systemctl restart conference`;
5. проверить `/internal/health`, `/login` и журнал `/opt/conference/logs/app.log`.

Откат:

1. вернуть `start-app.sh` на предыдущий каталог релиза;
2. `sudo systemctl restart conference`;
3. проверить `/internal/health` и `/login`;
4. если менялась схема базы, восстановить дамп:
   `sudo -u postgres psql -d conference < /tmp/conference-<дата>.sql`.

## Связанные документы

- [CHECKLIST.md](CHECKLIST.md) – статус выполнения требований ЛР2;
- [отчёт по ЛР2](../labs/LR2_Popikov_Kazaryan_241_372.docx);
- [CONTRIBUTING.md](../../CONTRIBUTING.md) – процесс работы с репозиторием.