#!/usr/bin/env bash
# Rebuild SPA and restart Docker web on :8080
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/frontend"
npm run build
rm -rf "$ROOT/backend/app/static/spa"/*
cp -a dist/. "$ROOT/backend/app/static/spa/"
cd "$ROOT"
docker compose up --build -d
echo "Ready → http://127.0.0.1:8080"
