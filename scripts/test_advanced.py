"""LS-06 protocol checks with real research inputs and isolated arithmetic fixtures."""

import unittest
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path

import numpy as np
import pandas as pd
from advanced_data import (
    TIME_FEATURES,
    diary_folds,
    enrich,
    reserved_submission,
    serial_features,
    submission_features,
)
from baseline_data import load_benchmarks
from threadpoolctl import threadpool_limits


class AdvancedChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases, _ = load_benchmarks()
        cls.ext = [enrich(case) for case in cls.cases]

    def test_same_samples(self):
        for base, ext in zip(self.cases, self.ext):
            for name in ("train", "validation", "test"):
                old, new = getattr(base, name), getattr(ext, name)
                pd.testing.assert_frame_equal(old, new[old.columns])
            self.assertFalse(set(ext.fields).intersection(
                ["partition", "team", "id_student", "id", "date_submitted", base.study.target]))

    @unittest.skipUnless(find_spec("xgboost") and find_spec("lightgbm"), "Requires Phase 6 environment")
    def test_archived_oulad_hash_rejects_changed_labels(self):
        from advanced import matches_split, read

        frame = self.cases[0].test
        original = read(Path(__file__).with_name("ls06_oulad_order.json"))["test"]["original"]
        args = (original, "LS-06-v1", "oulad", "test")
        self.assertTrue(matches_split(frame, *args))
        self.assertFalse(matches_split(frame.assign(on_time=1 - frame.on_time), *args))
        self.assertFalse(matches_split(frame, original, "different", "oulad", "test"))

    def test_serial_forecasts_ignore_current_and_future(self):
        for base, cutoff in zip(self.cases[1:], [pd.Timestamp("2015-02-14"), 18]):
            target = base.study.target
            rows = base.study.rows
            modified = rows.copy()
            modified.loc[modified.stamp.ge(cutoff), target] = 9000
            cols = TIME_FEATURES + ["ewm_2", "ewm_8"]
            before = serial_features(rows, base.name, target)
            after = serial_features(modified, base.name, target)
            mask = rows.stamp.le(cutoff)
            pd.testing.assert_frame_equal(before.loc[mask, cols], after.loc[mask, cols])
            self.assertFalse(before.loc[~mask, cols].equals(after.loc[~mask, cols]))

    def test_prior_submission_boundary(self):
        x = self.cases[0].train.copy()
        x["date_submitted_prior"] = x.stamp
        with self.assertRaisesRegex(ValueError, "future"):
            submission_features(x)

    def test_reserved_transfer(self):
        case = self.cases[0]
        reserved = reserved_submission(case)
        self.assertEqual(set(reserved.code_presentation), {"2014B"})
        self.assertFalse(set(case.train.id_student) & set(reserved.id_student))
        self.assertTrue(reserved.date_submitted.ge(reserved.stamp).all())
        with self.assertRaises(ValueError):
            reserved_submission(replace(case, train=case.train.assign(date_submitted=201)))

    def test_grouped_future_diary(self):
        case = self.ext[-1]
        seen = set()
        for earlier, held in diary_folds(case):
            self.assertLess(earlier.day.max(), held.day.min())
            self.assertFalse(set(earlier.id) & set(held.id))
            self.assertFalse(seen & set(held.index))
            seen.update(held.index)
        self.assertEqual(seen, set(case.test.index))

    @unittest.skipUnless(find_spec("xgboost"), "Requires Phase 6 environment")
    def test_uncertainty_arithmetic(self):
        from advanced_eval import interval_radius, paired_interval
        # Synthetic arithmetic inputs only.
        result = paired_interval(np.array([-1., -1., -1.]), np.array([1, 1, 2]))
        self.assertEqual(result["ci95"], [-1., -1.])
        self.assertEqual(result["groups"], 2)
        self.assertEqual(interval_radius(np.arange(10.), np.zeros(10)), 9)
        with self.assertRaises(ValueError):
            interval_radius(np.ones(3), np.zeros(3))

    @unittest.skipUnless(find_spec("xgboost") and find_spec("lightgbm"), "Requires Phase 6 environment")
    def test_tuning_is_test_blind_and_explanations_add_up(self):
        from advanced_eval import explain
        from advanced_models import FIXED, fit_boost, search
        base, ext = self.cases[-1], self.ext[-1]
        with threadpool_limits(limits=1):
            clean = search(base, ext, "XGB")
            no_test = search(replace(base, test=None), replace(ext, test=None), "XGB")
            self.assertEqual(clean, no_test)
            model = fit_boost(ext, ext.train, FIXED)
            info = explain(ext, model, "XGB")
            self.assertLess(info["max_additivity_error"], 2e-5)
            self.assertAlmostEqual(sum(info["gain"]), 1)

    @unittest.skipUnless(find_spec("xgboost") and find_spec("lightgbm"), "Requires Phase 6 environment")
    def test_calibration_preserves_base_model(self):
        from advanced_models import FIXED, Sigmoid, fit_boost, forecast
        case = self.ext[0]
        with threadpool_limits(limits=1):
            model = fit_boost(case, case.train, FIXED)
            p = forecast(model, case.validation, True)
            calibrated = Sigmoid(model, case.validation, case.study.target)
            np.testing.assert_array_equal(p, forecast(model, case.validation, True))
            adjusted = forecast(calibrated, case.validation, True)
            self.assertTrue(np.all((adjusted >= 0) & (adjusted <= 1)))


if __name__ == "__main__":
    unittest.main()
