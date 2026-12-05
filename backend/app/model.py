import os
import re
from pathlib import Path

import nltk
from gensim.models import KeyedVectors
from nltk.corpus import wordnet

from app.errors import ModelUnavailable

DEFAULT_MODEL = Path(__file__).resolve().parents[2] / "ml" / "models" / "skipgram.kv"
MODEL_PATH = Path(os.getenv("MODEL_PATH", DEFAULT_MODEL))
TOKEN = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*|\S")
PARTS = {"N": ("n", "noun"), "V": ("v", "verb"), "J": ("a", "adjective"), "R": ("r", "adverb")}
NEIGHBOURS = 50
LIMIT = 5

vectors = None


def load_vectors():
    global vectors
    if vectors is None:
        if not MODEL_PATH.exists():
            raise ModelUnavailable()
        vectors = KeyedVectors.load(str(MODEL_PATH), mmap="r")
    return vectors


def part_of_speech(before, term, after):
    tokens = TOKEN.findall(before)
    tags = nltk.pos_tag(tokens + [term] + TOKEN.findall(after))
    return PARTS.get(tags[len(tokens)][1][0])


def find_alternatives(term, before, after):
    model = load_vectors()
    word = term.lower()
    part = part_of_speech(before, term, after)
    if word not in model or part is None:
        return None

    pos, part_name = part
    lemma = wordnet.morphy(word, pos) or word
    seen = {lemma}
    alternatives = []
    for name, similarity in model.most_similar(word, topn=NEIGHBOURS):
        base = wordnet.morphy(name, pos)
        if base is None or base in seen or (name == base) != (word == lemma):
            continue
        seen.add(base)
        gloss = wordnet.synsets(base, pos)[0].definition()
        score = round(100 * max(similarity, 0))
        alternatives.append({"name": name, "gloss": gloss[0].upper() + gloss[1:], "score": score})
        if len(alternatives) == LIMIT:
            break

    if not alternatives:
        return None
    return {"part": part_name, "alternatives": alternatives}
