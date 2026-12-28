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

    def test_fenced_plan_still_requires_valid_schema(self):
        choice = self.post.return_value.json.return_value["choices"][0]
        plan = {
            "title": "Read a book",
            "steps": [
                {
                    "title": "Read a section",
                    "criterion": "Explain the idea.",
                    "minutes": 20,
                }
            ],
        }
        choice["message"]["content"] = "```json\n" + json.dumps(plan) + "\n```"
        self.assertEqual(self.ask(planning=True).source, "cloud_ai")
        choice["message"]["content"] = choice["message"]["content"].replace("20", "999")
        self.assertEqual(self.ask(planning=True).source, "unavailable")

    def test_safe_failure_reasons_and_no_retries(self):
        self.allowed = False
        self.assertEqual(self.ask().cloud_failure, "limit")
        self.allowed = True
        choice = self.post.return_value.json.return_value["choices"][0]
        choice["finish_reason"] = "length"
        choice["message"]["content"] = "private test output"
        with self.assertLogs("lifesync", level="WARNING") as log:
            self.assertEqual(self.ask().cloud_failure, "truncated")
            choice["finish_reason"] = "stop"
            choice["message"]["content"] = "private test output" * 200
            self.assertEqual(self.ask().cloud_failure, "invalid")
            self.post.side_effect = httpx.ReadTimeout("sensitive debug detail")
            self.assertEqual(self.ask().cloud_failure, "timeout")
        self.assertEqual(self.post.call_count, 3)
        for secret in (
            "private test output",
            "Prepare a talk",
            "sensitive debug detail",
            "fixture",
        ):
            self.assertNotIn(secret, str(log.output))

    def reading(
        self,
        content,
        planning=False,
        message="Plan reading the AI Engineering book b Oreilley",
    ):
        self.post.return_value.json.return_value["choices"][0]["message"]["content"] = (
            content
        )
        return cloud.generate(
            message, planning=planning, consent=True, reserve=lambda: True
        )

    def test_cloud_reading_sessions_in_both_modes(self):
        plan = {
            "title": "Read AI Engineering",
            "steps": [
                {
                    "title": "Read AI Engineering",
                    "minutes": 20,
                    "criterion": "Choose a section about evaluation and note your pace.",
                },
                {
                    "title": "Compare prompts",
                    "minutes": 15,
                    "criterion": "Test two prompts with the same questions.",
                },
            ],
        }
        content = json.dumps(plan)
        answer = self.reading(content)
        self.assertEqual(answer.source, "cloud_ai")
        self.assertIn("Chip Huyen (O’Reilly)", answer.answer)
        self.assertIn("Compare prompts (15 min)", answer.answer)
        messages = self.post.call_args.kwargs["json"]["messages"]
        self.assertIn("O'Reilly is the publisher", messages[0]["content"])
        self.assertEqual(len(messages), 2)
        draft = self.reading(content, True)
        self.assertEqual(draft.outline.model_dump(), plan)
        self.assertIsNone(draft.answer)
        self.assertEqual(self.post.call_count, 2)

    def test_reject_invented_or_generic_reading_details(self):
        for criterion in (
            "Read chapters 13–14 and test prompts.",
            "Study 600 pages on evaluation.",
            "Review prompts by John B. Oreilley.",
            "Read a section and take notes.",
        ):
            content = json.dumps(
                {
                    "title": "Read AI Engineering",
                    "steps": [
                        {"title": "Practice", "minutes": 25, "criterion": criterion}
                    ],
                }
            )
            for planning in (True, False):
                self.assertEqual(
                    self.reading(content, planning).cloud_failure, "invalid"
                )
        self.assertEqual(self.reading("| Book | Chapter |").cloud_failure, "invalid")

    def test_reading_reference_does_not_leak_to_other_books_or_general_ask(self):
        content = json.dumps(
            {
                "title": "Read a novel",
                "steps": [
                    {
                        "title": "Read chapter 3",
                        "minutes": 15,
                        "criterion": "Recall the turning point.",
                    }
                ],
            }
        )
        answer = self.reading(
            content, message="How to plan reading chapter 3 of a novel?"
        )
        self.assertIn("Read chapter 3", answer.answer)
        self.assertNotIn("Chip Huyen", str(self.post.call_args.kwargs))
        response = self.reading(
            "A bookmark marks a page.", message="What is a bookmark?"
        )
        self.assertEqual(response.answer, "A bookmark marks a page.")
