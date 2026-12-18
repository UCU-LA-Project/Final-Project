"""Figure 2: accuracy against time, and time against the size of M, over repeated runs.

Reads results/svd_runs.csv and results/svd_scaling.csv, written by svd_experiments.py, and saves
figures/svd_experiments.pdf and .png. Markers are medians over the seeds, bars span min to max.
"""

import csv
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from plot_svd import FIGURES, INK, INK_2, RESULTS, ROOT, read, style  # noqa: E402

BLOCK_COLORS = {110: "#257de0", 200: "#f47230"}  # categorical slots 1 and 2; ARPACK in ink
FLOOR = 1e-16


def spread(values):
    values = np.array(values, dtype=float)
    median = np.median(values)
    return median, median - values.min(), values.max() - median


def grouped(rows, key):
    groups = defaultdict(list)
    for row in rows:
        groups[key(row)].append(row)
    return groups


def point(ax, rows, color, marker, label=None):
    """Median time and median σ error over the seeds of one setting, with min-max bars."""
    t, t_lo, t_hi = spread([r["seconds"] for r in rows])
    e = np.maximum([float(r["sigma_error"]) for r in rows], FLOOR)
    e_med = np.median(e)
    ax.errorbar(t, e_med, xerr=[[t_lo], [t_hi]], yerr=[[e_med - e.min()], [e.max() - e_med]],
                fmt=marker, color=color, markersize=7, markeredgecolor="white", markeredgewidth=1.2,
                elinewidth=1, capsize=2, label=label, zorder=3)
    return t, e_med


def main():
    runs = read(RESULTS / "svd_runs.csv")
    fig, (ax_acc, ax_size) = plt.subplots(1, 2, figsize=(7.2, 3.1), constrained_layout=True)

    # (a) Accuracy against time: our SVD for each (l, q), ARPACK for each tolerance.
    ours = grouped([r for r in runs if r["method"] == "ours"], lambda r: (int(r["l"]), int(r["q"])))
    for l, color in BLOCK_COLORS.items():
        settings = sorted(q for block, q in ours if block == l)
        points = [point(ax_acc, ours[(l, q)], color, "o", f"ours, l = {l}" if q == settings[0] else None)
                  for q in settings]
        ax_acc.plot(*zip(*points), color=color, linewidth=1.5, zorder=2)
        for q, (t, e) in zip(settings, points):
            if l == 200:
                ax_acc.annotate(f"q={q}", (t, e), xytext=(5, 4), textcoords="offset points",
                                fontsize=7, color=INK_2)
    arpack = grouped([r for r in runs if r["method"] == "arpack"], lambda r: float(r["tol"]))
    points = [point(ax_acc, arpack[tol], INK, "s", "ARPACK svds" if i == 0 else None)
              for i, tol in enumerate(sorted(arpack, reverse=True))]
    ax_acc.plot(*zip(*points), color=INK, linewidth=1, linestyle=(0, (4, 3)), zorder=2)
    for tol, (t, e) in zip(sorted(arpack, reverse=True), points):
        ax_acc.annotate(f"tol={tol:g}", (t, e), xytext=(5, -9), textcoords="offset points",
                        fontsize=7, color=INK_2)
    ax_acc.set_yscale("log")
    ax_acc.set_xlim(left=0)
    ax_acc.set_xlabel("SVD time (s)")
    ax_acc.set_ylabel(r"max. relative error of $\sigma_1..\sigma_{100}$")
    legend = ax_acc.legend(loc="upper right", fontsize=8, frameon=False)
    plt.setp(legend.get_texts(), color=INK_2)
    style(ax_acc, "(a) Accuracy against time, k = 100")

    # (b) Time against nnz(M) on prefixes of text8, with the predicted t ∝ nnz line.
    sizes = grouped(read(RESULTS / "svd_scaling.csv"), lambda r: int(r["nnz"]))
    nnz = np.array(sorted(sizes))
    for column, color, marker, label in [("ours_seconds", BLOCK_COLORS[110], "o", "ours, l = 110, q = 2"),
                                         ("arpack_seconds", INK, "s", "ARPACK svds")]:
        stats = np.array([spread([r[column] for r in sizes[n]]) for n in nnz])
        ax_size.errorbar(nnz, stats[:, 0], yerr=stats[:, 1:].T, fmt=marker + "-", color=color,
                         markersize=6, markeredgecolor="white", markeredgewidth=1.2, linewidth=1.5,
                         elinewidth=1, capsize=2, label=label, zorder=3)
        if column == "ours_seconds":
            c = stats[:, 0] @ nnz / (nnz @ nnz)  # least squares for t = c · nnz
            ax_size.plot(nnz, c * nnz, color=INK_2, linewidth=1, linestyle=(0, (1, 2)),
                         label="predicted, t ∝ nnz(M)", zorder=2)
    ax_size.set_xscale("log")
    ax_size.set_yscale("log")
    ax_size.set_xlabel("nonzeros of the PPMI matrix, nnz(M)")
    ax_size.set_ylabel("SVD time (s)")
    legend = ax_size.legend(loc="upper left", fontsize=8, frameon=False)
    plt.setp(legend.get_texts(), color=INK_2)
    style(ax_size, "(b) Runtime against matrix size")

    FIGURES.mkdir(exist_ok=True)
    for suffix in ("pdf", "png"):
        fig.savefig(FIGURES / f"svd_experiments.{suffix}", dpi=200)
    print(f"Saved {(FIGURES / 'svd_experiments.pdf').relative_to(ROOT)} and .png")


if __name__ == "__main__":
    main()
