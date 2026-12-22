"""Aggregate LS-05 diagnostics. No participant identifiers or individual records."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INK = "#173047"
TEAL = "#00796e"
ORANGE = "#bc532b"
BLUE = "#355ca8"
COLORS = [INK, TEAL, ORANGE, BLUE]
TASKS = [("oulad", "Submission timeliness"), ("garment", "Factory output"),
         ("diary", "Learning goals")]


def save(fig, folder, name):
    fig.savefig(folder / f"{name}.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def render(report, folder):
    with plt.rc_context({"font.size": 10, "text.color": INK, "axes.labelcolor": INK,
                         "axes.titleweight": "bold", "axes.spines.top": False,
                         "axes.spines.right": False, "axes.titlepad": 12}):
        classification(report["oulad"]["test"], folder)
        curves(report, folder)
        importance(report, folder)
        clusters(report["cluster"], folder)


def classification(scores, folder):
    fig, axes = plt.subplots(2, 2, figsize=(8, 7), layout="constrained")
    fig.suptitle("On-time submission  /  test counts at a 0.50 threshold", weight="bold")
    peak = max(np.max(s["confusion"]) for s in scores.values())
    for ax, (name, record) in zip(axes.flat, scores.items()):
        matrix = np.array(record["confusion"])
        ax.imshow(matrix, cmap="Blues", vmin=0, vmax=peak)
        for (i, j), n in np.ndenumerate(matrix):
            ax.text(j, i, f"{n:,}", ha="center", va="center", fontsize=12,
                    color="white" if n > .55 * peak else INK)
        ax.set(xticks=[0, 1], xticklabels=["Late", "On time"], xlabel="Predicted",
               yticks=[0, 1], yticklabels=["Late", "On time"], ylabel="Observed", title=name)
    save(fig, folder, "confusion")
    fig, ax = plt.subplots(figsize=(7, 4.5), layout="constrained")
    ax.plot([0, 1], [0, 1], "--", color="#89949d", label="Perfect calibration")
    for color, (name, record) in zip(COLORS, scores.items()):
        n, p, f = np.array(record["calibration"]).T
        ax.plot(p, f, color=color, label=name, lw=1.3)
        ax.scatter(p, f, color=color, s=12 + 120*n/n.sum(), alpha=.8)
    ax.set(xlim=(0, 1), ylim=(0, 1), ylabel="Observed on-time fraction",
           xlabel="Mean probability in bin", title="Test calibration  /  larger dots represent more attempts")
    ax.legend(frameon=False, loc="upper left")
    save(fig, folder, "calibration")


def curves(report, folder):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4), layout="constrained")
    fig.suptitle("Learning curves  /  solid validation, dashed training  /  lower is better", weight="bold")
    for ax, (key, title) in zip(axes, TASKS):
        record = report[key]
        for color, (name, values) in zip(COLORS, record["curves"].items()):
            x, train, validation = np.array(values).T
            ax.plot(x, train, "--", color=color, alpha=.65)
            ax.plot(x, validation, "o-", color=color, label=name, markersize=4)
        ax.set(xlabel="Earlier training rows", ylabel=record["objective"].upper(), title=title)
        ax.legend(frameon=False, fontsize=8)
    save(fig, folder, "learning_curves")


def importance(report, folder):
    fig, axes = plt.subplots(3, 1, figsize=(9, 9), layout="constrained")
    fig.suptitle("Validation loss increase after shuffling a feature  /  ±1 SD over five repeats", weight="bold")
    for ax, (key, title) in zip(axes, TASKS):
        record = report[key]
        info = record["importance"]
        order = np.argsort(info["mean"])
        names = [record["fields"][i].replace("_", " ") for i in order]
        ax.barh(names, np.array(info["mean"])[order], color=TEAL,
                xerr=np.array(info["std"])[order], error_kw={"ecolor": INK, "capsize": 3})
        ax.axvline(0, color=INK, lw=.7)
        ax.set(title=f"{title}   /   {info['model']}   /   {record['objective'].upper()}")
    save(fig, folder, "importance")


def clusters(record, folder):
    fig, axes = plt.subplots(1, 2, figsize=(9, 4), layout="constrained")
    fig.suptitle("Diary groups  /  separation and consistency across periods", weight="bold")
    for ax, metric, label in zip(axes, ["silhouette", "half_ari"],
                                  ["Mean silhouette", "Adjusted Rand index"]):
        for family, color in zip(["KMeans", "Ward"], [TEAL, ORANGE]):
            values = [record["partitions"][f"{family}_{k}"][metric] for k in range(2, 6)]
            ax.plot(range(2, 6), values, "o-", color=color, label=family)
        ax.axhline(0, color=INK, lw=.7)
        ax.set(xticks=range(2, 6), xlabel="Number of clusters", ylabel=label)
        ax.legend(frameon=False)
    save(fig, folder, "clusters")
