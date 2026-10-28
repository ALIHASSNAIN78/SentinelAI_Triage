"""Heuristic AI triage scoring used by the async worker and sync fallback."""

from __future__ import annotations

from typing import Any


HIGH_SIGNAL_KEYWORDS = {
    "ransomware",
    "exfiltration",
    "lateral",
    "privilege",
    "mimikatz",
    "c2",
    "beacon",
    "rootkit",
    "exploit",
    "shellcode",
}

NOISE_KEYWORDS = {
    "heartbeat",
    "policy",
    "informational",
    "scan completed",
    "successful login",
}

SEVERITY_BASE = {
    "low": 25,
    "medium": 50,
    "high": 75,
    "critical": 90,
}


def score_alert(
    *,
    event_type: str,
    severity: str,
    source_ip: str | None,
    raw_payload: dict[str, Any],
) -> tuple[float, str, str]:
    text_blob = " ".join(
        [
            event_type.lower(),
            str(raw_payload.get("rule", "")).lower(),
            str(raw_payload.get("description", "")).lower(),
            str(raw_payload.get("signature", "")).lower(),
        ]
    )

    score = float(SEVERITY_BASE.get(severity.lower(), 40))
    reasons: list[str] = [f"Base severity weight for {severity}"]

    hits = [k for k in HIGH_SIGNAL_KEYWORDS if k in text_blob]
    if hits:
        score += min(20, 8 * len(hits))
        reasons.append(f"High-signal indicators: {', '.join(hits)}")

    noise = [k for k in NOISE_KEYWORDS if k in text_blob]
    if noise:
        score -= min(25, 10 * len(noise))
        reasons.append(f"Noise patterns: {', '.join(noise)}")

    if source_ip and source_ip.startswith(("10.", "192.168.", "172.")):
        score -= 5
        reasons.append("Internal RFC1918 source IP (slightly lower priority)")
    elif source_ip:
        score += 8
        reasons.append("External source IP increases priority")

    rule_level = raw_payload.get("rule_level") or raw_payload.get("level")
    if isinstance(rule_level, (int, float)):
        if rule_level >= 12:
            score += 10
            reasons.append(f"SIEM rule level {rule_level} is critical")
        elif rule_level <= 3:
            score -= 10
            reasons.append(f"SIEM rule level {rule_level} is informational")

    score = max(0.0, min(100.0, round(score, 1)))

    if score >= 80:
        recommendation = "escalate"
    elif score >= 55:
        recommendation = "investigate"
    elif score >= 35:
        recommendation = "review"
    else:
        recommendation = "likely_fp"

    reasoning = "; ".join(reasons) + f". Confidence score: {score}%."
    return score, reasoning, recommendation
