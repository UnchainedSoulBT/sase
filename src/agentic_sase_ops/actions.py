"""Simulated SASE actions.

IMPORTANT: every action here is SIMULATED. Nothing in this module talks to a
real SASE/ZTNA platform, makes a network call, or changes any external state.
It returns a structured description of the change that *would* be made. This is
a deliberate design choice for a public demo — see the README honesty section.
"""

from __future__ import annotations

from dataclasses import dataclass

from .llm import Action

SIMULATED = "simulated"


@dataclass(frozen=True)
class ActionResult:
    status: str  # "simulated", "skipped", or "rejected"
    action_type: str
    params: dict[str, str]
    message: str


def _describe(action: Action) -> str:
    p = action.params
    match action.type:
        case "grant_access":
            return f"[SIMULATED] Would create a ZTNA policy granting {p.get('subject')} access to {p.get('application')}."
        case "revoke_access":
            return f"[SIMULATED] Would remove {p.get('subject')} from the policy for {p.get('application')}, revoking access."
        case "block_destination":
            return f"[SIMULATED] Would add a secure-web-gateway deny rule for {p.get('destination')}."
        case "allow_destination":
            return f"[SIMULATED] Would add a narrowly scoped allow rule for {p.get('destination')}."
        case "set_qos_priority":
            return f"[SIMULATED] Would place {p.get('application')} into a high-priority QoS class."
        case "rate_limit":
            return f"[SIMULATED] Would apply a bandwidth rate-limit to {p.get('application')}."
        case "dlp_block":
            return f"[SIMULATED] Would block and quarantine the DLP event involving {p.get('target')}."
        case _:
            return "[SIMULATED] Read-only investigation; no change proposed."


def execute(action: Action, *, approved: bool) -> ActionResult:
    """Return a simulated result for ``action``.

    When ``approved`` is False the action is *not* simulated as applied — it is
    recorded as ``rejected`` so the audit trail shows the gate did its job.
    """
    if not approved:
        return ActionResult(
            status="rejected",
            action_type=action.type,
            params=action.params,
            message="Action was not applied: approval was not granted.",
        )
    return ActionResult(
        status=SIMULATED,
        action_type=action.type,
        params=action.params,
        message=_describe(action),
    )
