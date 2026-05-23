"""
Conversation orchestrator — the end-to-end flow from intake to summary.

Flow per customer turn
-----------------------
1. Run escalation detection (Stage 3) on the message.
       -> if a trigger fires, log it, hand off, and stop normal handling.
2. Otherwise run FAQ answering (Stage 1).
       -> if confidence is below threshold OR the question is out of scope and
          we've now hit the SOP's ">2 unanswered questions" rule, escalate.
3. Once the customer signals booking interest, run lead qualification (Stage 2).
4. At session end, generate the structured summary (Stage 4).

The orchestrator is transport-agnostic: the CLI in main.py drives it, but the
same Conversation object is exercised directly by the test harness.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Optional

from .llm import LLMClient
from .logger import log_escalation
from .sop import SOP
from .stages import (
    CONFIDENCE_THRESHOLD,
    ConversationSummary,
    EscalationResult,
    FaqResult,
    LeadQualifier,
    answer_faq,
    detect_escalation,
    summarise,
)


@dataclass
class TurnResult:
    """What the orchestrator returns to the caller for one customer turn."""

    reply: str
    escalated: bool = False
    escalation_trigger: Optional[str] = None
    escalation_reason: Optional[str] = None
    stage: str = "faq"
    meta: dict = field(default_factory=dict)


class Conversation:
    def __init__(self, llm: LLMClient, sop: SOP, session_id: Optional[str] = None):
        self.llm = llm
        self.sop = sop
        self.session_id = session_id or uuid.uuid4().hex[:8]

        # Full message history sent to the model (FAQ stage).
        self.history: list[dict] = []
        # Plain transcript for the final summary (includes every visible line).
        self.transcript: list[str] = []

        self.qualifier = LeadQualifier(sop)
        self.qualifying = False

        self.escalated = False
        self.escalation_trigger: Optional[str] = None
        self.escalation_reason: Optional[str] = None

        # Counts out-of-scope/unanswered questions for the SOP's
        # ">2 unanswered questions" escalation rule.
        self.unanswered_count = 0

    # --------------------------------------------------------------------- #
    # Transcript helpers
    # --------------------------------------------------------------------- #
    def _record(self, speaker: str, text: str) -> None:
        self.transcript.append(f"{speaker}: {text}")

    def transcript_text(self) -> str:
        return "\n".join(self.transcript)

    # --------------------------------------------------------------------- #
    # Booking-intent detection (lightweight keyword heuristic)
    # --------------------------------------------------------------------- #
    BOOKING_KEYWORDS = (
        "book",
        "booking",
        "appointment",
        "schedule",
        "come in",
        "interested in",
        "sign up",
    )

    def _looks_like_booking_intent(self, message: str) -> bool:
        low = message.lower()
        return any(k in low for k in self.BOOKING_KEYWORDS)

    # --------------------------------------------------------------------- #
    # Main entry point
    # --------------------------------------------------------------------- #
    def handle(self, message: str) -> TurnResult:
        """Process one customer message and return the AI's response."""
        self._record("Customer", message)
        self.history.append({"role": "user", "content": message})

        # If we are mid-qualification, treat this message as the answer to the
        # outstanding question rather than a fresh FAQ.
        if self.qualifying and not self.qualifier.done:
            return self._handle_qualification_answer(message)

        # ---- Stage 3: escalation detection runs first on every turn ------- #
        esc = detect_escalation(self.llm, self.sop, self.history)
        if esc.should_escalate:
            return self._escalate(esc.trigger or "unspecified", esc.reason, message)

        # ---- Stage 1: FAQ answering -------------------------------------- #
        faq = answer_faq(self.llm, self.sop, self.history)

        # Confidence-based escalation: low confidence => hand off.
        if faq.confidence < CONFIDENCE_THRESHOLD:
            reason = (
                f"Low confidence ({faq.confidence:.2f} < {CONFIDENCE_THRESHOLD}): "
                f"{faq.reasoning or 'model unsure answer is grounded in SOP.'}"
            )
            return self._escalate("low_confidence", reason, message)

        # Track out-of-scope questions for the ">2 unanswered" rule.
        if not faq.in_scope:
            self.unanswered_count += 1
            if self.unanswered_count > 2:
                reason = "More than 2 questions could not be answered from the SOP."
                return self._escalate("unanswered_questions", reason, message)

        # ---- Stage 2 trigger: did the customer signal booking interest? --- #
        # If so, fold the FAQ answer into the qualification bridge so the reply
        # appears exactly once (avoids double-recording in history/transcript).
        if not self.qualifying and self._looks_like_booking_intent(message):
            return self._begin_qualification(faq.reply)

        # Normal answer accepted — record it and return.
        self.history.append({"role": "assistant", "content": faq.reply})
        self._record("AI", faq.reply)
        return TurnResult(
            reply=faq.reply,
            stage="faq",
            meta={"in_scope": faq.in_scope, "confidence": faq.confidence},
        )

    # --------------------------------------------------------------------- #
    # Stage 2: lead qualification flow
    # --------------------------------------------------------------------- #
    def _begin_qualification(self, prior_reply: str) -> TurnResult:
        self.qualifying = True
        question = self.qualifier.current_question()
        # Bridge from the FAQ answer straight into the first qualifying question.
        combined = (
            f"{prior_reply}\n\nTo help get you booked in, may I ask a couple of "
            f"quick questions? {question}"
        )
        self.history.append({"role": "assistant", "content": combined})
        self._record("AI", combined)
        return TurnResult(reply=combined, stage="qualification")

    def _handle_qualification_answer(self, message: str) -> TurnResult:
        self.qualifier.record_answer(message)

        if not self.qualifier.done:
            question = self.qualifier.current_question()
            self.history.append({"role": "assistant", "content": question})
            self._record("AI", question)
            return TurnResult(reply=question or "", stage="qualification")

        # Qualification complete — produce a short confirmation + summary line.
        answers = self.qualifier.summary()
        readable = "; ".join(f"{k}: {v}" for k, v in answers.items())
        closing = (
            "Brilliant, thank you! I've noted your details and the team will be "
            "in touch to confirm your booking. Is there anything else I can help "
            "with in the meantime?"
        )
        self.history.append({"role": "assistant", "content": closing})
        self._record("AI", closing)
        self.qualifying = False
        return TurnResult(
            reply=closing,
            stage="qualification_complete",
            meta={"lead": answers, "lead_readable": readable},
        )

    # --------------------------------------------------------------------- #
    # Escalation handling
    # --------------------------------------------------------------------- #
    def _escalate(self, trigger: str, reason: str, message: str) -> TurnResult:
        self.escalated = True
        self.escalation_trigger = trigger
        self.escalation_reason = reason
        log_escalation(self.session_id, trigger, reason, message)

        handoff_reply = (
            "Thanks for your patience — I'm going to pass you over to one of our "
            "team members who can help you with this directly. They'll be with "
            "you shortly."
        )
        self.history.append({"role": "assistant", "content": handoff_reply})
        self._record("AI", f"[ESCALATED: {trigger}] {handoff_reply}")
        return TurnResult(
            reply=handoff_reply,
            escalated=True,
            escalation_trigger=trigger,
            escalation_reason=reason,
            stage="escalation",
        )

    # --------------------------------------------------------------------- #
    # Stage 4: end-of-session summary
    # --------------------------------------------------------------------- #
    def summary(self) -> ConversationSummary:
        return summarise(
            self.llm,
            self.sop,
            self.transcript_text(),
            self.qualifier.summary(),
        )
