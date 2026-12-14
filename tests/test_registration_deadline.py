"""Крайний срок приёма заявок у конференции (задание 10 ЛР3).

Новое поле ``registration_deadline`` требует изменения схемы: оно добавлено
миграцией 0002, проверяется на уровне API и ограничением CHECK в базе.
Правило: срок не позже даты начала конференции.
"""

from __future__ import annotations

from fastapi.testclient import TestClient


def _payload(**overrides: object) -> dict:
    payload: dict = {
        "title": "Конференция со сроком приёма",
        "slug": "deadline-conf",
        "starts_on": "2026-09-10",
        "ends_on": "2026-09-12",
        "registration_deadline": "2026-09-01",
    }
    payload.update(overrides)
    return payload


def test_registration_deadline_is_saved_and_returned(admin_client: TestClient) -> None:
    response = admin_client.post("/api/v1/conferences", json=_payload())
    assert response.status_code == 201, response.text
    created = response.json()
    assert created["registration_deadline"] == "2026-09-01"

    fetched = admin_client.get(f"/api/v1/conferences/{created['id']}").json()
    assert fetched["registration_deadline"] == "2026-09-01"


def test_registration_deadline_is_optional(admin_client: TestClient) -> None:
    payload = _payload(slug="no-deadline")
    payload.pop("registration_deadline")
    response = admin_client.post("/api/v1/conferences", json=payload)
    assert response.status_code == 201, response.text
    assert response.json()["registration_deadline"] is None


def test_registration_deadline_cannot_be_after_start(admin_client: TestClient) -> None:
    response = admin_client.post("/api/v1/conferences", json=_payload(registration_deadline="2026-09-11"))
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_registration_deadline_on_start_day_is_allowed(admin_client: TestClient) -> None:
    """Граница: срок в день начала конференции допустим."""
    response = admin_client.post("/api/v1/conferences", json=_payload(registration_deadline="2026-09-10"))
    assert response.status_code == 201, response.text


def test_single_day_conference_with_deadline(admin_client: TestClient) -> None:
    """Граница: однодневная конференция со сроком в этот же день."""
    response = admin_client.post(
        "/api/v1/conferences",
        json=_payload(
            slug="single-day-deadline",
            starts_on="2026-08-01",
            ends_on="2026-08-01",
            registration_deadline="2026-08-01",
        ),
    )
    assert response.status_code == 201, response.text


def test_patch_updates_registration_deadline(admin_client: TestClient) -> None:
    created = admin_client.post("/api/v1/conferences", json=_payload()).json()
    response = admin_client.patch(
        f"/api/v1/conferences/{created['id']}", json={"registration_deadline": "2026-08-20"}
    )
    assert response.status_code == 200, response.text
    assert response.json()["registration_deadline"] == "2026-08-20"


def test_patch_rejects_deadline_after_start(admin_client: TestClient) -> None:
    created = admin_client.post("/api/v1/conferences", json=_payload()).json()
    response = admin_client.patch(
        f"/api/v1/conferences/{created['id']}", json={"registration_deadline": "2026-09-11"}
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_registration_deadline"


def test_patch_rejects_start_before_existing_deadline(admin_client: TestClient) -> None:
    """Сдвиг начала конференции раньше срока приёма тоже отклоняется."""
    created = admin_client.post("/api/v1/conferences", json=_payload()).json()
    response = admin_client.patch(f"/api/v1/conferences/{created['id']}", json={"starts_on": "2026-08-25"})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_registration_deadline"


def test_patch_clears_registration_deadline(admin_client: TestClient) -> None:
    created = admin_client.post("/api/v1/conferences", json=_payload()).json()
    response = admin_client.patch(
        f"/api/v1/conferences/{created['id']}", json={"registration_deadline": None}
    )
    assert response.status_code == 200, response.text
    assert response.json()["registration_deadline"] is None


def test_participant_cannot_set_registration_deadline(client: TestClient, conference: dict) -> None:
    attempts = [
        client.post("/api/v1/conferences", json=_payload(slug="participant-deadline")),
        client.patch(f"/api/v1/conferences/{conference['id']}", json={"registration_deadline": "2026-05-01"}),
    ]
    for response in attempts:
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "forbidden"
