"""Optional, one-message study comparisons. No account, service or database reads."""

import hashlib
import json
import os
from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import Field, StrictInt, model_validator

from .schemas import Input
from .study_math import diary_scores, lookup_coursework

FILE = Path(__file__).with_name("study_weights.json")
DIGEST = "80668ad4a58bc55d0e7f7f1caf66802be635586d37856cff33cad560b13bb9b0"


class Ratings(Input):
    kind: Literal["ratings"]
    ratings: list[Annotated[StrictInt, Field(ge=0, le=4)]] = Field(
        min_length=1, max_length=7
    )


class Coursework(Input):
    kind: Literal["coursework"]
    days_until_due: StrictInt = Field(ge=7, le=7)
    submitted: StrictInt = Field(ge=1, le=10000)
    on_time: StrictInt = Field(ge=0, le=10000)

    @model_validator(mode="after")
    def possible(self) -> Self:
        if self.on_time > self.submitted:
            raise ValueError("More on-time submissions than attempts")
        return self


class Comparison(Input):
    status: Literal["matched", "unsupported", "unavailable"]
    version: Literal["study-v1"] | None = None
    models: str | None = None
    explanation: str
    tip: str | None = None


def weights() -> dict | None:
    # The daily stack mounts only the small, non-executable export.
    if os.getenv("LIFESYNC_STUDY_MODELS") != "1":
        return None
    try:
        payload = FILE.read_bytes().replace(b"\r\n", b"\n")
    except OSError:
        return None
    if hashlib.sha256(payload).hexdigest() != DIGEST:
        return None
    return json.loads(payload)


def compare(history: Ratings | Coursework | None) -> Comparison | None:
    if history is None:
        return None
    data = weights()
    if data is None:
        return Comparison(
            status="unavailable",
            explanation="Study models are unavailable. No comparison was used.",
        )
    if isinstance(history, Ratings):
        params = data["diary"]
        linear, smooth = diary_scores(params, history.ratings)
        # Smoothing is primary. The regression can flag a disagreement, never override it.
        if max(linear, smooth) < params["mean"]:
            direction = "Both estimates were below the study average."
            tip = "Start with one worked example. Close it and repeat the first step from memory before moving on."
        elif min(linear, smooth) > params["mean"]:
            direction = "Both estimates were above the study average."
            tip = "Try one practice question without notes, then check the answer and correct one gap."
        else:
            direction = "The models gave mixed signals."
            tip = "Try a short self-check first. Review one missed idea before deciding what to practice next."
        return Comparison(
            status="matched",
            version=data["version"],
            models="Flueckiger · Linear regression + EWMA",
            tip=tip,
            explanation=f"{direction} The models compare next-day learning ratings on a 0–4 scale using your {len(history.ratings)} past ratings. This is an experimental study comparison, not a measure of ability.",
        )
    course = data["coursework"]
    match = lookup_coursework(course, history.on_time, history.submitted)
    if not match:
        return Comparison(
            status="unsupported",
            explanation="Too few matching coursework records for this history. No comparison was used.",
        )
    count, estimate = match
    lower = estimate < course["mean"]
    return Comparison(
        status="matched",
        version=data["version"],
        models="Open University · Decision tree",
        tip=(
            "Set an early checkpoint for a rough draft. Keep the last study session for checking the submission requirements."
            if lower
            else "Keep a final review slot. Check the rubric, file format and upload receipt."
        ),
        explanation=(
            f"The model’s average on-time estimate for {count:,} matching tutor-marked submissions was "
            f"{'below' if lower else 'at or above'} the study reference. Only recorded submissions were included. "
            "This does not predict your chance of finishing."
        ),
    )
