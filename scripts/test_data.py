"""Offline checks for the acquisition and synthetic fixture tools."""

import json
import tempfile
import unittest
from datetime import datetime
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from acquire import ARCHIVES, DATA, SOURCES, acquire, prepare
from audit_sources import audit, longitudinal_audit
from generate_synthetic import events, generate


class DataChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        prepare(self.root)

    def test_corrupt_reply_not_saved(self):
        with (
            patch("acquire.urlopen", return_value=BytesIO(b"not a zip")),
            self.assertRaises(ValueError),
        ):
            acquire("student", self.root)
        self.assertFalse(list((self.root / "raw").iterdir()))

    def test_corrupt_cache_preserved(self):
        file = self.root / "raw" / "student.zip"
        file.write_bytes(b"unexpected")
        with self.assertRaises(ValueError):
            acquire("student", self.root)
        self.assertEqual(file.read_bytes(), b"unexpected")

    def test_approval_boundary(self):
        self.assertEqual(set(SOURCES), {"student", "garment", "oulad", "0004_wang_ts",
                         "0015_flueckiger_ts", "0015_flueckiger_codebook",
                         "0060_beck_ts", "0060_beck_codebook"})
        with self.assertRaises(KeyError):
            acquire("other", self.root)
        with self.assertRaises(FileNotFoundError):
            acquire("student", self.root, offline=True)

    def test_local_inventory(self):
        result = audit(DATA)
        self.assertEqual(result["student-mat.csv"]["rows"], 395)
        self.assertEqual(result["student-por.csv"]["rows"], 649)
        g = result["garments_worker_productivity.csv"]
        self.assertEqual(g["rows"], 1197)
        self.assertEqual(g["blank_or_question"], {"wip": 506})
        self.assertEqual(g["above_one"], 37)

    def test_download_and_cache(self):
        for name in ARCHIVES:
            payload = acquire(name, DATA, offline=True).read_bytes()
            with patch("acquire.urlopen", return_value=BytesIO(payload)) as fetch:
                self.assertEqual(acquire(name, self.root).read_bytes(), payload)
                acquire(name, self.root)
                fetch.assert_called_once()

    def test_research_inventory(self):
        report = longitudinal_audit(DATA)
        self.assertEqual(report["oulad"]["submission_counts"],
                         {"banked": 1909, "late": 49318, "on_time": 119820, "unknown_date": 2865})
        self.assertEqual(report["0015_flueckiger_ts"]["observed"]["learning_goal_achievement"], 2049)
        self.assertEqual(report["0060_beck_ts"]["observed"]["procrastinating"], 8665)
        self.assertEqual(report["0004_wang_ts"]["ids"], 49)

    def test_non_archive_download_and_integrity(self):
        name = "0015_flueckiger_ts"
        content = acquire(name, DATA, offline=True).read_bytes()
        with patch("acquire.urlopen", return_value=BytesIO(content)):
            path = acquire(name, self.root)
        self.assertEqual(path.suffix, ".tsv")
        path.write_bytes(content[:-1])
        with self.assertRaises(ValueError):
            acquire(name, self.root, offline=True)

    def test_reproducible_isolated_fixture(self):
        path = generate(self.root, 42, 4, 28)
        self.assertEqual(path.parent, self.root / "synthetic")
        with self.assertRaises(FileExistsError):
            generate(self.root, 42, 4, 28)
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        self.assertEqual(rows, list(events(42, 4, 28)))
        self.assertNotEqual(rows, list(events(43, 4, 28)))
        self.assertTrue(all(r["is_synthetic"] and r["user_id"].startswith("SYNTHETIC-")
                            and r["source"] == "SYNTHETIC_LIFESYNC_V1" for r in rows))

    def test_temporal_constraints(self):
        parse = datetime.fromisoformat
        outcomes = set()
        windows = {}
        for r in events(42, 4, 28):
            if r["kind"] == "check_in":
                self.assertTrue(1 <= r["mood"] <= 5 and 1 <= r["energy"] <= 5)
                continue
            end = parse(r["cutoff_at"])
            if r["kind"] == "focus":
                start = parse(r["started_at"])
                self.assertLessEqual(windows.get(r["user_id"], start), start)
                windows[r["user_id"]] = end
                duration = (end - start).total_seconds()
                self.assertEqual(duration, r["budget_minutes"] * 60)
                seconds = r["confirmed_seconds"]
                if seconds is None:
                    self.assertIsNone(r["reviewed_at"])
                else:
                    self.assertTrue(0 <= seconds <= duration)
                    self.assertGreaterEqual(parse(r["reviewed_at"]), end)
            else:
                outcomes.add(r["outcome"])
                self.assertLess(parse(r["committed_at"]), end)
                self.assertEqual(end.hour, 0)
                if r["outcome"] in ("yes", "no"):
                    self.assertGreaterEqual(parse(r["label_available_at"]), end)
                else:
                    self.assertIsNone(r["label_available_at"])
        self.assertEqual(outcomes, {"yes", "no", "unknown", "withdrawn"})


if __name__ == "__main__":
    unittest.main()
