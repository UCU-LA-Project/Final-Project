ALTERNATIVES = {
    "write": {
        "part": "verb",
        "alternatives": [
            {"name": "compose", "gloss": "Create a piece of writing", "score": 94},
            {"name": "draft", "gloss": "Write a first version", "score": 88},
        ],
    },
    "important": {
        "part": "adjective",
        "alternatives": [
            {"name": "significant", "gloss": "Having a meaningful impact", "score": 96},
            {"name": "essential", "gloss": "Absolutely necessary", "score": 92},
            {"name": "valuable", "gloss": "Of considerable worth", "score": 82},
        ],
    },
    "help": {
        "part": "verb",
        "alternatives": [
            {"name": "assist", "gloss": "Give practical help", "score": 97},
            {"name": "aid", "gloss": "Offer help or resources", "score": 95},
            {"name": "support", "gloss": "Give someone what they need", "score": 87},
        ],
    },
}


def find_alternatives(term):
    return ALTERNATIVES.get(term.lower())
