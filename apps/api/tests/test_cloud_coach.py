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
        self.allowed = True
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
            "Prepare a talk",
            planning=planning,
            consent=consent,
            reserve=lambda: self.allowed,
        )

    def test_private_by_default(self):
        self.assertEqual(self.ask(False).source, "unavailable")
        del os.environ["LIFESYNC_CLOUD_FREE_CONFIRMED"]
        self.assertEqual(self.ask().source, "unavailable")
        self.post.assert_not_called()

    def test_answer_and_limit(self):
        self.assertEqual(self.ask().source, "cloud_ai")
        self.allowed = False
        self.assertEqual(self.ask().source, "unavailable")
        self.assertEqual(self.post.call_count, 1)

    def test_bad_plan_and_timeout(self):
        self.assertEqual(self.ask(planning=True).source, "unavailable")
        self.post.side_effect = httpx.ReadTimeout("timeout")
        self.assertEqual(self.ask().source, "unavailable")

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
