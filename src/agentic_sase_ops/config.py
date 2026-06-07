"""Central configuration: paths and environment-driven defaults.

Everything here is overridable so tests and the eval harness stay deterministic
and never depend on machine-specific state.
"""

from __future__ import annotations

import os
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
DOCS_DIR = PACKAGE_DIR / "docs"
EVAL_DIR = PACKAGE_DIR / "eval"
DEFAULT_DATASET = EVAL_DIR / "dataset.jsonl"

# Environment variables (all optional).
ENV_AUTO_APPROVE = "SASE_OPS_AUTO_APPROVE"  # "1" => approve without prompting
ENV_LOG_DIR = "SASE_OPS_LOG_DIR"  # directory for JSONL run logs

DEFAULT_TOP_K = 3


def auto_approve_from_env() -> bool:
    """True when the environment opts into non-interactive auto-approval.

    Used so the test suite and CI can exercise the full pipeline without a TTY.
    """
    return os.environ.get(ENV_AUTO_APPROVE, "").strip().lower() in {"1", "true", "yes"}


def default_log_dir() -> Path:
    """Resolve the log directory, honoring ``SASE_OPS_LOG_DIR`` when set."""
    override = os.environ.get(ENV_LOG_DIR)
    if override:
        return Path(override)
    return Path.cwd() / "logs"
