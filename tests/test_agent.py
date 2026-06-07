"""End-to-end pipeline tests via run_agent."""

from __future__ import annotations

import json

from agentic_sase_ops.agent import run_agent
from agentic_sase_ops.approval import Decision, auto_approve, preset


def test_approved_run_simulates_action_with_citations(rag, tmp_path):
    result = run_agent(
        "Block the phishing domain evil-login.com",
        provider=auto_approve(),
        rag=rag,
        log_dir=tmp_path,
    )
    assert result.plan.action.type == "block_destination"
    assert result.plan.action.params["destination"] == "evil-login.com"
    assert result.approval.approved is True
    assert result.action_result.status == "simulated"
    assert result.plan.citations  # grounded in at least one doc
    assert result.plan.requires_approval is True


def test_rejected_run_does_not_apply(rag, tmp_path):
    result = run_agent(
        "Revoke Bob's access to the finance app",
        provider=preset(Decision.REJECT),
        rag=rag,
        log_dir=tmp_path,
    )
    assert result.plan.action.type == "revoke_access"
    assert result.approval.approved is False
    assert result.action_result.status == "rejected"


def test_read_only_request_needs_no_approval(rag, tmp_path):
    result = run_agent(
        "What is our change control process?",
        # Even a rejecting provider cannot block a read-only investigation.
        provider=preset(Decision.REJECT),
        rag=rag,
        log_dir=tmp_path,
    )
    assert result.plan.action.type == "investigate"
    assert result.plan.requires_approval is False
    assert result.approval.approved is True
    assert result.action_result.status == "simulated"


def test_jsonl_audit_log_written(rag, tmp_path):
    result = run_agent(
        "Block evil.com",
        provider=auto_approve(),
        rag=rag,
        log_dir=tmp_path,
    )
    assert result.log_path is not None
    assert result.log_path.exists()
    events = [json.loads(line) for line in result.log_path.read_text().splitlines()]
    event_types = [e["event"] for e in events]
    # Every stage of the pipeline must appear in the audit trail.
    for expected in ("run_start", "retrieve", "plan", "approval", "action", "run_end"):
        assert expected in event_types
