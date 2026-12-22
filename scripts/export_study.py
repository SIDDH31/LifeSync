"""Build or verify Planify's public study comparison data, offline. Never run in the API."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from baseline_data import load_benchmarks

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apps.api.study_math import diary_scores, lookup_coursework

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "apps/api/study_weights.json"
PINNED = {
    "phase5/diary_Linear.joblib": "17eb8793972d40dff06169bcf0502aecde7e3189b12118a14964e06b7c97b02a",
    "phase5/oulad_Tree.joblib": "49a566d4154465bfebf53075e9ae7fbae2d3b2d2b39c3ef70cb80e2caf5c2e95",
    "phase6/LS-06-v3/diary_EWMA.joblib": "9d39de0aedfc51b203af8e124ff7192817c0f9359fe83839ab5a14d82dfc1b08",
}


def trusted_models():
    # Only these locally trained artifacts are eligible for deserialization.
    files = []
    for name, expected in PINNED.items():
        path = ROOT / "artifacts" / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Unexpected artifact: {name}")
        files.append(path)
    return [joblib.load(path) for path in files]


def diary_export(case, linear, smoother):
    # The four wellness columns are uncollected by design. Average the fitted
    # predictions over their development distribution, including missingness.
    # The resulting function is affine in the three observed history features.
    assert case.fields[4:] == [
        "yesterday_learning_goal_achievement",
        "past_mean",
        "past_count",
    ]
    probe = pd.concat([case.train, case.validation])[case.fields].copy()
    values = []
    for vector in np.vstack([np.zeros(3), np.eye(3)]):
        probe.iloc[:, 4:] = vector
        values.append(linear.predict(probe).mean())
    predictions = np.array(values)
    assert smoother.column == "ewm_2"
    return {
        "intercept": round(float(predictions[0]), 12),
        "coefficients": (predictions[1:] - predictions[0]).round(12).tolist(),
        "alpha": int(smoother.column.split("_")[1]) / 10,
        "mean": float(smoother.fallback),
    }


def coursework_export(case, tree):
    # Preserve the observed joint mix of modules, days, weights and workload.
    # Only tutor-marked assessments with at least one earlier submission.
    dev = pd.concat([case.train, case.validation])
    rows = eligible(dev)
    predicted = rows.assign(score=tree.predict_proba(rows[case.fields])[:, 1])
    groups = predicted.groupby(["previous_hits", "previous_attempts"]).score
    cells = {
        f"{int(h)}/{int(n)}": [len(scores), round(float(scores.mean()), 12)]
        for (h, n), scores in groups
        if len(scores) >= tree[-1].min_samples_leaf
    }
    return {"cells": cells, "mean": float(rows.on_time.mean())}


def eligible(frame):
    rows = frame.loc[frame.assessment_type.eq("TMA") & frame.previous_attempts.gt(0)]
    if not (rows.date_submitted_prior < rows.stamp).all():
        raise ValueError("Submission history crossed the seven-day cutoff")
    return rows


def evaluate_diary(case, params, linear, smoother):
    # Replay up to seven consecutive completed days, ending before the target.
    # A gap starts a new prefix. The holdout never enters the exported constants.
    rows = case.study.rows
    history = rows.set_index(["id", "stamp"])[case.study.target].to_dict()
    examples, labels = [], []
    for row in case.test.itertuples():
        values = []
        for day in range(row.stamp - 1, row.stamp - 8, -1):
            rating = history.get((row.id, day))
            if pd.isna(rating):
                break
            values.append(int(rating))
        if values:
            examples.append(values[::-1])
            labels.append(getattr(row, case.study.target))
    replay = np.array([diary_scores(params, seq) for seq in examples])
    inputs = pd.DataFrame(np.nan, index=range(len(labels)), columns=case.fields)
    inputs.iloc[:, 4:] = [[seq[-1], np.mean(seq), len(seq)] for seq in examples]
    # Cross-check with predictions averaged over development wellness columns.
    reference = pd.concat([case.train, case.validation])[case.fields].copy()
    for idx in np.linspace(0, len(examples) - 1, 12, dtype=int):
        reference.iloc[:, 4:] = inputs.iloc[idx, 4:].to_numpy()
        np.testing.assert_allclose(
            replay[idx, 0], linear.predict(reference).mean(), atol=1e-10, rtol=0
        )
    masked = linear.predict(inputs)
    np.testing.assert_allclose(
        replay[:, 0] - replay[0, 0], masked - masked[0], atol=1e-10, rtol=0
    )
    ew = [
        pd.Series(seq).ewm(alpha=params["alpha"], adjust=False).mean().iloc[-1]
        for seq in examples
    ]
    np.testing.assert_allclose(
        replay[:, 1],
        smoother.predict(pd.DataFrame({smoother.column: ew})),
        atol=1e-10,
        rtol=0,
    )
    print("Diary", len(labels), "/", len(case.test), "MAE")
    for name, pred in [
        ("constant", params["mean"]),
        ("recent mean", inputs.past_mean),
        ("all missing", masked),
        ("marginal linear", replay[:, 0]),
        ("smoothing", replay[:, 1]),
    ]:
        print(name, float(np.abs(np.asarray(labels) - pred).mean()))


def evaluate_coursework(case, params):
    rows = eligible(case.test)
    observed = []
    for row in rows.itertuples():
        match = lookup_coursework(
            params, int(row.previous_hits), int(row.previous_attempts)
        )
        if match:
            observed.append((row.on_time, match[1], row.prior_timeliness))
    y, prediction, prior = np.asarray(observed).T
    print("Coursework", len(y), "/", len(rows), "Brier")
    for name, pred in [
        ("constant", params["mean"]),
        ("prior fraction", prior),
        ("tree groups", prediction),
    ]:
        print(name, float(np.mean((y - pred) ** 2)))


def main(write):
    (course, _, diary), _ = load_benchmarks()
    linear, tree, smoother = trusted_models()
    payload = {
        "version": "study-v1",
        "artifacts": PINNED,
        "diary": diary_export(diary, linear, smoother),
        "coursework": coursework_export(course, tree),
    }
    encoded = (
        json.dumps(payload, sort_keys=True, indent=2, allow_nan=False) + "\n"
    ).encode()
    evaluate_diary(diary, payload["diary"], linear, smoother)
    evaluate_coursework(course, payload["coursework"])
    if write:
        DEST.write_bytes(encoded)
    elif DEST.read_bytes().replace(b"\r\n", b"\n") != encoded:
        raise ValueError("The checked-in model export differs")
    print("study-v1", len(encoded), hashlib.sha256(encoded).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    main(parser.parse_args().write)
