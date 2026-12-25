"""Проверки /internal/metrics: публичный экспорт и базовые метрики."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_internal_metrics_is_public(anon_client: TestClient) -> None:
    assert anon_client.get("/login", follow_redirects=False).status_code == 200
    response = anon_client.get("/internal/metrics")
    assert response.status_code == 200
    assert "text/plain" in response.headers["content-type"]
    body = response.text
    assert "conference_app_up 1" in body
    assert 'conference_app_info{version="0.3.0"' in body
    assert "conference_database_up 1" in body
    assert "conference_conferences_total" in body
    assert "conference_http_requests_total" in body
    assert "conference_http_errors_total" in body
    assert "conference_http_request_duration_seconds_bucket" in body


def test_metrics_count_successful_request(anon_client: TestClient) -> None:
    login = anon_client.get("/login", follow_redirects=False)
    assert login.status_code == 200

    metrics = anon_client.get("/internal/metrics")
    assert metrics.status_code == 200
    assert 'path="/login"' in metrics.text
    assert 'status="200"' in metrics.text


def test_metrics_is_available_when_database_fails(anon_client: TestClient, monkeypatch) -> None:
    """Инцидент с БД не должен отключать наблюдаемость приложения."""
    import app.routers.service as service

    monkeypatch.setattr(service, "_database_state", lambda _db: "error: OperationalError")
    response = anon_client.get("/internal/metrics")
    assert response.status_code == 200
    assert "conference_database_up 0" in response.text
    assert "conference_app_up 1" in response.text
