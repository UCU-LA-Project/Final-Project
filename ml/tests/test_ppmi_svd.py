"""Our PPMI and SVD code on small inputs whose answer we know."""

import numpy as np
from scipy import sparse

from ppmi_svd import build_vocab, cooccurrence, ppmi, randomized_svd, to_ids


def test_build_vocab_filters_by_count_and_sorts_by_frequency():
    tokens = "pear pear apple banana banana banana".split()

    assert build_vocab(tokens, min_count=2) == ["banana", "pear"]


def test_to_ids_drops_out_of_vocabulary_tokens():
    ids = to_ids(["pear", "unknown", "banana"], ["banana", "pear"])

    np.testing.assert_array_equal(ids, [1, 0])
    assert ids.dtype == np.int32


def test_cooccurrence_matches_hand_count():
    tokens = "a b a c".split()
    words = build_vocab(tokens, min_count=1)
    C = cooccurrence(to_ids(tokens, words), len(words), window=2).toarray()

    # Pairs within 2 tokens: (a,b) (b,a) (a,c) at distance 1, (a,a) (b,c) at distance 2,
    # each counted once from either word's side.
    assert words == ["a", "b", "c"]
    np.testing.assert_array_equal(C, [[2, 2, 1], [2, 0, 1], [1, 1, 0]])


def test_ppmi_matches_dense_formula():
    rng = np.random.default_rng(0)
    counts = rng.poisson(2.0, size=(8, 8)).astype(float)
    counts += counts.T
    alpha = 0.75

    p_pair = counts / counts.sum()
    p_word = counts.sum(axis=1) / counts.sum()
    p_context = counts.sum(axis=0) ** alpha / np.sum(counts.sum(axis=0) ** alpha)
    with np.errstate(divide="ignore"):
        expected = np.maximum(np.log(p_pair / np.outer(p_word, p_context)), 0)

    got = ppmi(sparse.csr_array(counts), alpha).toarray()
    # Absolute tolerance: PMI is a difference of logs, accurate to ~1e-15 in absolute terms,
    # so an entry near 0 can differ by more than 1e-12 relatively.
    np.testing.assert_allclose(got, expected, rtol=0, atol=1e-12)


def test_ppmi_with_smoothed_contexts_can_be_asymmetric():
    counts = sparse.csr_array(
        [[0, 10, 0], [10, 0, 1], [0, 1, 0]],
        dtype=float,
    )

    result = ppmi(counts, alpha=0.75).toarray()

    assert np.all(result >= 0)
    assert not np.allclose(result, result.T)


def test_cooccurrence_with_zero_window_is_empty():
    counts = cooccurrence(np.array([0, 1, 0]), vocab_size=2, window=0)

    assert counts.nnz == 0


def test_randomized_svd_recovers_planted_factorization():
    rng = np.random.default_rng(1)
    m, n, k = 300, 200, 10
    U, _ = np.linalg.qr(rng.standard_normal((m, k)))
    V, _ = np.linalg.qr(rng.standard_normal((n, k)))
    s = np.logspace(0, -3, k)                      # known singular values, σ_1 / σ_k = 10³
    A = (U * s) @ V.T                              # exact rank k

    U_hat, s_hat, Vt_hat = randomized_svd(A, k, power_iters=0)

    # All three are about 1e-15 (double precision: 1.1e-16); 1e-13 leaves room for other BLAS.
    assert np.max(np.abs(s_hat - s) / s) < 1e-13
    assert np.linalg.norm(U_hat.T @ U_hat - np.eye(k)) < 1e-13
    assert np.linalg.norm(A - (U_hat * s_hat) @ Vt_hat) / np.linalg.norm(A) < 1e-13


def test_randomized_svd_is_near_the_best_rank_k_error_on_a_sparse_matrix():
    # A random sparse matrix has a flat spectrum (σ_2 .. σ_21 = 4.85 .. 4.17), the hard case:
    # single σ_i converge slowly (7% off at q = 2), but the error of the approximation is
    # already close to the Eckart–Young minimum ‖A − A_k‖_F = sqrt(σ_{k+1}² + ... + σ_n²).
    A = sparse.random_array((400, 300), density=0.05, rng=np.random.default_rng(2), format="csr")
    k = 10
    s_all = np.linalg.svd(A.toarray(), compute_uv=False)
    best = np.sqrt(np.sum(s_all[k:] ** 2))

    U, s, Vt = randomized_svd(A, k, power_iters=2)
    error = np.linalg.norm(A.toarray() - (U * s) @ Vt)

    assert best <= error <= 1.01 * best


def test_randomized_svd_is_reproducible_for_a_fixed_seed():
    A = sparse.random_array(
        (40, 30), density=0.2, rng=np.random.default_rng(7), format="csr"
    )

    first = randomized_svd(A, 5, power_iters=1, seed=13)
    second = randomized_svd(A, 5, power_iters=1, seed=13)

    for first_part, second_part in zip(first, second):
        np.testing.assert_array_equal(first_part, second_part)
