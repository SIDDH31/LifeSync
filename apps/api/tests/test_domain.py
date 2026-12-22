import unittest
from datetime import UTC, date, datetime, timedelta

from cryptography.fernet import Fernet
from pydantic import ValidationError

from apps.api import domain
from apps.api.schemas import Counts, Review, TaskCreate


class Rules(unittest.TestCase):
    def test_defaults_reject_insecure_configuration(self):
        from apps.api.common import Settings

        with self.assertRaises(ValueError):
            Settings(
                "dsn",
                "http://example.com",
                "https://auth.example",
                "sb_publishable_test",
                "invalid",
            )

    def test_malformed_origins_fail_at_startup(self):
        from apps.api.common import Settings

        for host in (
            "example.org:0",
            "auth example.org",
            "example.org:bad",
            "example.org:",
            "host\\suffix",
        ):
            with self.subTest(host=host), self.assertRaises(ValueError):
                Settings(
                    "dsn",
                    "https://" + host,
                    "https://auth.example",
                    "sb_publishable_test",
                    Fernet.generate_key().decode(),
                )

    def test_streak_caps_and_gaps(self):
        today = date(2026, 12, 1)
        self.assertEqual(domain.habit_streak(date.min, {}), 0)
        logs = {today - timedelta(days=n): "done" for n in range(1, 34)}
        self.assertEqual(domain.habit_streak(today, logs), 30)
        logs[today] = "skipped"
        self.assertEqual(domain.habit_streak(today, logs), 0)

    def test_week_and_leap_month(self):
        day = date(2024, 2, 29)
        self.assertEqual(
            domain.bounds(day, "week"), (date(2024, 2, 26), date(2024, 3, 3))
        )
        self.assertEqual(domain.bounds(day, "month"), (date(2024, 2, 1), day))

    def test_counts_then_division(self):
        blank = dict.fromkeys(Counts.model_fields, 0)
        a = dict(blank, completed=1, sleep_minutes=None, focus_minutes=None)
        b = dict(
            blank,
            completed=1,
            missed=2,
            unresolved=2,
            withdrawn=1,
            sleep_minutes=0,
            focus_minutes=0,
        )
        self.assertIsNone(domain.totals([a])["focus_minutes"])
        result = domain.totals([a, b])
        self.assertEqual(result["follow_through"], 0.5)
        self.assertEqual(result["outcome_coverage"], 4 / 6)
        self.assertEqual(result["possible_low"], 2 / 6)
        self.assertEqual(result["possible_high"], 4 / 6)
        self.assertEqual(result["focus_days"], 1)
        self.assertEqual(result["mean_sleep_minutes"], 0)

    def test_busy_time_and_no_shortening(self):
        a = datetime(2026, 1, 1, 16, tzinfo=UTC)

        def at(minutes):
            return a + timedelta(minutes=minutes)

        from apps.api.scheduling import Calendar, schedule

        cal = Calendar(
            a.date(),
            1,
            at(-5),
            {
                "zone": "UTC",
                "break_minutes": 0,
                "daily_limit": 480,
                "strict_hours": False,
                "preferred_start": at(70).time(),
                "preferred_end": at(120).time(),
            },
            [
                {"kind": "available", "starts_at": a, "ends_at": at(120)},
                {"kind": "busy", "starts_at": at(30), "ends_at": at(60)},
            ],
            [],
            [],
            {"hours": [], "weekdays": []},
        )
        task = {
            "id": 1,
            "priority": 2,
            "difficulty": 2,
            "state": "open",
            "created_at": a,
            "due_at": at(120),
            "block_minutes": 45,
        }
        result = schedule(
            cal,
            [
                task,
                dict(task, id=2, priority=1),
                dict(task, id=3, block_minutes=30, due_at=at(30)),
            ],
        )
        self.assertEqual([r["starts_at"] for r in result["suggestions"]], [a, at(70)])
        self.assertEqual(result["unplaced"], [{"task_id": 2, "reason": "capacity"}])

    def test_overlaps_and_unzoned_instants_rejected(self):
        span = {"starts_at": "2026-01-01T01:00:00Z", "ends_at": "2026-01-01T01:30:00Z"}
        with self.assertRaises(ValidationError):
            Review(intervals=[span, span])
        with self.assertRaises(ValidationError):
            TaskCreate(title="Test", due_at="2026-01-01T01:00:00")

    def test_unattended_cutoff(self):
        now = datetime.now(UTC)
        result = domain.session(
            {
                "expired": True,
                "discarded": False,
                "timer": [],
                "confirmed": None,
                "stopped_at": None,
                "running_since": now,
                "cutoff_at": now + timedelta(minutes=5),
            }
        )
        self.assertEqual(result["state"], "pending")
        self.assertEqual(result["timer"][0]["ends_at"], result["cutoff_at"])
        self.assertIsNone(result["confirmed"])
