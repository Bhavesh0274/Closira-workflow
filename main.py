"""
Closira AI support workflow — interactive CLI.

Usage:
    export GROQ_API_KEY='gsk_...'
    python main.py

Type your messages as a customer. Commands:
    /summary   end the session and print the structured summary
    /quit      end the session and print the summary, then exit
"""

from __future__ import annotations

import sys
from pathlib import Path

from closira.conversation import Conversation
from closira.llm import LLMClient
from closira.sop import SOP

SOP_PATH = Path(__file__).resolve().parent / "data" / "sop.json"

# ANSI colours for a slightly nicer CLI; degrade gracefully if unsupported.
DIM = "\033[2m"
BOLD = "\033[1m"
CYAN = "\033[36m"
YELLOW = "\033[33m"
RESET = "\033[0m"


def print_summary(convo: Conversation) -> None:
    print(f"\n{BOLD}=== Conversation Summary ==={RESET}")
    s = convo.summary()
    print(f"{BOLD}Customer intent:{RESET} {s.customer_intent}")
    print(f"{BOLD}Key details collected:{RESET}")
    for d in s.key_details_collected or ["(none)"]:
        print(f"  - {d}")
    print(f"{BOLD}SOP gaps identified:{RESET}")
    for g in s.sop_gaps_identified or ["(none)"]:
        print(f"  - {g}")
    print(f"{BOLD}Escalated:{RESET} {s.escalated}"
          + (f" ({s.escalation_reason})" if s.escalated else ""))
    print(f"{BOLD}Recommended next action:{RESET} {s.recommended_next_action}")
    print(f"{BOLD}============================{RESET}\n")


def main() -> None:
    try:
        sop = SOP.load(SOP_PATH)
        llm = LLMClient()
    except Exception as exc:  # configuration/SOP errors — show cleanly
        print(f"Startup error: {exc}", file=sys.stderr)
        sys.exit(1)

    convo = Conversation(llm, sop)

    print(f"{BOLD}{sop.business_name} — AI Assistant{RESET}")
    print(f"{DIM}Session {convo.session_id}. Type /summary or /quit to end.{RESET}\n")
    greeting = (
        f"Hi! Welcome to {sop.business_name}. How can I help you today?"
    )
    print(f"{CYAN}AI:{RESET} {greeting}\n")
    convo._record("AI", greeting)

    while True:
        try:
            message = input(f"{BOLD}You:{RESET} ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            print_summary(convo)
            break

        if not message:
            continue
        if message.lower() in ("/quit", "/exit"):
            print_summary(convo)
            break
        if message.lower() == "/summary":
            print_summary(convo)
            continue

        result = convo.handle(message)

        if result.escalated:
            print(f"\n{YELLOW}AI [handing off to human]:{RESET} {result.reply}")
            print(f"{DIM}  -> trigger: {result.escalation_trigger} | "
                  f"reason: {result.escalation_reason}{RESET}\n")
        else:
            print(f"\n{CYAN}AI:{RESET} {result.reply}\n")


if __name__ == "__main__":
    main()
