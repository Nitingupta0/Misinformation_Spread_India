#!/usr/bin/env bash
set -euo pipefail

# Deploy one branch to /opt/netsentry on the Lightsail host.
# Called by .github/workflows/deploy-aws.yml and safe to run by hand.
BRANCH="${1:-main}"
APP_DIR="/opt/netsentry"

cd "$APP_DIR"

echo "==> Fetching origin/$BRANCH"
git fetch --prune origin "$BRANCH"
git reset --hard "origin/$BRANCH"

echo "==> Building application image"
sudo env DOCKER_BUILDKIT=1 docker compose \
  -f docker-compose.yml -f docker-compose.prod.yml \
  build app

echo "==> Starting app, postgres, redis, qdrant"
sudo docker compose \
  -f docker-compose.yml -f docker-compose.prod.yml \
  up -d app postgres redis qdrant

echo "==> Installing Caddy config"
sudo install -m 0644 deploy/Caddyfile /etc/caddy/Caddyfile
sudo caddy validate --config /etc/caddy/Caddyfile
sudo systemctl reload caddy

echo "==> Pruning old images"
sudo docker image prune -f >/dev/null

echo "DEPLOY_OK branch=$BRANCH commit=$(git rev-parse --short HEAD)"
