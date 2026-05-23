# Video Walkthrough Script (2–5 min)

A suggested script for the required video. Aim for ~3 minutes. Have the repo open
in your editor and a terminal ready.

---

## 0:00 — Intro (20s)

> "Hi, I'm walking through my Closira assignment: a Python AI workflow that runs
> a customer support conversation end-to-end for a demo clinic, Bloom Aesthetics.
> It does four things — answers FAQs from an SOP, qualifies leads, escalates to a
> human when it should, and writes a structured summary. It's built on the
> Groq API using an open Llama model."

## 0:20 — The SOP and the one big idea (30s)

Show `data/sop.json`.

> "Everything grounds in this one file — the SOP. Prices, hours, booking policy,
> and the escalation rules all live here. The AI is only ever allowed to state
> facts from this file. And the core design idea is this:"

Show `closira/prompts.py`, the `faq_instruction`.

> "Every model call returns structured JSON, not just prose. The reply to the
> customer is one field — but the model also has to declare whether the question
> was in scope and how confident it is. That makes grounding a thing I can check
> in code, not just hope for."

## 0:50 — Architecture tour (40s)

Show the `closira/` folder.

> "The four stages are cleanly separated in `stages.py`, and `conversation.py`
> orchestrates them. On every turn it runs escalation detection first — as its
> own dedicated classifier call — then the FAQ stage. If confidence drops below
> a threshold, or a trigger fires, it hands off and logs the reason."

## 1:30 — Live demo (75s)

Run `python main.py`. Type these in turn:

1. `What are your Botox prices?`
   > "In-scope — answered straight from the SOP."
2. `Do you have parking?`
   > "Not in the SOP — notice it doesn't guess, it offers a human follow-up."
3. `Actually, I'd like to book Botox`
   > "Booking intent detected — now it runs lead qualification, asking the three
   > structured questions." (answer them: `Botox`, `this week`, `first time`)
4. `/summary`
   > "And here's the structured handover summary — intent, the details it
   > collected, any SOP gaps, and the recommended next action."

Then start a fresh run and type:

5. `This is awful, my last appointment was terrible and no one called me back`
   > "Frustration and a complaint — detected and escalated immediately, with the
   > reason logged."

## 2:45 — Logs + safety recap (20s)

Show `logs/escalations.log`.

> "Every handoff is logged as JSON with the trigger and reason. So grounding is
> defended three ways: the instruction, the model's own confidence signal, and a
> programmatic backstop that escalates when confidence is low or questions go
> unanswered. Full reasoning is in `prompt_design.md`."

## 3:05 — Close (10s)

> "That's the full flow — intake to summary, grounded and safe by design. Thanks
> for watching."

---

### Tips
- Pre-set `GROQ_API_KEY` before recording so startup is instant.
- If you prefer a key-free recording, `python generate_transcripts.py` shows all
  five behaviours running through the real orchestrator deterministically.
