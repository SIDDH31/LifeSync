"""Leakage checks on constructed examples only."""

import unittest

import pandas as pd
from personalization_study import compare, experiment


class DiaryTests(unittest.TestCase):
    def test_chronology_and_person_weight(self):
        rows = pd.DataFrame(
            [
                {"id": p, "day": d, "learning_goal_achievement": float(p)}
                for p in (1, 3)
                for d in range(1, 29)
            ]
        )
        result = experiment(rows)
        self.assertEqual(result["selected"], 1)
        self.assertEqual(result["test"]["pooled"], 1)
        self.assertEqual(result["test"]["incremental"], 0)
        changed = rows.copy()
        changed.loc[changed.day >= 24, "learning_goal_achievement"] = 2
        self.assertEqual(experiment(changed)["validation"], result["validation"])
        self.assertEqual(
            compare(rows.iloc[::-1], 24, 28, [1]), compare(rows, 24, 28, [1])
        )
        with self.assertRaises(ValueError):
            compare(pd.concat([rows, rows.iloc[:1]]), 24, 28, [1])
