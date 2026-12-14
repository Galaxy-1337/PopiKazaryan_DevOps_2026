# ЛР3. Версионные миграции (Alembic)

## Подключение Alembic

Проект использует Alembic 1.20.1. Структура:

| Файл | Назначение |
|---|---|
| `alembic.ini` | настройки Alembic, каталог `migrations` |
| `migrations/env.py` | окружение: адрес базы из настроек приложения, метаданные моделей |
| `migrations/script.py.mako` | шаблон новых миграций |
| `migrations/versions/` | версионные миграции |
| `scripts/migrate.py` | запуск миграций: `make migrate` / `python -m scripts.migrate` |

Адрес базы берётся из настроек приложения (`DATABASE_URL`), поэтому миграции работают и с
SQLite, и с PostgreSQL. Для SQLite включён режим `render_as_batch`: изменение колонок и
ограничений выполняется пересборкой таблицы.

## Версии миграций

| Ревизия | Что делает | Задание |
|---|---|---|
| `0001` initial schema | базовая схема: 11 таблиц, индексы, уникальные и CHECK-ограничения | 8 |
| `0002` registration deadline | поле `conferences.registration_deadline` и CHECK-ограничение «срок не позже начала» | 8, 10 |
| `0003` conference status index | индекс `applications(conference_id, status)` | 8 |

Последовательность: `0001 → 0002 → 0003`, у каждой ревизии есть `downgrade`.

## Команды

```bash
make migrate            # python -m scripts.migrate: alembic upgrade head
make migrate-check      # проверка миграций на временной базе
alembic upgrade head    # то же, что make migrate, для пустой базы
alembic current         # текущая ревизия базы
alembic history         # список ревизий
alembic downgrade 0001  # откат до ревизии
```

`python -m scripts.migrate` перед обновлением сам отмечает базовую ревизию, если база
была создана до подключения Alembic:

- есть таблицы, но нет `alembic_version` → применяются исправления прежней схемы и
  ставится отметка `0001`, затем обычный `upgrade head`;
- база пустая → применяется вся цепочка `0001 → 0003`;
- база уже под Alembic → выполняется `upgrade head`.

Это позволяет обновлять существующую базу без потери данных.

## Новая функция: крайний срок приёма заявок

Задание 10 требует функцию, меняющую схему. Добавлено поле
`conferences.registration_deadline` (тип DATE, может быть пустым):

- модель `app/models.py` — поле и CHECK-ограничение
  `registration_deadline IS NULL OR registration_deadline <= starts_on`;
- миграция `0002`;
- схемы `app/schemas.py` — поле в создании, изменении и выдаче конференции;
- маршрут `app/routers/conferences.py` — проверка при изменении: срок не позже начала;
- тесты `tests/test_registration_deadline.py` — 10 проверок, включая границы
  (срок в день начала, однодневная конференция, сдвиг начала раньше срока).

Правило: если срок позже даты начала, создание возвращает `422 validation_error`,
а изменение — `400 invalid_registration_deadline`.

## Тесты миграций

`tests/test_alembic_migrations.py` (6 тестов, у каждого своя временная база SQLite):

1. `upgrade head` на пустой базе создаёт 11 таблиц, ревизию `0003`, поле и индекс;
2. данные, записанные на ревизии `0001`, сохраняются после обновления до `head`;
3. повторный `upgrade head` ничего не меняет;
4. `downgrade 0001` убирает поле и индекс, данные конференции остаются;
5. CHECK-ограничение не даёт сохранить срок позже начала;
6. `scripts.migration_check.check_migrations()` не находит ошибок.

## Проверка на чистой и заполненной базе (задание 9)

| Сценарий | SQLite | PostgreSQL 16 |
|---|---|---|
| пустая база → `alembic upgrade head` | 11 таблиц, ревизия 0003, поле и индекс на месте | 11 таблиц, ревизия 0003, поле и индекс на месте |
| данные на ревизии 0001 → `upgrade head` | запись сохранилась, срок NULL | запись сохранилась, срок NULL |
| CHECK-ограничение | нарушение отклоняется | нарушение отклоняется |
| `downgrade 0001` | данные сохранены, поле и индекс удалены | — |

PostgreSQL проверялся во временном контейнере `postgres:16-alpine` на отдельном
порту: стендовая база `conference-db` не затрагивалась. Контейнер после проверки
удалён.

## Лог `make verify`

`make verify` (на Windows — `scripts\dev.ps1 verify`, те же шаги) выполняет:
ruff format, ruff check, bandit, pytest с покрытием, smoke, `scripts.migration_check`,
`scripts.backup_check`. Новая функция из задания 10 внесена вместе с этой веткой и
проходит полный контур до коммита. Результат последнего прогона — в
[REPORT_NOTES.md](REPORT_NOTES.md), раздел «Лог make verify».
