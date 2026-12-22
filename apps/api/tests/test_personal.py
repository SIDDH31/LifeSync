"""Fixed synthetic examples for chronology and export checks. No personal data."""

import unittest
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4
from zoneinfo import ZoneInfo

from apps.api.personal import Artifact, Estimate, Snapshot, infer
from apps.api.tests.personal_fixture import POLICY, fit
from scripts.learning_job import evaluate_later
from scripts.personal_fit import InsufficientHistory, candidate, partition, split


class PersonalTests(unittest.TestCase):
    def setUp(self):
        self.begin = datetime(2025, 1, 1, 10, tzinfo=UTC)
        self.boundary = self.begin + timedelta(days=43, hours=-10)
        self.cutoff = self.begin + timedelta(days=60, hours=-10)
        self.owner = uuid4()

    def test_fixture_rejects_non_test_database_before_reading(self):
        for host, name in (("127.0.0.1", "other"), ("remote.invalid", "lifesync_test")):
            db = SimpleNamespace(info=SimpleNamespace(host=host, dbname=name))
            with self.assertRaisesRegex(RuntimeError, "Disposable loopback"):
                fit(db, self.owner, "focus")

    def rows(self, target):
        for i in range(60):
            instant = self.begin + timedelta(days=i)
            horizon = instant + timedelta(minutes=25 if target == "focus" else 840)
            yield {
                "user_id": self.owner,
                "decision_id": uuid4(),
                "target": target,
                "feature_version": 1,
                "data_epoch": 1,
                "synthetic": True,
                "decided_at": instant,
                "horizon_at": horizon,
                "weekday": instant.isoweekday(),
                "local_hour": 10,
                "budget_minutes": 25,
                "priority": 2 + i % 2,
                "task_age_minutes": 3.0,
                "deadline_minutes": None,
                "open_count": 0,
                "prior_count": i + 5,
                "prior_value": 0.5,
                "label_at": horizon,
                "label": float(5 + 15 * (i % 2) if target == "focus" else i % 2),
            }

    def fit(self, rows):
        return candidate(rows, POLICY, "test-1", self.boundary, self.cutoff)[0]

    def test_chronological_purge_and_fold_local_scaling(self):
        rows = list(self.rows("focus"))
        rows[4]["label_at"] = self.boundary
        rows[5]["label_at"] = self.cutoff
        train, valid, _ = split(rows, POLICY, self.boundary, self.cutoff)
        self.assertEqual((len(train), len(valid)), (41, 17))
        before = self.fit(rows)
        rows[4]["label"] = 25
        rows[5]["priority"] = 1
        self.assertEqual(self.fit(rows), before)
        rows[-1]["priority"] = 1
        after = self.fit(rows)
        self.assertEqual(
            (before.means, before.scales, before.weights),
            (after.means, after.scales, after.weights),
        )
        self.assertNotEqual(before.validation_loss, after.validation_loss)

    def test_weekly_folds_purge_delayed_outcomes_and_keep_invalid_inputs_visible(self):
        rows = list(self.rows("focus"))
        ends = (self.boundary, self.boundary + timedelta(days=8), self.cutoff)
        rows[42]["label_at"] = ends[0]
        rows[50]["label_at"] = ends[1]
        folds, _ = partition(rows, POLICY, *ends)
        self.assertEqual([len(fold) for fold in folds], [42, 7, 9])
        with self.assertRaises(InsufficientHistory):
            partition(rows[:50], POLICY, *ends)
        with self.assertRaisesRegex(ValueError, "Mixed history"):
            partition(rows + rows[-1:], POLICY, *ends)

    def test_invalid_sets_and_cold_start(self):
        # The final commitment label lands exactly on the exclusive cutoff.
        rows = list(self.rows("completion"))[:-1]
        for modified in (
            rows[:5],
            rows + rows[:1],
            [dict(r, label=1) for r in rows],
            [*rows[:-1], dict(rows[-1], user_id=uuid4())],
            [*rows[:-1], dict(rows[-1], synthetic=False)],
            [*rows[:-1], dict(rows[-1], data_epoch=2)],
            [*rows[:-1], dict(rows[-1], label_at=rows[-1]["decided_at"])],
        ):
            with self.assertRaises(ValueError):
                self.fit(modified)
        self.assertEqual(infer({"prior_count": 0}), "insufficient_history")
        self.assertEqual(infer({}), "invalid_model")
        self.assertEqual(
            infer({"prior_count": 10, "model_id": None}), "no_validated_model"
        )

    def request(self, target):
        rows = list(self.rows(target))
        model = self.fit(rows)
        self.assertEqual(self.fit(rows), model)
        row = rows[-1].copy()
        row.update(
            decided_at=row["decided_at"] + timedelta(days=7),
            horizon_at=row["horizon_at"] + timedelta(days=7),
            parameters=model.model_dump(),
            trained_through=self.cutoff,
            revision=model.revision,
            model_id=uuid4(),
            checksum=model.checksum(self.owner),
        )
        return row

    def test_future_outcomes_are_never_features(self):
        for target in ("focus", "completion"):
            row = self.request(target)
            initial = infer(row)
            self.assertIsInstance(initial, Estimate)
            row.update(
                label=0,
                label_at=self.cutoff + timedelta(days=100),
                rating="unhelpful",
                confirmed=50,
                stopped_at=self.cutoff,
                task_state="complete",
            )
            self.assertEqual(infer(row), initial)
            self.assertFalse(
                {"label", "confirmed", "rating", "task_state"}
                & Snapshot.from_row(row).features().keys()
            )

    def test_wrong_identity_version_or_future_model_abstains(self):
        row = self.request("completion")
        for key, value in (
            ("feature_version", 2),
            ("user_id", uuid4()),
            ("data_epoch", 3),
            ("revision", "stale"),
            ("parameters", {"format": "LS-06"}),
            ("checksum", "wrong"),
            ("priority", 6),
            ("prior_value", float("nan")),
        ):
            self.assertEqual(infer({**row, key: value}), "invalid_model", key)
        # A self-consistent artifact fitted up to the decision is still ineligible.
        model = Artifact.model_validate(row["parameters"]).model_copy(
            update={"through": row["decided_at"].isoformat()}
        )
        row.update(
            parameters=model.model_dump(),
            trained_through=row["decided_at"],
            checksum=model.checksum(self.owner),
        )
        self.assertEqual(infer(row), "invalid_model")

    def test_weekly_evaluation_matches_strict_issuance_boundary(self):
        row = self.request("focus")
        model = Artifact.model_validate(row["parameters"])
        observation = Snapshot.from_row(row)
        at_cutoff = observation.model_copy(
            update={
                "decided_at": self.cutoff,
                "horizon_at": self.cutoff + timedelta(minutes=25),
            }
        )
        result = evaluate_later(model, [], [(at_cutoff, 5), (observation, 5)])
        self.assertEqual(
            (result["eligible"], result["total"], result["coverage"]), (1, 2, 0.5)
        )

    def test_features_measure_elapsed_time_across_dst(self):
        row = self.request("focus")
        zone = ZoneInfo("America/New_York")
        row.update(
            decided_at=datetime(2026, 3, 8, 1, 50, tzinfo=zone),
            horizon_at=datetime(2026, 3, 8, 3, 15, tzinfo=zone),
        )
        self.assertEqual(Snapshot.from_row(row).remaining, 25)

    def test_unsupported_or_unreliable_context(self):
        row = self.request("focus")
        self.assertEqual(infer(dict(row, prior_count=1)), "insufficient_history")
        self.assertEqual(
            infer(
                dict(
                    row,
                    budget_minutes=60,
                    horizon_at=row["decided_at"] + timedelta(hours=1),
                )
            ),
            "low_confidence",
        )
        for change in (
            {"baseline_loss": 0.0},
            {"policy": POLICY.model_copy(update={"max_error": 1e-7})},
        ):
            model = Artifact.model_validate(row["parameters"]).model_copy(update=change)
            self.assertEqual(
                infer(
                    dict(
                        row,
                        parameters=model.model_dump(),
                        checksum=model.checksum(self.owner),
                    )
                ),
                "low_confidence",
            )
