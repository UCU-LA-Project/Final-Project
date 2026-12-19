"""Tests for small helpers used by training and SVD experiment scripts."""

import numpy as np

import train_ppmi_svd
import train_word2vec
from svd_experiments import accuracy


class FakeKeyedVectors:
    def __init__(self):
        self.wordsim = None

    def evaluate_word_pairs(self, wordsim):
        self.wordsim = wordsim
        return (0.712345, 0.0), (0.623456, 0.0), 4.26

    def __len__(self):
        return 12


def test_evaluate_vectors_maps_and_rounds_metrics():
    vectors = FakeKeyedVectors()
    result = train_word2vec.evaluate_vectors(
        "test-model", vectors, train_seconds=7
    )

    assert result == {
        "model": "test-model",
        "spearman": 0.623,
        "pearson": 0.712,
        "oov_percent": 4.3,
        "vocab": 12,
        "train_seconds": 7,
    }
    assert vectors.wordsim == train_word2vec.WORDSIM


def test_previous_results_handles_missing_file_and_reads_rows(tmp_path, monkeypatch):
    path = tmp_path / "runs.csv"
    monkeypatch.setattr(train_word2vec, "RESULTS", path)
    assert train_word2vec.previous_results() == {}

    path.write_text("model,spearman\ncbow,0.6\nskipgram,0.7\n", encoding="utf-8")

    assert train_word2vec.previous_results() == {
        "cbow": {"model": "cbow", "spearman": "0.6"},
        "skipgram": {"model": "skipgram", "spearman": "0.7"},
    }


def test_arpack_svd_sorts_triplets_by_descending_singular_value(monkeypatch):
    U = np.array([[10, 30, 20]])
    singular_values = np.array([1.0, 3.0, 2.0])
    Vt = np.array([[100], [300], [200]])

    def fake_svds(matrix, k, rng):
        assert matrix == "matrix"
        assert k == 3
        assert rng == 9
        return U, singular_values, Vt

    monkeypatch.setattr(train_ppmi_svd, "svds", fake_svds)
    sorted_U, sorted_s, sorted_Vt = train_ppmi_svd.arpack_svd("matrix", 3, 9)

    np.testing.assert_array_equal(sorted_U, [[30, 20, 10]])
    np.testing.assert_array_equal(sorted_s, [3.0, 2.0, 1.0])
    np.testing.assert_array_equal(sorted_Vt, [[300], [200], [100]])


def test_timed_returns_result_and_elapsed_time(monkeypatch):
    clock = iter([10.0, 12.5])
    monkeypatch.setattr(train_ppmi_svd.time, "perf_counter", lambda: next(clock))

    result, elapsed = train_ppmi_svd.timed(lambda value: value + 1, 4)

    assert result == 5
    assert elapsed == 2.5


def test_accuracy_reports_relative_error_and_leading_prefix():
    U_ref = np.eye(3)[:, :2]
    singular_values_ref = np.array([3.0, 2.0])
    singular_values = np.array([3.0, 1.996])

    result = accuracy(U_ref, singular_values, U_ref, singular_values_ref)

    assert result["sigma_error"] == "2.0e-03"
    assert result["leading_sigmas"] == 1
    assert result["subspace_sin"] == "0.00e+00"
