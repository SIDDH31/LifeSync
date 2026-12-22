"""LS-06 decision-time features and independent checks. No model fitting."""

from dataclasses import replace

import numpy as np
import pandas as pd
from preprocess import deadline_history
from sklearn.model_selection import GroupKFold
from study_data import studies

ALPHAS = (0.2, 0.5, 0.8)
TIME_FEATURES = ["previous", "gap_days", "recent_sd", "recent_change", "ewm_5"]
SUBMISSION_FEATURES = ["days_since_attempt", "smoothed_rate", "previous_late", "log_attempts"]


def series_keys(name):
    return ["id"] if name == "diary" else ["department", "team"]


def serial_features(rows, name, target):
    """Rolling-origin simulation. A prior report can inform the next decision."""
    keys = series_keys(name)
    if rows.duplicated(keys + ["stamp"]).any():
        raise ValueError("Ambiguous event order")
    x = rows.sort_values(keys + ["stamp"]).copy()
    groups = x.groupby(keys)
    gap = groups.stamp.diff()
    x["gap_days"] = gap.dt.days if name == "garment" else gap
    x["previous"] = groups[target].shift()
    x["recent_sd"] = groups[target].transform(lambda s: s.shift().rolling(7, min_periods=2).std())
    x["recent_change"] = x.previous - groups[target].shift(2)
    for alpha in ALPHAS:
        x[f"ewm_{int(alpha * 10)}"] = groups[target].transform(
            lambda s, alpha=alpha: s.shift().ewm(alpha=alpha, adjust=False).mean())
    return x.reindex(rows.index)


def submission_features(rows):
    x = rows.copy()
    if (x.date_submitted_prior >= x.stamp).any():
        raise ValueError("Same-day or future submission in history")
    x["days_since_attempt"] = x.stamp - x.date_submitted_prior
    hits = x.previous_hits.fillna(0)
    x["smoothed_rate"] = (hits + 1) / (x.previous_attempts + 2)
    x["previous_late"] = x.previous_attempts - hits
    x["log_attempts"] = np.log1p(x.previous_attempts)
    return x


def enrich(case):
    """Reattach by original indices. Preserve LS-05 sample membership and ordering."""
    rows = case.study.rows
    if not rows.index.is_unique:
        raise ValueError("Need unique source row keys")
    if case.binary:
        x = submission_features(rows)
        extra = SUBMISSION_FEATURES
    else:
        x = serial_features(rows, case.name, case.study.target)
        extra = TIME_FEATURES
    study = replace(case.study, rows=x, numeric=case.study.numeric + extra)
    parts = {k: x.loc[getattr(case, k).index] for k in ("train", "validation", "test")}
    return replace(case, study=study, **parts).validate()


def reserved_submission(case):
    """2014B is outside the LS-05 modeling samples. Never use later intake labels to fit."""
    rows = deadline_history(studies())
    earlier = case.study.rows.loc[case.study.rows.partition.eq("train"), "id_student"]
    keep = (rows.code_presentation.eq("2014B") & rows.date_submitted.ge(rows.stamp)
            & ~rows.id_student.isin(earlier))
    result = submission_features(rows.loc[keep])
    if (result.empty or set(result.id_student) & set(earlier)
            or case.train.date_submitted.max() > 200):
        raise ValueError("Transfer check cohort invalid")
    return result


def diary_folds(case):
    """Test days 24+ for held-out people. Their earlier reports may supply lagged inputs."""
    development = pd.concat([case.train, case.validation])
    for _, idx in GroupKFold(n_splits=5).split(case.test, groups=case.test.id):
        held = case.test.iloc[idx]
        train = development.loc[~development.id.isin(held.id)]
        if train.stamp.max() >= held.stamp.min() or set(train.id) & set(held.id):
            raise ValueError("Crossed diary participant or time boundary")
        yield train, held


def sequence_audit(case):
    """Count opportunities to use an uninterrupted history, within development only."""
    rows = pd.concat([case.train, case.validation])
    if case.binary:
        lengths = rows.groupby(["id_student", "code_module", "code_presentation"]).stamp.nunique()
        return {"enrolments": len(lengths), "median_decision_days": float(lengths.median()),
                    "max_decision_days": int(lengths.max()), "at_least_eight": int((lengths >= 8).sum())}
    keys = series_keys(case.name)
    rows = rows.sort_values(keys + ["stamp"])
    rows["run"] = rows.groupby(keys).gap_days.transform(lambda s: s.ne(1).cumsum())
    runs = rows.groupby(keys + ["run"]).size()
    return {"series": rows.groupby(keys).ngroups, "longest_run": int(runs.max()),
                "windows_7": int((runs-7).clip(lower=0).sum()),
                "windows_14": int((runs-14).clip(lower=0).sum()),
                "disjoint_7": int((runs//8).sum())}
