"""Small, data-only personal models. Shared by the private fitter and request path."""

import hashlib
import math
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

Target = Literal["focus", "completion"]
Number = Annotated[float, Field(ge=-1e9, le=1e9)]
Count = Annotated[int, Field(ge=1, le=10_000_000)]
ALGORITHM = {"focus": "ridge", "completion": "logistic"}


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Snapshot(Contract):
    """Only the original SQL snapshot may contribute fields, including during fitting."""

    target: Target
    feature_version: Literal[1]
    decided_at: datetime
    horizon_at: datetime
    weekday: int = Field(ge=1, le=7)
    local_hour: int = Field(ge=0, le=23)
    budget_minutes: int | None = Field(ge=1, le=1440)
    priority: int | None = Field(ge=1, le=3)
    task_age_minutes: float | None = Field(ge=0)
    deadline_minutes: float | None
    open_count: int | None = Field(ge=0)
    prior_count: int = Field(ge=0)
    prior_value: float | None = Field(ge=0, le=1)

    @classmethod
    def from_row(cls, row):
        return cls.model_validate({key: row[key] for key in cls.model_fields})

    @property
    def remaining(self):
        return (
            self.horizon_at.astimezone(UTC) - self.decided_at.astimezone(UTC)
        ).total_seconds() / 60

    @model_validator(mode="after")
    def consistent(self) -> Self:
        if (
            not self.decided_at.tzinfo
            or not self.horizon_at.tzinfo
            or self.remaining <= 0
        ):
            raise ValueError("Invalid horizon")
        if (self.prior_count == 0) != (self.prior_value is None):
            raise ValueError("Inconsistent history")
        if self.target == "focus" and self.budget_minutes != self.remaining:
            raise ValueError("Invalid focus budget")
        if self.target == "completion" and None in (
            self.open_count,
            self.priority,
            self.task_age_minutes,
        ):
            raise ValueError("Missing task inputs")
        return self

    def features(self) -> dict[str, float]:
        # Unknown priority is a distinct category. Missing slack or duration has a flag.
        common = {
            "priority_1": float(self.priority == 1),
            "priority_2": float(self.priority == 2),
            "priority_3": float(self.priority == 3),
            "history": self.prior_value or 0.0,
            "budget": float(self.budget_minutes or 0),
        }
        if self.target == "focus":
            return {
                **common,
                "hour_sin": math.sin(math.tau * self.local_hour / 24),
                "hour_cos": math.cos(math.tau * self.local_hour / 24),
                "day_sin": math.sin(math.tau * self.weekday / 7),
                "day_cos": math.cos(math.tau * self.weekday / 7),
            }
        slack = self.deadline_minutes or 0.0
        return {
            **common,
            "no_budget": float(self.budget_minutes is None),
            "remaining": self.remaining,
            "age": math.log1p(self.task_age_minutes),
            "open": float(self.open_count),
            "slack": math.copysign(math.log1p(abs(slack)), slack),
            "no_deadline": float(self.deadline_minutes is None),
        }


class Policy(Contract):
    """Per-run review criteria. No pilot thresholds are assumed."""

    min_history: Count
    min_fit: Count = Field(ge=2)
    min_band: Count
    max_error: float = Field(gt=0, le=1440)
    min_improvement: float = Field(gt=0, le=1440)


class Evidence(Contract):
    count: int = Field(ge=0, le=10_000_000)
    error: float = Field(ge=0, le=1440)


class Artifact(Contract):
    format: Literal["personal-v1"]
    target: Target
    algorithm: Literal["logistic", "ridge"]
    revision: str = Field(pattern=r"^[a-zA-Z0-9._-]{1,64}$")
    epoch: Count
    through: str
    fit_rows: Count
    policy: Policy
    names: list[str] = Field(max_length=16)
    means: list[Number] = Field(max_length=16)
    scales: list[Annotated[float, Field(ge=1e-12, le=1e9)]] = Field(max_length=16)
    weights: list[Number] = Field(max_length=16)
    intercept: Number
    baseline_loss: float = Field(ge=0, le=1440)
    validation_loss: float = Field(ge=0, le=1440)
    bands: list[Evidence] = Field(min_length=4, max_length=4)

    @model_validator(mode="after")
    def check_layout(self) -> Self:
        if (
            self.algorithm != ALGORITHM[self.target]
            or not datetime.fromisoformat(self.through).tzinfo
        ):
            raise ValueError("Wrong algorithm or cutoff")
        if not self.names or not len(self.names) == len(self.means) == len(
            self.scales
        ) == len(self.weights):
            raise ValueError("Inconsistent parameter dimensions")
        if (
            self.target == "completion"
            and max(
                self.policy.max_error,
                self.baseline_loss,
                self.validation_loss,
                *(b.error for b in self.bands),
            )
            > 1
        ):
            raise ValueError("Invalid probability metrics")
        return self

    def checksum(self, owner):
        # Bind a reviewed record to its account without including identity as a feature.
        return hashlib.sha256(
            (str(owner) + "|" + self.model_dump_json()).encode()
        ).hexdigest()

    def score(self, snapshot: Snapshot):
        features = snapshot.features()
        if self.target != snapshot.target or list(features) != self.names:
            raise ValueError("Feature contract mismatch")
        contributions = {}
        for name, mean, scale, weight in zip(
            self.names, self.means, self.scales, self.weights, strict=True
        ):
            term = (features[name] - mean) / scale * weight
            group = name.split("_")[0] if not name.startswith("no_") else name[3:]
            contributions[group] = contributions.get(group, 0.0) + term
        raw = self.intercept + math.fsum(contributions.values())
        if not math.isfinite(raw):
            raise ValueError("Nonfinite score")
        if self.target == "focus":
            value = snapshot.budget_minutes * min(1.0, max(0.0, raw))
        else:
            # Numerically stable sigmoid.
            small = math.exp(-abs(raw))
            value = 1 / (1 + small) if raw >= 0 else small / (1 + small)
        factors = [
            name + ("+" if amount > 0 else "-")
            for name, amount in sorted(
                contributions.items(), key=lambda pair: -abs(pair[1])
            )
            if abs(amount) > 1e-8
        ]
        return value, factors[:2]


def band(snapshot: Snapshot, value: float) -> int:
    if snapshot.target == "focus":
        return sum(snapshot.budget_minutes > limit for limit in (15, 30, 60))
    return min(3, int(value * 4))


@dataclass(frozen=True)
class Estimate:
    value: float
    factors: list[str]
    support_count: int
    validation_error: float


def infer(row) -> Estimate | str:
    """A refusal is a recorded decision, never a substitute numerical prediction."""
    try:
        if not row["prior_count"]:
            return "insufficient_history"
        if not row["model_id"]:
            return "no_validated_model"
        x = Snapshot.from_row(row)
        model = Artifact.model_validate(row["parameters"])
        if (
            model.checksum(row["user_id"]) != row["checksum"]
            or model.revision != row["revision"]
            or model.epoch != row["data_epoch"]
            or datetime.fromisoformat(model.through) != row["trained_through"]
            or row["trained_through"] >= x.decided_at
        ):
            return "invalid_model"
        policy = model.policy
        if x.prior_count < policy.min_history or model.fit_rows < policy.min_fit:
            return "insufficient_history"
        value, factors = model.score(x)
        evidence = model.bands[band(x, value)]
        if (
            model.baseline_loss - model.validation_loss < policy.min_improvement
            or evidence.count < policy.min_band
            or evidence.error > policy.max_error
        ):
            return "low_confidence"
        return Estimate(value, factors, evidence.count, evidence.error)
    except (ValueError, TypeError, ArithmeticError, KeyError):
        return "invalid_model"
