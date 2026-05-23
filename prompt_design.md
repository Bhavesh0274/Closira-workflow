# Prompt Design

This document explains the prompt engineering behind the Closira support workflow:
the system prompt, how hallucination is prevented, how confidence-based escalation
works, and how tone/persona are defined. The actual prompt strings live in
[`closira/prompts.py`](closira/prompts.py) — this document explains *why* they are
written the way they are.

---

## 1. Architecture in one line

Every model call returns **structured JSON**, never free-form prose that we then
have to interpret. The customer-facing text is just one field inside that JSON.
This single decision is what makes the system both grounded and auditable: the
model has to *declare* its scope and confidence on every turn, so escalation is a
data check, not a guess.

There are three distinct prompts, each with one job:

| Prompt | Stage | Returns |
|--------|-------|---------|
| System prompt + FAQ instruction | 1 — FAQ answering | `reply`, `in_scope`, `confidence`, `reasoning` |
| Escalation classifier | 3 — Escalation detection | `should_escalate`, `trigger`, `reason` |
| Summary instruction | 4 — Conversation summary | structured handover object |

Stage 2 (lead qualification) is deterministic Python that walks the SOP's
qualification questions in order — no model call is needed to read a scripted
question, which removes a whole class of failure.

---

## 2. System prompt

The full system prompt is built by `build_system_prompt()` and has four blocks,
in this order:

1. **Identity** — who the assistant is and which business it represents.
2. **Knowledge boundary** — the hallucination contract (see §3).
3. **The SOP** — rendered directly from `data/sop.json`, so the prompt can never
   drift from the data file. The facts the AI is allowed to use and the text the
   AI reads are the *same object*.
4. **Tone & persona** — see §5.

### Key design choices and reasoning

- **The SOP is injected, not described.** Rather than hand-writing "Botox is
  £200" into the prompt, the SOP block is generated from the JSON at runtime.
  Update the data file and the behaviour updates with it. This is the single
  most important reliability decision: there is exactly one source of truth.
- **The boundary comes before the data.** The model is told *how* it may use the
  SOP (only state what's written; never guess) before it is shown the SOP. This
  framing primes it to treat the block as a closed set of facts.
- **Low temperature (0.2 for answers, 0.0 for classification).** Support replies
  should be repeatable and grounded, not creative. Classification is fully
  deterministic.

---

## 3. Hallucination prevention

This is enforced at three layers, defence-in-depth:

**Layer 1 — Instruction.** The system prompt states an explicit, repeated rule:
the AI may only state facts present in the SOP, and must never guess, infer,
estimate, or invent prices, times, policies, or medical facts. It is explicitly
told that "I'll check with the team" is always preferable to a risky answer.

**Layer 2 — Self-declared scope.** On every FAQ turn the model must return an
`in_scope` boolean and a `confidence` score (0.0–1.0) describing how well its
reply is grounded in the SOP. Making the model *commit to* a scope judgement on
every turn — rather than only producing prose — measurably reduces drift, because
the model has to reason about grounding as an explicit step.

**Layer 3 — Programmatic backstop.** The orchestrator does not trust prose. If
`confidence` falls below a threshold (0.55), the turn is escalated regardless of
what the reply says. If the model marks a question out of scope, that question is
counted; once more than two questions in a session are unanswered, the SOP's own
">2 unanswered questions" rule fires and the session escalates. Even a perfectly
phrased hallucination is caught if the model's own confidence is honest.

The net effect: to produce a confidently wrong answer, the model would have to
both fabricate a fact *and* lie about its confidence *and* mark it in-scope. Each
layer independently catches the common failure.

---

## 4. Confidence-based escalation

Escalation is detected two complementary ways:

**A. Dedicated classifier (semantic triggers).** A separate, single-purpose
prompt classifies each customer message against the SOP's escalation triggers
plus two universal ones:

- `complaint` — dissatisfaction with a service/staff/outcome
- `medical_question` — anything requiring clinical judgement
- `pricing_negotiation` — discount requests / haggling
- `unanswered_questions` — the >2 rule (also enforced in code, see below)
- `angry_sentiment` — frustrated/upset tone
- `explicit_request` — "I want to speak to a human"

Running this as its **own call** (rather than mixed into answer generation) keeps
each prompt simple and makes the escalation decision auditable in isolation. It
runs *first* on every turn, before the FAQ stage, so a complaint never gets a
chirpy price quote.

**B. Confidence threshold (uncertainty triggers).** The FAQ stage's
self-reported `confidence` is checked in code against `CONFIDENCE_THRESHOLD = 0.55`
(defined in `closira/stages.py`). Below it, the turn escalates as
`low_confidence`. This catches the case where no semantic trigger applies but the
model simply isn't sure its answer is grounded.

**Output format & logging.** Every escalation — from either path — is written to
`logs/escalations.log` as a JSON line with timestamp, session id, trigger, reason,
and the triggering message. This satisfies the "flag and log the reason"
requirement and gives the human team a clean handover record.

Why a fixed threshold of 0.55? It's deliberately cautious for a clinic context
where a wrong medical or pricing answer is costly: when in doubt, a human takes
over. It's a single constant so it's trivial to tune.

---

## 5. Tone and persona

The persona is defined explicitly in the system prompt: a **warm, polite,
professional front-desk assistant for a small premium clinic** — friendly like a
good receptionist, not a corporate bot.

Concrete instructions that shape the voice:

- **Concise** — one or two short sentences; no walls of text. SMB customers on
  WhatsApp expect quick, human-sized replies.
- **Reassuring, never pushy** — helping, not hard-selling.
- **Honest about limits** — saying "I'll check with the team" is framed as good
  service, not failure. This aligns the tone *with* the safety goal.
- **No medical jargon, no diagnosis, no clinical advice** — both a tone rule and
  a safety boundary.

The reasoning: for an SMB the AI *is* the brand's first impression. A tone that
is friendly but admits limits builds trust, and crucially it makes the safe
behaviour (handing off) feel like attentive service rather than a dead end.

---

## 6. Trade-offs

- **Two model calls per turn** (classifier + FAQ) costs more latency/tokens than
  one combined call, but buys a cleanly auditable escalation decision and simpler
  prompts. For a safety-sensitive clinic context this is the right trade.
- **Keyword-based booking-intent detection** (Stage 2 trigger) is simple and
  predictable but can miss unusual phrasings; it's easy to replace with a
  classifier call if needed.
- **Fixed confidence threshold** is simple and tunable but not adaptive per
  question type. A natural next step would be per-category thresholds (e.g.
  stricter for anything price-adjacent).
