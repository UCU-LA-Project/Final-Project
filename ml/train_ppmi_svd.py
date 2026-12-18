"""PPMI + SVD word vectors on text8, evaluated on WordSim-353 like the Word2Vec baseline.

Builds the PPMI matrix once, factors it with SciPy's ARPACK svds (the library routine) and with
our randomized SVD for several numbers of power iterations q, and writes
  results/ppmi_matrix.csv     size, sparsity and build time of the matrix
  results/ppmi_svd.csv        one row per SVD: time, singular value error, Spearman, Pearson
  results/singular_values.csv the top-k singular values of every run (for plot_svd.py)
  models/ppmi_svd.kv          our vectors with q = 2, readable by the editor backend
"""

import csv
import os
import time

import numpy as np
from gensim.models import KeyedVectors
from scipy.sparse.linalg import svds

from ppmi_svd import build_vocab, cooccurrence, ppmi, randomized_svd, to_ids, word_vectors
from train_word2vec import MODELS, ROOT, TEXT8, download_text8, evaluate_vectors

MIN_COUNT = 5      # Word2Vec's default: the same 71,290-word vocabulary
WINDOW = 5         # Word2Vec's default window
ALPHA = 0.75       # context-distribution smoothing (Levy et al., 2015)
DIM = 100          # rank k = Word2Vec's vector_size
POWER = 0.5        # E = U_k Σ_k^0.5
POWER_ITERS = [0, 1, 2, 4]
SAVED_Q = 2
SEED = 42
RESULTS = ROOT / "results" / os.getenv("RUN", "")  # RUN=name writes to results/name


def timed(function, *args, **kwargs):
    start = time.perf_counter()
    result = function(*args, **kwargs)
    return result, time.perf_counter() - start


def arpack_svd(A, k, seed):
    """The library routine we compare with: SciPy's svds (ARPACK), sorted to descending σ."""
    U, s, Vt = svds(A, k=k, rng=seed)
    order = np.argsort(s)[::-1]
    return U[:, order], s[order], Vt[order]


def write_csv(path, rows):
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {path.relative_to(ROOT)}")


def main():
    if not TEXT8.exists():
        download_text8()
    MODELS.mkdir(exist_ok=True)
    RESULTS.mkdir(exist_ok=True)

    tokens = TEXT8.read_text().split()
    words = build_vocab(tokens, MIN_COUNT)
    ids = to_ids(tokens, words)
    del tokens
    counts, count_seconds = timed(cooccurrence, ids, len(words), WINDOW)
    M, ppmi_seconds = timed(ppmi, counts, ALPHA)
    frobenius = np.sqrt(np.sum(M.data**2))
    print(f"{len(ids):,} tokens, V = {len(words):,}; counts: {counts.nnz:,} nonzeros in {count_seconds:.0f} s; "
          f"PPMI: {M.nnz:,} nonzeros ({M.nnz / len(words) ** 2:.3%}) in {ppmi_seconds:.0f} s")

    runs = {"arpack": timed(arpack_svd, M, DIM, SEED)}
    for q in POWER_ITERS:
        runs[f"randomized_q{q}"] = timed(randomized_svd, M, DIM, power_iters=q, seed=SEED)
    s_ref = runs["arpack"][0][1]

    rows = []
    for name, ((U, s, Vt), seconds) in runs.items():
        kv = KeyedVectors(vector_size=DIM)
        kv.add_vectors(words, word_vectors(U, s, POWER).astype(np.float32))
        if name == f"randomized_q{SAVED_Q}":
            kv.save(str(MODELS / "ppmi_svd.kv"))
        scores = evaluate_vectors(name, kv)
        q = int(name.removeprefix("randomized_q")) if name != "arpack" else None
        rows.append({
            "model": name,
            "power_iters": "" if q is None else q,
            "passes_over_A": "" if q is None else 2 * q + 2,
            "svd_seconds": round(seconds, 1),
            "max_rel_sigma_error": f"{np.max(np.abs(s - s_ref) / s_ref):.1e}",
            "spearman": scores["spearman"],
            "pearson": scores["pearson"],
            "oov_percent": scores["oov_percent"],
        })
        print(rows[-1])

    write_csv(RESULTS / "ppmi_matrix.csv", [{
        "tokens": len(ids),
        "vocab": len(words),
        "window": WINDOW,
        "alpha": ALPHA,
        "count_nonzeros": counts.nnz,
        "ppmi_nonzeros": M.nnz,
        "ppmi_density": f"{M.nnz / len(words) ** 2:.2e}",
        "csr_megabytes": round((M.data.nbytes + M.indices.nbytes + M.indptr.nbytes) / 1e6, 1),
        "asymmetry": f"{np.sqrt(np.sum((M - M.T).data ** 2)) / frobenius:.3f}",  # ‖M − Mᵀ‖_F / ‖M‖_F
        "top_k_energy": f"{np.sum(s_ref**2) / frobenius**2:.3f}",                # Σ_{i≤k} σ_i² / ‖M‖_F²
        "count_seconds": round(count_seconds, 1),
        "ppmi_seconds": round(ppmi_seconds, 1),
    }])
    write_csv(RESULTS / "ppmi_svd.csv", rows)
    write_csv(RESULTS / "singular_values.csv", [
        {"index": i + 1, **{name: f"{s[i]:.17g}" for name, ((_, s, _), _) in runs.items()}}
        for i in range(DIM)
    ])


if __name__ == "__main__":
    main()
