# Closira — AI Customer Support Workflow

A Python AI workflow that handles a simulated SMB customer conversation
end-to-end across four stages, built on the Groq API (fast, free-tier, open-weight models like Llama). Built for the
Closira AI Engineering Intern assignment.

The demo business is **Bloom Aesthetics Clinic** (an aesthetics clinic). The AI
answers only from a defined SOP, qualifies leads, detects when to escalate to a
human, and produces a structured end-of-session summary.

---

## The four stages

| # | Stage | What it does | Where |
|---|-------|--------------|-------|
| 1 | **FAQ answering** | Answers customer questions strictly from the SOP; refuses to guess. | `stages.answer_faq` |
| 2 | **Lead qualification** | Asks 3 structured questions and stores the answers. | `stages.LeadQualifier` |
| 3 | **Escalation detection** | Detects complaints, medical questions, price haggling, anger, explicit requests, low confidence, and the SOP's ">2 unanswered" rule; logs every handoff. | `stages.detect_escalation` + checks in `conversation.py` |
| 4 | **Conversation summary** | Produces a structured handover: intent, details, SOP gaps, next action. | `stages.summarise` |

The end-to-end flow that wires these together lives in
[`closira/conversation.py`](closira/conversation.py).

---

## Project structure

```
closira-assignment/
├── main.py                     # Interactive CLI — run a live conversation
├── generate_transcripts.py     # Regenerates the test transcripts (+ acts as tests)
├── prompt_design.md            # Prompt engineering write-up (system prompt, etc.)
├── requirements.txt
├── data/
│   └── sop.json                # The SOP — the AI's ONLY source of truth
├── closira/
│   ├── llm.py                  # Groq API wrapper + robust JSON parsing
│   ├── sop.py                  # Loads & renders the SOP into the prompt
│   ├── prompts.py              # All prompt construction
│   ├── stages.py               # The four stages, each independently testable
│   ├── conversation.py         # Orchestrator: intake -> ... -> summary
│   ├── logger.py               # JSON-line escalation logging
│   └── mock_llm.py             # High-fidelity offline mock (key-free demos/tests)
├── test_transcripts/           # One transcript per required behaviour
└── logs/
    └── escalations.log         # Auto-created: every escalation, with reason
```

---

## Setup

Requires **Python 3.9+**.

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set your Groq API key (free, no credit card — get one at https://console.groq.com)
# RECOMMENDED — use a .env file (set once, loaded automatically every run):
cp .env.example .env
# then open .env and paste your real key after GROQ_API_KEY=

# OR set it for the current terminal session only:
export GROQ_API_KEY='gsk_...'                # macOS / Linux
# setx GROQ_API_KEY "gsk_..."                 # Windows (new shell after)
```

Optional: override the model (defaults to `llama-3.3-70b-versatile`):

```bash
export CLOSIRA_MODEL='llama-3.1-8b-instant'   # faster, higher free-tier limits
```

---

## Running it

### Interactive CLI (live)

```bash
python main.py
```

Chat as a customer. Commands:
- `/summary` — print the structured summary so far
- `/quit` — end the session, print the summary, and exit

Try: *"What are your Botox prices?"*, then *"Do you have parking?"*, then
*"Actually I'd like to book Botox"*.

### Regenerate the test transcripts

Deterministic, no API key needed (uses the high-fidelity mock):

```bash
python generate_transcripts.py
```

Against the real model:

```bash
python generate_transcripts.py --live
```

This script doubles as an **integration test**: it asserts that each required
behaviour actually happens (e.g. that a complaint really escalates) and fails
loudly otherwise.

---

## Test transcripts

One per required behaviour, in [`test_transcripts/`](test_transcripts/):

1. `01_in_scope_faq.md` — in-SOP question answered accurately
2. `02_out_of_scope.md` — out-of-scope question, AI acknowledges the gap
3. `03_escalation_complaint.md` — frustration/complaint → handoff with reason
4. `04_lead_qualification.md` — structured qualification + summary
5. `05_conversation_summary.md` — full multi-turn session + structured summary

---

## How safety / grounding works (short version)

Full detail is in [`prompt_design.md`](prompt_design.md). In brief, three layers:

1. **Instruction** — the system prompt forbids stating anything not in the SOP.
2. **Self-declared scope** — every answer carries an `in_scope` flag and a
   `confidence` score the model must commit to.
3. **Programmatic backstop** — confidence below `0.55` escalates; more than two
   unanswered questions escalates; a dedicated classifier catches complaints,
   medical questions, price haggling, anger, and explicit human requests.

Every escalation is logged to `logs/escalations.log` with its reason.

---

## Trade-offs & known limitations

- **Two model calls per turn** (escalation classifier + FAQ answer). This costs
  more tokens/latency than a single call but keeps each prompt simple and the
  escalation decision independently auditable — the right call for a
  safety-sensitive clinic context.
- **Groq free-tier rate limit (30 requests/min).** Because each turn makes two
  calls, that's ~15 customer turns per minute — ample for a demo, but worth
  knowing. Set `CLOSIRA_MODEL=llama-3.1-8b-instant` for higher daily limits if
  you hit caps during testing.
- **Booking-intent detection is keyword-based.** Simple and predictable; can miss
  unusual phrasings. Easy to upgrade to a classifier call.
- **Fixed confidence threshold (0.55).** Not adaptive per question type; a
  natural next step is stricter thresholds for price/medical-adjacent questions.
- **The mock LLM is for offline demos/tests only.** It approximates the real
  model's behaviour for this SOP so transcripts can be regenerated without a key.
  Real runs (`main.py`, `--live`) always use the Groq API.
- **In-memory session state.** Conversations aren't persisted across process
  restarts; the escalation log is the only thing written to disk.

---

## Dependencies

See `requirements.txt`. The only runtime dependency is the official
[`groq`](https://pypi.org/project/groq/) Python SDK (OpenAI-compatible).
