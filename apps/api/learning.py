"""Conservative, walk-forward adaptation. No mutable profile or cross-owner cache."""

from collections import defaultdict
from datetime import date, timedelta
from math import comb, cos, fsum, sin, tau
from statistics import fmean
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

# Number of comparisons in a single ranking refresh: 24 focus hours, seven
# weekdays and 24 proposed hours. Repeated looks are not independent trials.
FAMILY = 24 + 7 + 24
# Shares and squared errors are in [0, 1]. Ignore roundoff at both comparisons.
TIE_TOLERANCE = 1e-12
KEYS = {"focus": "hours", "completion": "weekdays", "feedback": "feedback"}


def sign_tail(wins, losses):
    """One-sided exact sign tail, ignoring ties. Called on days, never task rows."""
    n = wins + losses
    return sum(comb(n, k) for k in range(wins, n + 1)) / (1 << n)


class Evidence(BaseModel):
    signal: Literal["focus", "completion", "feedback"]
    bucket: int
    days: int
    mean: float
    compared: int
    loss: float | None
    baseline: float | None
    enabled: bool


def evaluate(rows):
    """Predict each day's bucket mean from labels available *before* that day."""
    output = []
    for signal in KEYS:
        sample = [r for r in rows if r["signal"] == signal and r["known"] >= r["day"]]
        sample.sort(key=lambda r: (r["day"], r["bucket"]))
        by_day = defaultdict(list)
        for r in sample:
            by_day[r["day"], r["bucket"]].append(r)
        # Treat all observations from an hour on one day as one evaluation unit.
        ready = sorted(
            (max(r["known"] for r in group), day, b, fmean(r["value"] for r in group))
            for (day, b), group in by_day.items()
        )
        prior = defaultdict(list)
        actual = defaultdict(list)
        pairs = defaultdict(list)
        population = []
        index = 0
        for (day, b), group in by_day.items():
            while index < len(ready) and ready[index][0] < day:
                _, _, bucket, value = ready[index]
                prior[bucket].append(value)
                population.append(value)
                index += 1
            y = fmean(r["value"] for r in group)
            actual[b].append(y)
            if not prior[b] or len(prior) < 2:
                continue
            base = fmean(population)
            # One observation at the neutral mean shrinks sparse buckets toward it.
            prediction = (fsum(prior[b]) + base) / (len(prior[b]) + 1)
            if prediction - base > TIE_TOLERANCE:
                pairs[b].append(((prediction - y) ** 2, (base - y) ** 2))
        for b, values in sorted(actual.items()):
            results = pairs[b]
            wins = sum(q - p > TIE_TOLERANCE for p, q in results)
            losses = sum(p - q > TIE_TOLERANCE for p, q in results)
            loss = fmean(p for p, _ in results) if results else None
            baseline = fmean(q for _, q in results) if results else None
            enabled = bool(
                results
                and baseline - loss > TIE_TOLERANCE
                and sign_tail(wins, losses) * FAMILY <= 0.05
                and fmean(values) - fmean(r[3] for r in ready) > TIE_TOLERANCE
            )
            output.append(
                Evidence(
                    signal=signal,
                    bucket=b,
                    days=len(values),
                    mean=fmean(values),
                    compared=len(results),
                    loss=loss,
                    baseline=baseline,
                    enabled=enabled,
                )
            )
    return output


def signals(evidence):
    result = {key: [] for key in KEYS.values()}
    for e in evidence:
        if e.enabled:
            result[KEYS[e.signal]].append(e.bucket)
    return result


class Drift(BaseModel):
    target: str
    feature: str
    pairs: int
    change: float | None
    alert: bool


def drift(rows, today: date):
    """Pair the last eight completed weeks with the previous eight by weekday."""
    result = []
    for target in ("completion", "focus"):
        by_day = defaultdict(list)
        for r in rows:
            if (
                r["target"] == target
                and today - timedelta(days=112) <= r["day"] < today
            ):
                by_day[r["day"]].append(r)
        for field in ("hour_sin", "hour_cos", "minutes", "missing_duration"):

            def feature(r, name=field):
                if name == "minutes":
                    return r["budget_minutes"]
                if name == "missing_duration":
                    return float(r["budget_minutes"] is None)
                return (sin if name == "hour_sin" else cos)(tau * r["local_hour"] / 24)

            means = {}
            for day, group in by_day.items():
                values = [feature(r) for r in group if feature(r) is not None]
                if values:
                    means[day] = fmean(values)
            deltas = [
                value - means[day - timedelta(days=56)]
                for day, value in means.items()
                if day - timedelta(days=56) in means
                and day >= today - timedelta(days=56)
            ]
            pos = sum(d > 1e-10 for d in deltas)
            neg = sum(d < -1e-10 for d in deltas)
            result.append(
                Drift(
                    target=target,
                    feature=field,
                    pairs=len(deltas),
                    change=fmean(deltas) if deltas else None,
                    alert=2 * 8 * sign_tail(max(pos, neg), min(pos, neg)) <= 0.05,
                )
            )
    return result


class Association(BaseModel):
    name: str
    first: float
    second: float
    n_first: int
    n_second: int


class HabitAssociation(Association):
    id: UUID


class Postponement(BaseModel):
    id: UUID
    title: str
    days: int


class Reviews(BaseModel):
    accepted: int
    edited: int
    dismissed: int
    released: int
    helpful: int
    unhelpful: int


class HabitPrompt(BaseModel):
    id: UUID
    name: str
    done: int
    missed: int


class LearningReport(BaseModel):
    adaptive: bool
    habit_prompt: HabitPrompt | None = None
    since: date | None = None
    evidence: list[Evidence] = []
    drift: list[Drift] = []
    habits: list[HabitAssociation] = []
    focus: Association | None = None
    deferred: list[Postponement] = []
    reviews: Reviews | None = None


def report(repo):
    scope = repo.one(
        "SELECT today,(since AT TIME ZONE zone)::date AS since FROM learning_scope"
    )
    if not scope:
        return LearningReport(adaptive=False)
    return LearningReport(
        adaptive=True,
        since=scope["since"],
        evidence=repo.evidence(),
        drift=drift(repo.decision_features(), scope["today"]),
        **repo.associations(),
    )
