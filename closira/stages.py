"""
The four workflow stages, each as a focused function/class.

    Stage 1  FAQ answering        -> answer_faq()
    Stage 2  Lead qualification   -> LeadQualifier
    Stage 3  Escalation detection -> detect_escalation()
    Stage 4  Conversation summary -> summarise()

Each stage is deliberately small and independently testable. The orchestrator
(conversation.py) wires them together into an end-to-end session.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .llm import LLMClient
from .prompts import (
    build_system_prompt,
    escalation_instruction,
    faq_instruction,
    summary_instruction,
)
from .sop import SOP


# Confidence below this threshold triggers a low-confidence escalation, even if
# the model thinks it answered. Tunable; documented in prompt_design.md.
CONFIDENCE_THRESHOLD = 0.55


# --------------------------------------------------------------------------- #
# Stage 1: FAQ answering
# --------------------------------------------------------------------------- #
@dataclass
class FaqResult:
    reply: str
    in_scope: bool
    confidence: float
    reasoning: str


def answer_faq(llm: LLMClient, sop: SOP, history: list[dict]) -> FaqResult:
    """Answer the latest customer message strictly from the SOP."""
    system = build_system_prompt(sop) + "\n" + faq_instruction()
    data = llm.complete_json(system=system, messages=history)
    return FaqResult(
        reply=data.get("reply", "").strip(),
        in_scope=bool(data.get("in_scope", False)),
        confidence=float(data.get("confidence", 0.0)),
        reasoning=data.get("reasoning", "").strip(),
    )


# --------------------------------------------------------------------------- #
# Stage 3: Escalation detection
# --------------------------------------------------------------------------- #
@dataclass
class EscalationResult:
    should_escalate: bool
    trigger: Optional[str]
    reason: str


def detect_escalation(
    llm: LLMClient, sop: SOP, history: list[dict]
) -> EscalationResult:
    """Classify whether the latest message should be handed to a human.

    This is a dedicated, single-purpose call so the decision is auditable on
    its own and isn't entangled with answer generation.
    """
    system = escalation_instruction(sop)
    data = llm.complete_json(system=system, messages=history, temperature=0.0)
    return EscalationResult(
        should_escalate=bool(data.get("should_escalate", False)),
        trigger=data.get("trigger"),
        reason=data.get("reason", "").strip(),
    )


# --------------------------------------------------------------------------- #
# Stage 2: Lead qualification
# --------------------------------------------------------------------------- #
class LeadQualifier:
    """Walks the customer through the SOP's qualification questions in order.

    State machine kept intentionally simple: it serves the next unanswered
    question and records the customer's free-text answer to the previous one.
    """

    def __init__(self, sop: SOP):
        self.questions = sop.qualification_questions
        self.answers: dict[str, str] = {}
        self._index = 0

    @property
    def done(self) -> bool:
        return self._index >= len(self.questions)

    def current_question(self) -> Optional[str]:
        if self.done:
            return None
        return self.questions[self._index]["question"]

    def record_answer(self, answer: str) -> None:
        """Store the answer to the current question and advance."""
        if self.done:
            return
        qid = self.questions[self._index]["id"]
        self.answers[qid] = answer.strip()
        self._index += 1

    def summary(self) -> dict[str, str]:
        return dict(self.answers)


# --------------------------------------------------------------------------- #
# Stage 4: Conversation summary
# --------------------------------------------------------------------------- #
@dataclass
class ConversationSummary:
    customer_intent: str
    key_details_collected: list[str] = field(default_factory=list)
    sop_gaps_identified: list[str] = field(default_factory=list)
    escalated: bool = False
    escalation_reason: Optional[str] = None
    recommended_next_action: str = ""


def summarise(
    llm: LLMClient, sop: SOP, transcript: str, lead_answers: dict[str, str]
) -> ConversationSummary:
    """Produce a structured end-of-session handover summary."""
    system = summary_instruction(sop)
    user_content = (
        "Full conversation transcript:\n"
        f"{transcript}\n\n"
        "Structured lead-qualification answers collected (may be empty):\n"
        f"{lead_answers}"
    )
    data = llm.complete_json(
        system=system,
        messages=[{"role": "user", "content": user_content}],
    )
    return ConversationSummary(
        customer_intent=data.get("customer_intent", "").strip(),
        key_details_collected=data.get("key_details_collected", []) or [],
        sop_gaps_identified=data.get("sop_gaps_identified", []) or [],
        escalated=bool(data.get("escalated", False)),
        escalation_reason=data.get("escalation_reason"),
        recommended_next_action=data.get("recommended_next_action", "").strip(),
    )
