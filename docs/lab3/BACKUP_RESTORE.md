# ЛР3. Резервное копирование и восстановление

## Команды

```bash
make backup                  # python -m scripts.backup
make restore FILE=backups/conference-20261215-020019.db
make backup-check            # безопасная проверка backup/restore на временной базе
```

Каталог `backups/` в `.gitignore`: резервные копии в репозиторий не попадают.

## Как устроены скрипты

`scripts/backup.py`:

- SQLite — копирует файл базы в `backups/conference-<дата>-<время>.db`;
- PostgreSQL — вызывает `pg_dump` (plain SQL) в `backups/conference-<дата>-<время>.sql`;
- функция `backup_database(database_url, backup_dir)` принимает адрес базы и каталог,
  поэтому тот же код используется в проверке `scripts.backup_check`.

`scripts/restore.py`:

- SQLite — перед восстановлением сохраняет текущую базу как
  `<имя>.before-restore`, затем копирует файл из архива;
- PostgreSQL — вызывает `psql -f <архив>`;
- функция `restore_database(archive, database_url)` работает по явному адресу базы;
- `--list` выводит список доступных копий.

## Сценарий восстановления (задание 12)

Сценарий выполнен на отдельной временной базе SQLite (рабочая `data/conference.db`
не затрагивалась), скриптом `scripts.backup_check`:

1. создана временная база со схемой и записью конференции;
2. `backup_database` создал резервную копию;
3. запись удалена (данные «повреждены»);
4. `restore_database` восстановил базу из копии;
5. запись конференции снова на месте.

Результат: `Backup/restore check passed`.

Тот же сценарий проверен тестами `tests/test_backup_restore.py`:

- копия → удаление → восстановление → данные вернулись;
- создаётся файл `.before-restore`;
- ошибки при отсутствии файла базы и архива;
- `list_backups` показывает копии;
- `scripts.backup_check.check_backup_restore()` не находит ошибок.

## Проверка на PostgreSQL

На Windows-машине утилиты `pg_dump` и `psql` не установлены, поэтому серверная
часть проверена во временном контейнере `postgres:16-alpine` (отдельный порт,
стендовая база `conference-db` не затрагивалась):

1. база приведена миграциями `0001 → 0003`;
2. `pg_dump --no-owner --no-privileges` выгрузил схему и данные (26 КБ);
3. запись конференции удалена;
4. схема пересоздана и дамп восстановлен командой `psql -f`;
5. запись конференции снова в базе.

Ограничение: `scripts.backup.py` и `scripts.restore.py` для PostgreSQL вызывают
`pg_dump`/`psql` из `PATH`, поэтому на этой машине проверялась именно пара команд
`pg_dump`/`psql` в контейнере. На стенде с установленным клиентом PostgreSQL скрипты
работают с теми же командами.

## Что проверено на какой базе

| Проверка | SQLite | PostgreSQL |
|---|---|---|
| backup через `scripts.backup` | да, временная база | требует `pg_dump` в `PATH` |
| restore через `scripts.restore` | да, временная база | требует `psql` в `PATH` |
| `pg_dump` и восстановление | — | да, во временном контейнере |
| `make backup-check` | да | не входит |

## Безопасность

- `scripts.backup_check` и тесты работают только с временными файлами;
- рабочая база `data/conference.db` и база на стенде не используются;
- перед восстановлением SQLite текущая база сохраняется как `.before-restore`.
