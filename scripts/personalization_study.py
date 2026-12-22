"""LS-11. Offline learning-goal proxy, never an app model. Only aggregates leave RAM."""

from json import dumps

import numpy as np
from study_data import studies


def compare(diary, first, last, counts):
    cols = ["id", "day", "learning_goal_achievement"]
    data = diary[cols].dropna().sort_values(["id", "day"]).copy()
    if data.duplicated(["id", "day"]).any():
        raise ValueError("Duplicate participant-day")
    train = data[data.day < first]
    group = train.groupby("id").learning_goal_achievement
    prior = group.mean()
    eligible = group.size().loc[lambda n: n >= max(counts)].index
    score = data.loc[data.day.between(first, last) & data.id.isin(eligible)].copy()
    if score.empty or not len(train):
        raise ValueError("No comparable participants")
    # Same people and later dates at every prefix size. Each person has equal weight.
    y = score.learning_goal_achievement
    base = (y - train.learning_goal_achievement.mean()).abs().groupby(score.id).mean()
    table = {}
    rng = np.random.default_rng(1101)
    samples = rng.integers(0, len(base), size=(20000, len(base)))
    for n in counts:
        means = (
            train.groupby("id").head(n).groupby("id").learning_goal_achievement.mean()
        )
        errors = (y - score.id.map(means)).abs().groupby(score.id).mean()
        improvement = (base - errors).to_numpy()
        lower = float(
            np.quantile(improvement[samples].mean(axis=1), 0.05 / len(counts))
        )
        table[str(n)] = {"mae": float(errors.mean()), "lower": lower}
    # Expanding mean updates only after a reported outcome. No future-day imputation.
    past = data.groupby("id").learning_goal_achievement
    running = (
        past.cumsum() - data.learning_goal_achievement
    ) / past.cumcount().replace(0, np.nan)
    updated = (y - running.loc[score.index]).abs().groupby(score.id).mean()
    frozen = (y - score.id.map(prior)).abs().groupby(score.id).mean()
    return {
        "users": len(base),
        "rows": len(score),
        "pooled": float(base.mean()),
        "frozen": float(frozen.mean()),
        "incremental": float(updated.mean()),
        "prefixes": table,
    }


def experiment(data):
    counts = [1, 2, 4, 8, 12]
    validation = compare(data, 17, 23, counts)
    selected = next(
        (
            n
            for n in counts
            if all(
                validation["prefixes"][str(k)]["lower"] > 0 for k in counts if k >= n
            )
        ),
        None,
    )
    # Freeze the validation choice. Keep the same 12-report eligibility criterion.
    test = compare(data, 24, int(data.day.max()), counts)
    return {"validation": validation, "selected": selected, "test": test}


if __name__ == "__main__":
    print(dumps(experiment(studies()["diary"]), indent=2, allow_nan=False))
