# ЛР2. Требования безопасности

Документ фиксирует требования к стенду и способ их проверки. Пароли и приватные ключи
в документ не включаются.

## 1. Приложение не работает от root

Служба `conference.service` запускается от пользователя `conference`:

```ini
User=conference
Group=conference
```

Проверка:

```bash
systemctl show --no-pager -p User conference
ps -o user= -p "$(systemctl show -p MainPID --value conference)"
```

Ожидание: `User=conference`, процесс принадлежит `conference`.

## 2. Удалённый вход root запрещён

В `/etc/ssh/sshd_config.d/20-root.conf`:

```
PermitRootLogin no
```

Проверка:

```bash
sudo sshd -T | grep -i permitrootlogin
```

Ожидание: `permitrootlogin no`.

## 3. Открыты только нужные порты

`conference-app`:

- `22/tcp` – SSH из `192.168.56.0/24`;
- `8000/tcp` – приложение из `192.168.56.0/24`.

`conference-db`:

- `22/tcp` – SSH из `192.168.56.0/24`;
- `5432/tcp` – только с `192.168.56.10`.

Проверка:

```bash
ss -ltnp
sudo iptables -S
```

Ожидание: на app нет посторонних слушающих портов; на db `5432` принимает только
адрес сервера приложения.

## 4. Пароли и ключи не хранятся в репозитории

Проверка:

```bash
git ls-files | grep -Ei '\.env$|id_rsa|id_ed25519|lab2_key'
git grep -n 'BEGIN OPENSSH PRIVATE KEY'
```

Ожидание: пустой вывод.

Конфигурация с секретами лежит вне репозитория:

```
/etc/conference/conference.env
```

Права: `640`, владелец `root:conference`.

## 5. Права на файлы

- `/opt/conference` и подкаталоги – `750`;
- обычные файлы – `640`;
- секреты – `600`;
- `authorized_keys` – `600`;
- `sudoers` – `440 root:root`.

## 6. Ограничение PostgreSQL

`listen_addresses = 'localhost,192.168.56.20'`, доступ по `pg_hba.conf` только для
`conference_app` с `192.168.56.10/32`.

## 7. Итог

Все требования проверяются командами из отчёта и чек-листа. Если проверка не
выполнялась на стенде, это отмечается отдельно.
