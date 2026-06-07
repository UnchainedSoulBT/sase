"""Workflow orchestration: retrieve -> plan -> approve -> act.

If LangGraph is installed (``pip install 'agentic-sase-ops[graph]'``) the steps
run as a real ``StateGraph``. Otherwise an equivalent pure-Python sequential
runner is used. The node functions are identical in both cases, so behavior —
and the tests — do not depend on which backend is active.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from .actions import execute
from .approval import DecisionProvider, request_approval
from .llm import Planner
from .logging_utils import RunLogger
from .rag import RagIndex

# State is a plain dict so it works unchanged across LangGraph and the fallback.
State = dict[str, Any]


def build_nodes(
    *,
    rag: RagIndex,
    planner: Planner,
    provider: DecisionProvider,
    logger: RunLogger,
) -> dict[str, Callable[[State], State]]:
    """Build the four node functions as closures over their dependencies."""

    def retrieve(state: State) -> State:
        k = state.get("k", 3)
        retrieved = rag.retrieve(state["query"], k=k)
        logger.log(
            "retrieve",
            query=state["query"],
            k=k,
            hits=[{"citation": r.citation, "score": round(r.score, 4)} for r in retrieved],
        )
        return {**state, "retrieved": retrieved}

    def plan(state: State) -> State:
        result = planner.plan(state["query"], state["retrieved"])
        logger.log(
            "plan",
            summary=result.summary,
            action=result.action,
            risk=result.risk,
            requires_approval=result.requires_approval,
            citations=result.citations,
            rationale=result.rationale,
        )
        return {**state, "plan": result}

    def approve(state: State) -> State:
        result = request_approval(state["plan"], provider)
        logger.log(
            "approval",
            approved=result.approved,
            approver=result.approver,
            reason=result.reason,
        )
        return {**state, "approval": result}

    def act(state: State) -> State:
        result = execute(state["plan"].action, approved=state["approval"].approved)
        logger.log(
            "action",
            status=result.status,
            action_type=result.action_type,
            params=result.params,
            message=result.message,
        )
        return {**state, "action_result": result}

    return {"retrieve": retrieve, "plan": plan, "approve": approve, "act": act}


def langgraph_available() -> bool:
    try:
        import langgraph.graph  # noqa: F401
    except Exception:
        return False
    return True


def run_workflow(
    initial: State,
    *,
    rag: RagIndex,
    planner: Planner,
    provider: DecisionProvider,
    logger: RunLogger,
) -> State:
    """Execute the full workflow, preferring LangGraph when present."""
    nodes = build_nodes(rag=rag, planner=planner, provider=provider, logger=logger)

    if langgraph_available():
        return _run_langgraph(initial, nodes)
    return _run_sequential(initial, nodes)


def _run_sequential(initial: State, nodes: dict[str, Callable[[State], State]]) -> State:
    state = dict(initial)
    for name in ("retrieve", "plan", "approve", "act"):
        state.update(nodes[name](state))
    return state


def _run_langgraph(initial: State, nodes: dict[str, Callable[[State], State]]) -> State:
    from langgraph.graph import END, START, StateGraph

    builder = StateGraph(dict)
    for name, fn in nodes.items():
        builder.add_node(name, fn)
    builder.add_edge(START, "retrieve")
    builder.add_edge("retrieve", "plan")
    builder.add_edge("plan", "approve")
    builder.add_edge("approve", "act")
    builder.add_edge("act", END)
    graph = builder.compile()
    return graph.invoke(initial)
