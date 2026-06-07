"""Shared fixtures. A single RagIndex is reused across tests for speed."""

from __future__ import annotations

import pytest

from agentic_sase_ops.llm import Action, Plan
from agentic_sase_ops.rag import RagIndex


@pytest.fixture(scope="session")
def rag() -> RagIndex:
    return RagIndex.from_docs()


@pytest.fixture
def change_plan() -> Plan:
    """A representative state-changing plan that requires approval."""
    return Plan(
        summary="Block destination evil.com",
        action=Action(type="block_destination", params={"destination": "evil.com"}),
        citations=["firewall-and-blocking.md > Blocking a domain or URL category"],
        risk="high",
        requires_approval=True,
        rationale="test plan",
    )
