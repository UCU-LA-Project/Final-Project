"""Focused tests for confidence-interval analysis helpers."""

import numpy as np
import pytest

from confidence_intervals import (
    append_paired_seed_difference,
    bootstrap_wordsim,
    correlation,
    t_interval,
)


def test_paired_bootstrap_reports_pearson_and_spearman(tmp_path):
    path = tmp_path / "cosines.csv"
    path.write_text(
        "human,cbow,skipgram,ppmi_svd\n"
        "1,1,1,1\n"
        "2,2,2,2\n"
        "3,3,3,3\n"
        "4,4,4,4\n"
        "5,5,,5\n",
        encoding="utf-8",
    )

    rows = bootstrap_wordsim(path, n_boot=100, seed=0)

    assert {row["metric"] for row in rows} == {"pearson", "spearman"}
    differences = [
        row for row in rows
        if row["analysis"] == "wordsim_difference"
    ]
    assert all(row["n"] == 4 for row in rows)
    assert differences
    assert all(float(row["ci_low"]) == 0 for row in differences)
    assert all(float(row["ci_high"]) == 0 for row in differences)


def test_bootstrap_requires_two_complete_pairs(tmp_path):
    path = tmp_path / "cosines.csv"
    path.write_text(
        "human,cbow,skipgram,ppmi_svd\n"
        "1,1,1,1\n"
        "2,2,,2\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="at least two complete pairs"):
        bootstrap_wordsim(path, n_boot=10)


def test_t_interval_contains_mean():
    estimate, low, high = t_interval([1.0, 2.0, 3.0, 4.0, 5.0])

    assert estimate == 3.0
    assert low < estimate < high
    assert np.isfinite([low, high]).all()


def test_t_interval_requires_multiple_runs():
    with pytest.raises(ValueError, match="At least two repeated runs"):
        t_interval([1.0])


def test_pearson_and_spearman_measure_different_relationships():
    human = np.array([1.0, 2.0, 3.0, 4.0])
    model = np.array([1.0, 2.0, 4.0, 8.0])

    assert correlation(human, model, "spearman") == 1.0
    assert correlation(human, model, "pearson") == pytest.approx(
        np.corrcoef(human, model)[0, 1]
    )
    assert correlation(human, model, "pearson") < 1.0


def test_paired_seed_difference_rejects_unmatched_seed_sets():
    rows_a = [{"seed": "1", "score": "0.5"}]
    rows_b = [{"seed": "2", "score": "0.6"}]

    with pytest.raises(ValueError, match="matching seeds"):
        append_paired_seed_difference(
            [],
            "word2vec_seed_difference",
            "score",
            "model A - model B",
            rows_a,
            rows_b,
        )
