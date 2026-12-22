"""Owner-scoped preview, batch review and explicit release of scheduled blocks."""

from datetime import date, timedelta
from hmac import compare_digest
from typing import Literal, Self
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import AwareDatetime, Field, StrictBool, model_validator

from .common import Failure
from .scheduling import Calendar, midnight, schedule
from .schemas import Input, Interval, Unplaced


class Selection(Input):
    personalized: StrictBool = True
    start: date
    days: Literal[1, 7]
    task_ids: list[UUID] = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def unique(self) -> Self:
        if len(set(self.task_ids)) != len(self.task_ids):
            raise ValueError("Select each task only once")
        return self


class Placement(Input):
    task_id: UUID
    starts_at: AwareDatetime


class Proof(Input):
    selection: Selection
    adjusted: StrictBool
    original: list[Placement] = Field(max_length=50)
    signature: str = Field(pattern="^[a-f0-9]{64}$")


class Decision(Input):
    proof: Proof
    selected: list[Placement] = Field(max_length=50)


class Block(Interval):
    task_id: UUID


class Booking(Block):
    rating: Literal["helpful", "unhelpful"] | None
    id: UUID
    proposed_start: AwareDatetime
    response: Literal["accepted", "edited"]
    conflict: bool


class Offer(Block):
    reasons: list[str]


class Comparison(Input):
    scheduled: int
    minutes: int
    peak_minutes: int
    objective: int


class Preview(Input):
    proof: Proof
    zone: str
    status: Literal["optimal", "feasible", "priority_fallback", "empty"]
    baseline: Comparison
    result: Comparison
    suggestions: list[Offer]
    unplaced: list[Unplaced]


class Planner:
    def __init__(self, api, selection, *, preview=True):
        self.api = api
        self.selection = selection
        repo = api.repo
        clock = repo.calendar()
        prefs = repo.settings()
        if not 0 <= (selection.start - clock["today"]).days <= 366:
            raise Failure(422, "invalid_date", "Start today or within the next year")
        try:
            zone = ZoneInfo(prefs["zone"])
        except (ValueError, ZoneInfoNotFoundError) as exc:
            raise Failure(
                422, "invalid_zone", "Choose a supported IANA time zone in settings"
            ) from exc
        boundary = timedelta(hours=1)
        owner = repo.owner()
        adapt = (
            selection.personalized
            and owner["adaptive"]
            and prefs["preferred_start"] is not None
        )
        tasks, inputs = repo.plan_inputs(
            selection.task_ids,
            midnight(selection.start, zone) - boundary,
            midnight(selection.start + timedelta(days=selection.days), zone) + boundary,
            adapt,
        )
        if len(tasks) != len(selection.task_ids):
            raise Failure(404, "not_found", "Record not found")
        self.tasks = {t["id"]: t for t in tasks}
        self.cal = Calendar(
            selection.start,
            selection.days,
            clock["instant"],
            prefs,
            **inputs,
            preview=preview,
        )
        # Bind every input to this user and plan. Wall time is rechecked separately on save.
        self.snapshot = [
            owner["user_id"],
            owner["_rev"],
            selection.model_dump(mode="json"),
            prefs,
            tasks,
            inputs,
        ]

    def sign(self, original, adjusted):
        return self.api.tag(
            [*self.snapshot, adjusted, [p.model_dump(mode="json") for p in original]]
        )[1:-1]

    def preview(self):
        result = schedule(self.cal, self.tasks.values())
        original = [
            Placement(task_id=x["task_id"], starts_at=x["starts_at"])
            for x in result["suggestions"]
        ]
        adjusted = result.pop("adjusted")
        proof = Proof(
            selection=self.selection,
            original=original,
            adjusted=adjusted,
            signature=self.sign(original, adjusted),
        )
        return Preview(**result, proof=proof, zone=self.cal.zone.key)

    def apply(self, decision):
        proof = decision.proof
        if not compare_digest(
            proof.signature, self.sign(proof.original, proof.adjusted)
        ):
            raise Failure(
                412, "stale", "Your calendar or tasks changed. Generate a new preview."
            )
        offered = {p.task_id: p.starts_at for p in proof.original}
        chosen = {p.task_id: p.starts_at for p in decision.selected}
        if not offered or not chosen.keys() <= offered.keys():
            raise Failure(422, "invalid_plan", "Only suggested tasks may be scheduled")
        try:
            self.cal.manual(self.tasks, decision.selected)
        except ValueError as exc:
            raise Failure(422, "invalid_plan", str(exc)) from exc
        for tid, original in offered.items():
            start = chosen.get(tid, original)
            response = (
                "dismissed"
                if tid not in chosen
                else ("accepted" if start == original else "edited")
            )
            self.api.repo.record_plan(
                self.tasks[tid], original, start, response, proof.adjusted
            )


def decide(api, data):
    key, body, replay = api.retry_key("plans", data)
    if replay:
        return
    Planner(api, data.proof.selection, preview=False).apply(data)
    api.repo.remember(key, body, uuid4())


def release(api, item):
    row = api.read("scheduled", item)
    api.check(row)
    if row["starts_at"] <= api.repo.calendar()["instant"]:
        raise Failure(409, "started", "Only a future block can be released")
    api.repo.release(item)


def today(api, items):
    """Keep the small GET response in sync with the interactive planner."""
    selection = Selection(
        start=api.repo.calendar()["today"], days=1, task_ids=list(dict.fromkeys(items))
    )
    planner = Planner(api, selection)
    plan = planner.preview()
    suggestions = []
    for item in plan.suggestions:
        reason = "deadline" if planner.tasks[item.task_id]["due_at"] else "availability"
        if "Within preferred hours" in item.reasons:
            reason = "preferred_time"
        suggestions.append(
            {
                "task_id": item.task_id,
                "starts_at": item.starts_at,
                "ends_at": item.ends_at,
                "reason": reason,
                "reasons": item.reasons,
            }
        )
    return {
        "local_date": selection.start,
        "zone": plan.zone,
        "suggestions": suggestions,
        "unplaced": plan.unplaced,
    }
