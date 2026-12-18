"""SVD experiments for the final report, on the text8 PPMI matrix of train_ppmi_svd.py.

    python svd_experiments.py [k_and_p] [runs] [scaling]     (no argument: all three)

  results/svd_k_and_p.csv  Spearman ρ of exact (ARPACK) vectors for rank k and exponent p in
                           E = U_k Σ_k^p, and the gap σ_k / σ_{k+1} that conditions U_k
  results/svd_runs.csv     k = 100, p = 0: our SVD for block size l, power iterations q and seed, and
                           ARPACK for tolerance tol and seed; time and accuracy against an exact
                           reference, and ρ
  results/svd_scaling.csv  time against the size of M, on growing prefixes of text8
"""

import sys

import numpy as np
from gensim.models import KeyedVectors
from scipy.sparse.linalg import svds

from ppmi_svd import build_vocab, cooccurrence, ppmi, randomized_svd, to_ids, word_vectors
from train_ppmi_svd import ALPHA, MIN_COUNT, RESULTS, WINDOW, timed, write_csv
from train_word2vec import TEXT8, download_text8, evaluate_vectors

K = 100
RANKS = [25, 50, 100, 200, 300]
POWERS = [0.0, 0.5, 1.0]
BLOCKS = [K + 10, 2 * K]          # l = k + 10 (interim report 2) and l = 2k
POWER_ITERS = [0, 1, 2, 4]
TOLERANCES = [1e-2, 1e-4, 1e-6, 0.0]  # svds: 0 means machine precision
SEEDS = range(5)
FRACTIONS = [1 / 8, 1 / 4, 1 / 2, 1]
SCALING_Q = 2


def ppmi_matrix(tokens):
    words = build_vocab(tokens, MIN_COUNT)
    return words, ppmi(cooccurrence(to_ids(tokens, words), len(words), WINDOW), ALPHA)


def arpack_svd(A, k, seed, tol=0.0):
    U, s, Vt = svds(A, k=k, tol=tol, rng=seed)
    order = np.argsort(s)[::-1]
    return U[:, order], s[order], Vt[order]


def spearman(words, U, s, power=0.0):
    kv = KeyedVectors(vector_size=U.shape[1])
    kv.add_vectors(words, word_vectors(U, s, power).astype(np.float32))
    return evaluate_vectors("", kv)["spearman"]


def accuracy(U, s, U_ref, s_ref):
    """Errors against the exact rank-k SVD.

    sigma_error: max_i |σ̂_i − σ_i| / σ_i;  leading_sigmas: how many σ_1, σ_2, ... in a row are
    within 1e-3;  subspace_sin: sine of the largest principal angle between span(Û) and span(U),
    sqrt(1 − σ_min(Uᵀ Û)²), as both bases are orthonormal.
    """
    error = np.abs(s - s_ref) / s_ref
    bad = np.flatnonzero(error > 1e-3)
    cos_min = np.linalg.svd(U_ref.T @ U, compute_uv=False).min()
    return {
        "sigma_error": f"{error.max():.1e}",
        "leading_sigmas": bad[0] if len(bad) else len(s),
        "subspace_sin": f"{np.sqrt(max(0.0, 1 - cos_min**2)):.2e}",
    }


def k_and_p(words, M, reference):
    """One ARPACK SVD of rank 301 holds the exact rank-k SVD for every k ≤ 300 (its first k terms)."""
    U, s, _ = reference
    rows = []
    for k in RANKS:
        row = {"k": k, "gap": f"{s[k - 1] / s[k]:.4f}", "energy": f"{np.sum(s[:k] ** 2) / np.sum(M.data ** 2):.3f}"}
        row |= {f"spearman_p{p}": spearman(words, U[:, :k], s[:k], p) for p in POWERS}
        rows.append(row)
        print(row, flush=True)
    write_csv(RESULTS / "svd_k_and_p.csv", rows)


def runs(words, M, reference):
    U_ref, s_ref = reference[0][:, :K], reference[1][:K]
    rows = []

    def record(method, params, result, seconds, seed):
        U, s, _ = result
        rows.append({"method": method, **params, "seed": seed, "seconds": round(seconds, 2),
                     **accuracy(U, s, U_ref, s_ref), "spearman": spearman(words, U, s)})
        print(rows[-1], flush=True)

    for seed in SEEDS:
        for tol in TOLERANCES:
            result, seconds = timed(arpack_svd, M, K, seed, tol)
            record("arpack", {"l": "", "q": "", "passes": "", "tol": tol}, result, seconds, seed)
        for l in BLOCKS:
            for q in POWER_ITERS:
                result, seconds = timed(randomized_svd, M, K, oversample=l - K, power_iters=q, seed=seed)
                record("ours", {"l": l, "q": q, "passes": 2 * q + 2, "tol": ""}, result, seconds, seed)
    write_csv(RESULTS / "svd_runs.csv", rows)


def scaling(tokens):
    """Prefixes of text8: our SVD should take time ∝ nnz(M) · l · (2q + 2), plus QR ∝ V l²."""
    rows = []
    for fraction in FRACTIONS:
        words, M = ppmi_matrix(tokens[: int(fraction * len(tokens))])
        for seed in range(3):
            _, ours = timed(randomized_svd, M, K, power_iters=SCALING_Q, seed=seed)
            _, arpack = timed(arpack_svd, M, K, seed)
            rows.append({"fraction": fraction, "vocab": len(words), "nnz": M.nnz, "seed": seed,
                         "ours_seconds": round(ours, 2), "arpack_seconds": round(arpack, 2)})
            print(rows[-1], flush=True)
    write_csv(RESULTS / "svd_scaling.csv", rows)


def main():
    parts = sys.argv[1:] or ["k_and_p", "runs", "scaling"]
    if not TEXT8.exists():
        download_text8()
    RESULTS.mkdir(exist_ok=True)
    tokens = TEXT8.read_text().split()
    if "k_and_p" in parts or "runs" in parts:
        words, M = ppmi_matrix(tokens)
        reference, seconds = timed(arpack_svd, M, RANKS[-1] + 1, 0)
        print(f"Exact reference: ARPACK, rank {RANKS[-1] + 1}, {seconds:.0f} s", flush=True)
        if "k_and_p" in parts:
            k_and_p(words, M, reference)
        if "runs" in parts:
            runs(words, M, reference)
    if "scaling" in parts:
        scaling(tokens)


if __name__ == "__main__":
    main()
