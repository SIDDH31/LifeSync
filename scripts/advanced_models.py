"""Small, auditable search space for offline studies. All transforms are fold-local."""

from itertools import product

import numpy as np
from advanced_data import ALPHAS
from advanced_eval import evaluate, predict
from baselines import SEED
from lightgbm import LGBMClassifier
from preprocess import feature_transformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier, XGBRegressor

FIXED = {"family": "XGB", "extended": True, "size": 2, "rounds": 40, "balanced": False}


def grid(family, binary):
    if family == "EWMA":
        return [{"family": family, "extended": True, "alpha": a} for a in ALPHAS]
    sizes = [2, 4] if family == "XGB" else [7, 15]
    return [{"family": family, "extended": extra, "size": size, "rounds": trees, "balanced": balanced}
            for extra, size, trees, balanced in product([False, True], sizes, [40, 120],
                                                         [False, True] if binary else [False])]


class Smoother:
    """One-step forecast using the precomputed, shifted, exponentially weighted history."""

    def __init__(self, alpha, fallback):
        self.column = f"ewm_{int(alpha * 10)}"
        self.feature_names_in_ = [self.column]
        self.fallback = fallback

    def predict(self, x):
        return x[self.column].fillna(self.fallback).to_numpy()


class Sigmoid:
    """Fit a two-parameter map to later labels, leaving the base learner frozen."""

    def __init__(self, model, validation, target):
        self.base = model
        self.feature_names_in_ = list(model.feature_names_in_)
        self.link = LogisticRegression(C=1e4).fit(self.margin(validation), validation[target])

    def margin(self, x):
        p = self.base.predict_proba(x[self.feature_names_in_])[:, 1].astype(float)
        p = np.clip(p, 1e-7, 1-1e-7)
        return np.log(p/(1-p))[:, None]

    def predict_proba(self, x):
        return self.link.predict_proba(self.margin(x))


def fit_boost(case, rows, params):
    y = rows[case.study.target]
    if params["family"] == "EWMA":
        return Smoother(params["alpha"], float(y.mean()))
    config = {"learning_rate": .05, "n_estimators": params["rounds"], "n_jobs": 1, "random_state": SEED}
    if params["family"] == "XGB":
        cls = XGBClassifier if case.binary else XGBRegressor
        learner = cls(**config, max_depth=params["size"], tree_method="hist")
    else:
        learner = LGBMClassifier(**config, num_leaves=params["size"], deterministic=True,
                                 force_col_wise=True, verbosity=-1)
    prep = feature_transformer(case.study).set_output(transform="pandas")
    model = make_pipeline(prep, learner)
    weight = compute_sample_weight("balanced", y) if params["balanced"] else None
    model.fit(rows[case.fields], y, **{model.steps[-1][0] + "__sample_weight": weight})
    return model


def forecast(model, frame, binary):
    return predict(model, frame[list(model.feature_names_in_)], binary)


def search(original, extended, family):
    """Choose by LS-05 validation loss alone. Ties prefer the first, simpler specification."""
    objective = "brier" if original.binary else "mae"
    trials = []
    for params in grid(family, original.binary):
        case = extended if params["extended"] else original
        fit = fit_boost(case, case.train, params)
        row = {"params": params}
        for name in ("train", "validation"):
            part = getattr(case, name)
            row[name] = evaluate(part[case.study.target], forecast(fit, part, case.binary), case.binary)
        trials.append(row)
    winner = min(trials, key=lambda r: r["validation"][objective])
    return trials, winner
