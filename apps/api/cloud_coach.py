"""Opt-in Workers AI transport. No account records, history or study attachments."""

import json
import logging
import os
import re
from collections.abc import Callable

import httpx

from . import reading
from .coach import CloudFailure, Outline, Reply, _ask, _schema, _system


def configured() -> bool:
    return (
        os.getenv("LIFESYNC_CLOUD_FREE_CONFIRMED") == "1"
        and bool(re.fullmatch("[0-9a-f]{32}", os.getenv("LIFESYNC_CF_ACCOUNT", "")))
        and bool(os.getenv("LIFESYNC_CF_TOKEN", "").strip())
    )


def _failed(reason: CloudFailure) -> Reply:
    # Provider exceptions can contain the account URL, prompts or generated text.
    logging.getLogger("lifesync").warning(
        json.dumps({"event": "cloud_coach_fallback", "reason": reason})
    )
    return Reply(source="unavailable", cloud_failure=reason)


def _outline(content: str) -> Outline:
    # Allow one Markdown wrapper, never extract snippets from surrounding prose.
    fence = re.fullmatch(
        r"```(?:json)?\s*\n(.*?)\n\s*```", content.strip(), re.I | re.S
    )
    return Outline.model_validate_json(fence[1] if fence else content)


def generate(
    message: str, *, planning: bool, consent: bool, reserve: Callable[[], bool]
) -> Reply:
    """Only the current, explicitly approved text may leave LifeSync."""
    unavailable = Reply(source="unavailable")
    if not consent or not message.strip() or len(message) > 2000 or not configured():
        return unavailable
    if not reserve():
        return _failed("limit")
    reading_schedule = reading.wants_schedule(message, planning)
    instructions = _ask
    if planning or reading_schedule:
        instructions = (
            _system
            + (reading.guidance(message) if reading_schedule else "")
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
                    # Allow room for reasoning as well as the visible answer.
                    "max_tokens": 2048,
                    "reasoning_effort": "low",
                },
            )
            response.raise_for_status()
            choice = response.json()["choices"][0]
            if choice.get("finish_reason") == "length":
                return _failed("truncated")
            if choice.get("finish_reason") != "stop":
                return _failed("invalid")
            content = choice["message"]["content"]
            if not isinstance(content, str) or not content.strip():
                return _failed("invalid")
            if reading_schedule:
                return reading.reply(message, _outline(content), planning)
            if planning:
                return Reply(source="cloud_ai", outline=_outline(content))
            return Reply(source="cloud_ai", answer=content)
    except httpx.TimeoutException:
        return _failed("timeout")
    except httpx.HTTPStatusError as exc:
        return _failed("limit" if exc.response.status_code == 429 else "provider")
    except httpx.HTTPError:
        return _failed("provider")
    except (
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError,
        RecursionError,
    ):
        return _failed("invalid")
