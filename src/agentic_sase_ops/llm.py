"""The planner — the demo's "LLM" layer.

The DEFAULT planner is :class:`MockPlanner`: a deterministic, rule-based mapping
from a natural-language operations request to a structured, citation-grounded
plan. It needs no API key and gives identical output every run, which is what
makes the eval harness and tests reproducible.

The :class:`Planner` protocol means a real LLM-backed planner could be dropped in
later without touching the orchestration — but that is intentionally NOT wired
up here (see the README honesty section).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from .rag import RetrievedChunk

# Action vocabulary the assistant can propose. Each maps to a simulated handler
# in actions.py. "investigate" is the only read-only action (no approval needed).
ACTION_TYPES = (
    "grant_access",
    "revoke_access",
    "block_destination",
    "allow_destination",
    "set_qos_priority",
    "rate_limit",
    "dlp_block",
    "investigate",
)

# Risk tier per action — drives how loudly the approval gate warns the operator.
_RISK = {
    "revoke_access": "high",
    "block_destination": "high",
    "dlp_block": "high",
    "grant_access": "medium",
    "allow_destination": "medium",
    "set_qos_priority": "medium",
    "rate_limit": "medium",
    "investigate": "low",
}

_DOMAIN_RE = re.compile(r"\b([a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)+)\b")
_QUOTED_RE = re.compile(r"['\"]([^'\"]+)['\"]")


@dataclass(frozen=True)
class Action:
    type: str
    params: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.type not in ACTION_TYPES:
            raise ValueError(f"Unknown action type: {self.type!r}")


@dataclass(frozen=True)
class Plan:
    summary: str
    action: Action
    citations: list[str]
    risk: str
    requires_approval: bool
    rationale: str


@runtime_checkable
class Planner(Protocol):
    def plan(self, query: str, retrieved: list[RetrievedChunk]) -> Plan: ...


# --- keyword rules, evaluated top-to-bottom (first match wins) -------------- #
# Order matters: revoke is checked before grant, allow-list before block, etc.
_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("revoke_access", ("revoke", "offboard", "off-board", "deprovision", "remove access", "disable user")),
    ("allow_destination", ("allow-list", "allowlist", "whitelist", "unblock", "allow list")),
    ("block_destination", ("block", "deny", "phishing", "malware", "malicious", "blacklist")),
    ("dlp_block", ("dlp", "data loss", "exfiltrat", "leak", "sensitive data", "quarantine")),
    ("rate_limit", ("rate limit", "rate-limit", "throttle", "cap bandwidth", "bandwidth cap")),
    ("set_qos_priority", ("qos", "prioriti", "slow", "latency", "congest", "lagg", "lag", "bandwidth")),
    ("grant_access", ("grant", "give access", "provision", "onboard", "allow access", "enable access")),
]

_STOP_OBJ = frozenset(
    ["the", "a", "an", "to", "for", "of", "access", "user", "users", "group", "app", "application", "destination", "domain", "site", "url", "our", "their", "this", "that", "please", "can", "you"]
)


def _first_domain(text: str) -> str | None:
    for m in _DOMAIN_RE.finditer(text.lower()):
        token = m.group(1)
        if token.endswith((".com", ".net", ".org", ".io", ".co", ".dev", ".ru", ".cn", ".info", ".xyz")):
            return token
        # Generic two-label match (e.g. internal.example) still counts.
        return token
    return None


def _object_after(text: str, markers: tuple[str, ...]) -> str | None:
    """Grab the first meaningful noun following any marker word."""
    words = re.findall(r"[A-Za-z0-9.\-_]+", text)
    lower = [w.lower() for w in words]
    for i, w in enumerate(lower):
        if w in markers:
            for nxt, raw in zip(lower[i + 1 :], words[i + 1 :], strict=True):
                if nxt not in _STOP_OBJ and len(nxt) > 1:
                    return raw
    return None


def _extract_params(action_type: str, query: str) -> dict[str, str]:
    domain = _first_domain(query)
    quoted = _QUOTED_RE.search(query)
    quoted_val = quoted.group(1) if quoted else None

    if action_type in {"block_destination", "allow_destination"}:
        return {"destination": domain or quoted_val or "<destination>"}

    if action_type in {"grant_access", "revoke_access"}:
        subject = quoted_val or _object_after(query, ("user", "for", "to", "revoke", "grant"))
        application = _object_after(query, ("application", "app", "to", "for")) or "<application>"
        # Avoid using the same token for both subject and application.
        if application == subject:
            application = "<application>"
        return {"subject": subject or "<user-or-group>", "application": application}

    if action_type in {"set_qos_priority", "rate_limit"}:
        target = _object_after(query, ("for", "to", "the", "app", "application")) or "<application>"
        return {"application": target}

    if action_type == "dlp_block":
        return {"target": domain or quoted_val or "<session-or-destination>"}

    return {"note": query.strip()}


class MockPlanner:
    """Deterministic, rule-based planner (the default 'LLM')."""

    def plan(self, query: str, retrieved: list[RetrievedChunk]) -> Plan:
        q = query.lower()
        action_type = "investigate"
        for candidate, keywords in _RULES:
            if any(kw in q for kw in keywords):
                action_type = candidate
                break

        action = Action(type=action_type, params=_extract_params(action_type, query))
        citations = [r.citation for r in retrieved]
        risk = _RISK[action_type]
        requires_approval = action_type != "investigate"

        summary = _summarize(action)
        top = retrieved[0].citation if retrieved else "no matching guidance"
        rationale = (
            f"Mapped the request to '{action_type}'. Grounded primarily in {top}. "
            f"{'Requires operator approval before any change is applied.' if requires_approval else 'Read-only; no change to apply.'}"
        )
        return Plan(
            summary=summary,
            action=action,
            citations=citations,
            risk=risk,
            requires_approval=requires_approval,
            rationale=rationale,
        )


def _summarize(action: Action) -> str:
    p = action.params
    match action.type:
        case "grant_access":
            return f"Grant {p.get('subject')} access to {p.get('application')}."
        case "revoke_access":
            return f"Revoke {p.get('subject')}'s access to {p.get('application')}."
        case "block_destination":
            return f"Block destination {p.get('destination')} at the secure web gateway."
        case "allow_destination":
            return f"Allow-list destination {p.get('destination')}."
        case "set_qos_priority":
            return f"Raise QoS priority for {p.get('application')}."
        case "rate_limit":
            return f"Apply a rate-limit to {p.get('application')}."
        case "dlp_block":
            return f"Block and quarantine the DLP event involving {p.get('target')}."
        case _:
            return "Investigate (read-only): gather guidance, propose no change."
