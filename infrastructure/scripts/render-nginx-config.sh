#!/usr/bin/env bash
# Renders infrastructure/nginx/nginx.prod.conf.template into a deployable nginx.conf using
# the ADMIN_ALLOWED_CIDRS, SERVER_NAME, and ADMIN_SERVER_NAME environment variables.
#
# Usage: ADMIN_ALLOWED_CIDRS="10.10.0.0/16,203.0.113.10/32" SERVER_NAME=zbid.et \
#        ./render-nginx-config.sh > /etc/nginx/nginx.conf
#
# This keeps the admin IP allowlist out of version control (it's deployment-specific) while
# keeping the Nginx template itself reviewable (docs/security.md §4, Layer 1).

set -euo pipefail

TEMPLATE_PATH="$(cd "$(dirname "${BASH_SOURCE[0]}")/../nginx" && pwd)/nginx.prod.conf.template"

: "${ADMIN_ALLOWED_CIDRS:?ADMIN_ALLOWED_CIDRS must be set, e.g. 10.10.0.0/16,203.0.113.10/32}"
: "${SERVER_NAME:?SERVER_NAME must be set, e.g. zbid.et}"
ADMIN_SERVER_NAME="${ADMIN_SERVER_NAME:-admin.${SERVER_NAME}}"

allow_lines=""
IFS=',' read -ra CIDRS <<< "$ADMIN_ALLOWED_CIDRS"
for cidr in "${CIDRS[@]}"; do
    cidr_trimmed="$(echo "$cidr" | xargs)"
    [ -z "$cidr_trimmed" ] && continue
    allow_lines+="            allow ${cidr_trimmed};\n"
done

sed \
    -e "s/__SERVER_NAME__/${SERVER_NAME}/g" \
    -e "s/__ADMIN_SERVER_NAME__/${ADMIN_SERVER_NAME}/g" \
    "$TEMPLATE_PATH" | awk -v lines="$allow_lines" '{gsub(/__ADMIN_ALLOW_LINES__/, lines); print}'
