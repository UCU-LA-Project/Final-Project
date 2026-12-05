# Word2Vec baseline

Gensim Word2Vec (CBOW and Skip-gram, default settings) trained on text8 and evaluated on
WordSim-353 with Spearman ρ and Pearson r.

## Run

Requires Python 3.13 (Gensim has no Python 3.14 build yet).

```sh
cd ml
python3.13 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python train_word2vec.py
```

The script downloads text8 into `data/` if it is missing, saves the vectors to `models/` and
the metrics to `results/word2vec_baseline.csv`. Training takes about 2 minutes.
