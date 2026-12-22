"""Dependency-free inference shared by Planify and the offline export verifier."""

from statistics import mean


def diary_scores(params: dict, ratings: list[int]) -> tuple[float, float]:
    features = (ratings[-1], mean(ratings), len(ratings))
    linear = params["intercept"] + sum(
        weight * value
        for weight, value in zip(params["coefficients"], features, strict=True)
    )
    smooth = float(ratings[0])
    for rating in ratings[1:]:
        smooth += params["alpha"] * (rating - smooth)
    return linear, smooth


def lookup_coursework(params: dict, on_time: int, submitted: int):
    return params["cells"].get(f"{on_time}/{submitted}")
