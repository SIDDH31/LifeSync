"""Synthetic messages. These verify software behavior, never predictive accuracy."""

import os
import unittest
from pathlib import Path
from unittest.mock import patch

from pydantic import ValidationError

from apps.api import coach, study
from apps.api.study_math import diary_scores


class StudyTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(
            patch.dict(
                os.environ, {"LIFESYNC_STUDY_MODELS": "1", "LIFESYNC_LOCAL_COACH": "0"}
            )
        )

    def test_comparison_can_run_without_qwen(self):
        tips = set()
        for ratings in ([0, 0, 1], [4, 4, 3], [4, 0, 0]):
            result = coach.draft(
                coach.Chat(
                    message="Study",
                    study_history={"kind": "ratings", "ratings": ratings},
                )
            )
            self.assertEqual(result.source, "unavailable")
            self.assertEqual(result.comparison.status, "matched")
            tips.add(result.comparison.tip)
        self.assertEqual(len(tips), 3)
        self.assertIsNone(coach.draft(coach.Chat(message="Study")).comparison)

    def test_order_and_signed_input(self):
        params = study.weights()["diary"]
        self.assertAlmostEqual(diary_scores(params, [0, 4])[1], 0.8)
        self.assertAlmostEqual(diary_scores(params, [4, 0])[1], 3.2)
        for seq in ([], [False], [1.5], ["2"], [5], [-1], [0] * 8):
            with self.assertRaises(ValidationError):
                study.Ratings(kind="ratings", ratings=seq)

    def test_exact_match_only(self):
        def compare(h, n):
            return study.compare(
                study.Coursework(
                    kind="coursework", on_time=h, submitted=n, days_until_due=7
                )
            )

        self.assertNotEqual(compare(1, 4).tip, compare(4, 4).tip)
        self.assertIsNone(compare(21, 21).tip)
        with self.assertRaises(ValidationError):
            compare(4, 3)
        with self.assertRaises(ValidationError):
            study.Coursework(
                kind="coursework", on_time=1, submitted=2, days_until_due=1
            )

    def test_missing_or_modified_export_abstains(self):
        history = study.Ratings(kind="ratings", ratings=[2])
        for data in (b"{}", b"corrupt"):
            with patch.object(Path, "read_bytes", return_value=data):
                self.assertEqual(study.compare(history).status, "unavailable")
        with patch.object(Path, "read_bytes", side_effect=FileNotFoundError):
            self.assertIsNone(study.compare(history).tip)
        with patch.dict(os.environ, {"LIFESYNC_STUDY_MODELS": "0"}):
            self.assertIsNone(study.compare(history).tip)
