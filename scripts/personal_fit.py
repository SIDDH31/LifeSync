"""Private fitting adapter. Does not publish models or run in the HTTP process."""

from datetime import UTC, datetime
from itertools import pairwise
from math import isclose, isfinite
from statistics import fmean

from psycopg.rows import dict_row
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from apps.api.personal import ALGORITHM, Artifact, Policy, Snapshot, band
from db.database import owner_transaction


def read_history(db, subject, target, cutoff):
    """Use the trainer login. Release the account lock before doing any fitting."""
    if target not in ALGORITHM or not cutoff.tzinfo or cutoff > datetime.now(UTC):
        raise ValueError("Invalid request for historical observations")
    with owner_transaction(db, subject), db.cursor(row_factory=dict_row) as cur:
        return cur.execute(
            "SELECT * FROM lifesync.training_rows(%s,%s,false)", (target, cutoff)
        ).fetchall()


class InsufficientHistory(ValueError):
    """Eligible rows or classes are missing. Invalid input must still fail."""


def partition(rows, policy: Policy, *ends):
    """Build two or three disjoint folds. Purge labels crossing their fold end."""
    if (
        len(ends) not in (2, 3)
        or any(not end.tzinfo for end in ends)
        or any(a >= b for a, b in pairwise(ends))
        or ends[-1] > datetime.now(UTC)
    ):
        raise ValueError("Invalid training dates")
    folds = [[] for _ in ends]
    keys = set()
    seen = set()
    for row in rows:
        if row["decided_at"] >= ends[-1] or row["label_at"] >= ends[-1]:
            continue
        index = next(i for i, end in enumerate(ends) if row["decided_at"] < end)
        boundary = ends[index]
        if row["label_at"] >= boundary or row["horizon_at"] > boundary:
            continue
        keys.add((row["user_id"], row["target"], row["data_epoch"], row["synthetic"]))
        if len(keys) > 1 or row["decision_id"] in seen:
            raise ValueError("Mixed history or duplicate decision")
        seen.add(row["decision_id"])
        x = Snapshot.from_row(row)
        y = row["label"]
        if (
            row["label_at"] < x.decided_at
            or not isfinite(y)
            or (
                x.target == "completion"
                and (y not in (0, 1) or row["label_at"] < x.horizon_at)
            )
            or (x.target == "focus" and not 0 <= y <= x.budget_minutes)
        ):
            raise ValueError("Invalid label or observation time")
        if x.prior_count >= policy.min_history:
            folds[index].append((x, y))
    if len(folds[0]) < policy.min_fit or any(
        len(fold) < policy.min_band for fold in folds[1:]
    ):
        raise InsufficientHistory("Insufficient eligible history")
    return folds, keys.pop()


def split(rows, policy: Policy, validation_start, cutoff):
    (train, validation), identity = partition(rows, policy, validation_start, cutoff)
    return train, validation, identity


def candidate(
    rows, policy: Policy, revision: str, validation_start: datetime, cutoff: datetime
):
    """One fixed fold. A reviewer must reserve later, independent days for testing."""
    train, validation, identity = split(rows, policy, validation_start, cutoff)
    return fit_candidate(
        train, validation, identity, policy, revision, validation_start, cutoff
    )


def fit_candidate(
    train, validation, identity, policy, revision, validation_start, cutoff
):
    """Use the same prevalidated folds for fitting, scoring and diagnostics."""
    owner, target, epoch, synthetic = identity
    binary = target == "completion"
    if binary and any(len({y for _, y in group}) != 2 for group in (train, validation)):
        raise InsufficientHistory("Both classes required in each period")
    estimator = LogisticRegression(max_iter=1000) if binary else Ridge(alpha=1.0)
    model = make_pipeline(StandardScaler(), estimator)
    model.fit(
        [list(x.features().values()) for x, _ in train],
        [y if binary else y / x.budget_minutes for x, y in train],
    )
    scaler = model[0]
    parameters = {
        "format": "personal-v1",
        "target": target,
        "algorithm": ALGORITHM[target],
        "revision": revision,
        "epoch": epoch,
        "through": cutoff.astimezone(UTC).isoformat(),
        "fit_rows": len(train),
        "policy": policy,
        "names": list(train[0][0].features()),
        "means": scaler.mean_.tolist(),
        "scales": scaler.scale_.tolist(),
        "weights": estimator.coef_.ravel().tolist(),
        "intercept": float(estimator.intercept_[0] if binary else estimator.intercept_),
    }
    inputs = [list(x.features().values()) for x, _ in validation]
    expected = (
        model.predict_proba(inputs)[:, 1]
        if binary
        else model.predict(inputs).clip(0, 1)
    )
    groups = [[] for _ in range(4)]
    losses, baselines = [], []
    for (x, y), score in zip(validation, expected, strict=True):
        unit = 1 if binary else x.budget_minutes
        value = float(score * unit)
        groups[band(x, value)].append(value - y)
        losses.append((value - y) ** 2 if binary else abs(value - y))
        baselines.append(
            (x.prior_value - y) ** 2 if binary else abs(x.prior_value * unit - y)
        )
    # Probability reliability uses the absolute gap between mean estimate and observed rate.
    # Focus uses mean absolute error in minutes for similar planned durations.
    evidence = [
        {
            "count": len(g),
            "error": (abs(fmean(g)) if binary else fmean(map(abs, g))) if g else 0.0,
        }
        for g in groups
    ]
    artifact = Artifact(
        **parameters,
        baseline_loss=fmean(baselines),
        validation_loss=fmean(losses),
        bands=evidence,
    )
    exported = Artifact.model_validate_json(artifact.model_dump_json())
    for (x, _), score in zip(validation, expected, strict=True):
        value, _ = exported.score(x)
        if not isclose(
            value,
            score * (1 if binary else x.budget_minutes),
            abs_tol=1e-10,
            rel_tol=1e-10,
        ):
            raise ValueError("Training and serving predictions differ")
    return exported, {
        "sha256": exported.checksum(owner),
        "review": "pending",
        "synthetic": synthetic,
        "validation_start": validation_start.isoformat(),
        "validation_rows": len(validation),
    }
