#!/usr/bin/env node
console.error(`
SentinelAI Triage runs on a single port only:

  → http://localhost:8080

Do not start Vite on :5173.
Build the SPA, then open the Python app:

  cd frontend && npm run build
  # copy dist → backend/app/static/spa  (or use scripts/dev.sh / docker compose)

  docker compose up --build
`)
process.exit(1)
