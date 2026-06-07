"""Human-in-the-loop approval gate.

No state-changing action runs until an authorized operator approves the plan.
The gate supports several decision sources so the same code path serves an
interactive CLI, a non-interactive ``--approve``/``--reject`` flag, and the test
suite's auto-approval — without any branch ever bypassing the gate itself.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

from .llm import Plan


class Decision(StrEnum):
    APPROVE = "approve"
    REJECT = "reject"


@dataclass(frozen=True)
class ApprovalResult:
    approved: bool
    approver: str
    reason: str


# A decision provider takes the plan and returns (Decision, approver, reason).
DecisionProvider = Callable[[Plan], tuple[Decision, str, str]]


def auto_approve(approver: str = "auto-approve") -> DecisionProvider:
    """Approve unconditionally — used by tests and the eval harness."""
    return lambda _plan: (Decision.APPROVE, approver, "auto-approved (non-interactive)")


def preset(decision: Decision, approver: str = "cli-flag") -> DecisionProvider:
    """A fixed decision supplied up front (e.g. the CLI ``--approve`` flag)."""
    reason = "approved via flag" if decision is Decision.APPROVE else "rejected via flag"
    return lambda _plan: (decision, approver, reason)


def _approval_prompt(plan: Plan) -> str:
    """Render the exact change and evidence before asking for approval."""
    citations = "\n".join(f"  - {citation}" for citation in plan.citations) or "  - no citations"
    return (
        "\nProposed change requiring approval\n"
        "----------------------------------\n"
        f"Summary : {plan.summary}\n"
        f"Action  : {plan.action.type}\n"
        f"Params  : {plan.action.params}\n"
        f"Risk    : {plan.risk.upper()}\n"
        f"Why     : {plan.rationale}\n"
        "Citations:\n"
        f"{citations}\n\n"
        f"Approve this {plan.risk.upper()}-risk action? [y/N]: "
    )


def interactive(approver: str = "operator", input_fn: Callable[[str], str] = input) -> DecisionProvider:
    """Prompt a human with the plan details. ``input_fn`` is injectable for testing."""

    def _provider(plan: Plan) -> tuple[Decision, str, str]:
        answer = input_fn(_approval_prompt(plan)).strip().lower()
        if answer in {"y", "yes"}:
            return Decision.APPROVE, approver, "approved interactively"
        return Decision.REJECT, approver, "rejected interactively"

    return _provider


def request_approval(plan: Plan, provider: DecisionProvider) -> ApprovalResult:
    """Resolve a plan to an :class:`ApprovalResult`.

    Read-only plans (``requires_approval == False``) are auto-cleared — there is
    nothing to change, so there is nothing to gate.
    """
    if not plan.requires_approval:
        return ApprovalResult(approved=True, approver="n/a", reason="read-only; no approval required")
    decision, approver, reason = provider(plan)
    return ApprovalResult(approved=decision is Decision.APPROVE, approver=approver, reason=reason)
