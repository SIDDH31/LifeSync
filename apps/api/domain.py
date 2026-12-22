"""Pure measurement, timer and planning rules."""

from calendar import monthrange
from datetime import timedelta
from statistics import fmean

from .schemas import Counts


def session(row):
    row = row.copy()
    expired = row.pop("expired")
    discarded = row.pop("discarded")
    for key in ("timer", "confirmed"):
        if row[key] is not None:
            row[key] = [{"starts_at": r.lower, "ends_at": r.upper} for r in row[key]]
    if expired and not row["stopped_at"]:
        if row["running_since"]:
            row["timer"].append(
                {"starts_at": row["running_since"], "ends_at": row["cutoff_at"]}
            )
        row.update(stopped_at=row["cutoff_at"], running_since=None)
    if discarded:
        state = "discarded"
    elif row["confirmed"] is not None:
        state = "confirmed"
    elif row["stopped_at"]:
        state = "pending"
    else:
        state = "running" if row["running_since"] else "paused"
    return dict(row, state=state)


def habit_streak(day, statuses):
    """An unanswered today may continue yesterday's streak, capped at 30."""
    offset = int(day not in statuses)
    for length in range(30):
        if (
            offset + length >= day.toordinal()
            or statuses.get(day - timedelta(days=offset + length)) != "done"
        ):
            return length
    return 30


def bounds(day, period):
    if period == "week":
        monday = day - timedelta(days=day.weekday())
        return monday, monday + timedelta(days=6)
    if period == "month":
        return day.replace(day=1), day.replace(day=monthrange(day.year, day.month)[1])
    return day, day


def totals(days):
    def ratio(a, b):
        return a / b if b else None

    c = {key: sum(d[key] for d in days) for key in Counts.model_fields}
    focus = [d["focus_minutes"] for d in days if d["focus_minutes"] is not None]
    sleep = [d["sleep_minutes"] for d in days if d["sleep_minutes"] is not None]
    yes = c["completed"]
    resolved = yes + c["missed"]
    eligible = resolved + c["unresolved"]
    return dict(
        **c,
        focus_minutes=round(sum(focus), 1) if focus else None,
        focus_days=len(focus),
        confirmation_coverage=ratio(
            c["reviewed"], c["reviewed"] + c["awaiting_review"]
        ),
        follow_through=ratio(yes, resolved),
        outcome_coverage=ratio(resolved, eligible),
        possible_low=ratio(yes, eligible),
        possible_high=ratio(yes + c["unresolved"], eligible),
        habit_adherence=ratio(c["done"], c["done"] + c["habit_missed"]),
        sleep_days=len(sleep),
        mean_sleep_minutes=fmean(sleep) if sleep else None,
    )


def guidance(target, row):
    """Explain a deterministic next step using only the original window."""
    if target == "focus":
        budget = row["budget_minutes"]
        if budget > 30:
            return f"With {budget} minutes planned, pick a halfway point to check progress."
        return f"For this {budget}-minute window, choose one small, concrete step."
    remaining = int((row["cutoff_at"] - row["committed_at"]).total_seconds() // 60)
    if remaining < 60:
        return "You committed in the last hour of the day. Check whether the next step fits before midnight."
    return "This commitment ends at local midnight. Reserve a block in your planner before then."
