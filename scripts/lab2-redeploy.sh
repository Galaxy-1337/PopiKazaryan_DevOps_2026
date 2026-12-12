#!/bin/bash
set -euo pipefail

SERVICE="conference"
RELEASE="/opt/conference/releases/20261212-1830"
VENV="/opt/conference/venv"
CONFIG="/etc/conference/conference.env"
HEALTH="http://127.0.0.1:8000/internal/health"

for path in "$RELEASE" "$VENV" "$CONFIG"; do
    if [ ! -e "$path" ]; then
        echo "FAIL: missing $path" >&2
        exit 1
    fi
done

echo "== restart $SERVICE =="
systemctl restart "$SERVICE"

for _ in $(seq 1 20); do
    if curl -fsS "$HEALTH" >/dev/null 2>&1; then
        echo "OK: $HEALTH"
        systemctl is-active "$SERVICE"
        exit 0
    fi
    sleep 1
done

echo "FAIL: health is not responding" >&2
systemctl status "$SERVICE" --no-pager >&2 || true
exit 1
