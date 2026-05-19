"""Structured JSONL logging for agent trajectories.

Every session gets its own JSONL file. Each line is a timestamped
event: model call, tool call, error, completion. The format is chosen
for grep-ability and easy replay.

A separate replay tool (``scripts/replay.py``) reads these logs and
renders them as a human-readable trajectory.

Example event stream:

    {"t": 0.12, "session": "abc...", "event": "iter_start", "iteration": 0}
    {"t": 1.84, "session": "abc...", "event": "model_response", "input_tokens": 412, ...}
    {"t": 1.89, "session": "abc...", "event": "tool_call", "tool": "read_file", ...}
"""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any, Optional


class TrajectoryLogger:
    """Append structured events to a per-session JSONL file.

    Thread-safety: file appends are atomic for short writes on POSIX,
    but this class is not thread-safe across multiple Logger instances
    writing to the same file. Each session should have its own logger.

    Attributes:
        session_id: Short hex identifier for this session.
        path: The JSONL file being written to.
    """

    def __init__(
        self,
        log_dir: Path,
        session_id: Optional[str] = None,
    ) -> None:
        log_dir = Path(log_dir)
        log_dir.mkdir(parents=True, exist_ok=True)
        self.session_id = session_id or uuid.uuid4().hex[:12]
        self.path = log_dir / f"{self.session_id}.jsonl"
        self.start = time.time()

    def log(self, event_type: str, **data: Any) -> None:
        """Append an event to the log.

        Args:
            event_type: Short event name like ``"tool_call"`` or
                ``"model_response"``.
            **data: Additional fields. Non-serializable values fall
                back to ``str()`` via ``default=str``.
        """
        entry = {
            "t": round(time.time() - self.start, 3),
            "session": self.session_id,
            "event": event_type,
            **data,
        }
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, default=str) + "\n")

    def __repr__(self) -> str:
        return f"TrajectoryLogger(session={self.session_id}, path={self.path})"


class NullLogger:
    """No-op logger for tests or when logging is disabled."""

    session_id = "null"
    path = Path("/dev/null")

    def log(self, event_type: str, **data: Any) -> None:  # noqa: D401
        return None
