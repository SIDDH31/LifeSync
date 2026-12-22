"""Versioned offline LS-06 comparisons. Run with the separate advanced requirements."""

import argparse
import hashlib
import json
import platform
import re
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

import joblib
import numpy as np
import pandas as pd
from acquire import DATA, SOURCES
from advanced_data import diary_folds, enrich, reserved_submission, sequence_audit
from advanced_eval import (
    evaluate,
    explain,
    interval_radius,
    latency,
    losses,
    paired_interval,
    slices,
)
from advanced_models import FIXED, Sigmoid, fit_boost, forecast, search
from baseline_data import load_benchmarks
from baselines import OUTPUT as BASE
from baselines import SEED, candidates, digest, fit
from threadpoolctl import threadpool_limits

ROOT = DATA.parent / "artifacts" / "phase6"


def split_hash(frame):
    # Include labels, stable row keys, group IDs and time in a digest, never a row export.
    return hashlib.sha256(pd.util.hash_pandas_object(frame).values.tobytes()).hexdigest()


def dump(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False), encoding="utf8")


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def matches_split(frame, expected, run, study, part):
    if split_hash(frame) == expected:
        return True
    # LS-06-v1 included platform-dependent ties and positional indexes in its hashes.
    # Only accept the corresponding verified, ordered rows for that exact snapshot.
    if run != "LS-06-v1" or study != "oulad":
        return False
    pair = read(Path(__file__).with_name("ls06_oulad_order.json")).get(part)
    return (pair is not None and expected == pair["original"]
            and split_hash(frame.reset_index(drop=True)) == pair["canonical"])


def compare_scores(actual, expected):
    for key in expected:
        np.testing.assert_allclose(actual[key], expected[key], rtol=1e-7, atol=1e-9,
                                   err_msg=f"Metric mismatch: {key}")


def summarize(model, case, file, reference):
    frame = case.test
    p = forecast(model, frame, case.binary)
    y = frame[case.study.target].to_numpy()
    groups = frame[{"oulad": "id_student", "diary": "id", "garment": "team"}[case.name]]
    diff = losses(y, p, case.binary) - losses(y, reference, case.binary)
    fields = list(model.feature_names_in_)
    return dict(metrics=evaluate(y, p, case.binary), periods_and_slices=slices(case, p),
                paired=paired_interval(diff, groups), fields=fields, bytes=file.stat().st_size,
                **latency(model, frame[fields], case.binary))


def independent(case, extended):
    """No validation-selected parameters or post-cutoff fits in these extra comparisons."""
    target = case.study.target
    if case.binary:
        reserved = reserved_submission(case)
        totals = {}
        for name in ("Logistic", "Forest", "XGB"):
            model = (fit_boost(extended, extended.train, FIXED) if name == "XGB"
                     else fit(case, candidates(True)[name], case.train))
            totals[name] = evaluate(reserved[target], forecast(model, reserved, True), True)
        return {"n": len(reserved), "people": reserved.id_student.nunique(), "results": totals}
    if case.name != "diary":
        return None
    truths, forecasts = [], {"Linear": [], "XGB": []}
    for earlier, held in diary_folds(extended):
        truths.extend(held[target])
        linear = fit(case, candidates(False)["Linear"], earlier)
        forecasts["Linear"].extend(forecast(linear, held, False))
        forecasts["XGB"].extend(forecast(fit_boost(extended, earlier, FIXED), held, False))
    return {"n": len(truths), "people": case.test.id.nunique(),
                "results": {k: evaluate(truths, v, False) for k, v in forecasts.items()}}


def benchmark(case, history, folder):
    ext = enrich(case)
    task = case.name
    record = history[task]
    target = case.study.target
    models = {}
    for name in record["test"]:
        path = BASE / f"{task}_{name}.joblib"
        if digest(path) != history["artifacts"][path.name]:
            raise ValueError("LS-05 artifact drift")
        models[name] = joblib.load(path)
    reference = forecast(models[record["selected"]], case.test, case.binary)
    result = {"reference": record["selected"], "objective": record["objective"], "target": target,
                  "sequence": sequence_audit(ext), "splits": {}, "models": {}, "tuning": {}, "explanations": {}}
    for part in ("train", "validation", "test"):
        frame = getattr(case, part)
        if len(frame) != record["samples"][part]["rows"]:
            raise ValueError("LS-05 sample count changed")
        result["splits"][part] = {"rows": len(frame), "sha256": split_hash(frame)}
    for name, model in models.items():
        path = BASE / f"{task}_{name}.joblib"
        summary = summarize(model, ext, path, reference)
        compare_scores(summary["metrics"], record["test"][name])
        result["models"][name] = summary

    def save(name, model):
        path = folder / f"{task}_{name}.joblib"
        joblib.dump(model, path, compress=3)
        result["models"][name] = summarize(model, ext, path, reference)

    for family in (["XGB", "LightGBM"] if case.binary else ["XGB", "EWMA"]):
        trials, best = search(case, ext, family)
        result["tuning"][family] = {"trials": trials, "winner": best}
        spec = ext if best["params"]["extended"] else case
        if family != "EWMA":
            validation_fit = fit_boost(spec, spec.train, best["params"])
            result["explanations"][family] = explain(spec, validation_fit, family)
        development = pd.concat([spec.train, spec.validation], ignore_index=True)
        save(family, fit_boost(spec, development, best["params"]))

    # A separate experiment. Freeze before opening calibration labels.
    fixed = fit_boost(ext, ext.train, FIXED)
    save("Frozen", fixed)
    if case.binary:
        calibrated = Sigmoid(fixed, ext.validation, target)
        save("Sigmoid", calibrated)
        result["calibration"] = {"slope": float(calibrated.link.coef_[0, 0]),
                                     "intercept": float(calibrated.link.intercept_[0])}
    else:
        radius = interval_radius(ext.validation[target], forecast(fixed, ext.validation, False))
        residual = np.abs(ext.test[target].to_numpy()-forecast(fixed, ext.test, False))
        result["interval"] = {"level": .9, "radius": radius, "coverage": float((residual <= radius).mean()),
                                  "mean_width": 2*radius, "model": "Frozen"}
    result["transfer"] = independent(case, ext)
    return result


def verify(folder):
    """Only load trusted local outputs. Content hashes detect accidental changes."""
    manifest = read(folder / "manifest.json")
    for filename, checksum in manifest["files"].items():
        if Path(filename).name != filename or digest(folder / filename) != checksum:
            raise ValueError(f"Artifact integrity failure: {filename}")
    results = read(folder / "results.json")
    cases, _ = load_benchmarks()
    checked = 0
    for case in cases:
        ext = enrich(case)
        result = results[case.name]
        for part, spec in result["splits"].items():
            frame = getattr(case, part)
            if len(frame) != spec["rows"] or not matches_split(
                    frame, spec["sha256"], manifest["run"], case.name, part):
                raise ValueError("Input drift")
        for name, summary in result["models"].items():
            filename = f"{case.name}_{name}.joblib"
            if filename not in manifest["files"]:
                if name in candidates(case.binary):
                    continue
                raise ValueError(f"Missing {filename}")
            model = joblib.load(folder / filename)
            p = forecast(model, ext.test, case.binary)
            compare_scores(evaluate(ext.test[case.study.target], p, case.binary), summary["metrics"])
            checked += 1
    print("Verified saved Phase 6 models and test metrics:", checked)


def run(root, run_id):
    from advanced_plots import render

    if not re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", run_id):
        raise ValueError("Provide a short alphanumeric run ID with optional - or _")
    root.mkdir(parents=True, exist_ok=True)
    destination = root / run_id
    if destination.exists():
        raise FileExistsError("Use a new run ID. Earlier experiments are immutable.")
    history = read(BASE / "results.json")
    for source, expected in history["sources"].items():
        if SOURCES[source]["sha256"] != expected:
            raise ValueError("LS-05 source mismatch")
    cases, _ = load_benchmarks()
    with TemporaryDirectory(dir=root) as temporary:
        folder = Path(temporary) / run_id
        folder.mkdir()
        results = {}
        for case in cases:
            print("Evaluating", case.name, flush=True)
            results[case.name] = benchmark(case, history, folder)
        dump(folder / "results.json", results)
        render(results, folder)
        inputs = ["acquire", "study_data", "preprocess", "baseline_data", "baselines",
                  "advanced_data", "advanced_models", "advanced_eval", "advanced", "advanced_plots"]
        manifest = {"run": run_id, "utc": datetime.now(UTC).isoformat(), "seed": SEED,
            "python": platform.python_version(), "machine": platform.machine(), "processor": platform.processor(),
            "packages": {name: version(name) for name in ["xgboost", "lightgbm", "scikit-learn",
                      "pandas", "numpy", "scipy", "joblib", "threadpoolctl", "matplotlib"]},
            "fixed": FIXED, "sources": history["sources"], "phase5": digest(BASE / "results.json"),
            "code": {name: digest(Path(__file__).with_name(name+".py")) for name in inputs},
            "files": {p.name: digest(p) for p in sorted(folder.iterdir())}}
        dump(folder / "manifest.json", manifest)
        verify(folder)
        folder.rename(destination)
        print("Saved", destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["train", "verify"])
    parser.add_argument("run_id")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    with threadpool_limits(limits=1):
        if args.command == "train":
            run(args.root, args.run_id)
        else:
            verify(args.root / args.run_id)
