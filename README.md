# Word relatedness: PPMI + SVD versus Word2Vec

Linear Algebra project, UCU Data Science. We build the sparse PPMI word–context matrix of the
text8 corpus, factor it with our own randomized truncated SVD, and compare the word vectors with
Gensim's Word2Vec on the WordSim-353 relatedness benchmark. A text editor suggests related words
for a selected word using either model.

| Folder     | Contents                                                                    |
| ---------- | --------------------------------------------------------------------------- |
| `ml/`      | models and experiments: Word2Vec baseline, our PPMI + SVD, tables, figures  |
| `backend/` | FastAPI service that returns related words for the editor                   |
| `UI/`      | the text editor                                                             |

## Reproduce the results

Python 3.13; details in [ml/README.md](ml/README.md).

```sh
cd ml
python3.13 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python train_word2vec.py    # the editor's Skip-gram model -> results/word2vec_baseline.csv
python repeat_word2vec.py   # Table 1, Word2Vec rows -> results/word2vec_runs.csv
python train_ppmi_svd.py    # Table 1, PPMI + SVD rows -> results/ppmi_svd.csv, results/ppmi_matrix.csv
python svd_experiments.py   # choice of k and p, repeated SVD runs, scaling -> results/svd_*.csv
python plot_svd.py          # Figure 1 -> figures/svd_vs_arpack.pdf
python plot_experiments.py  # Figure 2 -> figures/svd_experiments.pdf
python -m pytest            # our code on small inputs with a known answer
```

text8 (100 MB) is downloaded by the scripts and is not stored in the repository.

## Run the editor

Set up `backend/` and `UI/` as their READMEs describe, then run `./run-dev.sh`. It uses the
Skip-gram vectors; to use our PPMI + SVD vectors instead:

```sh
MODEL_PATH="$PWD/ml/models/ppmi_svd.kv" ./run-dev.sh
```
