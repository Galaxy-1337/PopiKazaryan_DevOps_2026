#!/bin/bash
set -euo pipefail

SERVICE="conference"
HEALTH="http://127.0.0.1:8000/internal/health"

echo "== service =="
systemctl is-active "$SERVICE"
systemctl is-enabled "$SERVICE"

echo "== health =="
curl -fsS "$HEALTH"
echo

echo "== ports =="
ss -ltnp | grep -E ':(22|8000)\b' || true

echo "== database =="
psql -h 192.168.56.20 -U conference_app -d conference -tAc 'select current_user, current_database()'

echo "== firewall =="
sudo iptables -S
