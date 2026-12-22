"""Build separate research matrices. Run from the repository with python scripts/preprocess.py."""

import json
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
from acquire import DATA
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, RobustScaler
from study_data import studies


@dataclass
class Study:
    rows: pd.DataFrame
    target: str
    numeric: list[str]
    categories: list[str]
    split: str


def student(df):
    # Static school records lack a reliable ID. Assign whole schools together.
    x = df.copy()
    x["partition"] = np.where(x.school.eq("GP"), "train", "holdout")
    return Study(x, "G3", ["age", "traveltime", "failures", "studytime"],
                 ["schoolsup", "higher", "internet"], "GP / MS school transfer")


def garment(df):
    x = df.copy()
    x["stamp"] = pd.to_datetime(x.date, format="%m/%d/%Y")
    x["weekday"] = x.stamp.dt.day_name()
    x["department"] = x.department.str.strip().replace({"sweing": "sewing"})
    x = x.sort_values("stamp").reset_index(drop=True)
    keys = ["team", "department"]
    if x.duplicated(keys + ["stamp"]).any():
        raise ValueError("Team dates must be unique within department")
    x["prior_output"] = x.groupby(keys).actual_productivity.transform(
        lambda s: s.shift().rolling(5, min_periods=1).mean())
    x["partition"] = np.where(x.stamp < "2015-03-01", "train", "holdout")
    return Study(x, "actual_productivity", ["targeted_productivity", "prior_output"],
                 ["weekday", "department"], "March 2015 onwards")


def daily(df, name):
    """Predict a reported outcome for day d from days strictly before d."""
    x = df.copy()
    if name == "diary":
        x["stamp"] = x.day
        cutoff = 24
        target = "learning_goal_achievement"
        fields = ["sleep_quality", "physical_activity", "pa", "na", target]
    else:
        x["stamp"] = pd.to_datetime(x.date, format="%Y-%m-%d")
        cutoff = pd.Timestamp("2013-05-15")
        target = "stress_level"
        x["sleep_duration"] = x.sleep_duration.where(x.sleep_duration.between(0, 24))
        fields = ["sleep_duration", "sleep_quality", target]
    x = x.sort_values(["id", "stamp"]).reset_index(drop=True)
    if x.duplicated(["id", "stamp"]).any():
        raise ValueError("Duplicate user-day")
    grouped = x.groupby("id")
    gap = grouped.stamp.diff()
    adjacent = gap.eq(1 if name == "diary" else pd.Timedelta(days=1))
    prior = grouped[fields].shift().where(adjacent, np.nan).add_prefix("yesterday_")
    x = x.join(prior)
    x["past_mean"] = grouped[target].transform(lambda s: s.shift().rolling(7, min_periods=1).mean())
    x["past_count"] = grouped[target].transform(lambda s: s.shift().rolling(7, min_periods=1).count())
    features = [*prior, "past_mean", "past_count"]
    if name == "wang":
        x["weekday"] = x.stamp.dt.day_name()
        x["sleep_sd"] = grouped.sleep_duration.transform(
            lambda s: s.shift().rolling(7, min_periods=2).std())
        features.append("sleep_sd")
    x["partition"] = np.where(x.stamp < cutoff, "train", "holdout")
    return Study(x, target, features, ["weekday"] if name == "wang" else [], str(cutoff))


def beck(df):
    x = df.copy()
    x["stamp"] = (pd.to_datetime(x.date, format="%Y-%m-%d") +
                  pd.to_timedelta(x.hour, unit="h") + pd.to_timedelta(x.minute, unit="m"))
    if x.duplicated(["id", "stamp"]).any():
        raise ValueError("Ambiguous response order")
    x = x.sort_values(["id", "stamp"]).reset_index(drop=True)
    g = x.groupby("id")
    x["weekday"] = x.stamp.dt.day_name()
    angle = 2 * np.pi * (x.hour + x.minute / 60) / 24
    x["hour_sin"], x["hour_cos"] = np.sin(angle), np.cos(angle)
    x["gap_hours"] = g.stamp.diff().dt.total_seconds() / 3600
    x["prior_rate"] = g.procrastinating.transform(lambda s: s.shift().expanding().mean())
    x["prior_energy"] = g.energetic.transform(lambda s: s.shift().ffill())
    x["partition"] = np.where(x.stamp < "2019-01-01", "train", "holdout")
    return Study(x, "procrastinating", ["hour_sin", "hour_cos", "gap_hours", "prior_rate",
                                        "prior_energy"], ["weekday"], "2019-01-01")


def ordered_attempts(frame):
    """Break tied forecast dates by identity, independent of source order and outcomes."""
    keys = ["id_assessment", "id_student"]
    if frame.duplicated(keys).any():
        raise ValueError("Duplicate student assessment")
    return frame.sort_values(["stamp", *keys]).reset_index(drop=True)


def deadline_history(tables):
    """Build strictly prior histories before selecting eligible presentations."""
    attempts = tables["studentAssessment"]
    definitions = tables["assessments"]
    keys = ["code_module", "code_presentation"]
    definitions = definitions[definitions.date.notna()].copy()
    # Schedule density counts assessment definitions, independent of who submitted.
    schedule = definitions.merge(definitions[keys + ["date"]], on=keys, suffixes=("", "_other"))
    nearby = schedule.date_other.between(schedule.date - 7, schedule.date)
    workload = schedule.loc[nearby].groupby("id_assessment").size()
    x = attempts.loc[attempts.is_banked.eq(0)].merge(definitions, on="id_assessment",
                                                      validate="many_to_one")
    x["stamp"] = x.date - 7
    x["due_in_window"] = x.id_assessment.map(workload)
    x["on_time"] = (x.date_submitted <= x.date).astype(int)
    # Only earlier, observed submissions in the same enrolment can enter this rate.
    # Collapse same-day submissions so their ordering cannot change a feature.
    cohort = keys + ["id_student"]
    events = (x.groupby(cohort + ["date_submitted"], as_index=False)
              .agg(previous_hits=("on_time", "sum"), previous_attempts=("on_time", "size"))
              .sort_values("date_submitted"))
    counts = ["previous_hits", "previous_attempts"]
    events[counts] = events.groupby(cohort)[counts].cumsum()
    x["stamp"] = x.stamp.astype(int)
    x = pd.merge_asof(ordered_attempts(x), events, left_on="stamp",
                      right_on="date_submitted", by=cohort, direction="backward",
                      allow_exact_matches=False, suffixes=("", "_prior"))
    x["prior_timeliness"] = x.previous_hits / x.previous_attempts
    x["previous_attempts"] = x.previous_attempts.fillna(0)
    return x


def deadlines(tables):
    """Retrospective timeliness among non-banked, recorded attempts at a seven-day horizon."""
    x = deadline_history(tables)
    # Use 2013 starts for fitting and October 2014 for holdout. February 2014 is a gap.
    # Only labels observed by day 300 enter training, before the later presentation starts.
    train = x.code_presentation.isin(["2013B", "2013J"]) & x.date_submitted.le(300)
    test = x.code_presentation.eq("2014J")
    x["partition"] = np.where(train, "train", "holdout")
    x = x.loc[(train | test) & x.date_submitted.ge(x.stamp)].copy()
    return Study(x, "on_time", ["weight", "due_in_window", "stamp", "prior_timeliness",
                                "previous_attempts"],
                 ["assessment_type", "code_module"], "2013 starts through day 300 / 2014J")


def build(tables):
    return {"mat": student(tables["mat"]), "por": student(tables["por"]),
            "garment": garment(tables["garment"]), "diary": daily(tables["diary"], "diary"),
            "wang": daily(tables["wang"], "wang"), "beck": beck(tables["beck"]),
            "oulad": deadlines(tables)}


def feature_transformer(study):
    """Return a fresh, unfitted transformer for each split or learning curve point."""
    cols = study.numeric + study.categories
    if study.target in cols or "partition" in cols:
        raise ValueError("Outcome or partition in features")
    numeric = make_pipeline(SimpleImputer(strategy="median", add_indicator=True,
                                          keep_empty_features=True), RobustScaler())
    categorical = make_pipeline(SimpleImputer(strategy="constant", fill_value="unknown"),
                                OneHotEncoder(handle_unknown="ignore", sparse_output=False))
    return ColumnTransformer([("num", numeric, study.numeric),
                              ("cat", categorical, study.categories)])


def transform(study):
    """Fit imputers, indicators, scales and category vocabularies only on labeled training rows."""
    pipeline = feature_transformer(study)
    cols = study.numeric + study.categories
    data = study.rows.dropna(subset=[study.target]).reset_index(drop=True)
    train = data.partition.eq("train")
    if train.sum() == 0 or not data.partition.eq("holdout").any():
        raise ValueError("Empty partition")
    pipeline.fit(data.loc[train, cols])
    matrix = pipeline.transform(data[cols])
    if not np.isfinite(matrix).all():
        raise ValueError("Non-finite model feature")
    features = pd.DataFrame(matrix, columns=pipeline.get_feature_names_out())
    metadata = ["partition", study.target]
    if "stamp" in data:
        metadata.append("stamp")
    # Keep grouping information outside the model matrix, for clustered evaluation.
    for col in ("id", "id_student", "team", "code_presentation", "id_assessment"):
        if col in data:
            metadata.append(col)
    return pd.concat([data[metadata], features], axis=1), pipeline


def export(root=DATA):
    output = Path(root) / "processed"
    output.mkdir(exist_ok=True)
    summary = {}
    with TemporaryDirectory(dir=output) as stage:
        for name, study in build(studies(root)).items():
            matrix, pipeline = transform(study)
            matrix.to_csv(Path(stage) / f"{name}.csv", index=False)
            summary[name] = {"target": study.target, "split": study.split,
                                 "rows": matrix.partition.value_counts().to_dict(),
                                 "features": pipeline.get_feature_names_out().tolist()}
        manifest = Path(stage) / "research.json"
        manifest.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        for name in summary:
            file = Path(stage) / f"{name}.csv"
            file.replace(output / file.name)
        manifest.replace(output / manifest.name)
    return summary


if __name__ == "__main__":
    for name, result in export().items():
        print(name, result["target"], result["rows"])
