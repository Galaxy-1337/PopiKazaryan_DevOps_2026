# ЛР3. Покрытие тестами

## Команда

```bash
make coverage
```

Она запускает:

```bash
pytest --cov=app --cov-report=term-missing --cov-report=xml --cov-report=html --cov-fail-under=60 -q
```

## Результат

- тестов: 128;
- строк в `app`: 2002;
- не покрыто операторов: 164;
- покрытие: 91,81%;
- порог: 60% – выполнен.

Отчёты:

- `coverage.xml`;
- `htmlcov/index.html`;
- `junit.xml` – JUnit-отчёт тестов;
- вывод в консоль.

## Тестовые данные

Тесты используют отдельную SQLite-базу `data/test_conference.db`. Рабочая база
`data/conference.db` не затрагивается. Переменная `CONFERENCE_SKIP_DOTENV=1`
отключает локальный `.env`, чтобы настройки разработчика не влияли на тесты.

## Матрица покрытия

| Область | Что проверяется | Тесты |
|---|---|---|
| Аутентификация и роли | вход, пароль, сессии, права администратора и участника | `tests/test_auth.py`, `tests/test_workflow.py` |
| Конференции и секции | создание, даты, вместимость, ограничения | `tests/test_conferences.py` |
| Участники | регистрация, дубликаты, доступ | `tests/test_participants.py` |
| Заявки и взносы | статусы, оплата, переходы | `tests/test_applications.py` |
| Тезисы и гостиница | проверка данных, доклады, бронирование | `tests/test_workflow.py` |
| Отчёты | агрегаты и права доступа | `tests/test_reports.py` |
| Служебные страницы | health, version, login | `tests/test_service.py` |
| Миграция схемы | старая схема, сохранение данных | `tests/test_migration.py` |
| Журналирование | формат и идентификатор запроса | `tests/test_logging.py` |
