"""Calculate bootstrap and repeated-seed confidence intervals for ML results."""

import csv
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).parent
RESULTS = ROOT / "results"
OUTPUT = RESULTS / "confidence_intervals.csv"
CONFIDENCE = 0.95
BOOTSTRAPS = 10_000
MODELS = ("cbow", "skipgram", "ppmi_svd")
CORRELATIONS = ("spearman", "pearson")


def read_csv(path):
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def correlation(x, y, metric):
    if np.ptp(x) == 0 or np.ptp(y) == 0:
        return float("nan")
    if metric == "spearman":
        return float(stats.spearmanr(x, y).statistic)
    if metric == "pearson":
        return float(stats.pearsonr(x, y).statistic)
    raise ValueError(f"Unsupported correlation metric: {metric}")


def percentile_interval(values, confidence=CONFIDENCE):
    alpha = 1 - confidence
    low, high = np.quantile(values, [alpha / 2, 1 - alpha / 2])
    return float(low), float(high)


def t_interval(values, confidence=CONFIDENCE):
    """Student-t confidence interval for the mean of repeated runs."""
    values = np.asarray(values, dtype=float)
    if len(values) < 2:
        raise ValueError("At least two repeated runs are required.")

    estimate = float(np.mean(values))
    margin = float(
        stats.t.ppf((1 + confidence) / 2, df=len(values) - 1)
        * stats.sem(values)
    )
    return estimate, estimate - margin, estimate + margin


def result_row(analysis, metric, comparison, n, estimate, low, high):
    excludes_zero = low > 0 or high < 0
    if analysis.endswith("difference"):
        finding = (
            "difference CI excludes zero"
            if excludes_zero
            else "difference CI includes zero"
        )
    elif analysis == "wordsim_model":
        finding = (
            "correlation CI excludes zero"
            if excludes_zero
            else "correlation CI includes zero"
        )
    else:
        finding = (
            "mean CI excludes zero"
            if excludes_zero
            else "mean CI includes zero"
        )
    return {
        "analysis": analysis,
        "metric": metric,
        "comparison": comparison,
        "n": n,
        "estimate": f"{estimate:.8g}",
        "ci_low": f"{low:.8g}",
        "ci_high": f"{high:.8g}",
        "finding": finding,
    }


def bootstrap_wordsim(path, n_boot=BOOTSTRAPS, seed=42):
    """Paired bootstrap CIs for Pearson/Spearman and between-model differences."""
    rows = read_csv(path)
    columns = ("human", *MODELS)
    complete_rows = []
    for row in rows:
        try:
            values = [float(row[column]) for column in columns]
        except (KeyError, TypeError, ValueError):
            continue
        if np.all(np.isfinite(values)):
            complete_rows.append(values)

    data = np.asarray(complete_rows, dtype=float)
    if len(data) < 2:
        raise ValueError(f"Need at least two complete pairs in {path}")

    human = data[:, 0]
    model_scores = data[:, 1:]
    pairs = list(combinations(range(len(MODELS)), 2))
    model_samples = {(metric, name): [] for metric in CORRELATIONS for name in MODELS}
    difference_samples = {
        (metric, left, right): []
        for metric in CORRELATIONS
        for left, right in combinations(MODELS, 2)
    }

    rng = np.random.default_rng(seed)
    valid_draws = 0
    for _ in range(n_boot):
        indices = rng.integers(0, len(data), size=len(data))
        draw = {
            (metric, name): correlation(human[indices], model_scores[indices, i], metric)
            for metric in CORRELATIONS
            for i, name in enumerate(MODELS)
        }
        if not all(np.isfinite(value) for value in draw.values()):
            continue

        valid_draws += 1
        for key, value in draw.items():
            model_samples[key].append(value)
        for metric in CORRELATIONS:
            for left, right in pairs:
                left_name, right_name = MODELS[left], MODELS[right]
                difference_samples[(metric, left_name, right_name)].append(
                    draw[(metric, left_name)] - draw[(metric, right_name)]
                )

    if valid_draws < 0.95 * n_boot:
        raise RuntimeError(
            f"Only {valid_draws}/{n_boot} bootstrap draws had defined correlations."
        )

    output_rows = []
    for metric in CORRELATIONS:
        estimates = {
            name: correlation(human, model_scores[:, i], metric)
            for i, name in enumerate(MODELS)
        }
        for name in MODELS:
            low, high = percentile_interval(model_samples[(metric, name)])
            output_rows.append(
                result_row(
                    "wordsim_model",
                    metric,
                    name,
                    len(data),
                    estimates[name],
                    low,
                    high,
                )
            )

        for left_name, right_name in combinations(MODELS, 2):
            samples = difference_samples[(metric, left_name, right_name)]
            low, high = percentile_interval(samples)
            output_rows.append(
                result_row(
                    "wordsim_difference",
                    metric,
                    f"{left_name} - {right_name}",
                    len(data),
                    estimates[left_name] - estimates[right_name],
                    low,
                    high,
                )
            )
    return output_rows


def append_seed_summary(output_rows, analysis, comparison, metric, rows):
    values = [float(row[metric]) for row in rows]
    estimate, low, high = t_interval(values)
    output_rows.append(
        result_row(analysis, metric, comparison, len(values), estimate, low, high)
    )


def append_paired_seed_difference(
    output_rows, analysis, metric, comparison, rows_a, rows_b
):
    by_seed_a = {row["seed"]: float(row[metric]) for row in rows_a}
    by_seed_b = {row["seed"]: float(row[metric]) for row in rows_b}
    if by_seed_a.keys() != by_seed_b.keys():
        raise ValueError(f"Runs for {comparison} do not have matching seeds.")

    differences = [
        by_seed_a[seed] - by_seed_b[seed]
        for seed in sorted(by_seed_a)
    ]
    estimate, low, high = t_interval(differences)
    output_rows.append(
        result_row(
            analysis,
            metric,
            comparison,
            len(differences),
            estimate,
            low,
            high,
        )
    )


def seed_results():
    output_rows = []

    word2vec = read_csv(RESULTS / "word2vec_runs.csv")
    word2vec_by_model = {
        model: [row for row in word2vec if row["model"] == model]
        for model in ("cbow", "skipgram")
    }
    for model, runs in word2vec_by_model.items():
        for metric in ("spearman", "pearson", "train_seconds"):
            append_seed_summary(
                output_rows, "word2vec_seed_model", model, metric, runs
            )
    for metric in ("spearman", "pearson", "train_seconds"):
        append_paired_seed_difference(
            output_rows,
            "word2vec_seed_difference",
            metric,
            "cbow - skipgram",
            word2vec_by_model["cbow"],
            word2vec_by_model["skipgram"],
        )

    svd_runs = read_csv(RESULTS / "svd_runs.csv")
    ours_q2 = [
        row for row in svd_runs
        if row["method"] == "ours" and row["l"] == "110" and row["q"] == "2"
    ]
    arpack = [
        row for row in svd_runs
        if row["method"] == "arpack" and np.isclose(float(row["tol"]), 1e-4)
    ]
    if not ours_q2 or not arpack:
        raise ValueError("Missing SVD q=2, l=110 or ARPACK tol=1e-4 runs.")

    for label, runs in (("ours q=2, l=110", ours_q2), ("ARPACK tol=1e-4", arpack)):
        for metric in ("spearman", "seconds"):
            append_seed_summary(
                output_rows, "svd_seed_model", label, metric, runs
            )
    for metric in ("spearman", "seconds"):
        append_paired_seed_difference(
            output_rows,
            "svd_seed_difference",
            metric,
            "ours q=2, l=110 - ARPACK tol=1e-4",
            ours_q2,
            arpack,
        )
    return output_rows


def main():
    RESULTS.mkdir(exist_ok=True)
    rows = bootstrap_wordsim(RESULTS / "wordsim_cosines.csv")
    rows.extend(seed_results())
    fieldnames = (
        "analysis",
        "metric",
        "comparison",
        "n",
        "estimate",
        "ci_low",
        "ci_high",
        "finding",
    )
    with OUTPUT.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {OUTPUT.relative_to(ROOT)} ({len(rows)} findings)")


if __name__ == "__main__":
    main()
