# Word vectors: Word2Vec baseline and PPMI + SVD

Both models are trained on text8 and evaluated on WordSim-353 with Spearman ρ and Pearson r.

- `train_word2vec.py`: Gensim Word2Vec (CBOW and Skip-gram, default settings), the baseline.
- `ppmi_svd.py`: our implementation: vocabulary, sparse co-occurrence counts, the PPMI matrix
  and a randomized truncated SVD (Halko, Martinsson & Tropp, 2011).
- `train_ppmi_svd.py`: builds the PPMI matrix of text8, factors it with our SVD and with SciPy's
  ARPACK `svds` for comparison, and evaluates the vectors like the baseline.
- `repeat_word2vec.py`: Word2Vec with five seeds, for the mean and spread of ρ, r and time.
- `wordsim_cosines.py`: the cosines of every model on the test pairs, for the bootstrap.
- `svd_experiments.py`: the choice of rank k and exponent p, our SVD over block sizes, power
  iterations and seeds against ARPACK at several tolerances, and runtime against matrix size.
- `plot_svd.py`: Figure 1, our SVD against ARPACK.
- `plot_experiments.py`: Figure 2, accuracy against time and runtime against matrix size.
- `tests/`: our code on small inputs with a known answer.

## Run

Requires Python 3.13 (Gensim has no Python 3.14 build yet).

```sh
cd ml
python3.13 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python train_word2vec.py         # the editor's model, seed 42 -> results/word2vec_baseline.csv (~2 min)
python repeat_word2vec.py        # Word2Vec rows of Table 1 -> results/word2vec_runs.csv (~10 min)
python train_ppmi_svd.py         # PPMI + SVD rows of Table 1 -> results/ppmi_*.csv (~1.5 min)
python wordsim_cosines.py        # cosines of the saved models -> results/wordsim_cosines.csv
python svd_experiments.py        # results/svd_k_and_p.csv, svd_runs.csv, svd_scaling.csv (~30 min)
python confidence_intervals.py   # results/confidence_intervals.csv
python plot_confidence_intervals.py # figures/confidence_intervals.pdf and .png
python plot_svd.py               # Figure 1 -> figures/svd_vs_arpack.pdf and .png
python plot_experiments.py       # Figure 2 -> figures/svd_experiments.pdf and .png
python -m pytest                 # tests on small inputs
```

The scripts download text8 into `data/` if it is missing and save the vectors to `models/`;
`models/ppmi_svd.kv` holds our PPMI + SVD vectors (q = 2) in the format the editor backend reads.
Seeds are fixed. Word2Vec trains with 4 threads, so its scores still vary between runs;
`train_word2vec.py` therefore keeps the results of a model that already exists in `models/`
(delete the model to retrain it and refresh its row). The SVD results are deterministic up to the
timing. Gensim may print `Exception ignored in our_dot_float`: harmless, a dot product was exactly −1.

The SVD and the Word2Vec times in `results/` were measured on an Acer Aspire 7 (16 GB).
