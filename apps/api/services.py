"""Owner-scoped use cases. All writes run under the same per-owner lock."""

import json
import logging
from datetime import timedelta
from itertools import groupby
from operator import itemgetter
from zoneinfo import ZoneInfo

import psycopg

from . import cloud_coach, domain, personal, study
from .common import Failure, required
from .scheduling import midnight


def conflict():
    return Failure(409, "conflict", "Operation conflicts with current state")


class Service:
    def __init__(self, repo, digest, headers):
        self.repo = repo
        self.digest = digest
        self.headers = headers
        self.etag = None

    def tag(self, row):
        return '"' + self.digest(json.dumps(row, default=str, sort_keys=True)) + '"'

    def output(self, row):
        self.etag = self.tag(required(row))
        return {k: v for k, v in row.items() if k != "_rev"}

    def check(self, row):
        new = self.headers.get("if-none-match")
        match = self.headers.get("if-match")
        if not new and not match:
            raise Failure(
                428, "precondition_required", "Supply If-Match or If-None-Match"
            )
        if (row is None and new == "*" and not match) or (
            row is not None and not new and match == self.tag(row)
        ):
            return
        raise Failure(412, "stale", "Reload the latest version")

    def profile(self, edit=None):
        row = self.repo.owner()
        if edit:
            self.check(row)
            self.repo.update("users", edit.model_dump())
            row = self.repo.owner()
        return {
            **self.output(row),
            "study_models": study.weights() is not None,
            "cloud_coach": cloud_coach.configured(),
        }

    def preferences(self, data=None):
        if data:
            self.check(self.repo.settings())
            self.repo.update("preferences", data.model_dump())
        return self.output(self.repo.settings())

    def consent(self, data):
        owner = self.repo.owner()
        self.check(owner)
        if (data.granted, data.adaptive) != (owner["ml_consent"], owner["adaptive"]):
            self.repo.one(
                "SELECT consent(%s,%s)",
                data.granted,
                "adaptive-v2" if data.adaptive else "personal-v1",
            )
        return self.profile()

    def reset_history(self):
        self.check(self.repo.owner())
        self.repo.one("SELECT lifesync_web.reset_history()")
        return self.profile()

    def rate_plan(self, item, rating):
        self.check(self.read("scheduled", item))
        self.repo.rate_plan(item, rating)
        return self.get("scheduled", item)

    def read(self, table, item):
        row = self.repo.get(table, item)
        return domain.session(row) if table == "focus_sessions" else row

    def get(self, table, item):
        return self.output(self.read(table, item))

    def listing(self, table, page):
        rows = self.repo.listing(table, page.limit, page.after)
        if table == "focus_sessions":
            rows = list(map(domain.session, rows))
        return [{k: v for k, v in row.items() if k != "_rev"} for row in rows]

    def edit(self, table, item, data):
        self.check(self.read(table, item))
        self.repo.update(table, data.model_dump(exclude_unset=True), item)
        return self.get(table, item)

    def delete(self, table, item):
        self.check(self.read(table, item))
        self.repo.remove(table, item)

    def retry_key(self, table, data, item=None):
        key = self.headers.get("idempotency-key", "")
        if not (
            1 <= len(key) <= 128 and key.isascii() and key.isprintable() and key.strip()
        ):
            raise Failure(422, "invalid_key", "Supply a valid Idempotency-Key")
        key = self.digest(f"{table}:{item}:{key}")
        body = self.tag(data.model_dump(mode="json"))
        replay = self.repo.retry(key)
        if replay and replay["body_hash"] != body:
            raise conflict()
        return key, body, replay

    def create_goal(self, data):
        """Accept a reviewed roadmap atomically. Never book or commit its tasks here."""
        key, body, replay = self.retry_key("goals", data)
        if replay:
            return self.get("goals", replay["resource"])
        clock = self.repo.calendar()
        if not 0 <= (data.deadline - clock["today"]).days <= 3650:
            raise Failure(
                422, "invalid_date", "Choose a deadline within the next 3650 days"
            )
        end = midnight(data.deadline + timedelta(days=1), ZoneInfo(clock["zone"]))
        goal = self.repo.create("goals", data.model_dump(exclude={"steps"}))
        for position, step in enumerate(data.steps, 1):
            task = self.repo.create(
                "tasks",
                {
                    "title": step.title,
                    "block_minutes": step.minutes,
                    "due_at": end,
                    "priority": 3 if position == 1 else 2,
                },
            )
            self.repo.link_step(goal, position, task, step.criterion)
        self.repo.remember(key, body, goal)
        return self.get("goals", goal)

    def command(self, table, data, item=None):
        key, body, replay = self.retry_key(table, data, item)
        if replay:
            return self.get(table, replay["resource"])

        if item:
            row = self.read(table, item)
            self.check(row)
            if table == "tasks":
                previous = row["state"]
                allowed = {
                    "open": {"complete", "defer", "cancel"},
                    "deferred": {"reopen", "complete", "cancel"},
                    "completed": {"reopen"},
                    "cancelled": {"reopen"},
                }
                if data.action not in allowed[previous]:
                    raise conflict()
                self.repo.one("SELECT task_event(%s,%s)", item, data.action)
            else:
                if row["state"] not in ("running", "paused"):
                    raise conflict()
                self.repo.one("SELECT timer_action(%s,%s)", item, data.action)
        elif table == "commitments":
            self.repo.get("tasks", data.task_id)
            item = self.repo.one("SELECT promise(%s) AS id", data.task_id)["id"]
            self.predict(item, "completion")
        elif table == "focus_sessions":
            if data.task_id:
                self.repo.get("tasks", data.task_id)
            item = self.repo.one(
                "SELECT start_focus(%s,%s) AS id", data.budget_minutes, data.task_id
            )["id"]
            self.predict(item, "focus")
        else:
            item = self.repo.create(table, data.model_dump())
        self.repo.remember(key, body, item)
        return self.get(table, item)

    def correct(self, item, data):
        row = self.repo.get("commitments", item)
        self.check(row)
        self.repo.one("SELECT task_event(%s,%s,%s)", row["task_id"], data.outcome, item)
        return self.get("commitments", item)

    def review(self, item, data):
        self.check(self.read("focus_sessions", item))
        self.repo.review(item, data)
        return self.get("focus_sessions", item)

    def habit_activity(self, day, page):
        if day > self.repo.calendar()["today"]:
            raise Failure(422, "future_day", "Cannot summarize a future day")
        rows = self.repo.habit_activity(day, page.limit, page.after)
        activities = []
        for item, group in groupby(rows, itemgetter("id")):
            statuses = {}
            log = tag = None
            for row in group:
                if row["local_date"] is None:
                    continue
                statuses[row["local_date"]] = row["status"]
                if row["local_date"] == day:
                    # Exactly the representation used by the individual edit guard.
                    tag = self.tag({k: v for k, v in row.items() if k != "id"})
                    log = {k: row[k] for k in ("local_date", "status", "zone")}
            activities.append(
                {
                    "id": item,
                    "log": log,
                    "etag": tag,
                    "streak": domain.habit_streak(day, statuses),
                }
            )
        return activities

    def habit_log(self, item, day, data=None, delete=False):
        self.repo.get("habits", item)
        row = self.repo.habit_log(item, day)
        if delete:
            self.check(required(row))
            return self.repo.delete_log(item, day)
        if data:
            self.check(row)
            self.repo.one("SELECT log_habit(%s,%s,%s)", item, day, data.status)
            row = self.repo.habit_log(item, day)
        return self.output(row)

    def daily(self, day, data=None, delete=False, partial=False):
        row = self.repo.daily(day)
        if delete:
            self.check(required(row))
            return self.repo.delete_daily(day)
        if data:
            self.check(row)
            if day > self.repo.calendar()["today"]:
                raise Failure(422, "future_day", "Cannot record a future day")
            self.repo.save_daily(day, data, partial)
            row = self.repo.daily(day)
        return self.output(row)

    def predict(self, item, target):
        # The tracking command survives a bad artifact or rejected estimate.
        try:
            with self.repo.db.transaction():
                row = self.repo.personal_input(item, target)
                if row is None:
                    return
                decision = personal.infer(row)
                if isinstance(decision, str):
                    self.repo.abstain(item, target, decision)
                else:
                    self.repo.issue(row, decision)
        except (psycopg.Error, ValueError, TypeError, ArithmeticError, RecursionError):
            logging.getLogger("lifesync").warning('{"event":"inference_failed"}')
            with self.repo.db.transaction():
                self.repo.abstain(item, target, "inference_failed")

    def forecast(self, item, target):
        row = self.repo.get(
            "focus_sessions" if target == "focus" else "commitments", item
        )
        result = (
            self.repo.one(
                "SELECT * FROM lifesync_web.forecast_detail(%s,%s)", item, target
            )
            or {}
        )
        reason = None
        if not self.repo.owner()["ml_consent"]:
            reason = "consent_disabled"
        elif not result:
            reason = "no_snapshot"
        elif result["value"] is None:
            reason = result["abstention"] or (
                "no_validated_model"
                if result["prior_count"]
                else "insufficient_history"
            )
        return self.output(
            {
                "target": target,
                "unit": "minutes" if target == "focus" else "probability",
                "status": "unavailable" if reason else "available",
                "reason": reason,
                "value": None if reason else result["value"],
                "version": None if reason else result["revision"],
                "decided_at": result.get("decided_at"),
                "horizon_at": row["cutoff_at"],
                "source": "rules" if reason else "ml",
                "guidance": domain.guidance(target, row) if reason else None,
                "factors": [] if reason else result["factors"],
                "support_count": None if reason else result["support_count"],
                "validation_error": None if reason else result["validation_error"],
                "rating": None if reason else result["rating"],
                "issued_at": None if reason else result["issued_at"],
                "outcome": result.get("outcome"),
                "observed_at": result.get("observed_at"),
            }
        )

    def rate(self, item, target, data):
        current = self.forecast(item, target)
        if current["source"] != "ml":
            raise conflict()
        self.check(current)
        if not self.repo.one(
            "SELECT lifesync_web.rate_forecast(%s,%s,%s) AS ok",
            item,
            target,
            data.rating,
        )["ok"]:
            raise conflict()
        return self.forecast(item, target)

    def patterns(self, period, day):
        today = self.repo.calendar()["today"]
        if day and day > today:
            raise Failure(422, "future_day", "Report date is in the future")
        start, end = domain.bounds(day or today, period)
        return self.repo.patterns(start, min(end, today))

    def report(self, period, day):
        calendar = self.repo.calendar()
        today = calendar["today"]
        if day and day > today:
            raise Failure(422, "future_day", "Report date is in the future")
        start, end = domain.bounds(day or today, period)
        through = min(today, end)
        days = self.repo.metrics(start, through)
        totals = domain.totals(days)
        for d in days:
            if d["focus_minutes"] is not None:
                d["focus_minutes"] = round(d["focus_minutes"], 1)
        return {
            "zone": calendar["zone"],
            "period": period,
            "start": start,
            "through": through,
            "so_far": end >= today,
            "totals": totals,
            "days": days,
        }
