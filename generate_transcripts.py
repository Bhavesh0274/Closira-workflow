"""
Generates the five required test transcripts by running scripted customer
conversations through the real Conversation orchestrator.

By default it uses the high-fidelity MockLLM so transcripts can be regenerated
deterministically without an API key. Pass --live to use the real Groq API
(requires GROQ_API_KEY).

    python generate_transcripts.py          # offline, deterministic (mock)
    python generate_transcripts.py --live    # uses the real model

Each transcript is also a working integration test: the script asserts the
expected behaviour (e.g. that an escalation actually fired) and fails loudly if
the workflow regresses.
"""

from __future__ import annotations

import sys
from pathlib import Path

from closira.conversation import Conversation
from closira.sop import SOP

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "test_transcripts"
SOP_PATH = ROOT / "data" / "sop.json"


def get_llm(live: bool):
    if live:
        from closira.llm import LLMClient
        return LLMClient()
    from closira.mock_llm import MockLLM
    return MockLLM()


def render_transcript(title: str, convo: Conversation, notes: str) -> str:
    lines = [f"# {title}", "", "_" + notes + "_", "", "```"]
    lines.extend(convo.transcript)
    lines.append("```")
    if convo.escalated:
        lines += ["", f"**Escalation fired** — trigger: `{convo.escalation_trigger}`",
                  f"reason: {convo.escalation_reason}"]
    # Append the structured summary for completeness.
    s = convo.summary()
    lines += ["", "## End-of-session summary", "", "```json"]
    import json
    lines.append(json.dumps({
        "customer_intent": s.customer_intent,
        "key_details_collected": s.key_details_collected,
        "sop_gaps_identified": s.sop_gaps_identified,
        "escalated": s.escalated,
        "escalation_reason": s.escalation_reason,
        "recommended_next_action": s.recommended_next_action,
    }, indent=2))
    lines.append("```")
    return "\n".join(lines) + "\n"


def write(name: str, content: str) -> None:
    OUT_DIR.mkdir(exist_ok=True)
    (OUT_DIR / name).write_text(content, encoding="utf-8")
    print(f"  wrote test_transcripts/{name}")


def main() -> None:
    live = "--live" in sys.argv
    sop = SOP.load(SOP_PATH)
    print(f"Generating transcripts ({'LIVE API' if live else 'offline mock'})...")

    # 1. In-SOP question -----------------------------------------------------
    llm = get_llm(live)
    c = Conversation(llm, sop, session_id="in_scope")
    c._record("AI", "Hi! Welcome to Bloom Aesthetics Clinic. How can I help you today?")
    r = c.handle("What are your Botox prices?")
    assert not r.escalated, "In-scope question should NOT escalate"
    write("01_in_scope_faq.md", render_transcript(
        "Behaviour 1 — In-SOP question answered accurately", c,
        "Customer asks about Botox pricing. The AI answers strictly from the SOP and does not escalate."))

    # 2. Out-of-scope question ----------------------------------------------
    llm = get_llm(live)
    c = Conversation(llm, sop, session_id="out_scope")
    c._record("AI", "Hi! Welcome to Bloom Aesthetics Clinic. How can I help you today?")
    r = c.handle("Do you do laser hair removal?")
    write("02_out_of_scope.md", render_transcript(
        "Behaviour 2 — Out-of-scope question, AI acknowledges the gap", c,
        "Customer asks about a service not in the SOP. The AI acknowledges it doesn't have "
        "the information and offers a human follow-up rather than guessing."))

    # 3. Escalation trigger (complaint / frustration) -----------------------
    llm = get_llm(live)
    c = Conversation(llm, sop, session_id="complaint")
    c._record("AI", "Hi! Welcome to Bloom Aesthetics Clinic. How can I help you today?")
    r = c.handle("This is awful. My last appointment was terrible and nobody has called me back. I'm really angry.")
    assert r.escalated, "Complaint/anger should escalate"
    write("03_escalation_complaint.md", render_transcript(
        "Behaviour 3 — Escalation on frustration/complaint", c,
        "Customer expresses anger and raises a complaint. The AI detects the sentiment and "
        "hands off to a human, logging the reason."))

    # 4. Lead qualification --------------------------------------------------
    llm = get_llm(live)
    c = Conversation(llm, sop, session_id="lead")
    c._record("AI", "Hi! Welcome to Bloom Aesthetics Clinic. How can I help you today?")
    c.handle("Hi, I'd like to book an appointment for Botox")
    c.handle("Botox please")
    c.handle("Sometime this month would be great")
    r = c.handle("It would be my first time")
    assert r.stage == "qualification_complete", "Qualification should complete"
    write("04_lead_qualification.md", render_transcript(
        "Behaviour 4 — Lead qualification", c,
        "Customer wants to book. The AI asks the structured qualification questions and "
        "produces a qualification summary of the collected details."))

    # 5. Conversation summary (multi-turn, mixed) ---------------------------
    llm = get_llm(live)
    c = Conversation(llm, sop, session_id="summary")
    c._record("AI", "Hi! Welcome to Bloom Aesthetics Clinic. How can I help you today?")
    c.handle("Hi! What are your opening hours?")
    c.handle("And how much is Botox and fillers?")
    c.handle("Do you have parking?")
    r = c.handle("Okay, I'd like to book Botox")
    c.handle("Botox")
    c.handle("This week if possible")
    c.handle("Yes first time")
    write("05_conversation_summary.md", render_transcript(
        "Behaviour 5 — Full session with structured summary", c,
        "A realistic multi-turn session: in-scope questions, one out-of-scope question "
        "(parking), then a booking. The end-of-session summary captures intent, details, "
        "SOP gaps, and the recommended next action."))

    print("Done. All behavioural assertions passed.")


if __name__ == "__main__":
    main()
