# Agentic SASE Ops Assistant (demo)

A small, honest, **runnable-offline** demo of an agentic operations assistant for
**SASE / ZTNA** workflows. You ask it for an operations change in plain English;
it retrieves relevant guidance from a bundled knowledge base (with citations),
proposes a structured plan, **pauses for human approval**, and then performs a
**simulated** action — writing a full JSONL audit trail along the way.

It needs **no API key** and makes **no network calls**. The default "LLM" is a
deterministic rule-based planner, which is what makes the behavior reproducible
and the eval harness meaningful.

```
request ──▶ retrieve (RAG + citations) ──▶ plan ──▶ APPROVAL GATE ──▶ act (simulated) ──▶ audit log
```

---

## Honesty section (please read)

This is a **portfolio demo**, engineered to be inspectable and correct — not a
product. Specifically:

- **It is NOT a Cato integration** (or an integration with any other named SASE
  vendor). The knowledge base is generic, public, vendor-neutral SASE/ZTNA
  guidance written for this repo.
- **All actions are SIMULATED.** Nothing here connects to a real SASE/ZTNA
  platform, changes any policy, or makes a network call. `actions.py` returns a
  structured *description* of the change that would be made, prefixed
  `[SIMULATED]`.
- **The default "LLM" is a deterministic mock planner** — a transparent
  keyword-and-rules mapping in `llm.py`, not a hosted model. There is a `Planner`
  protocol so a real model could be substituted, but that is intentionally not
  wired up.
- **Retrieval is lexical (TF-IDF), not embedding-based.** For a small curated
  corpus this is deterministic and dependency-free; it is genuinely
  retrieval-augmented, just not vector-based.
- **The human approval gate is real and is the point.** No state-changing action
  is ever produced as "applied" without an explicit approval decision.

What it *does* demonstrate honestly: agent workflow structure, RAG with real
citations, a human-in-the-loop control, structured/auditable logging, an eval
harness with metrics, and a clean test/lint/build setup.

---

## Quick start

```bash
make install        # create .venv and install the package (editable) + dev tools
make demo           # run one sample request end-to-end (auto-approved)
make eval           # run the offline eval harness
make check          # lint + tests + eval (the CI gate)
```

Or manually:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e '.[dev]'
sase-ops ask "Block the phishing domain evil-login.com at the gateway" --auto-approve
sase-ops eval
```

## CLI

```bash
# Interactive approval (prompts y/N before any change):
sase-ops ask "Revoke Alice's access to the CRM application"

# Non-interactive decisions:
sase-ops ask "Block evil-login.com" --approve        # approve up front
sase-ops ask "Block evil-login.com" --reject         # reject up front
sase-ops ask "Block evil-login.com" --auto-approve   # for scripts/CI

# Machine-readable output and a custom audit-log location:
sase-ops ask "Prioritize Zoom traffic" --json --log-dir ./logs

sase-ops eval            # scorecard table (exit 0 only if every case passes)
sase-ops eval --json     # metrics as JSON
sase-ops docs            # list the bundled knowledge base
```

A read-only request (e.g. *"What is our change-control process?"*) maps to the
`investigate` action and needs no approval — there is nothing to change.

## How it works

| Module | Responsibility |
| --- | --- |
| `rag.py` | Loads the bundled docs, splits them at `##` headings, and retrieves the top-k chunks by TF-IDF cosine similarity. Each chunk carries a citation `doc.md > Heading`. |
| `llm.py` | The default **deterministic planner**. Maps a request to one of eight action types, extracts parameters, and attaches citations + a risk tier. |
| `approval.py` | The **human approval gate**. Decision providers: interactive prompt, `--approve`/`--reject` preset, and auto-approve. Read-only plans bypass the gate. |
| `actions.py` | **Simulated** SASE actions. Returns `[SIMULATED] …`; rejected plans are recorded as `rejected`, never applied. |
| `graph.py` | Orchestrates `retrieve → plan → approve → act`. Uses **LangGraph** if installed (the `[graph]` extra), otherwise an equivalent pure-Python runner. |
| `logging_utils.py` | Append-only **JSONL audit log**, one event per pipeline step. |
| `eval/` | A labeled dataset + harness scoring **action accuracy** and **citation accuracy**. |

### Optional: the real LangGraph backend

```bash
pip install -e '.[dev,graph]'
```

When LangGraph is importable the workflow runs as a real `StateGraph`; otherwise
the identical node functions run sequentially. `sase-ops ask` prints which
backend was used (`langgraph` or `sequential`). Behavior and tests are the same
either way.

## Audit log

Every run appends a JSONL file under `./logs` (or `--log-dir`):

```jsonl
{"ts": "...", "run_id": "ab12cd34ef56", "event": "run_start", "query": "...", "backend": "sequential"}
{"ts": "...", "run_id": "ab12cd34ef56", "event": "retrieve", "hits": [{"citation": "firewall-and-blocking.md > Blocking a domain or URL category", "score": 0.41}]}
{"ts": "...", "run_id": "ab12cd34ef56", "event": "plan", "action": {"type": "block_destination", "params": {"destination": "evil-login.com"}}, "risk": "high"}
{"ts": "...", "run_id": "ab12cd34ef56", "event": "approval", "approved": true, "approver": "cli-auto"}
{"ts": "...", "run_id": "ab12cd34ef56", "event": "action", "status": "simulated", "message": "[SIMULATED] Would add a secure-web-gateway deny rule for evil-login.com."}
```

## Development

```bash
make lint     # ruff check
make fmt      # ruff format + autofix
make test     # pytest
make clean    # remove venv, caches, logs
```

## License

MIT — see [LICENSE](LICENSE).
