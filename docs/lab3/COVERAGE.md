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

- тестов: 149;
- строк в `app`: 2016;
- не покрыто операторов: 164;
- покрытие: 91,87%;
- порог: 60% – выполнен.

Число 164 – это непокрытые операторы кода, а не пропущенные тесты: все 149 тестов
выполняются и проходят.

Отчёты:

- `coverage.xml`;
- `htmlcov/index.html`;
- `junit.xml` – JUnit-отчёт тестов;
- вывод в консоль.

## Тестовые данные

Тесты используют отдельную SQLite-базу `data/test_conference.db`. Рабочая база
`data/conference.db` не затрагивается. Переменная `CONFERENCE_SKIP_DOTENV=1`
отключает локальный `.env`, чтобы настройки разработчика не влияли на тесты.

## Области приложения и наличие тестов

| Область | Есть ли тест |
|---|---|
| Аутентификация и роли | да, `tests/test_auth.py` |
| Конференции и секции | да, `tests/test_conferences.py` |
| Участники | да, `tests/test_participants.py` |
| Заявки и взносы | да, `tests/test_applications.py`, `tests/test_workflow.py` |
| Тезисы и гостиница | да, `tests/test_workflow.py` |
| Отчёты | да, `tests/test_reports.py` |
| Служебные страницы | да, `tests/test_service.py` |
| Миграции | да, `tests/test_migration.py` |
| Журналирование | да, `tests/test_logging.py` |
| Тестовая конфигурация | да, `tests/test_test_config.py` |

## Матрица покрытия

| ID | Требование | Что проверяет тест | Файл теста | Unit/Integration | Статус |
|---|---|---|---|---|---|
| TC-01 | Аутентификация: вход администратора | вход, cookie сессии, роль администратора | tests/test_auth.py::test_login_returns_admin_and_sets_cookie | Integration | есть |
| TC-02 | Аутентификация участника | универсальная учётная запись, `participant_id` пуст | tests/test_auth.py::test_login_returns_universal_participant_account | Integration | есть |
| TC-03 | Пароли | неверный пароль, адрес существующей учётной записи не раскрывается | tests/test_auth.py::test_login_rejects_wrong_password, test_login_does_not_reveal_existing_email | Integration | есть |
| TC-04 | Хеширование паролей | пароль не хранится открытым текстом, хеш с солью | tests/test_auth.py::test_password_is_never_stored_in_plain_form, test_password_hash_is_salted | Unit | есть |
| TC-05 | Сессии | `/me` требует вход, выход завершает сессию | tests/test_auth.py::test_me_requires_login, test_me_returns_current_user, test_logout_ends_session | Integration | есть |
| TC-06 | Роли и права | две роли, права администратора, разделы закрыты участнику | tests/test_auth.py::test_roles_endpoint_describes_two_roles, test_roles_endpoint_is_admin_only, test_permission_mechanism_closes_reports_to_participant, test_seeding_keeps_exactly_two_accounts | Integration | есть |
| TC-07 | Доступ без сессии | данные не выдаются, веб-страницы перенаправляют на вход | tests/test_auth.py::test_anonymous_cannot_read_any_data, test_anonymous_cannot_create_data, test_web_paths_without_session_redirect_to_login | Integration | есть |
| TC-08 | Служебные страницы | `/health`, `/version`, `/docs` только администратору | tests/test_auth.py::test_internal_health_is_public, test_admin_can_open_service_pages, test_participant_cannot_open_service_pages; tests/test_service.py::test_service_endpoints_are_admin_only | Integration | есть |
| TC-09 | Конференции | создание, чтение, уникальность slug | tests/test_conferences.py::test_create_and_read_conference, test_conference_slug_must_be_unique | Integration | есть |
| TC-10 | Даты конференции | порядок дат, однодневная конференция | tests/test_conferences.py::test_conference_dates_are_validated, test_patch_conference_rejects_reversed_dates, test_conference_single_day_is_allowed | Integration | есть |
| TC-11 | Секции | вместимость, свободные места, дубликаты, права | tests/test_conferences.py::test_section_capacity_bounds, test_sections_report_free_seats, test_duplicate_section_title_is_rejected, test_participant_cannot_manage_sections | Integration | есть |
| TC-12 | Доступность справочников | участник читает конференции и секции, менять не может | tests/test_conferences.py::test_participant_can_read_conference_and_sections, test_participant_cannot_manage_conferences, test_participant_cannot_change_conference_state | Integration | есть |
| TC-13 | Участники | создание, уникальность почты, поиск, изменение | tests/test_participants.py::test_create_participant, test_email_must_be_unique, test_search_participants, test_update_and_delete_participant | Integration | есть |
| TC-14 | Проверка почты | формат адреса, служебные зоны | tests/test_participants.py::test_invalid_email_is_rejected, test_email_from_service_zone_is_rejected | Integration | есть |
| TC-15 | Доступ к реестру | участник не видит и не ищет участников | tests/test_participants.py::test_participant_cannot_access_registry, test_participant_cannot_search_registry | Integration | есть |
| TC-16 | Заявки: создание | черновик, данные из формы, дубликат, другой человек | tests/test_applications.py::test_new_application_is_draft, test_application_uses_entered_participant_data, test_duplicate_application_is_rejected, test_same_account_can_apply_for_another_person | Integration | есть |
| TC-17 | Заявки: ограничения | секция другой конференции, гостиница при онлайне, вместимость | tests/test_applications.py::test_section_must_belong_to_conference, test_online_participant_cannot_request_hotel, test_section_capacity_is_enforced | Integration | есть |
| TC-18 | Заявки: жизненный цикл | подача, переходы статусов, запрет правки после подачи | tests/test_applications.py::test_submit_application, test_invalid_status_transition_is_rejected, test_draft_cannot_be_deleted_after_submit, test_submitted_application_is_not_editable | Integration | есть |
| TC-19 | Заявки: права | администратор не подаёт, участник не решает, чужая заявка | tests/test_applications.py::test_admin_cannot_create_application, test_participant_cannot_decide_application, test_participant_cannot_read_foreign_application, test_participant_cannot_forge_participant_id | Integration | есть |
| TC-20 | Оргвзносы | начисление при принятии, оплата, возврат, чужие | tests/test_workflow.py::test_fee_is_charged_automatically_on_acceptance, test_pay_and_refund_fee, test_refund_requires_paid_fee, test_participant_cannot_pay_foreign_fee | Integration | есть |
| TC-21 | Приглашения | очередь, отправка, дубликаты, права | tests/test_workflow.py::test_invitation_is_queued_on_acceptance, test_send_invitation_success_and_failure, test_duplicate_invitation_is_rejected, test_participant_cannot_manage_invitations | Integration | есть |
| TC-22 | Тезисы | требуется принятая заявка, порог 6, права | tests/test_workflow.py::test_theses_require_accepted_application, test_thesis_review_threshold, test_thesis_score_six_is_accepted, test_participant_cannot_review_thesis, test_admin_cannot_submit_thesis | Integration | есть |
| TC-23 | Гостиница | жизненный цикл, даты, дубликаты, отказ, истечение, отзыв | tests/test_workflow.py::test_hotel_booking_lifecycle, test_hotel_dates_must_be_within_conference, test_second_hotel_booking_is_rejected, test_reject_hotel_booking, test_expire_stale_bookings_endpoint, test_withdraw_cancels_hotel_booking | Integration | есть |
| TC-24 | Отчёты: сводка | пустая конференция, агрегаты, неизвестная конференция, права | tests/test_reports.py::test_report_for_empty_conference, test_report_aggregates_data, test_report_for_unknown_conference, test_participant_cannot_read_reports | Integration | есть |
| TC-25 | Отчёты: рассылка и загрузка | группировка по организациям, отсев непринятых, заполненность секций | tests/test_reports.py::test_mailing_list_groups_accepted_participants, test_mailing_list_ignores_unaccepted_applications, test_sections_load_counts_submitted_and_accepted | Integration | есть |
| TC-26 | Служебные ответы | `/health`, `/version`, OpenAPI, единый формат ошибок 404/422 | tests/test_service.py::test_health_returns_ok, test_version_endpoint, test_openapi_schema_is_available, test_validation_error_has_unified_format, test_unknown_route_returns_404_in_unified_format | Integration | есть |
| TC-27 | Миграции | удаление роли из реестра, перенос ролей, идемпотентность | tests/test_migration.py::test_legacy_participant_role_column_is_removed, test_legacy_account_roles_are_mapped, test_migration_is_idempotent | Integration | есть |
| TC-28 | Журналирование | записи 401/422, пароль не попадает в журнал, JSON-формат, нет дублей обработчиков | tests/test_logging.py::test_unauthorized_request_is_logged, test_validation_error_is_logged, test_password_never_appears_in_logs, test_json_formatter_keeps_request_fields, test_configure_logging_does_not_duplicate_handlers | Unit/Integration | есть |
| TC-29 | Тестовая конфигурация | `.env` отключён, используется изолированная SQLite-база | tests/test_test_config.py::test_dotenv_is_disabled_for_tests, test_tests_use_isolated_sqlite_database | Unit | есть |

| TC-30 | Миграции Alembic | пустая база, данные с 0001, downgrade, CHECK-ограничение | tests/test_alembic_migrations.py | Integration |
| TC-31 | Крайний срок приёма заявок | создание, изменение, границы, запрет участнику | tests/test_registration_deadline.py | Integration |
| TC-32 | Резервное копирование и восстановление | сценарий восстановления, ошибки отсутствия файлов, список копий | tests/test_backup_restore.py | Integration |
| TC-33 | Проверки миграций и backup | `migration_check` и `backup_check` не находят ошибок | tests/test_alembic_migrations.py::test_safe_migration_check_passes, tests/test_backup_restore.py::test_safe_backup_check_passes | Integration |

## Как сверялось

1. `python -m pytest -q` – 149 passed;
2. `make coverage` (через `.venv` на Windows) – 91,87%, порог 60% выполнен;
3. матрица составлена по именам тестов в `tests/test_*.py`.
