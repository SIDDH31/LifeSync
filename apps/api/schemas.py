"""Public contracts. All ownership, timestamps of actions and IDs are server assigned."""

import itertools
from datetime import date, time
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StrictBool,
    StrictInt,
    StringConstraints,
    model_validator,
)


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


def text_field(size):
    return Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, min_length=1, max_length=size, pattern=r"^[^\x00]+$"
        ),
    ]


def local_time(value: time):
    if value.tzinfo:
        raise ValueError("Local time required")
    return value


Clock = Annotated[time, AfterValidator(local_time)]
Zone = text_field(80)
Budget = Annotated[StrictInt, Field(ge=1, le=1440)]
Minutes = Annotated[StrictInt, Field(ge=0, le=1440)]
Rating = Annotated[StrictInt, Field(ge=1, le=5)]
Priority = Annotated[StrictInt, Field(ge=1, le=3)]
Title = text_field(200)
Name = text_field(100)
Retention = Annotated[StrictInt, Field(ge=1, le=36500)]


class OAuthStart(Input):
    zone: Zone


class OAuthRedirect(BaseModel):
    url: str


class Login(Input):
    email: EmailStr


class Registration(Login):
    zone: Zone


class Verify(Input):
    code: str = Field(pattern=r"^[0-9]{6,10}$", repr=False)


class Browser(BaseModel):
    csrf_token: str
    authenticated: bool


class Challenge(BaseModel):
    status: Literal["requested"] = "requested"


class ProfileEdit(Input):
    display_name: text_field(80) | None


class Profile(ProfileEdit):
    study_models: bool = False
    cloud_coach: bool = False
    user_id: UUID
    created_at: AwareDatetime
    ml_consent: bool
    adaptive: bool


class Consent(Input):
    granted: StrictBool
    adaptive: StrictBool = False

    @model_validator(mode="after")
    def valid(self) -> Self:
        if self.adaptive and not self.granted:
            raise ValueError("Personalization needs consent")
        return self


class ResetHistory(Input):
    confirmation: Literal["RESET"]


class Preferences(Input):
    zone: Zone
    break_minutes: Annotated[StrictInt, Field(ge=0, le=60)] = 5
    daily_limit: Budget = 480
    strict_hours: StrictBool = False
    preferred_start: Clock | None = None
    preferred_end: Clock | None = None
    retention_days: Retention | None = None

    @model_validator(mode="after")
    def paired(self) -> Self:
        a, b = self.preferred_start, self.preferred_end
        if self.strict_hours and a is None:
            raise ValueError("Restricted hours require a preferred range")
        if (a is None) != (b is None) or a is not None and a >= b:
            raise ValueError("Provide an ordered preferred time range")
        return self


class Edit(Input):
    @model_validator(mode="after")
    def validate_changes(self) -> Self:
        if not self.model_fields_set or any(
            getattr(self, k) is None
            for k in self.model_fields_set & {"name", "title", "priority", "difficulty"}
        ):
            raise ValueError("Expected changes")
        return self


class TaskCreate(Input):
    title: Title
    difficulty: Priority = 2
    priority: Priority = 2
    block_minutes: Budget | None = None
    due_at: AwareDatetime | None = None


class TaskEdit(Edit):
    title: Title | None = None
    difficulty: Priority | None = None
    priority: Priority | None = None
    block_minutes: Budget | None = None
    due_at: AwareDatetime | None = None


class Task(TaskCreate):
    id: UUID
    created_at: AwareDatetime
    state: Literal["open", "completed", "deferred", "cancelled"]


class TaskEvent(Input):
    action: Literal["complete", "reopen", "defer", "cancel"]


class GoalBrief(Input):
    title: text_field(120)
    starting_point: Annotated[
        str,
        StringConstraints(strip_whitespace=True, max_length=300, pattern=r"^[^\x00]*$"),
    ] = ""
    deadline: date
    weekly_minutes: Annotated[StrictInt, Field(ge=5, le=10080)]
    source: Literal["rules", "local_ai", "cloud_ai", "custom"]


class StepDraft(Input):
    title: Title
    criterion: text_field(240)
    minutes: Annotated[StrictInt, Field(ge=5, le=240)]


class GoalCreate(GoalBrief):
    steps: list[StepDraft] = Field(min_length=1, max_length=12)


class GoalStep(Input):
    task_id: UUID | None
    criterion: text_field(240)


class Goal(GoalBrief):
    id: UUID
    created_at: AwareDatetime
    steps: list[GoalStep]


class Commit(Input):
    task_id: UUID


class Correction(Input):
    outcome: Literal["yes", "no", "withdrawn"]


class Commitment(Commit):
    id: UUID
    committed_at: AwareDatetime
    local_date: date
    cutoff_at: AwareDatetime
    zone: str
    state: Literal[
        "open", "completed", "deferred", "withdrawn", "yes", "no", "unresolved"
    ]


class HabitCreate(Input):
    name: Name
    started: date


class HabitEdit(Edit):
    name: Name | None = None
    archived: date | None = None


class Habit(HabitCreate):
    id: UUID
    archived: date | None


class HabitStatus(Input):
    status: Literal["done", "missed", "skipped"]


class HabitLog(HabitStatus):
    local_date: date
    zone: str


class HabitActivity(Input):
    id: UUID
    log: HabitLog | None
    etag: str | None
    streak: int = Field(ge=0, le=30)


class Daily(Input):
    sleep_minutes: Minutes | None = None
    mood: Rating | None = None
    energy: Rating | None = None
    activity_minutes: Minutes | None = None

    @model_validator(mode="after")
    def answered(self) -> Self:
        if all(v is None for v in self.model_dump().values()):
            raise ValueError("At least one answer required")
        return self


class Entry(Daily):
    local_date: date
    zone: str


class Start(Input):
    task_id: UUID | None = None
    budget_minutes: Budget


class Action(Input):
    action: Literal["pause", "resume", "stop"]


class Interval(Input):
    starts_at: AwareDatetime
    ends_at: AwareDatetime

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.starts_at >= self.ends_at:
            raise ValueError("Empty interval")
        return self


class Review(Input):
    discard: StrictBool = False
    intervals: list[Interval] | None = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def disjoint(self) -> Self:
        if self.discard and self.intervals is not None:
            raise ValueError("Cannot discard and confirm")
        spans = sorted(self.intervals or [], key=lambda x: x.starts_at)
        if any(a.ends_at > b.starts_at for a, b in itertools.pairwise(spans)):
            raise ValueError("Intervals overlap")
        return self


class Session(Start):
    id: UUID
    zone: str
    started_at: AwareDatetime
    cutoff_at: AwareDatetime
    running_since: AwareDatetime | None
    stopped_at: AwareDatetime | None
    reviewed_at: AwareDatetime | None
    state: Literal["running", "paused", "pending", "confirmed", "discarded"]
    timer: list[Interval]
    confirmed: list[Interval] | None


class WindowCreate(Interval):
    kind: Literal["available", "busy"]


class Window(WindowCreate):
    id: UUID


class ForecastFeedback(Input):
    rating: Literal["helpful", "unhelpful"] | None


class FocusHour(BaseModel):
    hour: int
    reviewed: int
    pending: int
    planned: int
    minutes: float | None
    share: float | None


class Reliability(BaseModel):
    target: Literal["focus", "completion"]
    revision: str
    issued: int
    observed: int
    loss: float | None
    baseline_loss: float | None


class Patterns(BaseModel):
    hours: list[FocusHour]
    versions: list[Reliability]


class Forecast(BaseModel):
    target: Literal["focus", "completion"]
    unit: Literal["minutes", "probability"]
    status: Literal["available", "unavailable"]
    reason: (
        Literal[
            "consent_disabled",
            "no_snapshot",
            "insufficient_history",
            "no_validated_model",
            "invalid_model",
            "low_confidence",
            "inference_failed",
        ]
        | None
    )
    value: float | None
    decided_at: AwareDatetime | None
    horizon_at: AwareDatetime
    version: str | None
    experimental: bool = True
    source: Literal["ml", "rules"]
    guidance: str | None
    factors: list[str]
    support_count: int | None
    validation_error: float | None
    rating: Literal["helpful", "unhelpful"] | None
    issued_at: AwareDatetime | None
    outcome: float | None
    observed_at: AwareDatetime | None


class Suggestion(Interval):
    task_id: UUID
    reason: Literal["deadline", "availability", "preferred_time"]
    reasons: list[str]


class Unplaced(BaseModel):
    task_id: UUID
    reason: Literal[
        "not_open",
        "missing_duration",
        "no_availability",
        "no_fit",
        "deadline_passed",
        "daily_limit",
        "capacity",
        "already_saved",
    ]


class Recommendations(BaseModel):
    local_date: date
    zone: str
    suggestions: list[Suggestion]
    unplaced: list[Unplaced]


class Counts(BaseModel):
    completed: int
    missed: int
    unresolved: int
    withdrawn: int
    live: int
    live_completed: int
    reviewed: int
    awaiting_review: int
    discarded_count: int
    done: int
    habit_missed: int
    skipped: int
    unreported: int


class Day(Counts):
    local_date: date
    focus_minutes: float | None
    mood: int | None
    energy: int | None
    sleep_minutes: int | None
    activity_minutes: int | None


class Totals(Counts):
    focus_minutes: float | None
    focus_days: int
    confirmation_coverage: float | None
    follow_through: float | None
    outcome_coverage: float | None
    possible_low: float | None
    possible_high: float | None
    habit_adherence: float | None
    sleep_days: int
    mean_sleep_minutes: float | None


class Report(BaseModel):
    zone: str
    period: Literal["day", "week", "month"]
    start: date
    through: date
    so_far: bool
    totals: Totals
    days: list[Day]
