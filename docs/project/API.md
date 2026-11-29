# Описание HTTP API

Базовый адрес: `http://127.0.0.1:8000`. Версия API: `v0.1.1`. Префикс прикладных методов:
`/api/v1`.

Живая документация: `/docs` (Swagger UI), `/redoc`, `/openapi.json` — доступны только
администратору. Полные схемы запросов и ответов отдаёт OpenAPI; здесь — состав методов,
правила и примеры ключевых сценариев.

**Сессия обязательна.** Без неё открыты только вход (`GET`/`POST /login`,
`POST /api/v1/auth/login`), выход (`GET /logout`), статика `/static/...`, `/favicon.ico`
и служебная проверка `GET /internal/health`.

## Общие соглашения

Запросы и ответы — `application/json; charset=utf-8`. Даты — `YYYY-MM-DD`, даты со временем —
ISO 8601 в UTC. Денежные суммы — строками с двумя знаками после запятой (`"3500.00"`).

Любой ответ с кодом `>= 400` имеет единый вид:

```json
{
  "error": {
    "code": "section_capacity_exceeded",
    "message": "В секции «CI/CD и автоматизация релизов» нет свободных мест (3 из 3 занято)",
    "details": null
  }
}
```

| Код HTTP | `error.code` | Когда возникает |
|---|---|---|
| 400 | `invalid_credentials` | неверный пароль или неизвестный адрес при входе (сообщение одинаково) |
| 400 | `invalid_conference_dates`, `section_not_in_conference`, `hotel_not_allowed_for_online` | данные, которые нельзя проверить схемой |
| 401 | `unauthorized` | запрос без сессии к API или служебному адресу |
| 403 | `admin_only` | участник обратился к разделу администратора |
| 403 | `participant_only` | администратор вызвал действие участника |
| 403 | `forbidden` | у учётной записи нет требуемого права |
| 403 | `user_disabled` | учётная запись отключена |
| 403 | `forbidden_not_owner`, `forbidden_foreign_fee`, `forbidden_foreign_thesis`, `forbidden_foreign_booking` | объект принадлежит чужой заявке |
| 404 | `not_found`, `http_error` | объект или маршрут не найден |
| 409 | код правила | нарушено правило предметной области (таблица ниже) |
| 422 | `validation_error` | схема запроса не прошла валидацию, `details` содержит поля |
| 500 | `internal_error` | непредвиденная ошибка сервера |

Коды правил предметной области (HTTP 409):

| `error.code` | Правило |
|---|---|
| `invalid_status_transition` | недопустимый переход статуса заявки |
| `status_already_set` | заявка уже в этом статусе |
| `conference_inactive` | приём заявок по конференции закрыт |
| `section_closed` | секция закрыта для приёма заявок |
| `section_capacity_exceeded` | в секции нет свободных мест |
| `section_capacity_below_load` | вместимость нельзя уменьшить ниже числа поданных заявок |
| `section_title_taken` | секция с таким названием уже есть |
| `conference_slug_taken` | код конференции уже занят |
| `participant_email_taken` | участник с таким e-mail уже зарегистрирован |
| `application_duplicate` | у этого участника уже есть заявка в этой секции |
| `application_not_editable` | редактировать можно только черновик |
| `application_not_deletable` | удалить можно только черновик или отозванную заявку |
| `fee_requires_accepted_application` | оргвзнос начисляется только по принятой заявке |
| `fee_already_paid` | оргвзнос уже оплачен |
| `fee_not_payable` | нельзя оплатить отменённый или возвращённый взнос |
| `fee_not_paid` | возврат возможен только для оплаченного взноса |
| `fee_for_withdrawn_application` | оплата по отозванной заявке запрещена |
| `refund_not_allowed_for_status` | возврат только по отозванной или отклонённой заявке |
| `invitation_exists` | приглашение по заявке уже создано |
| `invitation_already_sent` | приглашение уже отправлено |
| `invitation_cancelled` | приглашение отменено |
| `thesis_requires_accepted_application` | тезисы принимаются только по принятой заявке |
| `thesis_file_too_large` | размер файла тезисов превышает предел |
| `thesis_not_reviewable` | тезисы в этом статусе не рецензируются |
| `invalid_review_score` | оценка вне диапазона 1–10 |
| `hotel_requires_accepted_application` | бронь только по принятой заявке |
| `hotel_not_allowed_for_online` | дистанционному участнику гостиница не предоставляется |
| `hotel_dates_out_of_conference` | даты проживания вне дат конференции |
| `hotel_booking_exists` | по заявке уже есть активная бронь |
| `hotel_already_confirmed` | бронь уже подтверждена |
| `hotel_not_confirmable` | бронь отменена или истекла |
| `hotel_already_cancelled` | запрос на бронь уже отклонён |
| `hotel_not_rejectable` | нельзя отклонить истёкшую бронь |
| `hotel_confirmation_expired` | истёк срок подтверждения брони |
| `integrity_error` | операция нарушает ограничения целостности данных |

Методы списков принимают `limit` (1–200, по умолчанию 50) и `offset` и возвращают
`{"items": [...], "total": 12, "limit": 50, "offset": 0}`. Каждый ответ содержит заголовок
`X-Request-ID`; значение попадает в журнал приложения — по нему разбирают инциденты.

## Служебные методы

| Метод | Доступ | Что возвращает |
|---|---|---|
| `GET /internal/health` | без сессии | только `{"status": "ok"}` или `503` + `{"status": "degraded"}` |
| `GET /health` | администратор | состояние, версию, окружение и состояние базы |
| `GET /version` | администратор | `{"version": "0.1.1", "app_env": "local"}` |

```json
{ "status": "ok", "version": "0.1.1", "database": "ok", "app_env": "local", "checked_at": "2026-01-15T10:00:00Z" }
```

`/internal/health` используют `HEALTHCHECK` контейнера, `scripts/container_check.py` и CI.

## Аутентификация

Сессия живёт 12 часов, передаётся в cookie `conference_session` (`HttpOnly`, `SameSite=Lax`)
или в заголовке `Authorization: Bearer <токен>`. Пароли хранятся как PBKDF2-HMAC-SHA256
(200 000 итераций, случайная соль). Роль есть только у учётной записи.

| Метод | Доступ | Назначение |
|---|---|---|
| `POST /api/v1/auth/login` | без сессии | вход по `email` и `password`, устанавливает cookie |
| `POST /api/v1/auth/logout` | обе роли | удаляет сессию |
| `GET /api/v1/auth/me` | обе роли | текущая учётная запись |
| `GET /api/v1/auth/roles` | администратор | роли и их права |

```json
{
  "id": 1, "email": "organizer@example.com", "full_name": "Администратор программы",
  "role": "admin", "role_title": "Администратор", "participant_id": null,
  "is_active": true, "last_login_at": "2026-09-18T20:04:54Z"
}
```

Неверный пароль или неизвестный адрес → `400 invalid_credentials` с одинаковым текстом.

| Роль | Права |
|---|---|
| `admin` | `application:decide`, `application:read_all`, `conference:manage`, `fee:manage`, `fee:read_all`, `hotel:manage`, `hotel:read_all`, `invitation:manage`, `participant:read`, `report:read`, `section:manage`, `service:read`, `thesis:read_all`, `thesis:review`, `user:manage` |
| `participant` | `application:create`, `application:read_own`, `application:withdraw_own`, `catalog:read`, `fee:pay_own`, `fee:read_own`, `fee:refund_own`, `hotel:read_own`, `hotel:request_own`, `thesis:read_own`, `thesis:submit_own` |

Права `*_own` означают работу только со своими данными; администратор видит всё, но не
действует «от себя» — не подаёт заявки и не пишет тезисы.

## Конференции

| Метод | Доступ | Назначение |
|---|---|---|
| `GET /api/v1/conferences` | обе роли | список, фильтры `only_active`, `limit`, `offset` |
| `POST /api/v1/conferences` | администратор | создание |
| `GET /api/v1/conferences/{id}` | обе роли | одна конференция |
| `PATCH /api/v1/conferences/{id}` | администратор | изменение любого подмножества полей |
| `DELETE /api/v1/conferences/{id}` | администратор | удаление, `204`, каскадно секции и заявки |

```json
{
  "title": "Методология и практики DevOps", "slug": "devops-conf-2026",
  "description": "Ежегодная конференция", "starts_on": "2026-06-01",
  "ends_on": "2026-06-03", "location": "Москва", "fee_amount": "3500.00", "is_active": true
}
```

`slug` уникален (строчные латинские буквы, цифры, дефис), `ends_on` не раньше `starts_on`,
`fee_amount >= 0`.

## Секции

| Метод | Доступ | Назначение |
|---|---|---|
| `GET /api/v1/sections?conference_id=1` | обе роли | список, поля `taken_seats` и `free_seats` |
| `POST /api/v1/sections` | администратор | создание |
| `GET /api/v1/sections/{id}` | обе роли | одна секция |
| `PATCH /api/v1/sections/{id}` | администратор | изменение, в том числе вместимости |
| `DELETE /api/v1/sections/{id}` | администратор | удаление |

```json
{
  "id": 1, "conference_id": 1, "title": "CI/CD и автоматизация релизов",
  "description": "Пайплайны сборки, тестирования и доставки изменений.",
  "capacity": 3, "is_open": true, "taken_seats": 2, "free_seats": 1
}
```

`taken_seats` — заявки в статусах `submitted` и `accepted`. Уменьшение `capacity` ниже числа
поданных заявок отклоняется (`section_capacity_below_load`).

## Участники

Раздел целиком доступен только администратору (право `participant:read`); участнику —
`403 admin_only`. Поля `role` в схемах нет.

| Метод | Доступ | Назначение |
|---|---|---|
| `GET /api/v1/participants` | администратор | список, поиск `search` по ФИО и e-mail |
| `POST /api/v1/participants` | администратор | создание |
| `GET /api/v1/participants/{id}` | администратор | один участник |
| `PATCH /api/v1/participants/{id}` | администратор | изменение |
| `DELETE /api/v1/participants/{id}` | администратор | удаление |

```json
{
  "full_name": "Иванов Иван Иванович", "email": "ivanov@example.com",
  "organization": "Московский Политех", "position": "Студент", "city": "Москва"
}
```

E-mail приводится к нижнему регистру и проверяется схемой; повторный адрес —
`participant_email_taken`.

## Заявки

| Метод | Доступ | Назначение |
|---|---|---|
| `GET /api/v1/applications` | обе роли | список; участник видит только свои |
| `GET /api/v1/applications/{id}` | обе роли | заявка; чужая — `403 forbidden_not_owner` |
| `POST /api/v1/applications` | участник | создать черновик |
| `PATCH /api/v1/applications/{id}` | участник | изменить черновик |
| `DELETE /api/v1/applications/{id}` | участник | удалить черновик или отозванную |
| `POST /api/v1/applications/{id}/submit` | участник | подать: конференция активна, секция открыта, есть места |
| `POST /api/v1/applications/{id}/decision` | администратор | принять или отклонить |
| `POST /api/v1/applications/{id}/withdraw` | участник | отозвать; бронь и неоплаченный взнос отменяются |

Фильтры списка: `conference_id`, `section_id`, `participant_id`, `status` (`draft`,
`submitted`, `accepted`, `rejected`, `withdrawn`), `limit`, `offset`.

```json
{
  "conference_id": 1, "section_id": 1,
  "topic": "Автоматизация релизов: от ручных выкладок к GitOps",
  "annotation": "Опыт перехода к декларативному описанию инфраструктуры.",
  "format": "offline", "needs_hotel": true,
  "full_name": "Петрова Анна Сергеевна", "email": "petrova@example.com",
  "organization": "Московский Политех", "city": "Москва"
}
```

Участник заявки определяется её данными: по почте система находит запись в реестре или создаёт
новую, поэтому из одной учётной записи можно подать заявки на разных людей. Повторная заявка
того же человека в ту же секцию → `409 application_duplicate`.

```json
{ "accept": true, "comment": "Доклад соответствует тематике секции" }
```

При `accept: true` система начисляет оргвзнос в размере `fee_amount` и ставит приглашение
в очередь (`queued`).

## Приглашения

Раздел только для администратора (право `invitation:manage`); участнику — `403 admin_only`.

| Метод | Назначение |
|---|---|
| `GET /api/v1/invitations` | список, фильтры `status`, `participant_id` |
| `POST /api/v1/invitations` | поставить в очередь: `{"application_id": 1}` |
| `POST /api/v1/invitations/{id}/send` | отправить; параметры `success` и `error` имитируют результат |

```json
{
  "id": 1, "application_id": 1, "participant_id": 1,
  "status": "sent", "attempts": 2, "last_error": null,
  "queued_at": "2026-01-15T10:00:00Z", "sent_at": "2026-01-15T10:05:00Z"
}
```

## Оргвзносы

| Метод | Доступ | Назначение |
|---|---|---|
| `GET /api/v1/fees` | обе роли | список; участник видит только свои |
| `POST /api/v1/fees` | администратор | начислить вручную |
| `POST /api/v1/fees/{id}/pay` | обе роли | оплатить свой или любой (администратор) |
| `POST /api/v1/fees/{id}/refund` | обе роли | вернуть свой или любой (администратор) |

```json
{
  "id": 1, "application_id": 1, "amount": "3500.00", "currency": "RUB",
  "status": "paid", "application_status": "withdrawn",
  "payment_reference": "PAY-2026-0001", "paid_at": "2026-01-16T10:00:00Z",
  "refunded_at": null, "comment": null
}
```

Начисление — только по принятой заявке. Возврат — только для оплаченного взноса и только по
отозванной или отклонённой заявке.

## Тезисы

| Метод | Доступ | Назначение |
|---|---|---|
| `GET /api/v1/theses` | обе роли | список; участник видит только свои |
| `GET /api/v1/theses/{id}` | обе роли | тезисы; чужие — `403 forbidden_foreign_thesis` |
| `POST /api/v1/applications/{id}/theses` | участник | добавить тезисы по своей заявке |
| `POST /api/v1/theses/{id}/review` | администратор | рецензия с оценкой 1–10 |

```json
{
  "title": "Автоматизация релизов", "abstract": "Опыт перехода к GitOps.",
  "keywords": "DevOps, GitOps, CI/CD", "file_name": "thesis_ivanov.pdf", "file_size_kb": 180
}
```

Тезисы принимаются только по принятой заявке, `file_size_kb` не больше `ABSTRACT_MAX_SIZE_KB`
(по умолчанию 512). Порог принятия — 6 из 10: при `score >= 6` и `accepted: true` статус
`accepted`, иначе `rejected`.

## Гостиница

| Метод | Доступ | Назначение |
|---|---|---|
| `GET /api/v1/hotel-bookings` | обе роли | список; участник видит только свои |
| `GET /api/v1/hotel-bookings/{id}` | обе роли | бронь; чужая — `403 forbidden_foreign_booking` |
| `POST /api/v1/hotel-bookings` | участник | оформить запрос по своей заявке |
| `POST /api/v1/hotel-bookings/{id}/confirm` | администратор | подтвердить |
| `POST /api/v1/hotel-bookings/{id}/reject` | администратор | отклонить, тело `{"reason": "..."}` |
| `POST /api/v1/hotel-bookings/expire-stale` | администратор | пометить просроченные, ответ `{"expired": 2}` |

```json
{
  "id": 1, "application_id": 1, "hotel_name": "Гостиница «Семёновская»",
  "room_type": "standard", "guests_count": 1, "check_in": "2026-06-01",
  "check_out": "2026-06-03", "nights": 2, "status": "requested",
  "confirmation_deadline": "2026-01-17T10:00:00Z", "confirmed_at": null, "comment": null
}
```

Заявка должна быть принята, формат участия — не дистанционный, даты проживания — в пределах
дат конференции, активной брони ещё нет. Срок подтверждения —
`сейчас + HOTEL_CONFIRMATION_HOURS` (по умолчанию 48 часов); просроченная бронь переходит
в `expired` и подтверждена быть не может.

## Отчёты

Раздел только для администратора (право `report:read`); участнику — `403 forbidden`.

| Метод | Что показывает |
|---|---|
| `GET /api/v1/reports/conference/{id}` | сводка по конференции: заявки, участники, взносы, тезисы, приглашения, гостиница |
| `GET /api/v1/reports/invitations-queue` | неотправленные приглашения (`queued`, `failed`), параметр `limit` |
| `GET /api/v1/reports/mailing-list/{conference_id}` | участники принятых заявок, сгруппированные по организациям |
| `GET /api/v1/reports/sections-load/{conference_id}` | вместимость, занятые и свободные места по секциям, процент заполнения |

```json
{
  "conference_id": 1, "applications_total": 3,
  "applications_by_status": { "accepted": 2, "submitted": 1 },
  "participants_total": 3, "fees_total_amount": "7000.00", "fees_paid_amount": "0.00",
  "theses_total": 1, "hotel_bookings_total": 1, "generated_at": "2026-01-15T10:00:00Z"
}
```

Место в секции занимают заявки в статусах `submitted` и `accepted` — те же статусы использует
правило вместимости, поэтому отчёт и правило согласованы. В список рассылки попадают только
принятые заявки; неактивные участники исключаются, участники без организации — в группу
«Организация не указана».
