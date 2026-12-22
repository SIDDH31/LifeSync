"""Protocol and leakage checks for the public LS-05 studies."""

import unittest
from dataclasses import replace

import numpy as np
from baseline_data import load_benchmarks, profiles
from baselines import candidates, classification, fit, prefix, score
from sklearn.base import clone
from threadpoolctl import threadpool_limits


class BaselineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases, cls.diary = load_benchmarks()

    def test_chronology_and_group_isolation(self):
        submission, factory, diary = self.cases
        for case in self.cases:
            case.validate()
            self.assertFalse(set(case.fields) & {"id", "team", "partition", "score",
                                                "date_submitted", "id_student", case.study.target})
        self.assertEqual(submission.train.code_presentation.unique().tolist(), ["2013B"])
        self.assertEqual(submission.validation.code_presentation.unique().tolist(), ["2013J"])
        self.assertEqual(submission.test.code_presentation.unique().tolist(), ["2014J"])
        self.assertLessEqual(submission.train.stamp.max(), 160)
        self.assertLessEqual(submission.train.date_submitted.max(), 200)
        self.assertLessEqual(submission.validation.date_submitted.max(), 300)
        self.assertEqual(factory.test.stamp.min().month, 3)
        self.assertEqual(diary.test.stamp.min(), 24)
        with self.assertRaisesRegex(ValueError, "overlap"):
            replace(submission, test=submission.train).validate()
        with self.assertRaisesRegex(ValueError, "chronological"):
            replace(diary, validation=diary.test).validate()

    def test_prefixes_respect_dates_and_labels(self):
        for case in self.cases:
            previous = 0
            for fraction in (.25, .50, .75, 1):
                data = prefix(case, fraction)
                self.assertGreater(len(data), previous)
                previous = len(data)
                self.assertTrue(data.index.isin(case.train.index).all())
                if case.binary:
                    self.assertEqual(set(data.on_time), {0, 1})
                    if fraction < 1:
                        self.assertLessEqual(data.date_submitted.max(), data.stamp.max())
                else:
                    self.assertEqual(len(data), case.train.stamp.le(data.stamp.max()).sum())

    def test_cluster_cutoff_and_identifiers(self):
        before = profiles(self.diary)
        changed = self.diary.copy()
        changed.loc[changed.day >= 24, "physical_activity"] = 1e9
        self.assertTrue(profiles(changed).equals(before))
        self.assertTrue(before.index.is_unique)
        self.assertNotIn("id", before.columns)
        self.assertTrue(np.isfinite(before).all().all())

    def test_probability_metrics_and_orientation(self):
        # Hand-calculated fixture only. It is never used for fitting.
        scores = classification(np.array([0, 0, 1, 1]), np.array([0., .5, .8, 1.]))
        self.assertEqual(scores["confusion"], [[1, 1], [0, 2]])
        self.assertAlmostEqual(scores["precision"], 2/3)
        self.assertAlmostEqual(scores["brier"], (.25 + .04)/4)
        self.assertEqual(scores["roc_auc"], 1)
        self.assertEqual(scores["average_precision"], 1)

    def test_fit_ignores_test_outcomes(self):
        diary = self.cases[2]
        estimator = candidates(False)["Linear"]
        with threadpool_limits(limits=1):
            model = fit(diary, estimator, diary.train)
            later = diary.test.copy()
            later[diary.study.target] = -1000
            altered = replace(diary, test=later)
            other = fit(altered, clone(estimator), altered.train)
            self.assertEqual(score(diary, model, diary.validation),
                             score(altered, other, altered.validation))
            imputer = model[0].named_transformers_["num"].steps[0][1]
            np.testing.assert_allclose(imputer.statistics_, diary.train[diary.study.numeric].median())


if __name__ == "__main__":
    unittest.main()
