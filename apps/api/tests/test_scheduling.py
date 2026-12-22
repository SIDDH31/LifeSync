"""Fixed scheduling fixtures. These comparisons are not user performance data."""

import unittest
from datetime import UTC, datetime, time, timedelta
from itertools import product
from types import SimpleNamespace

from apps.api.scheduling import Calendar, Pick, metrics, schedule

START = datetime(2026, 3, 2, tzinfo=UTC)


def at(hour, minute=0, day=0):
    return START + timedelta(days=day, hours=hour, minutes=minute)


def window(start, end, kind="available"):
    return {"kind": kind, "starts_at": start, "ends_at": end}


def task(tid, minutes=30, priority=2, difficulty=2, due=None):
    return {
        "id": tid,
        "state": "open",
        "created_at": START,
        "due_at": due,
        "difficulty": difficulty,
        "priority": priority,
        "block_minutes": minutes,
    }


def calendar(*windows, days=1, pins=(), busy=(), hours=(), weekdays=(), **prefs):
    config = {
        "zone": "UTC",
        "break_minutes": 0,
        "daily_limit": 480,
        "preferred_start": None,
        "preferred_end": None,
        "strict_hours": False,
        **prefs,
    }
    return Calendar(
        START.date(),
        days,
        START,
        config,
        windows,
        busy,
        pins,
        {"hours": hours, "weekdays": weekdays},
    )


class ScheduleTests(unittest.TestCase):
    def test_small_optimum_matches_exhaustive_search(self):
        # Enumerate every allowed start plus omission, independently of CP-SAT.
        tasks = [task(1, 4, 3, 3), task(2, 3, 2, 1, due=at(9, 5)), task(3, 4, 2, 3)]
        for gap in [0, 1, 3]:
            cal = calendar(
                window(at(9), at(9, 12)),
                break_minutes=gap,
                preferred_start=time(9, 4),
                preferred_end=time(9, 11),
                daily_limit=10,
            )
            domains = []
            for item in tasks:
                slots, _ = cal.options(item)
                domains.append(
                    [None]
                    + [Pick(s, t) for s in slots for t in range(s.first, s.last + 1)]
                )
            best = 0
            for assignment in product(*domains):
                picks = [p for p in assignment if p]
                try:
                    cal.validate(picks)
                except ValueError:
                    continue
                best = max(best, metrics(cal, picks)["objective"])
            result = schedule(cal, tasks)
            self.assertEqual(result["status"], "optimal")
            self.assertEqual(result["result"]["objective"], best)

    def test_fragmentation_and_timeout(self):
        cal = calendar(window(at(9), at(10)), window(at(11), at(11, 30)))
        tasks = [task(1, 30, 3), task(2, 60, 1)]
        plan = schedule(cal, tasks)
        self.assertEqual(plan["status"], "optimal")
        self.assertEqual(plan["baseline"]["minutes"], 30)
        self.assertEqual(plan["result"]["minutes"], 90)
        self.assertEqual([s["task_id"] for s in plan["suggestions"]], [2, 1])
        fallback = schedule(cal, tasks, seconds=0)
        self.assertEqual(fallback["status"], "priority_fallback")
        self.assertEqual(fallback["result"], plan["baseline"])

    def test_week_balance_and_daily_limit(self):
        cal = calendar(
            window(at(9), at(12)),
            window(at(9, day=6), at(12, day=6)),
            days=7,
            daily_limit=75,
        )
        result = schedule(cal, [task(1, 60), task(2, 60), task(3, 50, 1)])
        self.assertEqual(result["result"]["peak_minutes"], 60)
        self.assertEqual(result["suggestions"][-1]["starts_at"], at(9, day=6))
        self.assertEqual(result["unplaced"], [{"task_id": 3, "reason": "capacity"}])
        self.assertEqual(cal.options(task(4, 90))[1], "daily_limit")
        balanced = calendar(
            window(at(9), at(12)), window(at(9, day=1), at(12, day=1)), days=7
        )
        self.assertEqual(
            schedule(balanced, [task(1, 60), task(2, 60)])["result"]["peak_minutes"], 60
        )

    def test_restrictions_and_manual_overrides(self):
        cal = calendar(
            window(at(7), at(15)),
            window(at(10), at(11), "busy"),
            break_minutes=10,
            preferred_start=time(9),
            preferred_end=time(14),
            strict_hours=True,
            busy=[window(at(11), at(12))],
            pins=[{"task_id": 5, **window(at(13), at(13, 30))}],
        )
        tasks = {1: task(1), 2: task(2)}

        def move(instant, tid=1):
            return SimpleNamespace(task_id=tid, starts_at=instant)

        for bad in [
            at(8, 59),
            at(9, 31),
            at(11, 55),
            at(12, 9),
            at(12, 21),
            at(13, 40),
            at(9).replace(second=1),
            at(9, day=1),
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                cal.manual(tasks, [move(bad)])
        self.assertEqual(
            len(cal.manual(tasks, [move(at(9, 30)), move(at(12, 10), 2)])), 2
        )
        self.assertEqual(cal.options(task(5))[1], "already_saved")
        self.assertEqual(cal.options(task(3, due=at(9, 29)))[1], "no_fit")
        self.assertEqual(cal.options(task(3, due=START))[1], "deadline_passed")
        self.assertEqual(cal.options(task(3, None))[1], "missing_duration")
        self.assertEqual(cal.options(dict(task(1), state="completed"))[1], "not_open")
        self.assertEqual(calendar().options(task(1))[1], "no_availability")

    def test_prior_patterns_and_frozen_risk(self):
        cal = calendar(
            window(at(8), at(12)),
            hours=[10],
            preferred_start=time(8),
            preferred_end=time(12),
        )
        self.assertEqual(
            schedule(cal, [task(1, difficulty=3)])["suggestions"][0]["starts_at"],
            at(10),
        )
        cal = calendar(window(at(8), at(8, 30)))
        plan = schedule(
            cal, [dict(task(1), probability=0.9), dict(task(2), probability=0.2)]
        )
        self.assertEqual(plan["suggestions"][0]["task_id"], 2)
        self.assertEqual(
            schedule(cal, [task(1), task(2, due=at(9))])["suggestions"][0]["task_id"], 2
        )
        cal = calendar(
            window(at(8), at(9)),
            window(at(8, day=1), at(9, day=1)),
            days=7,
            weekdays=[2],
            preferred_start=time(8),
            preferred_end=time(12),
        )
        self.assertEqual(
            schedule(cal, [task(1)])["suggestions"][0]["starts_at"], at(8, day=1)
        )

    def test_replan_and_required_gap(self):
        cal = calendar(
            window(at(9), at(10)),
            break_minutes=5,
            pins=[{"task_id": 2, **window(at(9, day=-1), at(10, day=-1))}],
        )
        plan = schedule(cal, [task(1), task(2)])
        self.assertEqual(plan["suggestions"][0]["task_id"], 2)
        self.assertEqual(len(plan["suggestions"]), 1)
        self.assertEqual(
            schedule(cal, [task(1, 25), task(2)])["result"]["scheduled"], 2
        )

    def test_dst_elapsed_time_and_local_date(self):
        # US spring transition 01:30–03:30 spans exactly 60 elapsed minutes.
        cal = calendar(
            window(at(6, 30, 6), at(7, 30, 6)), days=7, zone="America/New_York"
        )
        result = schedule(cal, [task(1, 60), task(2, 61)])
        self.assertEqual(result["result"]["minutes"], 60)
        self.assertEqual(result["suggestions"][0]["ends_at"], at(7, 30, 6))
        self.assertEqual(result["unplaced"][0]["reason"], "no_fit")
