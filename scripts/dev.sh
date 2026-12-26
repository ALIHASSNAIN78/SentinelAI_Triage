#!/usr/bin/env bash
# Single-port local run: build React SPA → serve via FastAPI on :8080 only.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

echo "==> Building React SPA (served by Python on :8080)…"
cd "$ROOT/frontend"
npm install --silent
npm run build
mkdir -p "$ROOT/backend/app/static/spa"
rm -rf "$ROOT/backend/app/static/spa"/*
cp -a "$ROOT/frontend/dist/." "$ROOT/backend/app/static/spa/"

echo "==> Starting Redis (if available)…"
redis-cli ping >/dev/null 2>&1 || redis-server --daemonize yes || true

echo "==> Backend on :8080 (UI + API)…"
cd "$ROOT/backend"
python3 -m venv .venv 2>/dev/null || true
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -q -r requirements.txt

export DATABASE_URL="${DATABASE_URL:-postgresql+psycopg2://sentinel:sentinel_secure_pass@127.0.0.1:5432/sentinelai}"
export REDIS_URL="${REDIS_URL:-redis://127.0.0.1:6379/0}"
export SECRET_KEY="${SECRET_KEY:-sentinel-ai-triage-dev-secret-key-change-in-prod}"
export INGEST_API_KEY="${INGEST_API_KEY:-wazuh-suricata-agent-key-demo}"
export APP_ENV=development
export COOKIE_SECURE=false

echo ""
echo "Open only: http://127.0.0.1:8080"
echo "(Port 5173 is disabled — do not run Vite.)"
exec uvicorn app.main:app --reload --host 127.0.0.1 --port 8080
