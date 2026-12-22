"""Offline weekly candidate staging and explicit, version-checked recovery.

Invoke from an operator's scheduler. Credentials and owner scope come from
the private job environment. This module never publishes a candidate.
"""

import argparse
import json
import os
from datetime import UTC, datetime, timedelta
from math import log
from statistics import fmean
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from sklearn.linear_model import LogisticRegression

from apps.api.personal import Artifact, Policy, band
from db.database import owner_transaction
from scripts.personal_fit import (
    InsufficientHistory,
    fit_candidate,
    partition,
    read_history,
)


def week_start(now):
    if now.tzinfo is None:
        raise ValueError("Use an aware clock")
    day = now.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    return day - timedelta(days=day.weekday())


def evaluate_later(model, validation, test):
    """Report later paired losses on display-eligible decisions. Never tune on test."""
    binary = model.target == "completion"
    calibration = None
    if binary:
        # Diagnostic only. The original served model is unchanged.
        def logit(p):
            p = max(1e-9, min(1 - 1e-9, p))
            return [log(p / (1 - p))]

        calibration = LogisticRegression().fit(
            [logit(model.score(x)[0]) for x, _ in validation],
            [y for _, y in validation],
        )
    losses = []
    through = datetime.fromisoformat(model.through)
    for x, y in test:
        if x.decided_at < through:
            raise ValueError("Test overlaps training")
        if x.decided_at == through:
            # Serving requires a strictly older model. Count this abstention in coverage.
            continue
        value, _ = model.score(x)
        evidence = model.bands[band(x, value)]
        if (
            evidence.count < model.policy.min_band
            or evidence.error > model.policy.max_error
        ):
            continue
        unit = 1 if binary else x.budget_minutes
        neutral = 0.5 * unit
        scores = [value, x.prior_value * unit, neutral]
        if calibration is not None:
            scores.append(float(calibration.predict_proba([logit(value)])[0, 1]))
        losses.append([abs(score - y) ** (2 if binary else 1) for score in scores])
    if not losses:
        return {"eligible": 0, "total": len(test), "coverage": 0.0}
    names = ["model", "history", "midpoint", "calibrated_diagnostic"][: len(losses[0])]
    return {
        "eligible": len(losses),
        "total": len(test),
        "coverage": len(losses) / len(test),
        **{
            name: fmean(column)
            for name, column in zip(names, zip(*losses, strict=True), strict=True)
        },
    }


def weekly(
    db,
    subject,
    target,
    policy: Policy,
    validation_days: int,
    test_days: int,
    expiry_days: int,
    *,
    now=None,
):
    """Stateless weekly job. Duplicate runners converge on one inactive version."""
    if min(validation_days, test_days, expiry_days) < 1:
        raise ValueError("Review windows and expiry must be positive")
    stop = week_start(now or datetime.now(UTC))
    test_start = stop - timedelta(days=test_days)
    validation_start = test_start - timedelta(days=validation_days)
    with owner_transaction(db, subject):
        last = db.execute("SELECT lifesync.last_personal(%s)", (target,)).fetchone()[0]
    if last and last >= test_start:
        return {"status": "already_staged"}
    rows = read_history(db, subject, target, stop)
    if not rows or (last and not any(last <= r["label_at"] < test_start for r in rows)):
        return {"status": "no_new_labels"}
    revision = f"weekly-{stop:%Y%m%d}"
    try:
        (train, validation, test), identity = partition(
            rows, policy, validation_start, test_start, stop
        )
        if target == "completion" and len({y for _, y in test}) < 2:
            return {"status": "insufficient_history"}
        model, metadata = fit_candidate(
            train, validation, identity, policy, revision, validation_start, test_start
        )
    except InsufficientHistory:
        return {"status": "insufficient_history"}
    result = evaluate_later(model, validation, test)
    if (
        result["eligible"] < policy.min_band
        or model.baseline_loss - model.validation_loss < policy.min_improvement
        or min(result["history"], result["midpoint"]) - result["model"]
        < policy.min_improvement
    ):
        return {"status": "withheld", "evaluation": result}
    metadata.update(
        test=result,
        test_until=stop.isoformat(),
        job="weekly-v1",
        synthetic=db.info.dbname == "lifesync_test",
    )
    with owner_transaction(db, subject):
        staged = db.execute(
            "SELECT lifesync.stage_personal(%s,%s,%s)",
            (
                Jsonb(model.model_dump()),
                Jsonb(metadata),
                stop + timedelta(days=expiry_days),
            ),
        ).fetchone()[0]
    return {
        "status": "pending_review" if staged else "already_staged",
        "evaluation": result,
    }


def rollback(db, subject, target, current, previous=None):
    """Trusted owner operator only. Without a prior revision, return to rules."""
    with owner_transaction(db, subject), db.cursor(row_factory=dict_row) as cur:
        cur.execute("SET LOCAL ROLE ls_owner")
        cur.execute("SELECT lifesync.lock_user()")
        active = cur.execute(
            """SELECT id,revision,trained_through FROM lifesync.model_versions
            WHERE target=%s AND active FOR UPDATE""",
            (target,),
        ).fetchone()
        if not active or active["revision"] != current:
            raise ValueError("Active revision changed")
        if previous is None:
            cur.execute(
                "UPDATE lifesync.model_versions SET active=false WHERE id=%s",
                (active["id"],),
            )
            return {"status": "rules"}
        row = cur.execute(
            """SELECT m.* FROM lifesync.model_versions m JOIN lifesync.users USING(user_id,data_epoch)
            WHERE target=%s AND revision=%s AND NOT active AND expires_at>clock_timestamp()
            AND trained_through<=%s AND metrics->>'review'='approved' AND parameters->>'format'='personal-v1'
            FOR UPDATE OF m""",
            (target, previous, active["trained_through"]),
        ).fetchone()
        if not row:
            raise ValueError("Prior revision unavailable")
        model = Artifact.model_validate(row["parameters"])
        if (
            model.checksum(subject) != row["metrics"]["sha256"]
            or model.revision != previous
            or model.target != target
            or model.epoch != row["data_epoch"]
            or datetime.fromisoformat(model.through) != row["trained_through"]
        ):
            raise ValueError("Invalid prior revision")
        cur.execute("SELECT lifesync.activate_personal(%s)", (row["id"],))
        return {"status": "rolled_back"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="command", required=True)
    train = actions.add_parser("weekly")
    for field in ("validation-days", "test-days", "expiry-days"):
        train.add_argument("--" + field, type=int, required=True)
    recover = actions.add_parser("rollback")
    recover.add_argument("--current", required=True)
    recover.add_argument("--previous")
    parser.add_argument("--target", required=True, choices=("focus", "completion"))
    args = parser.parse_args()
    subject = UUID(os.environ["LIFESYNC_JOB_SUBJECT"])
    with psycopg.connect(os.environ["LIFESYNC_DATABASE_URL"], autocommit=True) as db:
        if args.command == "weekly":
            policy = Policy.model_validate_json(os.environ["LIFESYNC_REVIEW_POLICY"])
            result = weekly(
                db,
                subject,
                args.target,
                policy,
                args.validation_days,
                args.test_days,
                args.expiry_days,
            )
        else:
            result = rollback(db, subject, args.target, args.current, args.previous)
    print(json.dumps({"status": result["status"]}))


if __name__ == "__main__":
    main()
