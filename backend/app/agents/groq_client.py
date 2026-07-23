"""
Thin wrapper around Groq's chat completion API.

Kept separate from the LangGraph nodes so that:
- every node calls the same retry/JSON-parsing logic
- swapping models (gemma2-9b-it <-> llama-3.3-70b-versatile) is a one-line change
"""
import json
import re
from groq import Groq

from app.config import get_settings

settings = get_settings()
_client = None


def get_client() -> Groq:
    global _client
    if _client is None:
        _client = Groq(api_key=settings.groq_api_key)
    return _client


def _strip_code_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```json", "", text, flags=re.IGNORECASE).strip()
    text = re.sub(r"^```", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    return text


def call_json(system_prompt: str, user_prompt: str, model=None) -> dict:
    """
    Calls Groq asking explicitly for JSON-only output, and parses the result.
    Falls back to an empty dict (rather than raising) so a single flaky node
    doesn't take down the whole LangGraph run — callers should treat {} as
    'model didn't return usable structured data'.
    """
    client = get_client()
    response = client.chat.completions.create(
        model=model or settings.groq_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.1,
        response_format={"type": "json_object"},
    )
    raw = response.choices[0].message.content or "{}"
    raw = _strip_code_fences(raw)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"_raw": raw, "_parse_error": True}


def call_text(system_prompt: str, user_prompt: str, model=None) -> str:
    """Free-form text completion, used for the chat assistant."""
    client = get_client()
    response = client.chat.completions.create(
        model=model or settings.groq_chat_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.3,
    )
    return response.choices[0].message.content or ""
