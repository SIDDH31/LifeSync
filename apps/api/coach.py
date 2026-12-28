"""Private local drafting only. The model has no tools or account access."""

import json
import os
from threading import BoundedSemaphore
from typing import Literal

import httpx
from pydantic import Field, StrictBool

from . import study
from .schemas import Input, StepDraft, text_field

_slot = BoundedSemaphore(1)


class Chat(Input):
    cloud_consent: StrictBool = False
    message: text_field(2000)
    mode: Literal["plan", "ask"] = "plan"
    context: text_field(1000) | None = None
    study_history: study.Ratings | study.Coursework | None = None


class Outline(Input):
    title: text_field(120)
    steps: list[StepDraft] = Field(min_length=1, max_length=6)


CloudFailure = Literal["limit", "timeout", "truncated", "invalid", "provider"]


class Reply(Input):
    cloud_failure: CloudFailure | None = None
    source: Literal["local_ai", "cloud_ai", "unavailable"]
    outline: Outline | None = None
    answer: text_field(2400) | None = None
    comparison: study.Comparison | None = None


# Keep grammar simple and validate every decoded field with the goal contract.
_schema = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "steps": {
            "type": "array",
            "minItems": 1,
            "maxItems": 6,
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "criterion": {"type": "string"},
                    "minutes": {"type": "integer"},
                },
                "required": ["title", "criterion", "minutes"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["title", "steps"],
    "additionalProperties": False,
}
_planning_guidance = (
    " Interpret informal spelling in context. For a reading goal, name the book, "
    "give a repeatable reading pace and a practical exercise tied to the subject. "
    "Use supplied time limits. Never invent a table of contents, length or progress."
)
_system = (
    "You are Planify, a practical planning assistant for everyday life, study and work. "
    "Plan only the goal in the user messages. "
    "Later corrections override earlier ones. Return JSON with a short goal title and steps. "
    "Give 3 to 5 ordered actions specific to the subject. Preserve explicit tasks and skip completed work. "
    "Each step needs a short title, criterion explaining HOW to do it and what result to check "
    "in one concise sentence, and realistic integer minutes from 5 to 240 within the stated budget. "
    "Do not request secrets, make purchases, schedule dates, or claim any task has been done."
    + _planning_guidance
)
_ask = (
    "You are Planify, LifeSync's planning assistant. Answer the last question directly "
    "in at most 150 words of plain text. For planning questions give a short schedule. Use the previous draft if relevant. Explain "
    "how to do the work with a concrete example. Ask one question if unclear. "
    "Never request secrets or claim to have saved, scheduled or performed actions."
    + _planning_guidance
)


def draft(chat: Chat) -> Reply:
    comparison = study.compare(chat.study_history)
    unavailable = Reply(source="unavailable", comparison=comparison)
    if os.environ.get("LIFESYNC_LOCAL_COACH") != "1" or not _slot.acquire(
        blocking=False
    ):
        return unavailable
    try:
        planning = chat.mode == "plan"
        instructions = _system if planning else _ask
        if comparison and comparison.tip:
            instructions += (
                " For a relevant study goal, work this optional strategy into the answer "
                "within the user's time limit. Skip it for unrelated goals. Never claim a "
                "personal forecast or mention a score. " + comparison.tip
            )
        messages = [{"role": "system", "content": instructions}]
        if chat.context:
            messages.append(
                {
                    "role": "user",
                    "content": "Previous draft or reply for reference only:\n"
                    + chat.context,
                }
            )
        messages.append({"role": "user", "content": chat.message})
        payload = {
            "messages": messages,
            "temperature": 0.1,
            "max_tokens": 650 if planning else 320,
        }
        if planning:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "plan", "schema": _schema},
            }
        with httpx.Client(
            timeout=httpx.Timeout(85, connect=3), trust_env=False
        ) as client:
            response = client.post(
                "http://coach:8080/v1/chat/completions",
                json=payload,
            )
            response.raise_for_status()
            raw = response.json()["choices"][0]["message"]["content"]
            if not planning:
                return Reply(source="local_ai", answer=raw, comparison=comparison)
            outline = Outline.model_validate(json.loads(raw))
            return Reply(source="local_ai", outline=outline, comparison=comparison)
    except (
        httpx.HTTPError,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        RecursionError,
    ):
        return unavailable
    finally:
        _slot.release()
