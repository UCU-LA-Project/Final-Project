"""Cosines of every model on the WordSim-353 pairs, for the bootstrap -> results/wordsim_cosines.csv"""

import csv

from gensim.models import KeyedVectors

from train_word2vec import MODELS, ROOT, WORDSIM

NAMES = ["cbow", "skipgram", "ppmi_svd"]


def main():
    models = [KeyedVectors.load(str(MODELS / f"{name}.kv")) for name in NAMES]
    with open(WORDSIM) as file:
        pairs = [line.lower().split("\t") for line in file if not line.startswith("#")]
    with (ROOT / "results" / "wordsim_cosines.csv").open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["word1", "word2", "human", *NAMES])
        for a, b, human in pairs:
            if a in models[0] and b in models[0]:
                writer.writerow([a, b, float(human), *(f"{kv.similarity(a, b):.6f}" for kv in models)])


if __name__ == "__main__":
    main()
