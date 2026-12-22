"""LS-06 diagnostics built entirely from aggregate experiment records."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INK, TEAL, BLUE, RUST = "#16344a", "#007565", "#3d5caa", "#bc562d"
TITLES = {"oulad": "Submission timing", "garment": "Team output", "diary": "Learning goals"}
LABEL = {"stamp": "Course day", "prior_output": "Prior team output",
         "yesterday_pa": "Prior positive affect", "yesterday_na": "Prior negative affect",
         "yesterday_learning_goal_achievement": "Prior goal", "ewm_5": "Smoothed history"}


def save(fig, folder, name):
    fig.savefig(folder / f"{name}.png", dpi=140, bbox_inches="tight")
    plt.close(fig)


def compare(results, folder):
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.4), layout="constrained")
    fig.suptitle("Change in test loss from the Phase 5 reference", weight="bold", fontsize=15)
    for ax, (task, title) in zip(axes, TITLES.items()):
        r = results[task]
        for name, row in r["models"].items():
            if name in (r["reference"], "Mean", "Majority", "Frozen", "Sigmoid"):
                continue
            point = row["paired"]["delta"]
            lo, hi = row["paired"]["ci95"]
            ax.plot([lo, hi], [name, name], color=BLUE, linewidth=2)
            ax.plot(point, name, "o", color=TEAL if point < 0 else RUST)
        ax.axvline(0, color=INK, lw=1, ls="--")
        ax.set(title=title+" vs "+r["reference"], xlabel="Brier difference" if task == "oulad"
               else "MAE difference")
        ax.xaxis.set_major_locator(plt.MaxNLocator(4))
    fig.supxlabel("Left favors the challenger. Lines show 95% paired group bootstrap intervals.",
                  fontsize=10)
    save(fig, folder, "comparison")


def reliability(results, folder):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), layout="constrained")
    data = results["oulad"]["models"]
    axes[0].plot([0, 1], [0, 1], "--", color="#888888")
    for name, label, color in [("Frozen", "Uncalibrated", BLUE), ("Sigmoid", "Sigmoid", TEAL)]:
        n, p, y = np.array(data[name]["metrics"]["calibration"]).T
        axes[0].plot(p, y, label=label, color=color)
        axes[0].scatter(p, y, s=12+160*n/n.sum(), color=color)
    axes[0].set(xlabel="Mean predicted probability", ylabel="Observed fraction on time",
                title="Fixed XGBoost across probability bins", xlim=(0, 1), ylim=(0, 1))
    for name, color in [("Forest", INK), ("XGB", BLUE), ("LightGBM", RUST), ("Sigmoid", TEAL)]:
        blocks = data[name]["periods_and_slices"]
        labels = [blocks[f"period_{i}"] for i in range(1, 4)]
        axes[1].plot([b["start"]+"–"+b["end"] for b in labels], [b["loss"] for b in labels],
                     "o-", color=color, label=name)
    axes[1].set(xlabel="Decision day within the course", ylabel="Brier score",
                title="Test error through the course")
    for ax in axes:
        ax.legend(frameon=False, fontsize=9)
    save(fig, folder, "reliability")


def contributions(results, folder):
    fig, axes = plt.subplots(3, 3, figsize=(12, 9), layout="constrained")
    fig.suptitle("XGBoost  /  most influential validation inputs by mean absolute SHAP",
                 fontsize=14, weight="bold")
    for row, (task, title) in zip(axes, TITLES.items()):
        record = results[task]
        info = record["explanations"]["XGB"]
        fields = record["models"]["XGB"]["fields"]
        order = np.argsort(info["shap_abs"])[-5:]
        names = [LABEL.get(fields[i], fields[i].replace("_", " ").capitalize()) for i in order]
        for ax, key, color in zip(row, ["gain", "shap_abs", "permutation"], [BLUE, TEAL, RUST]):
            err = np.array(info["permutation_sd"])[order] if key == "permutation" else None
            ax.barh(names, np.array(info[key])[order], color=color, xerr=err, capsize=2)
            ax.axvline(0, color=INK, lw=.6)
            if ax != row[0]:
                ax.tick_params(left=False, labelleft=False)
            ax.xaxis.set_major_locator(plt.MaxNLocator(4))
        row[0].set_title(title+" · gain share")
        row[1].set_title("SHAP · "+("log odds" if task == "oulad" else "target units"))
        row[2].set_title("Shuffled Δ"+record["objective"].upper()+" ± SD")
    save(fig, folder, "explanations")


def render(results, folder):
    with plt.rc_context({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "text.color": INK, "axes.labelcolor": INK, "axes.titlepad": 12,
                         "axes.titleweight": "bold"}):
        compare(results, folder)
        reliability(results, folder)
        contributions(results, folder)
