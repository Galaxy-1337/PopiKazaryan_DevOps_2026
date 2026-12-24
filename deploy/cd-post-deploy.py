"""Post-deploy проверка тестового окружения.

Проверяет:
- /internal/health;
- /version (через вход администратора) и совпадение image_tag;
- основной сценарий: вход администратора и создание конференции.
"""

from __future__ import annotations

import http.cookiejar
import json
import os
import sys
import urllib.request
import uuid
from datetime import date, timedelta

BASE = os.environ.get("CD_APP_URL", "http://127.0.0.1:18000").rstrip("/")
IMAGE_TAG = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("IMAGE_TAG", "")
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "organizer@example.com")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

if not IMAGE_TAG:
    raise SystemExit("IMAGE_TAG argument is required")


def request(opener, path, payload=None):
    url = BASE + path
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers)  # noqa: S310
    response = opener.open(req, timeout=10)  # noqa: S310
    body = response.read().decode("utf-8")
    return response.status, json.loads(body) if body else None


opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

status, health = request(opener, "/internal/health")
if status != 200 or health != {"status": "ok"}:
    raise SystemExit(f"healthcheck failed: {status} {health}")

status, login = request(
    opener,
    "/api/v1/auth/login",
    {"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
)
if status != 200:
    raise SystemExit(f"admin login failed: {status} {login}")

status, version = request(opener, "/version")
if status != 200:
    raise SystemExit(f"version endpoint failed: {status} {version}")
if version.get("image_tag") != IMAGE_TAG:
    raise SystemExit(f"wrong running version: {version} != {IMAGE_TAG}")

slug = f"cd-check-{uuid.uuid4().hex[:10]}"
starts_on = date.today() + timedelta(days=30)
ends_on = starts_on + timedelta(days=2)
status, created = request(
    opener,
    "/api/v1/conferences",
    {
        "title": "CD release check",
        "slug": slug,
        "description": "Проверка основного сценария после развёртывания",
        "starts_on": starts_on.isoformat(),
        "ends_on": ends_on.isoformat(),
        "location": "Москва",
        "fee_amount": "0.00",
        "is_active": True,
    },
)
if status != 201 or created.get("slug") != slug:
    raise SystemExit(f"main scenario failed: {status} {created}")

print(f"Release check passed: {IMAGE_TAG}")
