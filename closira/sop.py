"""Loads and formats the SOP (Standard Operating Procedure) data.

The SOP is the single source of truth the AI is allowed to draw facts from.
We load it once and render it into a clean, readable block that gets embedded
in the system prompt. Keeping the rendering here (rather than hand-writing the
facts into the prompt) means the prompt and the data can never drift apart.
"""

from __future__ import annotations

import json
from pathlib import Path


class SOP:
    def __init__(self, data: dict):
        self.data = data

    @classmethod
    def load(cls, path: str | Path) -> "SOP":
        with open(path, "r", encoding="utf-8") as f:
            return cls(json.load(f))

    @property
    def business_name(self) -> str:
        return self.data["business"]["name"]

    @property
    def qualification_questions(self) -> list[dict]:
        return self.data["lead_qualification"]["questions"]

    @property
    def escalation_triggers(self) -> list[dict]:
        return self.data["escalation_rules"]["triggers"]

    def render(self) -> str:
        """Render the SOP as a human-readable text block for the system prompt."""
        b = self.data["business"]
        lines: list[str] = []
        lines.append(f"BUSINESS: {b['name']} ({b['type']})")
        lines.append(f"HOURS: {b['hours']} (closed {b['closed']})")
        lines.append("")
        lines.append("SERVICES & PRICING:")
        for s in self.data["services"]:
            lines.append(f"  - {s['name']}: {s['price_display']}. {s['notes']}")
        lines.append("")
        booking = self.data["booking"]
        lines.append("BOOKING:")
        lines.append(f"  - {booking['policy']}")
        lines.append(f"  - Cancellation: {booking['cancellation_policy']}")
        lines.append("")
        lines.append("ESCALATION RULES (hand off to a human if ANY apply):")
        for t in self.escalation_triggers:
            lines.append(f"  - {t['description']}")
        return "\n".join(lines)
