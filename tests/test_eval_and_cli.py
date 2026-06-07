"""Eval harness + CLI smoke tests."""

from __future__ import annotations

import json

from agentic_sase_ops.cli import main
from agentic_sase_ops.eval.harness import run_eval


def test_eval_harness_all_cases_pass(rag, tmp_path):
    report = run_eval(rag=rag, log_dir=tmp_path)
    assert report.total >= 8
    assert report.passed == report.total, report.to_dict()
    assert report.pass_rate == 1.0


def test_cli_ask_json_auto_approve(capsys, tmp_path):
    code = main(
        ["ask", "Block the phishing domain evil-login.com",
         "--auto-approve", "--json", "--log-dir", str(tmp_path)]
    )
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["plan"]["action"]["type"] == "block_destination"
    assert payload["approval"]["approved"] is True
    assert payload["action_result"]["status"] == "simulated"


def test_cli_ask_reject_returns_nonzero(capsys, tmp_path):
    code = main(
        ["ask", "Revoke Bob's access to finance", "--reject",
         "--json", "--log-dir", str(tmp_path)]
    )
    assert code == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["action_result"]["status"] == "rejected"


def test_cli_eval_json_exit_zero(capsys, tmp_path):
    code = main(["eval", "--json", "--log-dir", str(tmp_path)])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["passed"] == payload["total"]


def test_cli_docs_lists_kb(capsys):
    code = main(["docs"])
    assert code == 0
    out = capsys.readouterr().out
    assert "ztna-access-policies.md" in out
