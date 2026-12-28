"""Opt-in Workers AI transport. No account records, history or study attachments."""

import json
import os
import re
from collections.abc import Callable

import httpx

from .coach import Outline, Reply, _ask, _schema, _system


def configured() -> bool:
    return (
        os.getenv("LIFESYNC_CLOUD_FREE_CONFIRMED") == "1"
        and bool(re.fullmatch("[0-9a-f]{32}", os.getenv("LIFESYNC_CF_ACCOUNT", "")))
        and bool(os.getenv("LIFESYNC_CF_TOKEN", "").strip())
    )


def generate(
    message: str, *, planning: bool, consent: bool, reserve: Callable[[], bool]
) -> Reply:
    """Only the current, explicitly approved text may leave LifeSync."""
    unavailable = Reply(source="unavailable")
    if (
        not consent
        or not message.strip()
        or len(message) > 2000
        or not configured()
        or not reserve()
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
