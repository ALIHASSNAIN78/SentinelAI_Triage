#!/usr/bin/env python3
"""Bulk-seed dummy SOC alerts (and optional audit-style noise) via the ingest API.

Usage:
  python3 scripts/seed_dummy_logs.py [--count 3000] [--base-url http://127.0.0.1:8080]
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

EVENT_TEMPLATES = [
    ("wazuh", "Possible ransomware file encryption pattern", "critical", "ransomware", 15),
    ("wazuh", "Privilege escalation attempt via sudo", "medium", "privilege", 8),
    ("wazuh", "Successful login from known VPN", "low", "authentication", 3),
    ("wazuh", "Brute force SSH authentication failures", "high", "bruteforce", 10),
    ("wazuh", "Suspicious PowerShell encoded command", "high", "powershell", 12),
    ("wazuh", "Windows Defender threat blocked", "medium", "malware", 7),
    ("wazuh", "New local admin account created", "high", "account", 11),
    ("wazuh", "Scheduled task persistence detected", "medium", "persistence", 9),
    ("wazuh", "Cleartext credential dump attempt", "critical", "mimikatz", 14),
    ("wazuh", "Agent disconnected heartbeat timeout", "low", "heartbeat", 2),
    ("suricata", "ET C2 beaconing HTTP pattern", "high", "c2", 12),
    ("suricata", "Suspicious lateral movement SMB", "high", "lateral", 10),
    ("suricata", "SQL injection attempt against web app", "high", "exploit", 11),
    ("suricata", "DNS tunneling / exfiltration pattern", "critical", "exfiltration", 13),
    ("suricata", "Port scan from external host", "medium", "recon", 6),
    ("suricata", "TLS certificate mismatch anomaly", "low", "policy", 4),
    ("suricata", "Known botnet C2 domain lookup", "critical", "botnet", 15),
    ("suricata", "Unusual outbound IRC traffic", "medium", "c2", 8),
    ("suricata", "HTTP request with shellcode payload", "critical", "shellcode", 14),
    ("suricata", "Informational IDS signature match", "low", "informational", 3),
]

HOSTNAMES = [
    "ws-finance-07",
    "ws-hr-03",
    "ws-dev-12",
    "ws-exec-01",
    "dc01-srv",
    "fs01-srv",
    "exch-srv",
    "jumpbox-02",
    "auth-gateway",
    "vpn-edge-01",
    "web-dmz-03",
    "db-prod-01",
]

DEPTS = ["Finance", "HR", "Engineering", "SOC", "Infrastructure", "Executive"]


def _ip(rng: random.Random, internal: bool) -> str:
    if internal:
        return f"10.{rng.randint(0, 8)}.{rng.randint(0, 20)}.{rng.randint(1, 254)}"
    return f"{rng.randint(1, 223)}.{rng.randint(0, 255)}.{rng.randint(0, 255)}.{rng.randint(1, 254)}"


def build_alert(i: int, prefix: str, rng: random.Random) -> dict:
    engine, event_type, severity, rule, level = rng.choice(EVENT_TEMPLATES)
    hostname = rng.choice(HOSTNAMES)
    internal = rng.random() < 0.65
    source_ip = _ip(rng, internal)
    dest_ip = _ip(rng, True)
    return {
        "external_id": f"{prefix}-{i:06d}",
        "source_engine": engine,
        "event_type": event_type,
        "severity": severity,
        "source_ip": source_ip,
        "dest_ip": dest_ip,
        "hostname": hostname,
        "raw_payload": {
            "rule": rule,
            "rule_level": level,
            "description": f"Dummy seeded event #{i} ({event_type})",
            "agent": f"wazuh-agent-{hostname}",
            "department": rng.choice(DEPTS),
            "seed_batch": prefix,
            "seq": i,
        },
    }


def post_alert(base_url: str, api_key: str, payload: dict, timeout: float = 15.0) -> tuple[bool, str]:
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/api/ingest/alerts",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-API-Key": api_key,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            if 200 <= resp.status < 300:
                return True, body
            return False, f"HTTP {resp.status}: {body}"
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        # Treat duplicate external_id as success for re-runs
        if exc.code == 409:
            return True, "duplicate"
        return False, f"HTTP {exc.code}: {body}"
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed thousands of dummy SOC alert logs")
    parser.add_argument("--count", type=int, default=3000, help="Number of alerts to create (default 3000)")
    parser.add_argument("--base-url", default="http://127.0.0.1:8080")
    parser.add_argument("--api-key", default="wazuh-suricata-agent-key-demo")
    parser.add_argument("--prefix", default="dummy", help="external_id prefix")
    parser.add_argument("--workers", type=int, default=16, help="Parallel HTTP workers")
    parser.add_argument("--seed", type=int, default=42, help="RNG seed for reproducibility")
    args = parser.parse_args()

    if args.count < 1:
        print("count must be >= 1", file=sys.stderr)
        return 2

    rng = random.Random(args.seed)
    alerts = [build_alert(i + 1, args.prefix, rng) for i in range(args.count)]

    print(f"Seeding {args.count} dummy alerts → {args.base_url} (workers={args.workers})")
    ok = 0
    fail = 0
    t0 = time.time()

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {
            pool.submit(post_alert, args.base_url, args.api_key, alert): alert["external_id"]
            for alert in alerts
        }
        done = 0
        for fut in as_completed(futures):
            done += 1
            success, detail = fut.result()
            if success:
                ok += 1
            else:
                fail += 1
                if fail <= 5:
                    print(f"  fail {futures[fut]}: {detail}", file=sys.stderr)
            if done % 250 == 0 or done == args.count:
                elapsed = time.time() - t0
                rate = done / elapsed if elapsed else 0
                print(f"  progress {done}/{args.count} ok={ok} fail={fail} ({rate:.0f}/s)")

    elapsed = time.time() - t0
    print(f"Done in {elapsed:.1f}s — created/accepted={ok}, failed={fail}")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
