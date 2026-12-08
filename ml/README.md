# Word vectors: Word2Vec baseline and PPMI + SVD

Both models are trained on text8 and evaluated on WordSim-353 with Spearman ρ and Pearson r.

- `train_word2vec.py`: Gensim Word2Vec (CBOW and Skip-gram, default settings), the baseline.
- `ppmi_svd.py`: our implementation: vocabulary, sparse co-occurrence counts, the PPMI matrix
  and a randomized truncated SVD (Halko, Martinsson & Tropp, 2011).
- `train_ppmi_svd.py`: builds the PPMI matrix of text8, factors it with our SVD and with SciPy's
  ARPACK `svds` for comparison, and evaluates the vectors like the baseline.
- `plot_svd.py`: Figure 1, our SVD against ARPACK.
- `tests/`: our code on small inputs with a known answer.

## Run

Requires Python 3.13 (Gensim has no Python 3.14 build yet).

```sh
cd ml
python3.13 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python train_word2vec.py         # Word2Vec rows of Table 1 -> results/word2vec_baseline.csv (~2 min)
python train_ppmi_svd.py         # PPMI + SVD rows of Table 1 -> results/ppmi_*.csv (~1.5 min)
python plot_svd.py               # Figure 1 -> figures/svd_vs_arpack.pdf and .png
python -m pytest                 # tests on small inputs
```

The scripts download text8 into `data/` if it is missing and save the vectors to `models/`;
`models/ppmi_svd.kv` holds our PPMI + SVD vectors (q = 2) in the format the editor backend reads.
Seeds are fixed (42). Word2Vec trains with 4 threads, so its scores vary by about ±0.01 between
runs; `train_word2vec.py` therefore keeps the results of a model that already exists in `models/`
(delete the model to retrain it and refresh its row). The SVD results are deterministic up to the
timing. The times in `results/` were measured
on an Apple M1 Pro (8 cores, 16 GB).
