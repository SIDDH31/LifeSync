"""Aggregate diagnostics. No person-level outputs in research reports."""

from time import perf_counter_ns

import numpy as np
import pandas as pd
import xgboost as xgb
from baselines import SEED, classification
from sklearn import metrics
from sklearn.inspection import permutation_importance


def predict(model, x, binary):
    return model.predict_proba(x)[:, 1] if binary else model.predict(x)


def losses(y, p, binary):
    return (y-p)**2 if binary else np.abs(y-p)


def evaluate(y, p, binary):
    y, p = np.asarray(y), np.asarray(p, dtype=float)
    if not np.isfinite(p).all() or y.shape != p.shape:
        raise ValueError("Invalid predictions")
    if binary:
        result = classification(y, p)
        late, missed = result["confusion"][0]
        uncertain = np.abs(p-.5) <= .1
        result.update(late_recall=late/(late+missed), ambiguous_share=float(uncertain.mean()),
                      log_loss=metrics.log_loss(y, p), mean_probability=float(p.mean()))
        return result
    return {"mae": metrics.mean_absolute_error(y, p), "rmse": metrics.root_mean_squared_error(y, p),
                "r2": metrics.r2_score(y, p), "bias": float((p-y).mean())}


def paired_interval(difference, groups, repeats=1000):
    """Percentile CI on paired mean loss difference, resampling whole groups."""
    codes, names = pd.factorize(groups)
    totals = np.bincount(codes, weights=difference)
    counts = np.bincount(codes)
    rng = np.random.default_rng(SEED)
    draws = []
    for first in range(0, repeats, 50):
        idx = rng.integers(len(names), size=(min(50, repeats-first), len(names)))
        draws.extend(totals[idx].sum(axis=1)/counts[idx].sum(axis=1))
    return {"groups": len(names), "delta": float(np.mean(difference)),
                "ci95": np.quantile(draws, [.025, .975]).tolist()}


def interval_radius(y, p, level=.90):
    residuals = np.sort(np.abs(np.asarray(y)-p))
    rank = int(np.ceil((len(residuals)+1)*level))
    if rank > len(residuals):
        raise ValueError("Insufficient calibration sample")
    return float(residuals[rank-1])


def slices(case, p):
    frame = case.test
    y = frame[case.study.target].to_numpy()
    masks = {}
    for i, block in enumerate(np.array_split(np.sort(frame.stamp.unique()), 3)):
        masks[f"period_{i+1}"] = frame.stamp.isin(block)
    if case.binary:
        masks["no_attempts"] = frame.previous_attempts.eq(0)
        masks["has_attempts"] = frame.previous_attempts.gt(0)
        for key in sorted(frame.code_module.unique()):
            masks["module_"+key] = frame.code_module.eq(key)
    elif case.name == "garment":
        for key in sorted(frame.department.unique()):
            masks[key] = frame.department.eq(key)
    else:
        masks["missed_previous_day"] = frame.yesterday_learning_goal_achievement.isna()
        masks["reported_previous_day"] = ~masks["missed_previous_day"]
    reports = {}
    for label, mask in masks.items():
        if not mask.any():
            continue
        dates = frame.stamp[mask]
        truth, pred = y[mask], p[mask]
        row = {"n": len(truth), "start": str(dates.min()), "end": str(dates.max()),
                   "loss": float(losses(truth, pred, case.binary).mean()),
                   "bias": float((pred-truth).mean()), "observed": float(truth.mean())}
        if case.binary and (truth == 0).any():
            row["late_recall"] = float((pred[truth == 0] < .5).mean())
        reports[label] = row
    return reports


def latency(model, frame, binary):
    """Warm process, one ready-to-transform row, prediction and preprocessing included."""
    rows = [frame.iloc[[i]] for i in np.linspace(0, len(frame)-1, 55, dtype=int)]
    times = []
    for row in rows:
        start = perf_counter_ns()
        predict(model, row, binary)
        times.append((perf_counter_ns()-start)/1e6)
    p50, p95 = np.percentile(times[5:], [50, 95])
    return {"median_ms": float(p50), "p95_ms": float(p95)}


def explain(case, model, family):
    """Explain the training-only fit on a fixed validation sample."""
    sample = case.validation.sample(n=min(1500, len(case.validation)), random_state=SEED)
    x = sample[case.fields]
    pi = permutation_importance(model, x, sample[case.study.target], n_repeats=5,
                                random_state=SEED, scoring="neg_brier_score" if case.binary
                                else "neg_mean_absolute_error")
    prep, estimator = model.steps[0][1], model.steps[1][1]
    z = prep.transform(x)
    if family == "XGB":
        booster = estimator.get_booster()
        data = xgb.DMatrix(z, nthread=1)
        contributions = booster.predict(data, pred_contribs=True)
        output = booster.predict(data, output_margin=True)
        gains = booster.get_score(importance_type="total_gain")
        gain = np.array([gains.get(col, 0.) for col in z.columns])
    else:
        booster = estimator.booster_
        contributions = booster.predict(z, pred_contrib=True, num_threads=1)
        output = booster.predict(z, raw_score=True, num_threads=1)
        gain = booster.feature_importance(importance_type="gain")
    np.testing.assert_allclose(contributions.sum(axis=1), output, atol=2e-5, rtol=1e-5)
    # Sum signed dummy and missing-indicator contributions before taking magnitudes.
    grouped = np.zeros((len(x), len(case.fields)))
    totals = np.zeros(len(case.fields))
    for j, col in enumerate(z.columns):
        feature = col.split("__", 1)[1].removeprefix("missingindicator_")
        if col.startswith("cat__"):
            feature = next(c for c in case.study.categories if feature.startswith(c+"_"))
        k = case.fields.index(feature)
        grouped[:, k] += contributions[:, j]
        totals[k] += gain[j]
    return {"n": len(x), "gain": (totals / totals.sum()).tolist(),
                "shap_abs": np.abs(grouped).mean(axis=0).tolist(),
                "max_additivity_error": float(np.max(np.abs(contributions.sum(axis=1)-output))),
                "permutation": pi.importances_mean.tolist(), "permutation_sd": pi.importances_std.tolist()}
