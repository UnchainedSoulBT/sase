"""Structured JSONL run logging.

Each agent run gets a ``run_id`` and writes one JSON object per line describing
every step (retrieval, plan, approval, action, result). JSONL is append-only and
trivially greppable — ideal for an audit trail that another tool can replay.
"""

from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _coerce(value: Any) -> Any:
    """Make arbitrary payloads JSON-serializable (dataclasses, Paths, sets)."""
    if is_dataclass(value) and not isinstance(value, type):
        return _coerce(asdict(value))
    if isinstance(value, dict):
        return {k: _coerce(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_coerce(v) for v in value]
    if isinstance(value, Path):
        return str(value)
    return value


class RunLogger:
    """Append structured events for a single run to a JSONL file.

    Pass ``log_dir=None`` to disable file writes (handy in unit tests); events
    are still buffered in ``self.events`` so callers can assert on them.
    """

    def __init__(self, run_id: str, log_dir: Path | None, *, echo: bool = False):
        self.run_id = run_id
        self.echo = echo
        self.events: list[dict[str, Any]] = []
        self.path: Path | None = None
        if log_dir is not None:
            log_dir.mkdir(parents=True, exist_ok=True)
            self.path = log_dir / f"run-{run_id}.jsonl"

    def log(self, event: str, **fields: Any) -> dict[str, Any]:
        record = {"ts": _now_iso(), "run_id": self.run_id, "event": event}
        record.update(_coerce(fields))
        self.events.append(record)
        line = json.dumps(record, ensure_ascii=False)
        if self.path is not None:
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        if self.echo:
            print(line)
        return record
