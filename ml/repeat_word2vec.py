"""Word2Vec with several seeds: the spread of ρ, r and training time -> results/word2vec_runs.csv"""

import csv

from gensim.models.word2vec import Text8Corpus

from train_word2vec import MODELS, ROOT, TEXT8, download_text8, train

SEEDS = range(1, 6)


def main():
    if not TEXT8.exists():
        download_text8()
    MODELS.mkdir(exist_ok=True)
    corpus = Text8Corpus(str(TEXT8))
    with (ROOT / "results" / "word2vec_runs.csv").open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["model", "seed", "spearman", "pearson", "train_seconds"])
        for seed in SEEDS:
            for name, sg in [("cbow", 0), ("skipgram", 1)]:
                row = train(name, sg, corpus, MODELS / f"{name}_seed{seed}.kv", seed)
                writer.writerow([name, seed, row["spearman"], row["pearson"], row["train_seconds"]])
                print(seed, row, flush=True)


if __name__ == "__main__":
    main()
