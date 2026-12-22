"""Synthetic checks for time boundaries and skeptical ranking."""

import unittest
from datetime import date, timedelta

from apps.api.learning import drift, evaluate, sign_tail, signals
from apps.api.scheduling import schedule
from apps.api.tests.test_scheduling import at, calendar, task, window


class LearningTests(unittest.TestCase):
    def observations(self, n, signal="feedback"):
        return [
            {
                "bucket": hour,
                "day": day,
                "known": day,
                "value": outcome,
                "signal": signal,
            }
            for day in range(n)
            for hour, outcome in [(8, 0), (10, 1)]
        ]

    def test_numerical_ties_never_drive_ranking(self):
        rows = self.observations(112, "focus")
        for delta in (0, 1e-14, 0.1):
            with self.subTest(delta=delta):
                for row in rows:
                    row["value"] = 0.7 + (delta if row["bucket"] == 10 else 0)
                evidence = evaluate(rows)
                self.assertEqual(evidence[0].compared, 0)
                self.assertEqual(evidence[1].compared, 111 if delta == 0.1 else 0)
                self.assertEqual(
                    signals(evidence)["hours"], [10] if delta == 0.1 else []
                )

    def test_threshold_is_evidence_dependent(self):
        self.assertLessEqual(sign_tail(11, 0) * 55, 0.05)
        self.assertGreater(sign_tail(10, 0) * 55, 0.05)
        self.assertEqual(signals(evaluate(self.observations(11)))["feedback"], [])
        history = signals(evaluate(self.observations(12)))
        self.assertEqual(history["feedback"], [10])
        noisy = self.observations(16)
        for r in noisy:
            if r["day"] % 2:
                r["value"] = 1 - r["value"]
        self.assertEqual(signals(evaluate(noisy))["feedback"], [])
        self.assertFalse(any(signals(evaluate([])).values()))

    def test_late_labels_and_many_reviews_same_day_do_not_inflate_evidence(self):
        data = self.observations(12, "focus")
        data[1]["known"] = 14
        evidence = evaluate(data * 25)
        self.assertEqual(signals(evidence)["hours"], [])
        self.assertEqual(evidence[1].compared, 10)
        self.assertEqual(evidence[1].days, 12)

    def test_feedback_cannot_override_preferences(self):
        cal = calendar(
            window(at(8), at(12)),
            preferred_start=at(8).time(),
            preferred_end=at(11).time(),
        )
        cal.history = signals(evaluate(self.observations(12)))
        block = schedule(cal, [task(1)])["suggestions"][0]
        self.assertEqual(block["starts_at"], at(10))
        cal.history["feedback"] = [11]
        self.assertEqual(schedule(cal, [task(1)])["suggestions"][0]["starts_at"], at(8))

    def test_only_feasible_bonuses_exclude_a_plan_from_timing_feedback(self):
        cal = calendar(
            window(at(8), at(9)),
            hours=[10],
            weekdays=[2],
            preferred_start=at(8).time(),
            preferred_end=at(12).time(),
        )
        demands = [task(1, difficulty=3), dict(task(2, 90), probability=0.3)]
        self.assertFalse(schedule(cal, demands)["adjusted"])
        cal.history["hours"] = [8]
        self.assertTrue(schedule(cal, demands)["adjusted"])
        self.assertFalse(schedule(cal, [task(1)])["adjusted"])

    def test_drift_needs_pairs_and_excludes_today(self):
        today = date(2026, 4, 1)
        data = [
            {
                "target": "focus",
                "day": today - timedelta(days=i),
                "budget_minutes": 50 if i <= 56 else 20,
                "local_hour": 10,
            }
            for i in range(113)
        ]
        flags = drift(data, today)
        self.assertEqual(
            [(f.feature, f.pairs, f.change) for f in flags if f.alert],
            [("minutes", 56, 30)],
        )
        self.assertFalse(any(f.alert for f in drift(data[:56], today)))
        self.assertEqual(drift(data[1:], today), flags)
