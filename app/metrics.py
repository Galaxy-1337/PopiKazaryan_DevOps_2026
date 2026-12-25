"""Минимальный Prometheus-экспортёр без внешних зависимостей.

Приложение отдаёт метрики в текстовом формате Prometheus на /internal/metrics.
Экспортёр потокобезопасен и подходит для одного процесса uvicorn.
"""

from __future__ import annotations

import threading
from collections import defaultdict
from dataclasses import dataclass, field

DURATION_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)


@dataclass
class _Histogram:
    buckets: list[int] = field(default_factory=lambda: [0] * (len(DURATION_BUCKETS) + 1))
    count: int = 0
    total: float = 0.0


class Metrics:
    """Счётчики, гистограммы и состояние приложения."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._requests: dict[tuple[str, str, int], int] = defaultdict(int)
        self._errors: dict[tuple[str, str, int], int] = defaultdict(int)
        self._durations: dict[tuple[str, str], _Histogram] = defaultdict(_Histogram)
        self._conferences: float | None = None

    def observe_request(self, method: str, path: str, status: int, duration_seconds: float) -> None:
        key = (method, path, status)
        with self._lock:
            self._requests[key] += 1
            if status >= 400:
                self._errors[key] += 1
            histogram = self._durations[(method, path)]
            histogram.count += 1
            histogram.total += duration_seconds
            for index, bucket in enumerate(DURATION_BUCKETS):
                if duration_seconds <= bucket:
                    histogram.buckets[index] += 1
            histogram.buckets[-1] += 1

    def set_conferences(self, count: int) -> None:
        with self._lock:
            self._conferences = float(count)

    def render(
        self,
        *,
        version: str,
        environment: str,
        image_tag: str,
        database_up: bool,
        conferences: int | None = None,
    ) -> str:
        with self._lock:
            if conferences is not None:
                self._conferences = float(conferences)
            conference_count = self._conferences if self._conferences is not None else 0.0

            requests_snapshot = sorted(self._requests.items())
            errors_snapshot = sorted(self._errors.items())
            durations_snapshot = sorted(self._durations.items())
            lines = [
                "# HELP conference_app_up Application is processing requests.",
                "# TYPE conference_app_up gauge",
                "conference_app_up 1",
                "# HELP conference_app_info Application build information.",
                "# TYPE conference_app_info gauge",
                'conference_app_info{version="'
                + _escape(version)
                + '",environment="'
                + _escape(environment)
                + '",image_tag="'
                + _escape(image_tag)
                + '"} 1',
                "# HELP conference_database_up Database is reachable.",
                "# TYPE conference_database_up gauge",
                f"conference_database_up {1 if database_up else 0}",
                "# HELP conference_conferences_total Number of conferences in the database.",
                "# TYPE conference_conferences_total gauge",
                f"conference_conferences_total {conference_count:g}",
                "# HELP conference_http_requests_total HTTP requests processed.",
                "# TYPE conference_http_requests_total counter",
            ]
            for (method, path, status), value in requests_snapshot:
                lines.append(
                    'conference_http_requests_total{method="'
                    + _escape(method)
                    + '",path="'
                    + _escape(path)
                    + '",status="'
                    + str(status)
                    + '"} '
                    + str(value)
                )
            lines.extend(
                [
                    "# HELP conference_http_errors_total HTTP requests with status >= 400.",
                    "# TYPE conference_http_errors_total counter",
                ]
            )
            for (method, path, status), value in errors_snapshot:
                lines.append(
                    'conference_http_errors_total{method="'
                    + _escape(method)
                    + '",path="'
                    + _escape(path)
                    + '",status="'
                    + str(status)
                    + '"} '
                    + str(value)
                )
            lines.extend(
                [
                    "# HELP conference_http_request_duration_seconds HTTP request duration.",
                    "# TYPE conference_http_request_duration_seconds histogram",
                ]
            )
            for (method, path), histogram in durations_snapshot:
                base = (
                    'conference_http_request_duration_seconds_bucket{method="'
                    + _escape(method)
                    + '",path="'
                    + _escape(path)
                    + '",le="'
                )
                for index, bucket in enumerate(DURATION_BUCKETS):
                    lines.append(base + f'{bucket:g}"' + f"}} {histogram.buckets[index]}")
                lines.append(base + '+Inf"' + f"}} {histogram.buckets[-1]}")
                lines.append(
                    'conference_http_request_duration_seconds_sum{method="'
                    + _escape(method)
                    + '",path="'
                    + _escape(path)
                    + '"} '
                    + f"{histogram.total:.6f}"
                )
                lines.append(
                    'conference_http_request_duration_seconds_count{method="'
                    + _escape(method)
                    + '",path="'
                    + _escape(path)
                    + '"} '
                    + str(histogram.count)
                )
            return "\n".join(lines) + "\n"


def _escape(value: str) -> str:
    return str(value).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


metrics = Metrics()
