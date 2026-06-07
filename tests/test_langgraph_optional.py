"""Optional LangGraph backend smoke test.

The default demo intentionally runs without LangGraph installed. When the
``graph`` extra is present, this test proves the real StateGraph branch returns
an equivalent completed workflow.
"""

from __future__ import annotations

import pytest

from agentic_sase_ops.approval import auto_approve
from agentic_sase_ops.graph import _run_langgraph, build_nodes
from agentic_sase_ops.llm import MockPlanner
from agentic_sase_ops.logging_utils import RunLogger
from agentic_sase_ops.rag import RagIndex

pytest.importorskip("langgraph.graph")


def test_langgraph_backend_runs_full_workflow(tmp_path):
    logger = RunLogger("test-langgraph", tmp_path)
    nodes = build_nodes(
        rag=RagIndex.from_docs(),
        planner=MockPlanner(),
        provider=auto_approve("test"),
        logger=logger,
    )

    state = _run_langgraph(
        {"query": "Block the phishing domain evil-login.com at the gateway", "k": 3},
        nodes,
    )

    assert state["plan"].action.type == "block_destination"
    assert state["approval"].approved is True
    assert state["action_result"].status == "simulated"
