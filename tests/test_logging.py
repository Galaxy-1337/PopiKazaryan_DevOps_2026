"""Проверки журналирования: ошибки фиксируются, секреты не попадают."""

import json
import logging

from app.logging_setup import JsonFormatter, configure_logging


def _records_with_status(caplog, status: int) -> list[logging.LogRecord]:
    return [record for record in caplog.records if getattr(record, "status", None) == status]


def test_unauthorized_request_is_logged(anon_client, caplog):
    """Запрос без сессии даёт запись с кодом 401 и тем же request_id, что в ответе."""
    with caplog.at_level(logging.WARNING):
        response = anon_client.get("/api/v1/conferences")

    assert response.status_code == 401
    records = _records_with_status(caplog, 401)
    assert records, "ответ 401 должен попадать в журнал"
    assert records[0].request_id == response.headers["X-Request-ID"]
    assert records[0].method == "GET"
    assert records[0].path == "/api/v1/conferences"


def test_validation_error_is_logged(admin_client, caplog):
    """Некорректные данные запроса (422) фиксируются в журнале."""
    with caplog.at_level(logging.WARNING):
        response = admin_client.post("/api/v1/participants", json={"email": "неверный"})

    assert response.status_code == 422
    records = _records_with_status(caplog, 422)
    assert records, "ответ 422 должен попадать в журнал"
    assert records[0].duration_ms >= 0


def test_password_never_appears_in_logs(anon_client, caplog):
    """Пароль из тела запроса не попадает в журнал даже при ошибке входа."""
    secret = "Sup3rSecret!"
    with caplog.at_level(logging.DEBUG):
        response = anon_client.post(
            "/api/v1/auth/login",
            json={"email": "organizer@example.com", "password": secret},
        )

    assert response.status_code == 400
    assert secret not in caplog.text
    assert "password" not in caplog.text


def test_json_formatter_keeps_request_fields():
    """JSON-формат сохраняет идентификатор запроса и поля ошибки."""
    record = logging.LogRecord("conference", logging.WARNING, __file__, 1, "Проверка записи", None, None)
    record.request_id = "abc123"
    record.event = "request_error"
    record.method = "POST"
    record.status = 409
    record.duration_ms = 12.5

    payload = json.loads(JsonFormatter().format(record))

    assert payload["request_id"] == "abc123"
    assert payload["event"] == "request_error"
    assert payload["status"] == 409
    assert payload["method"] == "POST"
    assert payload["message"] == "Проверка записи"


def test_configure_logging_does_not_duplicate_handlers():
    """Повторная настройка заменяет обработчик, а не добавляет новый."""
    configure_logging("INFO", "text")
    configure_logging("INFO", "json")

    handlers = [
        handler for handler in logging.getLogger().handlers if getattr(handler, "_conference_handler", False)
    ]
    assert len(handlers) == 1
