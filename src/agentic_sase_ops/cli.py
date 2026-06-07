"""Command-line interface: ``sase-ops``.

Subcommands:

* ``ask "<request>"`` — run the agent on one operations request. Approval is
  interactive by default; ``--approve`` / ``--reject`` give a non-interactive
  decision and ``--auto-approve`` (or ``SASE_OPS_AUTO_APPROVE=1``) approves
  without prompting (used by tests/CI).
* ``eval``            — run the offline eval harness and print a scorecard.
* ``docs``            — list the bundled knowledge-base docs and their sections.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import config
from .agent import AgentResult, run_agent
from .approval import Decision, auto_approve, preset
from .eval.harness import run_eval
from .rag import RagIndex


def _build_provider(args: argparse.Namespace):
    if getattr(args, "approve", False):
        return preset(Decision.APPROVE)
    if getattr(args, "reject", False):
        return preset(Decision.REJECT)
    if getattr(args, "auto_approve", False):
        return auto_approve("cli-auto")
    return None  # run_agent falls back to env-aware interactive default


def _result_to_dict(r: AgentResult) -> dict:
    return {
        "run_id": r.run_id,
        "query": r.query,
        "backend": r.backend,
        "retrieved": [{"citation": c.citation, "score": round(c.score, 4)} for c in r.retrieved],
        "plan": {
            "summary": r.plan.summary,
            "action": {"type": r.plan.action.type, "params": r.plan.action.params},
            "risk": r.plan.risk,
            "requires_approval": r.plan.requires_approval,
            "citations": r.plan.citations,
            "rationale": r.plan.rationale,
        },
        "approval": {
            "approved": r.approval.approved,
            "approver": r.approval.approver,
            "reason": r.approval.reason,
        },
        "action_result": {
            "status": r.action_result.status,
            "type": r.action_result.action_type,
            "params": r.action_result.params,
            "message": r.action_result.message,
        },
        "log_path": str(r.log_path) if r.log_path else None,
    }


def _print_human(r: AgentResult) -> None:
    print(f"\n  Request : {r.query}")
    print(f"  Run id  : {r.run_id}   (workflow backend: {r.backend})")
    print("\n  Retrieved context (citations):")
    for c in r.retrieved:
        print(f"    - {c.citation}   [score {c.score:.3f}]")
    print("\n  Proposed plan:")
    print(f"    Summary : {r.plan.summary}")
    print(f"    Action  : {r.plan.action.type}  params={r.plan.action.params}")
    print(f"    Risk    : {r.plan.risk}")
    print(f"    Why     : {r.plan.rationale}")
    print("\n  Approval:")
    print(f"    {'APPROVED' if r.approval.approved else 'NOT APPROVED'} "
          f"by {r.approval.approver} — {r.approval.reason}")
    print("\n  Result:")
    print(f"    [{r.action_result.status}] {r.action_result.message}")
    if r.log_path:
        print(f"\n  Audit log: {r.log_path}")
    print()


def _cmd_ask(args: argparse.Namespace) -> int:
    query = " ".join(args.request).strip()
    if not query:
        print("error: empty request", file=sys.stderr)
        return 2
    log_dir = Path(args.log_dir) if args.log_dir else None
    result = run_agent(
        query,
        provider=_build_provider(args),
        k=args.k,
        log_dir=log_dir,
    )
    if args.json:
        print(json.dumps(_result_to_dict(result), indent=2, ensure_ascii=False))
    else:
        _print_human(result)
    # Exit non-zero if a state-changing action was rejected, so scripts notice.
    return 0 if result.action_result.status != "rejected" else 1


def _cmd_eval(args: argparse.Namespace) -> int:
    dataset = Path(args.dataset) if args.dataset else None
    log_dir = Path(args.log_dir) if args.log_dir else None
    report = run_eval(dataset, log_dir=log_dir)
    if args.json:
        print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    else:
        print("\n  Eval scorecard")
        print("  " + "-" * 64)
        for r in report.results:
            mark = "PASS" if r.passed else "FAIL"
            print(f"  [{mark}] {r.id:24s} action={r.actual_action:17s} "
                  f"{'act✓' if r.action_ok else 'act✗'} {'cite✓' if r.citation_ok else 'cite✗'}")
        print("  " + "-" * 64)
        print(f"  Passed {report.passed}/{report.total}  "
              f"(pass_rate={report.pass_rate:.0%}, "
              f"action_acc={report.action_accuracy:.0%}, "
              f"citation_acc={report.citation_accuracy:.0%})\n")
    return 0 if report.passed == report.total else 1


def _cmd_docs(args: argparse.Namespace) -> int:
    index = RagIndex.from_docs()
    print("\n  Bundled knowledge base (generic, public SASE/ZTNA guidance):\n")
    current = None
    for chunk in index.chunks:
        if chunk.doc_id != current:
            current = chunk.doc_id
            print(f"  {chunk.doc_id}")
        print(f"      - {chunk.heading}")
    print()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sase-ops",
        description="Demo agentic operations assistant for SASE/ZTNA "
        "(RAG + plan + human approval + SIMULATED actions). Offline, no API key.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    ask = sub.add_parser("ask", help="run the agent on one operations request")
    ask.add_argument("request", nargs="+", help="the natural-language request")
    ask.add_argument("-k", type=int, default=config.DEFAULT_TOP_K, help="top-k retrieved chunks")
    ask.add_argument("--log-dir", default=None, help="directory for the JSONL audit log")
    ask.add_argument("--json", action="store_true", help="emit JSON instead of human text")
    group = ask.add_mutually_exclusive_group()
    group.add_argument("--approve", action="store_true", help="approve the action (non-interactive)")
    group.add_argument("--reject", action="store_true", help="reject the action (non-interactive)")
    group.add_argument("--auto-approve", action="store_true", help="approve without prompting")
    ask.set_defaults(func=_cmd_ask)

    ev = sub.add_parser("eval", help="run the offline eval harness")
    ev.add_argument("--dataset", default=None, help="path to a JSONL dataset")
    ev.add_argument("--log-dir", default=None, help="directory for per-case audit logs")
    ev.add_argument("--json", action="store_true", help="emit JSON instead of a table")
    ev.set_defaults(func=_cmd_eval)

    docs = sub.add_parser("docs", help="list the bundled knowledge-base docs")
    docs.set_defaults(func=_cmd_docs)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
