"""PPMI + truncated SVD word vectors: our own implementation of the core linear algebra.

    tokens -> vocabulary of V words -> co-occurrence counts C (V x V, sparse, symmetric)
           -> PPMI matrix M (V x V, sparse, nonnegative) -> truncated SVD M ≈ U_k Σ_k V_kᵀ
           -> word vectors E = U_k Σ_k^p (V x k), row i is the vector of word i.

Levy & Goldberg (2014) and Levy, Goldberg & Dagan (2015) for PPMI and E; Halko, Martinsson &
Tropp (2011) for the randomized SVD. SciPy only stores the sparse matrices; NumPy's QR and the
dense SVD of a small l x V matrix are the building blocks of our SVD.
"""

from collections import Counter

import numpy as np
from scipy import sparse


def build_vocab(tokens, min_count=5):
    """Words that occur at least min_count times, most frequent first (Word2Vec's rule)."""
    return [word for word, count in Counter(tokens).most_common() if count >= min_count]


def to_ids(tokens, words):
    """Token -> row index of its word; out-of-vocabulary tokens are dropped, as in Word2Vec."""
    index = {word: i for i, word in enumerate(words)}
    ids = np.fromiter((index.get(token, -1) for token in tokens), dtype=np.int32, count=len(tokens))
    return ids[ids >= 0]


def cooccurrence(ids, vocab_size, window=5):
    """Co-occurrence counts C[w, c] = how often word c occurs within `window` tokens of word w.

    For each distance d = 1..window the token pairs (ids[i], ids[i + d]) are counted once, in
    reading order; adding the transpose counts each pair from the other word's side, so C = Cᵀ.
    Converting COO to CSR sums the repeated pairs.
    """
    shape = (vocab_size, vocab_size)
    forward = sparse.csr_array(shape, dtype=np.float64)
    for d in range(1, window + 1):
        pairs = sparse.coo_array((np.ones(len(ids) - d), (ids[:-d], ids[d:])), shape=shape)
        forward = forward + pairs.tocsr()
    return (forward + forward.T).tocsr()


def ppmi(counts, alpha=0.75):
    """Positive pointwise mutual information with context-distribution smoothing:

        PMI(w, c) = log( P(w, c) / (P(w) · P_α(c)) ),   P_α(c) = #(c)^α / Σ_c' #(c')^α,
        PPMI(w, c) = max(PMI(w, c), 0).

    A pair never seen together has PMI = log 0 = -inf, so its PPMI is 0: only the stored entries
    of `counts` are computed and M stays sparse. With α < 1, M is not symmetric even though C is.
    """
    total = counts.sum()
    p_word = counts.sum(axis=1) / total              # P(w) = #(w) / D, row sums
    smoothed = counts.sum(axis=0) ** alpha           # #(c)^α, column sums
    p_context = smoothed / smoothed.sum()            # P_α(c)
    entries = counts.tocoo()
    pmi = np.log(entries.data / total) - np.log(p_word[entries.row]) - np.log(p_context[entries.col])
    keep = pmi > 0
    return sparse.csr_array((pmi[keep], (entries.row[keep], entries.col[keep])), shape=counts.shape)


def randomized_svd(A, k, oversample=10, power_iters=2, seed=0):
    """Rank-k truncated SVD A ≈ U diag(s) Vt by randomized subspace iteration.

    Halko, Martinsson & Tropp (2011), Algorithms 4.4 and 5.1, with l = k + oversample columns:
      1. Y = A Ω for a Gaussian n x l matrix Ω; the orthonormal basis Q of range(Y) captures the
         top singular directions of A.
      2. q power iterations replace A by (A Aᵀ)^q A, whose singular values are σ_i^(2q+1): the
         gap between wanted and unwanted directions grows, which matters when σ_i decay slowly.
         Orthonormalizing after every product keeps round-off from collapsing Q onto u_1.
      3. B = Qᵀ A is only l x n; its SVD B = Ũ Σ Vᵀ gives A ≈ Q B = (Q Ũ) Σ Vᵀ.
    A is multiplied by an l-column block 2q + 2 times, ≈ 2 nnz(A) l (2q + 2) flops for sparse A,
    plus O((m + n) l²) per QR and for the small SVD. Singular values come out in descending order.
    """
    rng = np.random.default_rng(seed)
    omega = rng.standard_normal((A.shape[1], k + oversample))
    Q, _ = np.linalg.qr(A @ omega)
    for _ in range(power_iters):
        W, _ = np.linalg.qr(A.T @ Q)
        Q, _ = np.linalg.qr(A @ W)
    B = (A.T @ Q).T                                  # = Qᵀ A, with the sparse A on the left
    U_small, s, Vt = np.linalg.svd(B, full_matrices=False)
    return (Q @ U_small)[:, :k], s[:k], Vt[:k]


def word_vectors(U, s, power=0.5):
    """E = U_k Σ_k^p, scaling column i of U by σ_i^p (p = 0.5: the symmetric split of Levy et al.)."""
    return U * s**power
