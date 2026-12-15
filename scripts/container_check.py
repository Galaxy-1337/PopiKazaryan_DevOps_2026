"""Container check: verify the running container environment.

The application itself requires an active session (``/health`` is available to the
administrator only), so the probe uses ``/internal/health``: it requires no
session and exposes nothing but readiness.

Checks (task 12 of lab 4):

* application container is running;
* application healthcheck answers ``{"status": "ok"}``;
* database is reachable from the application container;
* process inside the application container runs as a non-root user;
* port 5432 of the database is not published on the host.

Environment variables:

* ``APP_BASE_URL`` - address of the application on the host (default
  ``http://127.0.0.1:8000``);
* ``APP_CONTAINER`` - application container name (default ``conference-app``);
* ``DB_CONTAINER`` - database container name (default ``conference-db``); an empty
  value skips the database checks (the CI job runs the application alone);
* ``CONTAINER_CHECK_SKIP_DOCKER=1`` - skip docker checks (for an external deployment).

Console output is ASCII-only: Windows consoles decode program output using the
system code page, so non-ASCII text would be displayed as garbage.

Run (after ``docker compose up --build -d``):
    python -m scripts.container_check
"""

from __future__ import annotations

import json
import os
import subprocess  # noqa: S404 - docker CLI is called intentionally
import sys
import time
import urllib.error
import urllib.request

BASE = os.environ.get("APP_BASE_URL", "http://127.0.0.1:8000")
PROBE_PATH = os.environ.get("APP_PROBE_PATH", "/internal/health")
ATTEMPTS = int(os.environ.get("CONTAINER_CHECK_ATTEMPTS", "20"))
APP_CONTAINER = os.environ.get("APP_CONTAINER", "conference-app")
DB_CONTAINER = os.environ.get("DB_CONTAINER", "conference-db")
SKIP_DOCKER = os.environ.get("CONTAINER_CHECK_SKIP_DOCKER", "") == "1"

DB_CONNECT_SCRIPT = (
    "from sqlalchemy import create_engine; "
    "from app.config import get_settings; "
    "engine = create_engine(get_settings().database_url); "
    "connection = engine.connect(); "
    "connection.close(); "
    "engine.dispose()"
)


def _docker(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603
        ["docker", *args],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )


def _check_containers(failures: list[str]) -> None:
    names = [APP_CONTAINER]
    if DB_CONTAINER:
        names.append(DB_CONTAINER)
    for name in names:
        result = _docker("inspect", "--format", "{{.State.Running}}", name)
        running = result.returncode == 0 and result.stdout.strip() == "true"
        print(f"{'OK  ' if running else 'FAIL'} container {name} is running -> {running}")
        if not running:
            failures.append(f"container {name}")


def _check_health(failures: list[str]) -> None:
    url = f"{BASE}{PROBE_PATH}"
    last_error = ""
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(url, timeout=5) as response:  # noqa: S310
                payload = json.loads(response.read().decode("utf-8"))
            if payload.get("status") == "ok":
                print(f"OK   {url} -> {payload}")
                return
            last_error = f"status={payload.get('status')}"
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            last_error = str(exc)
        print(f"attempt {attempt}/{ATTEMPTS}: {last_error}")
        time.sleep(2)

    print(f"FAIL: service is not available at {url}: {last_error}")
    failures.append("application health")


def _check_database_from_app(failures: list[str]) -> None:
    result = _docker("exec", APP_CONTAINER, "python", "-c", DB_CONNECT_SCRIPT)
    ok = result.returncode == 0
    print(f"{'OK  ' if ok else 'FAIL'} database is reachable from {APP_CONTAINER} -> {ok}")
    if not ok:
        print(f"      {result.stderr.strip()[:300]}")
        failures.append("database connection")


def _check_process_user(failures: list[str]) -> None:
    result = _docker("exec", APP_CONTAINER, "id", "-u")
    uid = result.stdout.strip()
    ok = result.returncode == 0 and uid not in {"", "0"}
    name_result = _docker("exec", APP_CONTAINER, "id", "-un")
    user = name_result.stdout.strip() or "unknown"
    print(f"{'OK  ' if ok else 'FAIL'} process runs as non-root user: {user} (uid={uid or '?'})")
    if not ok:
        failures.append("process user")


def _check_database_port(failures: list[str]) -> None:
    result = _docker("inspect", "--format", "{{json .NetworkSettings.Ports}}", DB_CONTAINER)
    if result.returncode != 0:
        print(f"FAIL cannot inspect ports of {DB_CONTAINER}")
        failures.append("database ports")
        return
    try:
        ports = json.loads(result.stdout.strip() or "{}") or {}
    except json.JSONDecodeError:
        ports = {}
    published = []
    for container_port, bindings in ports.items():
        if not container_port.startswith("5432"):
            continue
        for binding in bindings or []:
            if binding.get("HostPort"):
                published.append(binding.get("HostPort"))
    ok = not published
    print(f"{'OK  ' if ok else 'FAIL'} database port 5432 is not published on the host -> {ok}")
    if not ok:
        print(f"      published on host ports: {published}")
        failures.append("database port")


def main() -> int:
    failures: list[str] = []

    if SKIP_DOCKER:
        print("SKIP docker checks (CONTAINER_CHECK_SKIP_DOCKER=1)")
    else:
        _check_containers(failures)

    _check_health(failures)

    if not SKIP_DOCKER:
        _check_process_user(failures)
        if DB_CONTAINER:
            _check_database_from_app(failures)
            _check_database_port(failures)
        else:
            print("SKIP database checks (DB_CONTAINER is empty)")

    if failures:
        print("FAIL: container check failed: " + ", ".join(failures))
        return 1
    print("Container check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
