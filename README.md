# SentinelAI Triage

Secure SOC alert triage platform with AI scoring, RBAC dashboards (L1 / L2 / L3 / Admin / Auditor), headless Wazuh/Suricata ingestion, and an immutable audit trail.

Stack: **React (built with Vite/Node)** · **FastAPI (Python)** · PostgreSQL · Redis · Docker Compose

**Single public port: `8080` only** (React UI + Python API together). Do not run Vite on `:5173`.

## Architecture

```
Wazuh/Suricata → /api/ingest/alerts → PostgreSQL + Redis queue
                                         ↓
                                   AI Triage Worker (Python)
                                         ↓
                         React portal on :8080 → Audit logs (WORM)
```

| Layer     | Tech                         | Role                                      |
|-----------|------------------------------|-------------------------------------------|
| Frontend  | React (Vite build → static)  | Login, role dashboards, alert workflow    |
| Backend   | FastAPI (Python) on **:8080**| Auth, RBAC APIs, ingest, serves SPA       |
| Worker    | Python                       | Async AI confidence scoring               |
| Data      | PostgreSQL + Redis           | Persistence + job queue                   |

## Quick start

```bash
cd /home/alihussnain/Desktop/SentinelAI_Triage
docker compose up --build
```

Open **http://localhost:8080**

### Frontend changes (still one port)

```bash
cd frontend && npm run build
cp -a dist/. ../backend/app/static/spa/
# then refresh http://localhost:8080
```

Or use `./scripts/dev.sh` (builds SPA + runs uvicorn on `:8080`).

### Demo accounts

| Role    | Username     | Password      |
|---------|--------------|---------------|
| Admin   | `admin` | `admin` |
| L1      | `l1`    | `l1`    |
| L2      | `l2`    | `l2`    |
| L3      | `l3`    | `l3`    |

### Ingest an alert (Wazuh/Suricata style)

```bash
curl -X POST http://localhost:8080/api/ingest/alerts \
  -H "Content-Type: application/json" \
  -H "X-API-Key: wazuh-suricata-agent-key-demo" \
  -d '{
    "external_id": "wazuh-demo-999",
    "source_engine": "wazuh",
    "event_type": "Suspicious privilege escalation",
    "severity": "high",
    "source_ip": "10.0.9.3",
    "hostname": "jumpbox-01",
    "raw_payload": {"rule": "privilege", "rule_level": 10, "description": "sudo abuse"}
  }'
```

## Security controls

- RBAC on every API route (Admin / L1 / L2 / L3 / Auditor)
- HttpOnly session cookies / Bearer tokens for the SPA
- CSRF protection for cookie sessions
- Account lockout after 5 failed logins
- Ingestion API key + rate limiting
- Parameterized ORM queries + Bleach input sanitization
- Append-only audit table (UPDATE/DELETE revoked)
- CSP and security response headers

## Project layout

```
frontend/         React source (build → backend/app/static/spa)
backend/          Python FastAPI (serves SPA + API on :8080)
worker/           Python AI triage worker
docker-compose.yml
scripts/          helpers (seed, tests, single-port dev)
```
