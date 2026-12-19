"""Plot WordSim correlation and paired-difference confidence intervals."""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).parent
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"
COLORS = {"spearman": "#257de0", "pearson": "#f47230"}


def read_csv(path):
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def plot_model_intervals(ax, rows):
    models = ("cbow", "skipgram", "ppmi_svd")
    offsets = {"spearman": 0.12, "pearson": -0.12}
    for metric, color in COLORS.items():
        selected = {
            row["comparison"]: row
            for row in rows
            if row["metric"] == metric
        }
        for index, model in enumerate(models):
            row = selected[model]
            estimate = float(row["estimate"])
            low, high = float(row["ci_low"]), float(row["ci_high"])
            ax.errorbar(
                estimate,
                index + offsets[metric],
                xerr=[[estimate - low], [high - estimate]],
                fmt="o",
                color=color,
                capsize=3,
                label=metric.capitalize() if index == 0 else None,
            )
    ax.set_yticks(range(len(models)), models)
    ax.set_xlabel("Correlation with WordSim human ratings")
    ax.set_title("WordSim correlations (95% paired-bootstrap CI)")
    ax.legend(frameon=False)
    ax.grid(axis="x", alpha=0.25)


def plot_difference_intervals(ax, rows):
    selected = [
        row for row in rows if row["analysis"] == "wordsim_difference"
    ]
    selected.sort(key=lambda row: (row["metric"], row["comparison"]))
    for index, row in enumerate(selected):
        estimate = float(row["estimate"])
        low, high = float(row["ci_low"]), float(row["ci_high"])
        ax.errorbar(
            estimate,
            index,
            xerr=[[estimate - low], [high - estimate]],
            fmt="o",
            color=COLORS[row["metric"]],
            capsize=3,
        )
    ax.axvline(0, color="#555555", linewidth=1, linestyle="--")
    ax.set_yticks(
        range(len(selected)),
        [f"{row['comparison']} ({row['metric']})" for row in selected],
    )
    ax.set_xlabel("Difference in correlation (left model − right model)")
    ax.set_title("Paired model differences (95% bootstrap CI)")
    ax.grid(axis="x", alpha=0.25)


def main():
    rows = read_csv(RESULTS / "confidence_intervals.csv")
    model_rows = [row for row in rows if row["analysis"] == "wordsim_model"]
    difference_rows = [
        row for row in rows if row["analysis"] == "wordsim_difference"
    ]
    if not model_rows or not difference_rows:
        raise ValueError("The results file has no WordSim confidence intervals.")

    fig, (ax_models, ax_differences) = plt.subplots(
        1, 2, figsize=(12, 5.5), constrained_layout=True
    )
    plot_model_intervals(ax_models, model_rows)
    plot_difference_intervals(ax_differences, difference_rows)

    FIGURES.mkdir(exist_ok=True)
    for suffix in ("png", "pdf"):
        fig.savefig(FIGURES / f"confidence_intervals.{suffix}", dpi=200)
    print(f"Saved confidence_intervals.png and .pdf to {FIGURES}")


if __name__ == "__main__":
    main()
