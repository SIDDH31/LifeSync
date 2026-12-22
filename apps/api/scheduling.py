"""Personal planning on a UTC minute axis. No database access or writes."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from itertools import groupby
from math import ceil, floor
from zoneinfo import ZoneInfo

from ortools.sat.python import cp_model

MINUTE = timedelta(minutes=1)


@dataclass(frozen=True)
class Slot:
    task: dict
    day: int
    first: int
    last: int  # inclusive latest possible start
    points: int
    reasons: tuple[str, ...]
    adjusted: bool

    @property
    def size(self):
        return self.task["block_minutes"]


@dataclass(frozen=True)
class Pick:
    slot: Slot
    start: int

    @property
    def end(self):
        return self.start + self.slot.size


def runs(values):
    """Inclusive index ranges of equal consecutive values."""
    start = 0
    for value, group in groupby(values):
        end = start + sum(1 for _ in group)
        yield start, end - 1, value
        start = end


def block(mask, lo, hi, value):
    lo = max(0, lo)
    hi = min(len(mask), hi)
    if lo < hi:
        mask[lo:hi] = bytes([value]) * (hi - lo)


def midnight(day: date, zone: ZoneInfo):
    return datetime.combine(day, time.min, zone).astimezone(UTC)


class Calendar:
    """Precompute availability once. Each elapsed minute has its own local wall time."""

    def __init__(
        self, start, days, now, prefs, windows, busy, pins, history, *, preview=True
    ):
        self.zone = ZoneInfo(prefs["zone"])
        self.now = now
        self.start = start
        self.gap = prefs["break_minutes"]
        self.limit = prefs["daily_limit"]
        self.days = days
        self.origin = midnight(start, self.zone)
        edges = [
            self.index(midnight(start + timedelta(days=i), self.zone))
            for i in range(days + 1)
        ]
        minutes = edges[-1]
        self.load = [0] * days
        self.pinned = set()
        self.past = set()
        self.history = history
        free = bytearray(minutes)
        for w in windows:
            if w["kind"] == "available":
                block(
                    free, self.index(w["starts_at"], ceil), self.index(w["ends_at"]), 1
                )
        self.available = any(free)
        for w in windows:
            if w["kind"] == "busy":
                block(
                    free, self.index(w["starts_at"]), self.index(w["ends_at"], ceil), 0
                )
        for pin in pins:
            a = self.index(pin["starts_at"])
            b = self.index(pin["ends_at"], ceil)
            for i in range(days):
                self.load[i] += max(0, min(b, edges[i + 1]) - max(a, edges[i]))
            (self.pinned if pin["ends_at"] > now else self.past).add(pin["task_id"])
        for event in [*pins, *busy]:
            block(
                free,
                self.index(event["starts_at"]) - self.gap,
                self.index(event["ends_at"], ceil) + self.gap,
                0,
            )
        # Leave time to review a proposal. Edits can use any still-future whole minute.
        block(free, 0, self.index(now, ceil) + (2 if preview else 0), 0)
        self.hours = []
        self.outside = [0]
        for i in range(minutes):
            local = self.instant(i).astimezone(self.zone)
            self.hours.append(local.hour)
            preferred = (
                prefs["preferred_start"] is not None
                and prefs["preferred_start"] <= local.time()
                and local.time()
                < prefs["preferred_end"].replace(second=0, microsecond=0)
            )
            self.outside.append(self.outside[-1] + int(not preferred))
            if prefs["strict_hours"] and not preferred:
                free[i] = 0
        self.spans = []
        for d in range(days):
            a, b = edges[d : d + 2]
            for lo, hi, ok in runs(free[a:b]):
                if ok:
                    self.spans.append((d, lo + a, hi + a + 1))

    def index(self, instant, rounding=floor):
        return rounding((instant.astimezone(UTC) - self.origin) / MINUTE)

    def instant(self, i):
        return self.origin + i * MINUTE

    def options(self, task):
        tid = task["id"]
        size = task["block_minutes"]
        due = task["due_at"]
        if task["state"] != "open":
            return [], "not_open"
        if tid in self.pinned:
            return [], "already_saved"
        if not size:
            return [], "missing_duration"
        if due and due <= self.now:
            return [], "deadline_passed"
        if not self.available:
            return [], "no_availability"
        slots = []
        for day, lo, hi in self.spans:
            if self.load[day] + size > self.limit:
                continue
            last = min(hi, self.index(due)) - size if due else hi - size
            if last < lo:
                continue
            points = 180 * task["priority"] - 3 * day
            reasons = [
                "High priority" if task["priority"] == 3 else "Fits your availability"
            ]
            if due:
                days_left = max(0, (due - self.now).days)
                points += max(0, 120 - 20 * days_left) - 8 * day
                reasons.append(
                    "Fits before your commitment cutoff"
                    if task.get("committed")
                    else "Fits by the deadline"
                )
            if tid in self.past:
                points += 25
                reasons.append("Earlier block ended with work still open")
            probability = task.get("probability")
            risk_bonus = round(40 * (1 - probability)) if probability is not None else 0
            if risk_bonus:
                points += risk_bonus
                reasons.append("Earlier ML completion estimate informed task priority")
            weekday = (self.start + timedelta(days=day)).isoweekday()
            stronger_day = weekday in self.history["weekdays"]

            # Split a feasible domain only when a soft preference changes.
            def attributes(t):
                preferred = self.outside[t + size] == self.outside[t]
                return (
                    preferred,
                    preferred
                    and task["difficulty"] == 3
                    and self.hours[t] in self.history["hours"],
                    preferred and self.hours[t] in self.history.get("feedback", []),
                )

            for a, b, (preferred, strong, liked) in runs(
                map(attributes, range(lo, last + 1))
            ):
                why = reasons.copy()
                if preferred:
                    why.append("Within preferred hours")
                if strong:
                    why.append("Demanding task in a stronger historical focus hour")
                if liked:
                    why.append("Times like this received better feedback")
                if preferred and stronger_day:
                    why.append("Higher past follow-through on this weekday")
                slots.append(
                    Slot(
                        task,
                        day,
                        lo + a,
                        lo + b,
                        points
                        + 30 * preferred
                        + 60 * strong
                        + 12 * (preferred and stronger_day)
                        + 10 * liked,
                        tuple(why),
                        bool(
                            risk_bonus
                            or strong
                            or liked
                            or (preferred and stronger_day)
                        ),
                    )
                )
        return slots, (
            "daily_limit" if all(n + size > self.limit for n in self.load) else "no_fit"
        )

    def validate(self, picks):
        load = self.load.copy()
        seen = set()
        previous = None
        for p in sorted(picks, key=lambda p: p.start):
            s = p.slot
            if not s.first <= p.start <= s.last or s.task["id"] in seen:
                raise ValueError("Invalid placement")
            seen.add(s.task["id"])
            if previous is not None and previous + self.gap > p.start:
                raise ValueError("Blocks overlap or leave too little break time")
            previous = p.end
            load[s.day] += s.size
            if load[s.day] > self.limit:
                raise ValueError("Daily workload limit exceeded")

    def manual(self, tasks, placements):
        picks = []
        for change in placements:
            at = change.starts_at.astimezone(UTC)
            t = self.index(at)
            slots, _ = self.options(tasks[change.task_id])
            slot = next((s for s in slots if s.first <= t <= s.last), None)
            if slot is None or self.instant(t) != at or at <= self.now:
                raise ValueError(
                    "Choose a future minute within availability, hours, workload and deadline limits"
                )
            picks.append(Pick(slot, t))
        self.validate(picks)
        return picks


def priority_first(calendar, groups):
    """First fit in priority order, with the exact same hard limits as CP-SAT."""
    occupied = []
    load = calendar.load.copy()
    for slots in groups:
        for s in slots:
            if load[s.day] + s.size > calendar.limit:
                continue
            start = s.first
            for p in occupied:
                if start + s.size + calendar.gap <= p.start:
                    break
                start = max(start, p.end + calendar.gap)
            if start <= s.last:
                occupied.append(Pick(s, start))
                occupied.sort(key=lambda p: p.start)
                load[s.day] += s.size
                break
    return occupied


def metrics(calendar, picks):
    load = calendar.load.copy()
    contexts = set()
    total = 0
    ordered = sorted(picks, key=lambda p: p.start)
    for i, p in enumerate(ordered):
        slot = p.slot
        load[slot.day] += slot.size
        contexts.add((slot.day, slot.task["difficulty"]))
        total += slot.points
        if slot.task["difficulty"] == 3 and (
            i + 1 == len(ordered) or ordered[i + 1].start >= p.end + calendar.gap + 5
        ):
            total += 6
    return {
        "scheduled": len(picks),
        "minutes": sum(p.slot.size for p in picks),
        "peak_minutes": max(load),
        "objective": 10
        * (total - 8 * (len(contexts) - len({day for day, _ in contexts})))
        - max(load),
    }


def optimize(calendar, groups, baseline, seconds):
    model = cp_model.CpModel()
    choices = []
    intervals = []
    rewards = []
    contexts = defaultdict(list)
    loads = [[] for _ in calendar.load]
    # One optional interval per day and score, even when its possible starts are disjoint.
    for slots in groups:
        options = defaultdict(list)
        for s in slots:
            options[s.day, s.points, s.reasons].append(s)
        present = []
        for ranges in options.values():
            s = ranges[0]
            use = model.new_bool_var("use")
            present.append(use)
            begin = model.new_int_var_from_domain(
                cp_model.Domain.from_intervals([(r.first, r.last) for r in ranges]),
                "start",
            )
            extra = 0
            if s.task["difficulty"] == 3:
                extra = model.new_bool_var("extra_recovery")
                model.add(extra <= use)
                rewards.append(6 * extra)
            length = s.size + calendar.gap + 5 * extra
            end = model.new_int_var(0, len(calendar.hours) + calendar.gap + 5, "end")
            intervals.append(
                model.new_optional_interval_var(begin, length, end, use, "work")
            )
            contexts[s.day, s.task["difficulty"]].append(use)
            loads[s.day].append(s.size * use)
            rewards.append(s.points * use)
            choices.append((use, begin, ranges))
        model.add_at_most_one(present)
    model.add_no_overlap(intervals)
    by_day = defaultdict(list)
    for (day, _), used in contexts.items():
        active = model.new_bool_var("context")
        model.add_max_equality(active, used)
        by_day[day].append(active)
        rewards.append(-8 * active)
    # The first difficulty band on a workday requires no switch.
    for bands in by_day.values():
        working = model.new_bool_var("working")
        model.add_max_equality(working, bands)
        rewards.append(8 * working)
    peak = model.new_int_var(0, max([calendar.limit, *calendar.load]), "peak")
    for fixed, terms in zip(calendar.load, loads, strict=True):
        model.add(sum(terms) <= max(0, calendar.limit - fixed))
        model.add(peak >= fixed + sum(terms))
    # Earliest starts break ties without trading away even one objective unit.
    tie = len(calendar.hours) * len(groups) + 1
    delay = []
    for use, begin, _ in choices:
        offset = model.new_int_var(0, len(calendar.hours), "offset")
        model.add(offset == begin).only_enforce_if(use)
        model.add(offset == 0).only_enforce_if(~use)
        delay.append(offset)
    model.maximize((10 * sum(rewards) - peak) * tie - sum(delay))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = seconds
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 42
    status = solver.solve(model)
    if status == cp_model.MODEL_INVALID:
        raise ValueError("Invalid scheduling model")
    if status not in (cp_model.FEASIBLE, cp_model.OPTIMAL):
        return baseline, "priority_fallback"
    picks = []
    for use, begin, ranges in choices:
        if solver.boolean_value(use):
            t = solver.value(begin)
            picks.append(Pick(next(s for s in ranges if s.first <= t <= s.last), t))
    if metrics(calendar, picks)["objective"] < metrics(calendar, baseline)["objective"]:
        return baseline, "priority_fallback"
    return sorted(picks, key=lambda p: p.start), (
        "optimal" if status == cp_model.OPTIMAL else "feasible"
    )


def schedule(calendar, tasks, seconds=1.0):
    ordered = sorted(
        tasks, key=lambda t: (-t["priority"], t["created_at"], str(t["id"]))
    )
    groups = []
    reasons = {}
    for task in ordered:
        slots, reason = calendar.options(task)
        if slots:
            groups.append(slots)
        reasons[task["id"]] = "capacity" if slots else reason
    baseline = priority_first(calendar, groups)
    calendar.validate(baseline)
    picks, status = (
        optimize(calendar, groups, baseline, seconds) if groups else ([], "empty")
    )
    calendar.validate(picks)
    offers = []
    for p in picks:
        tid = p.slot.task["id"]
        del reasons[tid]
        offers.append(
            {
                "task_id": tid,
                "starts_at": calendar.instant(p.start),
                "ends_at": calendar.instant(p.end),
                "reasons": list(p.slot.reasons),
            }
        )
    return {
        "suggestions": offers,
        # Competing slots share capacity. A bonus can displace another task
        # even if the winning placement has no bonus of its own.
        "adjusted": any(s.adjusted for group in groups for s in group),
        "status": status,
        "unplaced": [{"task_id": k, "reason": v} for k, v in reasons.items()],
        "baseline": metrics(calendar, baseline),
        "result": metrics(calendar, picks),
    }
