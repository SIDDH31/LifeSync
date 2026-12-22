"""Phase 12 supplemental checks. Run python -m apps.api.tests.review from the root.

All accounts, logs and tasks are synthetic. Timings are diagnostic, with no
machine-specific pass threshold. External identity is simulated.
"""

import logging
import re
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from random import Random
from statistics import median, quantiles
from threading import Barrier
from time import perf_counter
from uuid import uuid4

from apps.api.scheduling import schedule
from apps.api.tests import test_api
from apps.api.tests.personal_fixture import fixture_owner
from apps.api.tests.test_scheduling import at, calendar, task, window


class Review(test_api.ApiTests):
    def check_anonymous_routes(self):
        paths = self.client.get("/openapi.json").json()["paths"]
        checked = 0
        for path, methods in paths.items():
            if path.startswith(test_api.PREFIX + "/auth/"):
                continue
            endpoint = re.sub(r"\{item\}", str(uuid4()), path).replace(
                "{day}", "2026-01-01"
            )
            for method, operation in methods.items():
                with self.subTest(method=method, path=path):
                    self.assertTrue(operation.get("security"))
                    response = self.client.request(
                        method, endpoint, headers=test_api.key(), json={}
                    )
                    self.assertEqual(response.status_code, 401)
                    self.assertEqual(response.json()["code"], "session_required")
                    self.assertIn("no-store", response.headers["Cache-Control"])
                    self.assertEqual(
                        response.headers["X-Content-Type-Options"], "nosniff"
                    )
                    self.assertEqual(response.headers["X-Frame-Options"], "DENY")
                    self.assertEqual(response.headers["Referrer-Policy"], "no-referrer")
                    self.assertIn(
                        "max-age", response.headers["Strict-Transport-Security"]
                    )
                    checked += 1
        self.assertGreater(checked, 0)
        print("Anonymous operations checked", checked)

    def check_concurrent_accounts(self):
        # Use independent cookie jars and request transactions for each owner.
        clients = [self.client, self.browser(), self.browser(), self.browser()]
        ready = Barrier(len(clients), timeout=20)

        def read_own_task(client):
            title = f"Synthetic task {uuid4()}"
            item = self.call(
                "POST", "/tasks", 201, {"title": title}, test_api.key(), client
            )
            expected = item.json()["id"]
            samples = []
            ready.wait()
            for _ in range(10):
                start = perf_counter()
                tasks = self.call("GET", "/tasks", client=client).json()
                samples.append((perf_counter() - start) * 1000)
                self.assertEqual(
                    [(t["id"], t["title"]) for t in tasks], [(expected, title)]
                )
            return samples

        for client in clients:
            self.register(client)
        with ThreadPoolExecutor(max_workers=len(clients)) as pool:
            times = [ms for run in pool.map(read_own_task, clients) for ms in run]
        print(
            "Concurrent owner reads",
            len(times),
            "median ms",
            round(median(times), 2),
            "p95 ms",
            round(quantiles(times, n=100, method="inclusive")[94], 2),
        )

    def measure_habits(self):
        subject = self.provider.users[self.register()]
        day = datetime.now(UTC).date()
        with fixture_owner(self.db, subject):
            self.db.execute("""INSERT INTO habits(name,started)
                SELECT 'Fixture '||i,current_date-5 FROM generate_series(1,8) i""")
            self.db.execute("""INSERT INTO habit_logs(habit_id,local_date,status,zone)
                SELECT h.id,current_date-i,'done','UTC' FROM habits h
                CROSS JOIN generate_series(0,2) i""")
        ids = [h["id"] for h in self.call("GET", "/habits").json()]
        self.assertEqual(len(ids), 8)

        def individual():
            for item in ids:
                for i in range(4):
                    response = self.call(
                        "GET",
                        f"/habits/{item}/logs/{day - timedelta(days=i)}",
                        404 if i == 3 else 200,
                    )
                    if i < 3:
                        self.assertEqual(response.json()["status"], "done")

        def batch():
            summary = self.call("GET", f"/habit-activity/{day}?limit=100").json()
            self.assertEqual([x["id"] for x in summary], ids)
            self.assertTrue(
                all(x["streak"] == 3 and x["log"]["status"] == "done" for x in summary)
            )

        for read, n in [(individual, 3), (batch, 10)]:
            times = []
            for _ in range(n):
                start = perf_counter()
                read()
                times.append((perf_counter() - start) * 1000)
            print(
                "Synthetic habit reads",
                read.__name__,
                n,
                "runs, median ms",
                round(median(times), 2),
            )


class CalendarReview(unittest.TestCase):
    def check_calendar(self):
        rng = Random(1200)
        for days in (1, 7):
            times = []
            results = []
            for _ in range(5):
                gap = rng.randrange(5, 16)
                tasks = [
                    task(
                        i,
                        rng.choice((15, 30, 45, 60)),
                        rng.randint(1, 3),
                        rng.randint(1, 3),
                        due=at(rng.randint(11, 18), day=rng.randrange(days)),
                    )
                    for i in range(50)
                ]
                free = [window(at(8, day=d), at(18, day=d)) for d in range(days)]
                busy = [
                    window(at(12, day=d), at(13, day=d), "busy") for d in range(days)
                ]
                start = perf_counter()
                cal = calendar(
                    *free,
                    *busy,
                    pins=[
                        {"task_id": 100 + d, **window(at(15, day=d), at(15, 20, day=d))}
                        for d in range(days)
                    ],
                    days=days,
                    break_minutes=gap,
                    daily_limit=300,
                    strict_hours=True,
                    preferred_start=at(9).time(),
                    preferred_end=at(17).time(),
                )
                plan = schedule(cal, tasks)
                times.append((perf_counter() - start) * 1000)
                results.append(plan["status"])
                picks = plan["suggestions"]
                self.assertTrue(picks)
                self.assertGreaterEqual(
                    plan["result"]["objective"], plan["baseline"]["objective"]
                )
                self.assertEqual(len(picks), len({x["task_id"] for x in picks}))
                loads = [20] * days  # Reserved minutes count toward the work cap.
                last = None
                for x in picks:
                    a, b = x["starts_at"], x["ends_at"]
                    d = (a.date() - at(0).date()).days
                    self.assertIn(d, range(days))
                    item = tasks[x["task_id"]]
                    self.assertEqual(b - a, timedelta(minutes=item["block_minutes"]))
                    self.assertLessEqual(b, item["due_at"])
                    self.assertTrue(at(9, day=d) <= a < b <= at(17, day=d))
                    rest = timedelta(minutes=gap)
                    # Calendar events may occupy gaps. Reserved work needs a gap.
                    self.assertTrue(b <= at(12, day=d) or a >= at(13, day=d))
                    self.assertTrue(
                        b + rest <= at(15, day=d) or a >= at(15, 20, day=d) + rest
                    )
                    if last:
                        self.assertGreaterEqual(a, last + rest)
                    last = b
                    loads[d] += item["block_minutes"]
                self.assertLessEqual(max(loads), 300)
            print(
                "Synthetic planner",
                days,
                "days, median ms",
                round(median(times), 2),
                "max",
                round(max(times), 2),
                results,
            )


if __name__ == "__main__":
    logging.getLogger("lifesync").setLevel(logging.WARNING)
    suite = unittest.TestSuite(
        [
            Review("check_anonymous_routes"),
            Review("check_concurrent_accounts"),
            Review("measure_habits"),
            CalendarReview("check_calendar"),
        ]
    )
    raise SystemExit(
        0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    )
