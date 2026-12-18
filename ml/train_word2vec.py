import csv
import time
import urllib.request
import zipfile
from pathlib import Path

from gensim.models import KeyedVectors, Word2Vec
from gensim.models.word2vec import Text8Corpus
from gensim.test.utils import datapath

ROOT = Path(__file__).parent
TEXT8 = ROOT / "data" / "text8"
TEXT8_URL = "https://mattmahoney.net/dc/text8.zip"
MODELS = ROOT / "models"
RESULTS = ROOT / "results" / "word2vec_baseline.csv"
WORDSIM = datapath("wordsim353.tsv")


def download_text8():
    TEXT8.parent.mkdir(exist_ok=True)
    archive = TEXT8.parent / "text8.zip"
    print(f"Downloading {TEXT8_URL}")
    urllib.request.urlretrieve(TEXT8_URL, archive)
    with zipfile.ZipFile(archive) as zip_file:
        zip_file.extractall(TEXT8.parent)
    archive.unlink()


def evaluate_vectors(name: str, kv: KeyedVectors, train_seconds: int | None = None) -> dict:
    pearson, spearman, oov = kv.evaluate_word_pairs(WORDSIM)
    return {
        "model": name,
        "spearman": round(float(spearman[0]), 3),
        "pearson": round(float(pearson[0]), 3),
        "oov_percent": round(oov, 1),
        "vocab": len(kv),
        "train_seconds": train_seconds,
    }


def train(name: str, sg: int, corpus, kv_path: Path, seed: int = 42) -> dict:
    start = time.time()
    model = Word2Vec(corpus, sg=sg, workers=4, seed=seed)
    seconds = round(time.time() - start)
    model.wv.save(str(kv_path))
    return evaluate_vectors(name, model.wv, train_seconds=seconds)


def previous_results() -> dict:
    """Rows of the last run, by model; kept for a model that is loaded instead of trained."""
    if not RESULTS.exists():
        return {}
    with RESULTS.open(newline="") as file:
        return {row["model"]: row for row in csv.DictReader(file)}


def main():
    if not TEXT8.exists():
        download_text8()
    corpus = Text8Corpus(str(TEXT8))
    MODELS.mkdir(exist_ok=True)
    RESULTS.parent.mkdir(exist_ok=True)

    # Training is not deterministic (4 threads), so a row of the results always describes the
    # run that trained the model: it changes only when the model is retrained.
    previous = previous_results()
    rows = []
    for name, sg in [("cbow", 0), ("skipgram", 1)]:
        kv_path = MODELS / f"{name}.kv"
        if not kv_path.exists():
            row = train(name, sg, corpus, kv_path)
        elif name in previous:
            print(f"Skipping {name}: {kv_path.name} exists, keeping its results (delete it to retrain)")
            row = previous[name]
        else:
            print(f"Skipping {name}: {kv_path.name} exists, training time unknown")
            row = evaluate_vectors(name, KeyedVectors.load(str(kv_path)))
        print(row)
        rows.append(row)

    with RESULTS.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {RESULTS.relative_to(ROOT)}")

if __name__ == "__main__":
    main()
