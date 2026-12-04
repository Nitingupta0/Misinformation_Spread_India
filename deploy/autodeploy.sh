#!/usr/bin/env bash
set -euo pipefail

# Pull-based CD: run from a systemd timer on the Lightsail host.
# Deploys only when origin/<branch> differs from the checked-out commit.
BRANCH="${1:-arpan}"
APP_DIR="/opt/netsentry"
LOG="$APP_DIR/autodeploy.log"

cd "$APP_DIR"
git fetch --quiet origin "$BRANCH"
LOCAL="$(git rev-parse HEAD)"
REMOTE="$(git rev-parse "origin/$BRANCH")"

if [ "$LOCAL" = "$REMOTE" ]; then
  exit 0
fi

printf '%s deploying %s\n' "$(date -Is)" "$REMOTE" >> "$LOG"
./deploy/deploy.sh "$BRANCH" >> "$LOG" 2>&1
