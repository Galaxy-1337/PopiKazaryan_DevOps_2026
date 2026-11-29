"""Настройка журналирования приложения.

Одна запись журнала содержит время, уровень, модуль, идентификатор запроса и
сообщение. Для ошибок дополнительно передаются поля ``method``, ``path``,
``status`` и ``duration_ms`` — по ним запись можно найти в журнале и связать с
ответом, который получил клиент (тот же ``request_id`` уходит в заголовок
``X-Request-ID``).

Формат задаётся переменной ``LOG_FORMAT``: ``text`` — строка для чтения
человеком, ``json`` — одна JSON-строка на запись, удобно для сборщика журналов.
Уровень задаётся переменной ``LOG_LEVEL``.
"""

from __future__ import annotations

import json
import logging
import sys
from contextvars import ContextVar

# Идентификатор текущего запроса. Значение выставляет middleware, читает
# фильтр, поэтому идентификатор попадает в любую запись, сделанную во время
# обработки запроса, без передачи аргумента через все функции.
request_id_var: ContextVar[str] = ContextVar("request_id", default="-")

TEXT_FORMAT = "%(asctime)s %(levelname)s %(name)s [request=%(request_id)s] %(message)s"

# Поля, которые попадают в JSON, если запись их передала.
JSON_EXTRA_FIELDS = ("event", "method", "path", "status", "duration_ms", "user")


class RequestIdFilter(logging.Filter):
    """Добавляет в каждую запись идентификатор текущего запроса."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get()
        return True


class JsonFormatter(logging.Formatter):
    """Одна запись — одна JSON-строка."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict = {
            "time": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", "-"),
        }
        for field in JSON_EXTRA_FIELDS:
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value
        if record.exc_info:
            payload["traceback"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: str = "INFO", fmt: str = "text") -> None:
    """Настроить корневой журнал приложения.

    Вызывается при сборке приложения. Повторный вызов заменяет ранее
    установленный обработчик, поэтому перезапуск в тестах не плодит дубли.
    """
    handler = logging.StreamHandler(sys.stdout)
    handler.addFilter(RequestIdFilter())
    handler.setFormatter(JsonFormatter() if fmt == "json" else logging.Formatter(TEXT_FORMAT))

    root = logging.getLogger()
    for existing in list(root.handlers):
        if getattr(existing, "_conference_handler", False):
            root.removeHandler(existing)
    handler._conference_handler = True  # type: ignore[attr-defined]
    root.addHandler(handler)
    root.setLevel(level.upper())
