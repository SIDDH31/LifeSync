"""Offline LS-05 experiments. Run from repository root. No application or synthetic inputs."""

import argparse
import hashlib
import json
import platform
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from acquire import DATA, SOURCES
from baseline_data import load_benchmarks, profiles
from preprocess import feature_transformer
from sklearn import metrics as m
from sklearn.base import clone
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from threadpoolctl import threadpool_limits

SEED = 42
OUTPUT = DATA.parent / "artifacts" / "phase5"


def candidates(binary):
    forest = {"n_estimators": 100, "min_samples_leaf": 10, "random_state": SEED, "n_jobs": 1}
    if binary:
        return {
            "Majority": DummyClassifier(strategy="prior"),
            "Logistic": LogisticRegression(max_iter=1500),
            "Tree": DecisionTreeClassifier(max_depth=5, min_samples_leaf=30, random_state=SEED),
            "Forest": RandomForestClassifier(**forest),
        }
    return {"Mean": DummyRegressor(), "Linear": LinearRegression(),
            "Forest": RandomForestRegressor(**forest)}


def classification(y, probability):
    """Hard calls use a fixed threshold. Score probabilities separately from calls."""
    pred = probability >= .5
    precision, recall, _ = m.precision_recall_curve(y, probability)
    bins = np.minimum((probability * 10).astype(int), 9)
    reliability = []
    for b in np.unique(bins):
        mask = bins == b
        reliability.append([int(mask.sum()), float(probability[mask].mean()), float(y[mask].mean())])
    return {"accuracy": m.accuracy_score(y, pred),
                "precision": m.precision_score(y, pred, zero_division=0),
                "recall": m.recall_score(y, pred, zero_division=0),
                "f1": m.f1_score(y, pred, zero_division=0),
                "roc_auc": m.roc_auc_score(y, probability),
                "pr_auc": m.auc(recall, precision), "average_precision": m.average_precision_score(y, probability),
                "brier": m.brier_score_loss(y, probability),
                "ece": sum(n * abs(p - f) for n, p, f in reliability) / len(y),
                "calibration": reliability,
                "confusion": m.confusion_matrix(y, pred, labels=[0, 1]).tolist()}


def score(case, model, frame):
    x, y = frame[case.fields], frame[case.study.target].to_numpy()
    if case.binary:
        return classification(y, model.predict_proba(x)[:, 1])
    pred = model.predict(x)
    return {"mae": m.mean_absolute_error(y, pred), "rmse": m.root_mean_squared_error(y, pred),
                "r2": m.r2_score(y, pred)}


def fit(case, estimator, rows):
    pipeline = make_pipeline(feature_transformer(case.study), clone(estimator))
    return pipeline.fit(rows[case.fields], rows[case.study.target])


def prefix(case, fraction):
    # Preserve tied dates. For OULAD an earlier decision can have a late label.
    if fraction == 1:
        return case.train
    times = np.sort(case.train.stamp.unique())
    end = times[max(0, int(len(times) * fraction) - 1)]
    mask = case.train.stamp.le(end)
    if case.binary:
        mask &= case.train.date_submitted.le(end)
    return case.train.loc[mask]


def compare(case, folder):
    objective = "brier" if case.binary else "mae"
    scoring = "neg_brier_score" if case.binary else "neg_mean_absolute_error"
    splits = {"train": case.train, "validation": case.validation, "test": case.test}
    result = {"fields": case.fields, "target": case.study.target, "objective": objective,
                  "samples": {}, "validation": {}, "test": {}, "curves": {}}
    for name, frame in splits.items():
        key = "id_student" if case.binary else "id"
        result["samples"][name] = {"rows": len(frame), "first": str(frame.stamp.min()),
            "last": str(frame.stamp.max()), "mean": float(frame[case.study.target].mean()),
            "people": int(frame[key].nunique()) if key in frame else None}
    models = candidates(case.binary)
    val_models = {}
    for name, estimator in models.items():
        curve = []
        for fraction in (.25, .50, .75, 1):
            rows = prefix(case, fraction)
            model = fit(case, estimator, rows)
            scores = score(case, model, case.validation)
            curve.append([len(rows), score(case, model, rows)[objective], scores[objective]])
        result["curves"][name] = curve
        result["validation"][name] = scores
        val_models[name] = model
    winner = min(models, key=lambda k: result["validation"][k][objective])
    result["selected"] = winner
    # Explain the best nonconstant candidate even when a constant wins.
    explain = min(list(models)[1:], key=lambda k: result["validation"][k][objective])
    sample = case.validation.sample(n=min(3000, len(case.validation)), random_state=SEED)
    importance = permutation_importance(val_models[explain], sample[case.fields],
        sample[case.study.target], scoring=scoring, n_repeats=5, random_state=SEED)
    result["importance"] = {"model": explain, "n": len(sample), "mean": importance.importances_mean.tolist(),
                                "std": importance.importances_std.tolist()}
    development = pd.concat([case.train, case.validation], ignore_index=True)
    for name, estimator in models.items():
        model = fit(case, estimator, development)
        result["test"][name] = score(case, model, case.test)
        joblib.dump(model, folder / f"{case.name}_{name}.joblib", compress=3)
    return result


def cluster(diary, folder):
    data = profiles(diary)
    halves = [profiles(diary, 1, 11, 5), profiles(diary, 12, 23, 5)]
    common = data.index.intersection(halves[0].index).intersection(halves[1].index)
    partitions = {}
    for k in range(2, 6):
        for family, estimator in (
            ("KMeans", KMeans(n_clusters=k, n_init=30, random_state=SEED)),
            ("Ward", AgglomerativeClustering(n_clusters=k, linkage="ward")),
        ):
            name = f"{family}_{k}"
            pipeline = make_pipeline(StandardScaler(), estimator)
            labels = pipeline.fit_predict(data)
            scaled = pipeline[0].transform(data)
            a, b = [clone(pipeline).fit_predict(part.loc[common]) for part in halves]
            partitions[name] = {
                "sizes": np.bincount(labels).tolist(),
                "silhouette": m.silhouette_score(scaled, labels),
                "davies_bouldin": m.davies_bouldin_score(scaled, labels),
                "calinski_harabasz": m.calinski_harabasz_score(scaled, labels),
                "half_ari": m.adjusted_rand_score(a, b),
                "profiles": data.groupby(labels).mean().round(4).values.tolist()}
            joblib.dump(pipeline, folder / f"profiles_{name}.joblib", compress=3)
    eligible = [k for k, v in partitions.items() if min(v["sizes"]) >= 5]
    selected = max(eligible, key=lambda k: partitions[k]["silhouette"]) if eligible else None
    return {"participants": len(data), "paired": len(common), "fields": data.columns.tolist(),
                "selected": selected, "partitions": partitions}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(folder):
    from baseline_plots import render

    cases, diary = load_benchmarks()
    folder.mkdir(parents=True, exist_ok=True)
    result = {"seed": SEED, "python": platform.python_version(), "sklearn": sklearn.__version__,
              "sources": {k: SOURCES[k]["sha256"] for k in ("oulad", "garment", "0015_flueckiger_ts")},
              "code": {p.name: digest(p) for p in sorted(Path(__file__).parent.glob("*.py"))
                       if p.stem in ("baselines", "baseline_data", "preprocess", "study_data", "baseline_plots")}}
    for case in cases:
        print("Benchmark", case.name, flush=True)
        result[case.name] = compare(case, folder)
    result["cluster"] = cluster(diary, folder)
    render(result, folder)
    files = sorted(folder.glob("*.joblib"))
    result["artifacts"] = {p.name: digest(p) for p in files}
    (folder / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf8")
    print("Report", folder / "results.json")


def verify(folder):
    """Only use on locally generated, trusted joblib files. Hashes detect accidental drift."""
    saved = json.loads((folder / "results.json").read_text(encoding="utf8"))
    for name, checksum in saved["artifacts"].items():
        if digest(folder / name) != checksum:
            raise ValueError(f"Model checksum mismatch: {name}")
    cases, diary = load_benchmarks()
    for case in cases:
        for name, expected in saved[case.name]["test"].items():
            model = joblib.load(folder / f"{case.name}_{name}.joblib")
            for key, value in score(case, model, case.test).items():
                np.testing.assert_allclose(value, expected[key], atol=1e-10)
    data = profiles(diary)
    for name, expected in saved["cluster"]["partitions"].items():
        model = joblib.load(folder / f"profiles_{name}.joblib")
        labels = model[-1].labels_
        np.testing.assert_array_equal(np.bincount(labels), expected["sizes"])
        np.testing.assert_allclose(m.silhouette_score(model[0].transform(data), labels),
                                   expected["silhouette"])
    print("Verified saved pipelines and test scores:", len(saved["artifacts"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["train", "verify"])
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    with threadpool_limits(limits=1):
        (run if args.command == "train" else verify)(args.output)
