"""
Thin wrapper around the Groq Chat Completions API (OpenAI-compatible).

Centralising the client here means every stage of the workflow shares one
configuration (model, key handling, JSON-parsing helpers) and the rest of the
codebase never imports the SDK directly. That is what let us switch providers
(Anthropic -> Groq) by editing only THIS file: the four stages, the
orchestrator, prompts, and logging are all unchanged.

Why Groq: it serves fast, open-weight models (Llama etc.) with a generous
free tier and no credit card, which suits a prototype like this. It is
OpenAI-compatible, so the system prompt is passed as a `system` role message
inside the messages array (unlike Anthropic's separate `system` parameter).
"""

from __future__ import annotations

import json
import os
import re
from typing import Optional

try:
    from groq import Groq
except ImportError as exc:  # pragma: no cover - surfaced at runtime with a clear message
    raise ImportError(
        "The 'groq' package is required. Install dependencies with:\n"
        "    pip install -r requirements.txt"
    ) from exc

# Load variables from a local .env file (if present) into the environment, so
# the key can be read via os.environ below. This is optional: if python-dotenv
# isn't installed, or there's no .env file, we fall back to whatever is already
# in the real environment (e.g. an `export`ed variable). Either way works.
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover - .env is a convenience, not a requirement
    pass


# A capable open model that handles structured JSON and classification well.
# Override with the CLOSIRA_MODEL env var if desired (e.g. llama-3.1-8b-instant
# for higher free-tier rate limits, or a newer model as they are released).
DEFAULT_MODEL = os.environ.get("CLOSIRA_MODEL", "llama-3.3-70b-versatile")


class LLMClient:
    """Minimal Groq client used by every stage of the workflow."""

    def __init__(self, model: str = DEFAULT_MODEL, api_key: Optional[str] = None):
        api_key = api_key or os.environ.get("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GROQ_API_KEY is not set. Get a free key at https://console.groq.com "
                "and export it before running:\n"
                "    export GROQ_API_KEY='gsk_...'"
            )
        self.client = Groq(api_key=api_key)
        self.model = model

    def complete(
        self,
        system: str,
        messages: list[dict],
        max_tokens: int = 1024,
        temperature: float = 0.2,
    ) -> str:
        """Send a chat completion and return the text content.

        The Groq/OpenAI format puts the system prompt as the first message with
        role 'system', then the conversation. Temperature defaults low (0.2):
        in a support setting we want grounded, repeatable answers.
        """
        full_messages = [{"role": "system", "content": system}] + messages
        response = self.client.chat.completions.create(
            model=self.model,
            messages=full_messages,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        return (response.choices[0].message.content or "").strip()

    def complete_json(
        self,
        system: str,
        messages: list[dict],
        max_tokens: int = 1024,
        temperature: float = 0.0,
    ) -> dict:
        """Send a completion expected to return JSON, and parse it robustly.

        Groq supports a JSON response_format that constrains the model to emit
        valid JSON, which makes our structured-output design more reliable. We
        still defensively strip fences / extract the first object in case a
        model ignores the hint.
        """
        full_messages = [{"role": "system", "content": system}] + messages
        response = self.client.chat.completions.create(
            model=self.model,
            messages=full_messages,
            max_tokens=max_tokens,
            temperature=temperature,
            response_format={"type": "json_object"},
        )
        raw = (response.choices[0].message.content or "").strip()
        return _extract_json(raw)


def _extract_json(text: str) -> dict:
    """Best-effort extraction of a JSON object from model output."""
    # Strip ```json ... ``` or ``` ... ``` fences if present.
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1).strip()

    # Fast path: the whole thing is valid JSON.
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Fallback: grab the first {...} block.
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = text[start : end + 1]
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            pass

    raise ValueError(f"Could not parse JSON from model output:\n{text}")
