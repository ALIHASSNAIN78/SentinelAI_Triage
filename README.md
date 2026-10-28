# SentinelAI Triage

Secure Python SOC alert triage platform with AI scoring, RBAC dashboards (L1 / L2 / L3 / Admin / Auditor), headless Wazuh/Suricata ingestion, and an immutable audit trail.

Stack: **FastAPI (Python)** · PostgreSQL · Redis · Docker Compose

## Quick start

```bash
cd /home/alihussnain/Desktop/SentinelAI_Triage
docker compose up --build
```

Open **http://localhost:8080**

### Demo accounts

| Role    | Username     | Password      |
|---------|--------------|---------------|
| Admin   | `admin`      | `Admin@1234`  |
| L1      | `l1.analyst` | `Analyst@1234`|
| L2      | `l2.analyst` | `Analyst@1234`|
| L3      | `l3.manager` | `Manager@1234`|
| Auditor | `auditor`    | `Audit@1234`  |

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

## Architecture

```
Wazuh/Suricata → /api/ingest/alerts → PostgreSQL + Redis queue
                                         ↓
                                   AI Triage Worker
                                         ↓
                         Web portal (RBAC) → Audit logs (WORM)
```

| Service  | Purpose                          |
|----------|----------------------------------|
| `web`    | FastAPI app + Jinja dashboards   |
| `worker` | Async AI confidence scoring      |
| `db`     | PostgreSQL                       |
| `redis`  | Ingestion → worker queue         |

## Security controls (from project report)

- RBAC on every route (Admin / L1 / L2 / L3 / Auditor)
- HttpOnly + SameSite=Strict session cookies
- Account lockout after 5 failed logins
- Ingestion API key + rate limiting
- Parameterized ORM queries + Bleach input sanitization
- Append-only audit table (UPDATE/DELETE revoked)
- CSP and security response headers

## Project layout

```
backend/          Python FastAPI application
worker/           Python AI triage worker
docker-compose.yml
scripts/          DB init helpers
```
