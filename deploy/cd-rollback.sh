#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"

if [[ ! -f .previous_tag ]]; then
  echo "Rollback not possible: .previous_tag is missing" >&2
  exit 1
fi

TAG=$(cat .previous_tag)
if [[ ! "$TAG" =~ ^[0-9a-f]{40}$ ]]; then
  echo "Invalid previous tag: $TAG" >&2
  exit 1
fi

echo "Rolling back to $TAG"
SKIP_HISTORY=1 bash cd-deploy.sh "$TAG"
