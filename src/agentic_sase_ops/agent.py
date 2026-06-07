"""High-level entry point: :func:`run_agent`.

This is what the CLI, the eval harness, and the tests all call. It assembles the
default dependencies (RAG index, mock planner, approval provider, logger), runs
the workflow, and returns a single structured :class:`AgentResult`.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from pathlib import Path

from . import config
from .actions import ActionResult
from .approval import ApprovalResult, DecisionProvider, auto_approve, interactive
from .graph import langgraph_available, run_workflow
from .llm import MockPlanner, Plan, Planner
from .logging_utils import RunLogger
from .rag import RagIndex, RetrievedChunk


@dataclass
class AgentResult:
    run_id: str
    query: str
    retrieved: list[RetrievedChunk]
    plan: Plan
    approval: ApprovalResult
    action_result: ActionResult
    backend: str
    log_path: Path | None


def _default_provider() -> DecisionProvider:
    """Auto-approve when the env opts in (tests/CI), else prompt interactively."""
    return auto_approve() if config.auto_approve_from_env() else interactive()


def run_agent(
    query: str,
    *,
    provider: DecisionProvider | None = None,
    k: int = config.DEFAULT_TOP_K,
    planner: Planner | None = None,
    rag: RagIndex | None = None,
    log_dir: Path | None = None,
    echo_log: bool = False,
) -> AgentResult:
    """Run the full retrieve -> plan -> approve -> act pipeline for one query.

    ``log_dir`` defaults to ``logs/`` under the current working directory. Use
    the lower-level workflow directly in tests when you need a logger with no
    filesystem output.
    """
    planner = planner or MockPlanner()
    rag = rag or RagIndex.from_docs()
    provider = provider or _default_provider()
    log_dir = log_dir if log_dir is not None else config.default_log_dir()

    run_id = uuid.uuid4().hex[:12]
    logger = RunLogger(run_id, log_dir, echo=echo_log)
    backend = "langgraph" if langgraph_available() else "sequential"
    logger.log("run_start", query=query, k=k, backend=backend)

    state = run_workflow(
        {"query": query, "k": k},
        rag=rag,
        planner=planner,
        provider=provider,
        logger=logger,
    )

    logger.log("run_end", status=state["action_result"].status)
    return AgentResult(
        run_id=run_id,
        query=query,
        retrieved=state["retrieved"],
        plan=state["plan"],
        approval=state["approval"],
        action_result=state["action_result"],
        backend=backend,
        log_path=logger.path,
    )
