"""Opt-in Workers AI transport. No account records, history or study attachments."""

import json
import os
import re
from threading import Lock
from time import time

import httpx

from .coach import Outline, Reply, _ask, _schema, _system

_lock = Lock()
_counts: dict[str, int] = {}
_day = -1
_total = 0


def _reserve(subject: str) -> bool:
    """Conservative process-local guard. The provider free plan is the cost boundary."""
    global _day, _total
    with _lock:
        day = int(time() // 86400)
        if day != _day:
            _counts.clear()
            _day, _total = day, 0
        if _total >= 100 or _counts.get(subject, 0) >= 10:
            return False
        _total += 1
        _counts[subject] = _counts.get(subject, 0) + 1
        return True


def configured() -> bool:
    return (
        os.getenv("LIFESYNC_CLOUD_FREE_CONFIRMED") == "1"
        and bool(re.fullmatch("[0-9a-f]{32}", os.getenv("LIFESYNC_CF_ACCOUNT", "")))
        and bool(os.getenv("LIFESYNC_CF_TOKEN", "").strip())
    )


def generate(subject: str, message: str, *, planning: bool, consent: bool) -> Reply:
    """Only the current, explicitly approved text may leave LifeSync."""
    unavailable = Reply(source="unavailable")
    if (
        not consent
        or not subject
        or not message.strip()
        or len(message) > 2000
        or not configured()
        or not _reserve(subject)
    ):
        return unavailable
    instructions = _ask
    if planning:
        instructions = (
            _system
            + " Return only a JSON object matching this schema: "
            + json.dumps(_schema)
        )
    account = os.environ["LIFESYNC_CF_ACCOUNT"]
    url = f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1/chat/completions"
    try:
        with httpx.Client(
            timeout=httpx.Timeout(35, connect=4), trust_env=False
        ) as client:
            response = client.post(
                url,
                headers={"Authorization": "Bearer " + os.environ["LIFESYNC_CF_TOKEN"]},
                json={
                    "model": "@cf/openai/gpt-oss-20b",
                    "messages": [
                        {"role": "system", "content": instructions},
                        {"role": "user", "content": message},
                    ],
                    "max_tokens": 1400 if planning else 750,
                    "reasoning_effort": "low",
                },
            )
            response.raise_for_status()
            choice = response.json()["choices"][0]
            if choice.get("finish_reason") != "stop":
                return unavailable
            content = choice["message"]["content"]
            if planning:
                return Reply(
                    source="cloud_ai", outline=Outline.model_validate_json(content)
                )
            return Reply(source="cloud_ai", answer=content)
    except (
        httpx.HTTPError,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError,
        RecursionError,
    ):
        return unavailable
