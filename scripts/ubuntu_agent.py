#!/usr/bin/env python3
"""
SentinelAI Triage - Live Ubuntu Server Agent (stdlib only, zero pip dependencies).

Features:
  1. Auto-discovers the live SentinelAI server (pfSense/vmnet8, vmnet1, AHB.local, LAN).
  2. Immediately registers this Ubuntu Server in Machine Inventory (/gm/feeds).
  3. Sends a heartbeat every 1s with auto-failover after 3 failed heartbeats.
  4. Streams live auth/security logs from /var/log/auth.log or journalctl every 5s.

Usage:
  python3 ubuntu_agent.py --send-test-alert
  python3 ubuntu_agent.py --server-url http://172.16.0.1:8080 --dept Servers
"""

import argparse
import json
import os
import re
import socket
import subprocess
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

DEFAULT_CANDIDATES = [
    "http://172.16.0.1:8080",
    "http://172.16.1.1:8080",
    "http://AHB.local:8080",
    "http://192.168.10.22:8080",
    "http://192.168.100.173:8080",
]

IPV4_RE = re.compile(r"^(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}(?:25[0-5]|2[0-4]\d|[01]?\d\d?)$")
SRC_IP_RE = re.compile(r"(?:from|rhost=|SRC=)\s*(\d{1,3}(?:\.\d{1,3}){3})")


def get_os_version() -> str:
    try:
        with open("/etc/os-release", "r", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("PRETTY_NAME="):
                    return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return "Ubuntu Linux"


def get_local_ip() -> str:
    for probe in ("172.16.0.1", "8.8.8.8"):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.settimeout(0.5)
            s.connect((probe, 80))
            ip = s.getsockname()[0]
            s.close()
            if IPV4_RE.match(ip) and not ip.startswith("127."):
                return ip
        except OSError:
            pass
    try:
        out = subprocess.check_output(["hostname", "-I"], text=True, timeout=2).strip()
        for tok in out.split():
            if IPV4_RE.match(tok) and not tok.startswith("127."):
                return tok
    except Exception:
        pass
    return "127.0.0.1"


def http_json(url: str, method: str = "GET", data: dict | None = None, api_key: str = "", timeout: float = 2.0):
    headers = {}
    body = None
    if api_key:
        headers["X-API-Key"] = api_key
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def find_server(preferred: str, candidates: list[str]) -> str | None:
    urls: list[str] = []
    if preferred:
        urls.append(preferred.rstrip("/"))
    for u in candidates:
        clean = u.rstrip("/")
        if clean not in urls:
            urls.append(clean)
    for url in urls:
        try:
            health = http_json(f"{url}/health", timeout=2.0)
            if health.get("service") == "sentinelai-triage":
                return url
        except Exception:
            pass
    return None


def classify_line(line: str) -> tuple[str, str] | None:
    low = line.lower()
    if "new user:" in low or "useradd[" in low:
        return "critical", "Linux User Account Created"
    if ("usermod[" in low or "gpasswd[" in low) and any(g in low for g in ("sudo", "root", "wheel", "admin")):
        return "critical", "User Added to Privileged Group"
    if "failed password" in low:
        return "high", "SSH Failed Password"
    if "invalid user" in low:
        return "high", "SSH Invalid User Attempt"
    if "authentication failure" in low:
        return "high", "Linux Authentication Failure"
    if "sudo:" in low and "incorrect password" in low:
        return "high", "Sudo Authentication Failed"
    if "[ufw block]" in low:
        return "high", "UFW Firewall Block"
    if "accepted password" in low or "accepted publickey" in low:
        return "medium", "SSH Successful Login"
    if "sudo:" in low and "command=" in low:
        return "medium", "Sudo Command Executed"
    return None


def read_new_auth_lines(state: dict) -> list[str]:
    lines: list[str] = []
    auth_log = "/var/log/auth.log"
    if os.path.isfile(auth_log) and os.access(auth_log, os.R_OK):
        try:
            size = os.path.getsize(auth_log)
            pos = state.get("pos", size)
            if size < pos:
                pos = 0  # log rotated
            with open(auth_log, "r", encoding="utf-8", errors="replace") as fh:
                fh.seek(pos)
                chunk = fh.read()
                state["pos"] = fh.tell()
            if chunk:
                lines.extend(l.strip() for l in chunk.splitlines() if l.strip())
            return lines[-25:]
        except OSError:
            pass

    # Fallback: journalctl (last poll window)
    since = state.get("journal_since")
    cmd = ["journalctl", "-q", "--no-pager", "-n", "25", "-t", "sshd", "-t", "sudo", "-t", "useradd", "-t", "usermod"]
    if since:
        cmd.extend(["--since", since])
    try:
        out = subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL, timeout=3)
        state["journal_since"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        lines.extend(l.strip() for l in out.splitlines() if l.strip())
    except Exception:
        pass
    return lines[-25:]


def ts() -> str:
    return datetime.now().strftime("%H:%M:%S")


def main() -> None:
    parser = argparse.ArgumentParser(description="SentinelAI Ubuntu Server Live Agent")
    parser.add_argument("--server-url", default="", help="Preferred SentinelAI server URL")
    parser.add_argument("--api-key", default="wazuh-suricata-agent-key-demo", help="Ingest X-API-Key")
    parser.add_argument("--display-name", default="", help="Display name for Machine Inventory")
    parser.add_argument("--dept", default="Servers", help="Department label")
    parser.add_argument("--heartbeat-seconds", type=int, default=1)
    parser.add_argument("--poll-seconds", type=int, default=5)
    parser.add_argument("--send-test-alert", action="store_true")
    args = parser.parse_args()

    hostname = socket.gethostname()
    display_name = args.display_name or f"Ubuntu Server ({hostname})"
    os_version = get_os_version()
    local_ip = get_local_ip()
    agent_id = f"sentinel-ubuntu-{hostname.lower()}"
    safe_hostname = re.sub(r"[^A-Za-z0-9._-]", "-", hostname)[:250]

    active_url = find_server(args.server_url, DEFAULT_CANDIDATES)
    if not active_url:
        active_url = (args.server_url or DEFAULT_CANDIDATES[0]).rstrip("/")
        print(f"[!] Auto-discovery could not reach any server yet; starting with {active_url}")

    print("=" * 53)
    print("  SentinelAI Triage - Ubuntu Server Live Agent")
    print("=" * 53)
    print(f"  Server       : {active_url} (auto-discovery ON)")
    print(f"  Hostname     : {safe_hostname}")
    print(f"  Display Name : {display_name}")
    print(f"  OS           : linux")
    print(f"  Version      : {os_version}")
    print(f"  IP           : {local_ip}")
    print(f"  Agent        : {agent_id}")
    print(f"  Dept         : {args.dept}")
    print("=" * 53)

    fail_count = 0

    def send_heartbeat(show_details: bool = False) -> None:
        nonlocal active_url, fail_count, local_ip
        local_ip = get_local_ip()
        payload = {
            "hostname": safe_hostname,
            "display_name": display_name,
            "os_type": "linux",
            "os_version": os_version,
            "ip_address": local_ip,
            "agent_id": agent_id,
            "department": args.dept,
        }
        try:
            resp = http_json(f"{active_url}/api/ingest/heartbeat", "POST", payload, args.api_key, timeout=2.0)
            fail_count = 0
            print(f"[{ts()}] Heartbeat OK ({active_url}) -> {resp['hostname']} [{resp['status'].upper()}]", flush=True)
            if show_details:
                print(
                    f"    Hostname={resp['hostname']} | Display Name={resp['display_name']} | "
                    f"OS={resp['os_type']} | Version={resp['os_version']} | IP={resp['ip_address']} | "
                    f"Agent={resp['agent_id']} | Dept={resp['department']} | Status={resp['status']} | "
                    f"Last Seen={resp['last_seen']}",
                    flush=True,
                )
        except Exception as exc:
            fail_count += 1
            print(f"[{ts()}] Heartbeat FAILED ({fail_count}): {exc}", flush=True)
            if fail_count >= 3:
                print(f"[{ts()}] Re-discovering SentinelAI server...", flush=True)
                found = find_server(args.server_url, DEFAULT_CANDIDATES)
                if found:
                    active_url = found
                    fail_count = 0
                    print(f"[{ts()}] Switched to {active_url}", flush=True)

    def send_alert(external_id: str, event_type: str, severity: str, source_ip: str, raw_payload: dict) -> None:
        safe_ext = re.sub(r"[^A-Za-z0-9._:-]", "-", external_id)[:120]
        payload = {
            "external_id": safe_ext,
            "source_engine": "wazuh",
            "event_type": event_type[:120],
            "severity": severity,
            "hostname": safe_hostname,
            "raw_payload": raw_payload,
        }
        if IPV4_RE.match(source_ip):
            payload["source_ip"] = source_ip
        elif IPV4_RE.match(local_ip):
            payload["source_ip"] = local_ip
        try:
            resp = http_json(f"{active_url}/api/ingest/alerts", "POST", payload, args.api_key, timeout=5.0)
            print(f"[{ts()}] Alert #{resp['id']} [{severity}] {event_type}", flush=True)
        except Exception as exc:
            print(f"[{ts()}] Alert FAILED ({event_type}): {exc}", flush=True)

    send_heartbeat(show_details=True)

    if args.send_test_alert:
        send_alert(
            external_id=f"ubuntu-{safe_hostname}-connect-{int(time.time())}",
            event_type="Ubuntu Server Agent Connected",
            severity="low",
            source_ip=local_ip,
            raw_payload={
                "agent_id": agent_id,
                "os_version": os_version,
                "description": f"Live connectivity test from Ubuntu server {safe_hostname}",
            },
        )

    log_state: dict = {"journal_since": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    if os.path.isfile("/var/log/auth.log"):
        try:
            log_state["pos"] = os.path.getsize("/var/log/auth.log")
        except OSError:
            pass

    last_hb = time.monotonic()
    last_poll = time.monotonic()
    print(f"[*] Heartbeat every {args.heartbeat_seconds}s | Auth logs every {args.poll_seconds}s (Ctrl+C to stop)", flush=True)

    try:
        while True:
            time.sleep(1)
            now = time.monotonic()
            if now - last_hb >= args.heartbeat_seconds:
                send_heartbeat()
                last_hb = now

            if now - last_poll < args.poll_seconds:
                continue
            last_poll = now

            for line in read_new_auth_lines(log_state):
                classified = classify_line(line)
                if not classified:
                    continue
                sev, label = classified
                m = SRC_IP_RE.search(line)
                src_ip = m.group(1) if m else local_ip
                ext_id = f"ubuntu-{safe_hostname}-{int(time.time() * 1000)}-{abs(hash(line)) % 100000}"
                send_alert(
                    external_id=ext_id,
                    event_type=label,
                    severity=sev,
                    source_ip=src_ip,
                    raw_payload={
                        "source": "auth.log",
                        "time_utc": datetime.now(timezone.utc).isoformat(),
                        "description": line[:500],
                    },
                )
    except KeyboardInterrupt:
        print("\n[*] Agent stopped.")


if __name__ == "__main__":
    main()
