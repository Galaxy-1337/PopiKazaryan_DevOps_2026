#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"

IMAGE_TAG="${1:-}"
if [[ ! "$IMAGE_TAG" =~ ^[0-9a-f]{40}$ ]]; then
  echo "Invalid image tag: '$IMAGE_TAG' (expected full commit SHA)" >&2
  exit 1
fi

if [[ ! -f .env ]]; then
  echo "Missing /opt/conference-cd/.env" >&2
  exit 1
fi

set -a
# shellcheck disable=SC1091
. ./.env
set +a

for required in POSTGRES_PASSWORD ADMIN_PASSWORD PARTICIPANT_PASSWORD DEMO_PASSWORD; do
  if [[ -z "${!required:-}" ]]; then
    echo "Missing required variable in .env: $required" >&2
    exit 1
  fi
done

IMAGE="ghcr.io/galaxy-1337/popikazaryan_devops_2026:${IMAGE_TAG}"
CURRENT=""
if [[ -f .current_tag ]]; then
  CURRENT=$(cat .current_tag)
fi

if [[ "${SKIP_HISTORY:-0}" != "1" && -n "$CURRENT" && "$CURRENT" != "$IMAGE_TAG" ]]; then
  echo "$CURRENT" > .previous_tag
fi

if [[ -n "${GHCR_TOKEN:-}" ]]; then
  echo "Logging in to GHCR"
  printf '%s' "$GHCR_TOKEN" | docker login ghcr.io -u "${GHCR_USER:-deploy}" --password-stdin >/dev/null
fi

publish() {
  docker pull "$IMAGE"
}

compose_up() {
  IMAGE_TAG="$1" docker compose -f docker-compose.cd.yml up -d --no-build
}

wait_healthy() {
  for _ in $(seq 1 30); do
    app_id=$(docker compose -f docker-compose.cd.yml ps -q app)
    db_id=$(docker compose -f docker-compose.cd.yml ps -q db)
    if [[ -n "$app_id" && -n "$db_id" ]]; then
      app_status=$(docker inspect -f '{{.State.Status}}' "$app_id")
      db_status=$(docker inspect -f '{{.State.Status}}' "$db_id")
      app_health=$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$app_id")
      db_health=$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$db_id")
      if [[ "$app_status" == "running" && "$db_status" == "running" && "$app_health" == "healthy" && "$db_health" == "healthy" ]]; then
        return 0
      fi
    fi
    sleep 2
  done
  return 1
}

post_deploy() {
  python3 cd-post-deploy.py "$1"
}

rollback() {
  if [[ ! -f .previous_tag ]]; then
    echo "No previous tag to roll back to" >&2
    return 1
  fi
  previous=$(cat .previous_tag)
  echo "Rollback to $previous"
  docker pull "ghcr.io/galaxy-1337/popikazaryan_devops_2026:$previous"
  compose_up "$previous"
  wait_healthy || { echo "Rollback healthcheck failed" >&2; return 1; }
  post_deploy "$previous" || { echo "Rollback release check failed" >&2; return 1; }
  echo "$previous" > .current_tag
}

echo "Deploying image $IMAGE_TAG"
publish
compose_up "$IMAGE_TAG"

if ! wait_healthy; then
  echo "Containers did not become healthy" >&2
  docker compose -f docker-compose.cd.yml logs --tail=80 app db >&2 || true
  if [[ "${SKIP_HISTORY:-0}" != "1" ]]; then
    rollback || true
  fi
  exit 1
fi

if ! post_deploy "$IMAGE_TAG"; then
  echo "Post-deploy release check failed" >&2
  if [[ "${SKIP_HISTORY:-0}" != "1" ]]; then
    rollback || true
  fi
  exit 1
fi

echo "$IMAGE_TAG" > .current_tag
echo "Release $IMAGE_TAG deployed and verified"
