"""Regression checks for temporal ordering, transformations and exported data."""

import json
import unittest

import numpy as np
import pandas as pd
from acquire import DATA
from preprocess import Study, build, daily, deadlines, ordered_attempts, transform
from study_data import studies


class PreprocessingChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = studies()
        cls.cases = build(cls.raw)

    def test_train_only_statistics_and_unknown_levels(self):
        rows = pd.DataFrame({"value": [1., 3., np.nan, 1e6], "kind": ["A", "B", "A", "C"],
                                 "partition": ["train"] * 3 + ["holdout"], "y": [1, 0, 1, 0]})
        matrix, pipeline = transform(Study(rows, "y", ["value"], ["kind"], "test"))
        self.assertEqual(pipeline.named_transformers_["num"].steps[0][1].statistics_[0], 2)
        self.assertEqual(matrix.filter(like="cat__").iloc[-1].sum(), 0)
        self.assertEqual(matrix.loc[2, "num__value"], 0)

    def test_gap_and_missing_label(self):
        d = self.cases["diary"].rows
        breaks = d.groupby("id").day.diff().gt(1)
        self.assertTrue(breaks.any())
        self.assertTrue(d.loc[breaks, "yesterday_learning_goal_achievement"].isna().all())
        self.assertEqual(d.learning_goal_achievement.isna().sum(), 62)

    def test_same_day_and_future_excluded(self):
        d = self.raw["diary"].copy()
        d.loc[d.day.ge(15), "learning_goal_achievement"] = 999
        before = self.cases["diary"].rows
        after = daily(d, "diary").rows
        cols = self.cases["diary"].numeric
        pd.testing.assert_frame_equal(before.loc[before.day.le(15), cols], after.loc[after.day.le(15), cols])

    def test_oulad_history_is_strictly_earlier(self):
        d = self.cases["oulad"].rows
        prior = d.date_submitted_prior.dropna()
        self.assertGreater(len(prior), 0)
        self.assertTrue(prior.lt(d.loc[prior.index, "stamp"]).all())
        self.assertTrue(d.date_submitted.ge(d.stamp).all())
        self.assertTrue(d.loc[d.partition.eq("train"), "date_submitted"].le(300).all())
        self.assertTrue(d.loc[d.partition.eq("holdout"), "code_presentation"].eq("2014J").all())
        altered = self.raw["studentAssessment"].copy()
        altered["score"] = -999
        changed = deadlines(dict(self.raw, studentAssessment=altered))
        pd.testing.assert_frame_equal(d[changed.numeric], changed.rows[changed.numeric])

    def test_oulad_ties_are_reproducible(self):
        attempts = self.raw["studentAssessment"].sample(frac=1, random_state=12)
        rebuilt = deadlines(dict(self.raw, studentAssessment=attempts))
        pd.testing.assert_frame_equal(self.cases["oulad"].rows, rebuilt.rows)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            ordered_attempts(rebuilt.rows.iloc[[0, 0]])

    def test_train_test_boundaries(self):
        for name in ["diary", "wang", "beck", "garment"]:
            d = self.cases[name].rows
            self.assertLess(d.loc[d.partition.eq("train"), "stamp"].max(),
                            d.loc[d.partition.eq("holdout"), "stamp"].min())
        for name in ("mat", "por"):
            self.assertEqual(self.cases[name].rows.groupby("school").partition.nunique().max(), 1)

    def test_processed_matrices(self):
        directory = DATA / "processed"
        schema = json.loads((directory / "research.json").read_text())
        self.assertEqual(set(schema), set(self.cases))
        for name, study in self.cases.items():
            with self.subTest(name=name):
                saved = pd.read_csv(directory / f"{name}.csv")
                rebuilt, pipe = transform(study)
                if name == "oulad":
                    saved = ordered_attempts(saved)
                    keys = ["stamp", "id_student", "id_assessment", "code_presentation", "partition"]
                    pd.testing.assert_frame_equal(saved[keys], rebuilt[keys])
                cols = schema[name]["features"]
                self.assertEqual(cols, pipe.get_feature_names_out().tolist())
                self.assertNotIn(study.target, cols)
                self.assertEqual(len(saved), study.rows[study.target].count())
                self.assertTrue(np.isfinite(saved[cols]).all().all())
                np.testing.assert_allclose(saved[cols], rebuilt[cols], atol=1e-10)
                np.testing.assert_allclose(saved[study.target], rebuilt[study.target])


if __name__ == "__main__":
    unittest.main()
