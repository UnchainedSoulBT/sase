"""Simulated-action tests: approval drives whether a change is 'applied'."""

from __future__ import annotations

from agentic_sase_ops.actions import SIMULATED, execute
from agentic_sase_ops.llm import Action


def test_approved_action_is_simulated_not_real():
    action = Action(type="block_destination", params={"destination": "evil.com"})
    result = execute(action, approved=True)
    assert result.status == SIMULATED
    assert "SIMULATED" in result.message
    assert result.params["destination"] == "evil.com"


def test_unapproved_action_is_rejected_and_not_applied():
    action = Action(type="revoke_access", params={"subject": "alice", "application": "crm"})
    result = execute(action, approved=False)
    assert result.status == "rejected"
    assert "not applied" in result.message.lower()


def test_unknown_action_type_rejected_at_construction():
    import pytest

    with pytest.raises(ValueError):
        Action(type="launch_missiles")
