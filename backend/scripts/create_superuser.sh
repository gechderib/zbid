#!/usr/bin/env bash
# Recommended way to create the first privileged account (SUPER_ADMIN by default) for zbid.
# Thin wrapper around `python -m app.db.create_superuser` inside the running backend container
# — see that module's docstring for the full explanation (idempotent, pre-enrolls MFA, etc.).
#
# Usage:
#   ./backend/scripts/create_superuser.sh                 # interactive: prompts for phone + password
#   ./backend/scripts/create_superuser.sh --phone 911234567 --password "..." --role ADMIN
#
# Run from anywhere — it locates the repo's docker-compose.yml relative to this script.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

cd "$REPO_ROOT"
docker compose exec backend python -m app.db.create_superuser "$@"
