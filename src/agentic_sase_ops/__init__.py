"""agentic_sase_ops — a demo agentic operations assistant for SASE/ZTNA.

The package wires together four small, inspectable pieces:

* ``rag``      — retrieval over bundled, generic SASE/ZTNA docs with citations
* ``llm``      — a deterministic mock planner (the default "LLM")
* ``approval`` — a human-in-the-loop approval gate
* ``actions``  — simulated SASE actions (never a real integration)

``graph`` orchestrates them (via LangGraph when installed, else a pure-Python
fallback) and ``agent.run_agent`` is the high-level entry point used by the CLI,
the eval harness, and the tests.
"""

from .agent import AgentResult, run_agent

__all__ = ["AgentResult", "run_agent", "__version__"]
__version__ = "0.1.0"
