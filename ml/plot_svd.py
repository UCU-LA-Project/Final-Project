"""Figure 1: our randomized SVD against SciPy's ARPACK svds on the text8 PPMI matrix.

Reads results/singular_values.csv and results/ppmi_svd.csv, written by train_ppmi_svd.py,
and saves figures/svd_vs_arpack.pdf and figures/svd_vs_arpack.png.
"""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).parent
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"

# One blue, light to dark = more power iterations; neutral inks for references and text.
Q_COLORS = {0: "#84b9f3", 1: "#338ced", 2: "#1b64be", 4: "#0e3d7e"}
INK, INK_2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
FLOOR = 1e-16  # an error below double precision is drawn at 1e-16 on the log axis


def read(path):
    with path.open() as file:
        return list(csv.DictReader(file))


def style(ax, title):
    ax.set_title(title, loc="left", fontsize=9, color=INK)
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
    ax.tick_params(colors=INK_2, labelsize=8)
    ax.xaxis.label.set_color(INK_2)
    ax.yaxis.label.set_color(INK_2)


def main():
    sigma = read(RESULTS / "singular_values.csv")
    runs = {row["model"]: row for row in read(RESULTS / "ppmi_svd.csv")}
    ours = {int(row["power_iters"]): row for name, row in runs.items() if name != "arpack"}
    index = np.array([int(row["index"]) for row in sigma])
    reference = np.array([float(row["arpack"]) for row in sigma])

    fig, (ax_err, ax_time) = plt.subplots(1, 2, figsize=(7.2, 3.0), constrained_layout=True)

    # (a) Relative error of each singular value against ARPACK.
    for q, row in ours.items():
        s = np.array([float(r[row["model"]]) for r in sigma])
        error = np.maximum(np.abs(s - reference) / reference, FLOOR)
        ax_err.plot(index, error, color=Q_COLORS[q], linewidth=1.5, label=f"q = {q}")
    ax_err.set_yscale("log")
    ax_err.set_ylim(FLOOR / 3, 3)
    ax_err.set_xlim(0, index[-1] + 1)
    ax_err.set_yticks([1e-16, 1e-12, 1e-8, 1e-4, 1])
    ax_err.set_xlabel(r"index $i$ of the singular value $\sigma_i$")
    ax_err.set_ylabel(r"relative error $|\hat\sigma_i - \sigma_i| / \sigma_i$")
    legend = ax_err.legend(title="our SVD, power iterations", loc="lower right", fontsize=8,
                           title_fontsize=8, frameon=False)
    plt.setp(legend.get_texts() + [legend.get_title()], color=INK_2)
    style(ax_err, "(a) Top 100 singular values, error vs ARPACK")

    # (b) Runtime against the number of passes over M, 2q + 2, as predicted in interim report 1.
    passes = np.array([int(row["passes_over_A"]) for row in ours.values()])
    seconds = np.array([float(row["svd_seconds"]) for row in ours.values()])
    per_pass = passes @ seconds / (passes @ passes)  # least squares for t = c · (2q + 2)
    x = np.array([0, passes.max() + 2])
    ax_time.plot(x, per_pass * x, color=INK_2, linewidth=1, linestyle=(0, (4, 3)),
                 label=f"predicted t ∝ 2q + 2 ({per_pass:.2f} s per pass)")
    ax_time.axhline(float(runs["arpack"]["svd_seconds"]), color=INK, linewidth=1,
                    label=f"ARPACK svds, ρ = {float(runs['arpack']['spearman']):.3f}")
    for (q, row), p, t in zip(ours.items(), passes, seconds):
        ax_time.plot(p, t, "o", color=Q_COLORS[q], markersize=7, markeredgecolor="white",
                     markeredgewidth=1.5, zorder=3)
        ax_time.annotate(f"q = {q}, ρ = {float(row['spearman']):.3f}", (p, t), xytext=(8, -3),
                         textcoords="offset points", fontsize=8, color=INK_2, va="top")
    ax_time.set_xlim(0, passes.max() + 2)
    ax_time.set_ylim(0, 1.25 * max(seconds.max(), float(runs["arpack"]["svd_seconds"])))
    ax_time.set_xlabel("passes over the PPMI matrix, 2q + 2")
    ax_time.set_ylabel("SVD time (s)")
    legend = ax_time.legend(loc="upper left", fontsize=8, frameon=False)
    plt.setp(legend.get_texts(), color=INK_2)
    style(ax_time, "(b) Runtime and Spearman ρ, rank k = 100")

    FIGURES.mkdir(exist_ok=True)
    for suffix in ("pdf", "png"):
        fig.savefig(FIGURES / f"svd_vs_arpack.{suffix}", dpi=200)
    print(f"Saved {FIGURES.relative_to(ROOT)}/svd_vs_arpack.pdf and .png")


if __name__ == "__main__":
    main()
