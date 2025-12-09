import json
import re
from functools import lru_cache
from typing import Dict, Any

from openai import OpenAI

client = OpenAI()


def _slugify(text: str) -> str:
    """
    Simple deterministic fallback: lowercase, remove non-alphanumerics,
    collapse whitespace to underscores.
    """
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", "_", text).strip("_")
    # Avoid empty string
    return text or "unknown_event"


@lru_cache(maxsize=2048)
def canonicalize_event(title: str, description: str = "", venue: str = "") -> Dict[str, Any]:
    """
    Use the LLM to produce a normalized event key from a market title/description.

    Returns a dict like:
    {
        "event_key": "nyc_mayor_2025_winner_certified",
        "raw_event_key": "...",   # what the model suggested
        "debug": {...}            # optional extra info
    }

    On any error, falls back to a deterministic slug of the title.
    """

    title = title or ""
    description = description or ""
    venue = venue or ""

    # Quick deterministic fallback we can always compute:
    fallback = _slugify(title)

    # If there is basically no text, just return the fallback.
    if not title and not description:
        return {
            "event_key": fallback,
            "raw_event_key": fallback,
            "debug": {"reason": "empty_title_and_description"},
        }

    system_prompt = (
        "You normalize prediction market questions into stable event keys.\n"
        "Goal: if two markets from different platforms are about the same real-world event, "
        "you produce the SAME event_key string.\n\n"
        "Rules for event_key:\n"
        "- Use lowercase\n"
        "- Use only letters, numbers, and underscores\n"
        "- Be specific about year and major details (e.g. nyc_mayor_2025_winner_certified)\n"
        "- Do NOT include platform-specific tickers, IDs, or wording\n"
        "- Do not include prices, odds, or dates that are not essential to the event\n\n"
        "You must respond with a single JSON object only."
    )

    user_prompt = {
        "venue": venue,
        "title": title,
        "description": description,
    }

    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": (
                        "Given this market, produce a JSON object with this structure:\n\n"
                        '{\n'
                        '  "event_key": "<normalized_event_key>",\n'
                        '  "short_explanation": "<one sentence explanation of what event this is>"\n'
                        '}\n\n'
                        "Here is the market:\n"
                        f"{json.dumps(user_prompt, ensure_ascii=False)}"
                    ),
                },
            ],
            temperature=0.1,
        )

        text = resp.choices[0].message.content or ""
        # The model might wrap JSON in backticks; strip them.
        text = text.strip().strip("`")

        data = json.loads(text)

        raw_key = str(data.get("event_key", "")).strip()
        if not raw_key:
            raise ValueError("Missing event_key in model response")

        # Normalize whatever the model gave into slug form.
        normalized = _slugify(raw_key)

        return {
            "event_key": normalized,
            "raw_event_key": raw_key,
            "debug": {
                "short_explanation": data.get("short_explanation", ""),
            },
        }

    except Exception as e:
        # Any error: fall back to deterministic slug
        return {
            "event_key": fallback,
            "raw_event_key": fallback,
            "debug": {
                "reason": "llm_error_fallback",
                "error": str(e),
            },
        }
