"""Generate fictional LifeSync event fixtures only. Never use as model evidence."""

import argparse
import json
from datetime import datetime, timedelta, timezone
from random import Random

from acquire import DATA, prepare

ZONE = timezone(timedelta(hours=5, minutes=30))
START = datetime(2026, 1, 5, tzinfo=ZONE)


def bounded(value, low, high):
    return min(high, max(low, round(value)))


def events(seed, users, days):
    """Use deliberately chosen scenarios, not a fitted behavioural distribution."""
    rng = Random(seed)
    for person in range(users):
        preferred = rng.choice([9, 14, 19])
        context = {"is_synthetic": True, "source": "SYNTHETIC_LIFESYNC_V1",
                       "user_id": f"SYNTHETIC-{person}", "zone": "Asia/Kolkata"}
        sleep = rng.randint(360, 540)
        for index in range(days):
            day = START + timedelta(days=index)
            weekend = day.weekday() >= 5
            sleep = bounded(0.6 * sleep + 0.4 * (480 if weekend else 420)
                            + rng.gauss(0, 40), 240, 660)
            if rng.random() < (0.22 if weekend else 0.09):
                continue  # Entire day unobserved, not a zero-day record.
            energy = bounded(3 + (sleep - 420) / 90 + rng.gauss(0, 1), 1, 5)
            if rng.random() < 0.75:
                yield dict(context, kind="check_in", date=day.date().isoformat(),
                           recorded_at=(day + timedelta(hours=7)).isoformat(),
                           sleep_minutes=sleep if rng.random() < 0.9 else None,
                           energy=energy, mood=bounded(energy + rng.gauss(0, 1), 1, 5))
            # Change the preferred slot halfway through some histories to test drift.
            peak = 14 if person % 2 and index >= days // 2 else preferred
            for hour in (9, 14, 19):
                if rng.random() > (0.36 if weekend else 0.66):
                    continue
                anchor = f"SYNTHETIC-{person}-{index}-{hour}"
                start = day + timedelta(hours=hour, minutes=rng.randrange(30))
                budget = rng.choice([20, 30, 45, 60])
                end = start + timedelta(minutes=budget)
                cutoff = day + timedelta(days=1)
                pending = rng.random() < 0.15
                fraction = rng.gauss(0.55 + 0.13 * (hour == peak) + 0.04 * (energy - 3), 0.24)
                seconds = bounded(budget * 60 * fraction, 0, budget * 60)
                review = end + timedelta(minutes=rng.choice([5, 30, 1440]))
                yield dict(context, kind="focus", session_id=anchor, task_id=anchor,
                           started_at=start.isoformat(), budget_minutes=budget,
                           cutoff_at=end.isoformat(), confirmed_seconds=None if pending else seconds,
                           reviewed_at=None if pending else review.isoformat())
                if rng.random() < 0.7:
                    outcome = rng.choice(["yes", "yes", "no", "unknown", "withdrawn"])
                    resolved = None if outcome in ("unknown", "withdrawn") else (
                        cutoff + timedelta(hours=rng.choice([8, 32]))
                    ).isoformat()
                    yield dict(context, kind="commitment", task_id=anchor,
                               committed_at=(start - timedelta(minutes=30)).isoformat(),
                               cutoff_at=cutoff.isoformat(), outcome=outcome,
                               label_available_at=resolved)


def generate(root, seed, users, days):
    if users < 1 or days < 1:
        raise ValueError("users and days must be positive")
    prepare(root)
    path = root / "synthetic" / f"SYNTHETIC_v1_seed{seed}_users{users}_days{days}.jsonl"
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        for event in events(seed, users, days):
            handle.write(json.dumps(event, sort_keys=True) + "\n")
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--users", type=int, default=4)
    parser.add_argument("--days", type=int, default=28)
    args = parser.parse_args()
    print(generate(DATA, args.seed, args.users, args.days))
