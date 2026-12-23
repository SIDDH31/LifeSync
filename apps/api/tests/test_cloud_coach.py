"""Synthetic contract tests without live credentials or external calls."""

import json
import os
import unittest
from unittest.mock import patch

import httpx

from apps.api import cloud_coach as cloud


class CloudTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(
            patch.dict(
                os.environ,
                LIFESYNC_CF_ACCOUNT="a" * 32,
                LIFESYNC_CF_TOKEN="fixture",
                LIFESYNC_CLOUD_FREE_CONFIRMED="1",
            )
        )
        self.enterContext(patch.object(cloud, "_counts", {}))
        self.enterContext(patch.object(cloud, "_total", 0))
        self.enterContext(patch.object(cloud, "_day", -1))
        self.clock = self.enterContext(patch.object(cloud, "time", return_value=86399))
        self.post = self.enterContext(patch.object(httpx.Client, "post"))
        self.post.return_value.json.return_value = {
            "choices": [
                {
                    "finish_reason": "stop",
                    "message": {"content": "Practice a short talk."},
                }
            ]
        }

    def ask(self, consent=True, planning=False):
        return cloud.generate(
            "fixture-owner", "Prepare a talk", planning=planning, consent=consent
        )

    def test_private_by_default(self):
        self.assertEqual(self.ask(False).source, "unavailable")
        del os.environ["LIFESYNC_CLOUD_FREE_CONFIRMED"]
        self.assertEqual(self.ask().source, "unavailable")
        self.post.assert_not_called()

    def test_answer_and_limit(self):
        for _ in range(10):
            self.assertEqual(self.ask().source, "cloud_ai")
        self.assertNotIn("fixture-owner", str(self.post.call_args.kwargs["json"]))
        self.assertEqual(self.ask().source, "unavailable")
        self.assertEqual(self.post.call_count, 10)

    def test_bad_plan_and_timeout(self):
        self.assertEqual(self.ask(planning=True).source, "unavailable")
        self.post.side_effect = httpx.ReadTimeout("timeout")
        self.assertEqual(self.ask().source, "unavailable")

    def test_shared_cap_and_utc_reset(self):
        for i in range(100):
            self.assertTrue(cloud._reserve(f"owner-{i // 10}"))
        self.assertEqual(self.ask().source, "unavailable")
        self.post.assert_not_called()
        self.clock.return_value = 86400
        self.assertTrue(cloud._reserve("owner-0"))
        self.assertEqual(self.ask().source, "cloud_ai")

    def test_plan_label_and_truncation(self):
        choice = self.post.return_value.json.return_value["choices"][0]
        choice["message"]["content"] = json.dumps(
            {
                "title": "Prepare a talk",
                "steps": [
                    {
                        "title": "Rehearse",
                        "criterion": "Time one full run.",
                        "minutes": 15,
                    }
                ],
            }
        )
        reply = self.ask(planning=True)
        self.assertEqual(reply.source, "cloud_ai")
        self.assertEqual(reply.outline.steps[0].minutes, 15)
        choice["finish_reason"] = "length"
        self.assertEqual(self.ask(planning=True).source, "unavailable")
