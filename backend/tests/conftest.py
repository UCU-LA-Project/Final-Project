import numpy as np
import pytest
from gensim.models import KeyedVectors

from app import model

VECTORS = {
    "write": [1, 0, 0],
    "writes": [0.99, 0.1, 0],
    "compose": [0.95, 0.3, 0],
    "writer": [0.9, 0.1, 0.4],
    "drafted": [0.86, 0.49, 0],
    "draft": [0.85, 0.5, 0],
    "important": [0, 1, 0],
    "significant": [0.1, 0.99, 0],
    "essential": [0.3, 0.95, 0],
    "valuable": [0.5, 0.85, 0.2],
}


@pytest.fixture(autouse=True)
def fake_vectors(monkeypatch):
    vectors = KeyedVectors(vector_size=3)
    vectors.add_vectors(list(VECTORS), np.array(list(VECTORS.values()), dtype=np.float32))
    monkeypatch.setattr(model, "vectors", vectors)
