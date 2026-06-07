"""Offline eval harness.

Runs every case in the dataset through the agent (auto-approved, so the full
pipeline executes non-interactively) and scores two things per case:

* **action_ok**   — did the planner pick the expected action type?
* **citation_ok** — is the expected source doc among the plan's citations?

A case passes only when both hold. The harness is deterministic: same dataset +
mock planner => same report, every run.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .. import config
from ..agent import run_agent
from ..approval import auto_approve
from ..rag import RagIndex


@dataclass
class CaseResult:
    id: str
    query: str
    expected_action: str
    actual_action: str
    expected_doc: str
    cited_docs: list[str]
    action_ok: bool
    citation_ok: bool
    approved: bool
    status: str

    @property
    def passed(self) -> bool:
        return self.action_ok and self.citation_ok


@dataclass
class EvalReport:
    results: list[CaseResult] = field(default_factory=list)

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def passed(self) -> int:
        return sum(1 for r in self.results if r.passed)

    @property
    def pass_rate(self) -> float:
        return self.passed / self.total if self.total else 0.0

    @property
    def action_accuracy(self) -> float:
        if not self.total:
            return 0.0
        return sum(1 for r in self.results if r.action_ok) / self.total

    @property
    def citation_accuracy(self) -> float:
        if not self.total:
            return 0.0
        return sum(1 for r in self.results if r.citation_ok) / self.total

    def to_dict(self) -> dict:
        return {
            "total": self.total,
            "passed": self.passed,
            "pass_rate": round(self.pass_rate, 4),
            "action_accuracy": round(self.action_accuracy, 4),
            "citation_accuracy": round(self.citation_accuracy, 4),
            "cases": [
                {
                    "id": r.id,
                    "passed": r.passed,
                    "expected_action": r.expected_action,
                    "actual_action": r.actual_action,
                    "action_ok": r.action_ok,
                    "expected_doc": r.expected_doc,
                    "citation_ok": r.citation_ok,
                    "cited_docs": r.cited_docs,
                    "status": r.status,
                }
                for r in self.results
            ],
        }


def load_dataset(path: Path | None = None) -> list[dict]:
    path = path or config.DEFAULT_DATASET
    cases: list[dict] = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            cases.append(json.loads(line))
    return cases


def run_eval(
    dataset_path: Path | None = None,
    *,
    rag: RagIndex | None = None,
    log_dir: Path | None = None,
) -> EvalReport:
    """Execute all cases and return a scored :class:`EvalReport`."""
    cases = load_dataset(dataset_path)
    rag = rag or RagIndex.from_docs()
    log_dir = log_dir if log_dir is not None else (config.default_log_dir() / "eval")

    report = EvalReport()
    for case in cases:
        result = run_agent(
            case["query"],
            provider=auto_approve("eval-harness"),
            rag=rag,
            log_dir=log_dir,
        )
        actual_action = result.plan.action.type
        cited_docs = [c.split(" > ", 1)[0] for c in result.plan.citations]
        report.results.append(
            CaseResult(
                id=case["id"],
                query=case["query"],
                expected_action=case["expected_action"],
                actual_action=actual_action,
                expected_doc=case["expected_doc"],
                cited_docs=cited_docs,
                action_ok=actual_action == case["expected_action"],
                citation_ok=case["expected_doc"] in cited_docs,
                approved=result.approval.approved,
                status=result.action_result.status,
            )
        )
    return report
