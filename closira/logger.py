"""Simple structured logging for escalations and session events.

Escalations are appended to logs/escalations.log as JSON lines so they can be
audited later. This satisfies the assignment's requirement to "flag and log
the reason" for every handoff.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parent.parent / "logs"


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def log_escalation(session_id: str, trigger: str, reason: str, message: str) -> None:
    """Append an escalation event as a JSON line."""
    LOG_DIR.mkdir(exist_ok=True)
    record = {
        "timestamp": _timestamp(),
        "session_id": session_id,
        "event": "escalation",
        "trigger": trigger,
        "reason": reason,
        "customer_message": message,
    }
    with open(LOG_DIR / "escalations.log", "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
