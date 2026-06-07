"""Approval gate tests: approve, reject, interactive, and read-only bypass."""

from __future__ import annotations

from dataclasses import replace

from agentic_sase_ops.approval import (
    Decision,
    auto_approve,
    interactive,
    preset,
    request_approval,
)


def test_auto_approve_grants(change_plan):
    result = request_approval(change_plan, auto_approve())
    assert result.approved is True
    assert "auto" in result.reason.lower()


def test_preset_reject_blocks(change_plan):
    result = request_approval(change_plan, preset(Decision.REJECT))
    assert result.approved is False
    assert "reject" in result.reason.lower()


def test_preset_approve_grants(change_plan):
    result = request_approval(change_plan, preset(Decision.APPROVE))
    assert result.approved is True


def test_interactive_yes_and_no(change_plan):
    prompts: list[str] = []

    def yes_input(prompt: str) -> str:
        prompts.append(prompt)
        return "y"

    yes = request_approval(change_plan, interactive(input_fn=yes_input))
    no = request_approval(change_plan, interactive(input_fn=lambda _p: "n"))
    assert yes.approved is True
    assert no.approved is False
    prompt = prompts[0]
    assert change_plan.summary in prompt
    assert change_plan.action.type in prompt
    assert str(change_plan.action.params) in prompt
    assert change_plan.rationale in prompt
    for citation in change_plan.citations:
        assert citation in prompt


def test_read_only_plan_bypasses_gate(change_plan):
    # A plan that requires no approval is auto-cleared even with a rejecting
    # provider — there is nothing to change, so nothing to gate.
    read_only = replace(change_plan, requires_approval=False)
    result = request_approval(read_only, preset(Decision.REJECT))
    assert result.approved is True
    assert result.approver == "n/a"
