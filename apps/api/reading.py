"""Ground cloud reading schedules without looking up or storing user text."""

import re

from .coach import Outline, Reply


def wants_schedule(message: str, planning: bool) -> bool:
    return bool(
        (
            _ai_engineering(message)
            or re.search(
                r"\b(?:books?|textbooks?|novels?|chapters?|pages?|e-?books?)\b",
                message,
                re.I,
            )
        )
        and re.search(
            r"\b(?:read(?:ing)?|finish(?:ing)?|study(?:ing)?|work through)\b",
            message,
            re.I,
        )
        and (
            planning
            or re.search(
                r"\b(?:plan|schedule|pace|how (?:to|can i|do i|should i) (?:start |begin )?(?:read|finish|study)|routine|timetable|strategy)\b",
                message,
                re.I,
            )
        )
    )


def _ai_engineering(message: str) -> bool:
    # Bibliographic data and subject areas from https://github.com/chiphuyen/aie-book
    # The title alone is ambiguous. Require an author or publisher cue.
    return bool(
        re.search(r"\bAI\s+Engineering\b", message, re.I)
        and re.search(r"\b(?:o['’ ]?reille?y|chip\s+huyen)\b", message, re.I)
    )


def guidance(message: str) -> str:
    note = (
        " Make a starter reading routine, one step per session. Use the title in a step. "
        "Never supply an author, publisher, numbered chapters, page ranges or an assumed book length. "
        "Use the reader's own copy to choose sections. Include a timed reading session, "
        "one specific worked exercise and a check from memory. Tell the reader how to "
        "measure their pace and repeat the cycle. Use short plain text fields without Markdown. "
        "When no budget is given suggest 10 to 30 minutes per session."
    )
    if _ai_engineering(message):
        note += (
            " The intended book is AI Engineering by Chip Huyen. O'Reilly is the publisher. "
            "Use AI Engineering in the first step. Connect the sessions through a single "
            "foundation model application. Include a concrete prompt experiment with "
            "test questions and an evaluation criterion for comparing replies."
        )
    return note


_quantity = re.compile(
    r"\b(?:(?:chapters?|ch\.?|pages?|pp?\.)\s*#?\s*\d+(?:\s*[-–—]\s*\d+)?|\d+\s+(?:pages?|chapters?))\b",
    re.I,
)


def reply(message: str, outline: Outline, planning: bool) -> Reply:
    lines = [s.title + " " + s.criterion for s in outline.steps]
    text = "\n".join([outline.title, *lines])
    # A grammatical response can still invent a table of contents.
    if set(_quantity.findall(text.casefold())) - set(
        _quantity.findall(message.casefold())
    ):
        raise ValueError("Unsupported reading quantity")
    heading = outline.title
    if _ai_engineering(message):
        if re.search(
            r"\bby\s+(?:[\w.]+\s+){0,3}o['’ ]?reille?y\b", text, re.I
        ) or not re.search(
            r"\b(?:prompts?|evalua\w*|chatbots?|LLMs?|foundation models?)\b",
            "\n".join(lines),
            re.I,
        ):
            raise ValueError("Unverified attribution or missing subject practice")
        heading = "Assuming you mean AI Engineering by Chip Huyen (O’Reilly)."
    if planning:
        return Reply(source="cloud_ai", outline=outline)
    sessions = [
        f"{i}. {s.title} ({s.minutes} min)\n{s.criterion}"
        for i, s in enumerate(outline.steps, 1)
    ]
    return Reply(source="cloud_ai", answer="\n\n".join([heading, *sessions]))
