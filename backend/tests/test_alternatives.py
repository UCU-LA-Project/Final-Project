import pytest
from fastapi.testclient import TestClient

from app import model
from app.main import app

URL = "/api/v1/alternatives"
README_SENTENCE = (
    "We write a sentence, read it back, and notice the distance "
    "between the idea on the page and the one we had in mind."
)

client = TestClient(app)


def post(**body):
    return client.post(URL, json=body)


def test_readme_example_returns_ranked_alternatives():
    response = post(term="write", sentence=README_SENTENCE, start=3, end=8)

    assert response.status_code == 200
    body = response.json()
    assert body["part"] == "verb"
    assert [(a["name"], a["score"]) for a in body["alternatives"]] == [("compose", 95), ("draft", 86)]
    assert all(a["gloss"][0].isupper() for a in body["alternatives"])


def test_alternatives_are_sorted_strongest_first():
    body = post(term="important", sentence="It is important.", start=6, end=15).json()

    scores = [alternative["score"] for alternative in body["alternatives"]]
    assert scores == sorted(scores, reverse=True)


def test_second_occurrence_is_selected_by_offsets():
    response = post(term="write", sentence="We write what we write.", start=17, end=22)

    assert response.status_code == 200
    assert response.json()["part"] == "verb"


def test_capitalized_term_is_looked_up_case_insensitively():
    response = post(term="Write", sentence="Write it down.", start=0, end=5)

    assert response.status_code == 200
    assert response.json()["part"] == "verb"


def test_offsets_are_utf16_code_units():
    sentence = "I 😀 write daily."
    response = post(term="write", sentence=sentence, start=5, end=10)

    assert response.status_code == 200


def test_unknown_word_returns_null():
    response = post(term="zebra", sentence="A zebra ran.", start=2, end=7)

    assert response.status_code == 200
    assert response.json() is None


def test_word_used_as_another_part_of_speech_gets_matching_alternatives():
    body = post(term="important", sentence="It is important.", start=6, end=15).json()

    assert body["part"] == "adjective"
    assert [a["name"] for a in body["alternatives"]] == ["significant", "essential", "valuable"]


def test_function_word_returns_null():
    response = post(term="what", sentence="We write what we write.", start=9, end=13)

    assert response.status_code == 200
    assert response.json() is None


def test_missing_model_returns_503(monkeypatch, tmp_path):
    monkeypatch.setattr(model, "vectors", None)
    monkeypatch.setattr(model, "MODEL_PATH", tmp_path / "missing.kv")

    response = post(term="write", sentence="We write.", start=3, end=8)

    assert response.status_code == 503
    assert response.json() == {"error": "Word lookup is temporarily unavailable."}


@pytest.mark.parametrize(
    "body",
    [
        {"sentence": "We write.", "start": 3, "end": 8},
        {"term": "", "sentence": "We write.", "start": 3, "end": 3},
        {"term": "   ", "sentence": "We   write.", "start": 2, "end": 5},
        {"term": "write it", "sentence": "We write it.", "start": 3, "end": 11},
        {"term": 42, "sentence": "We write.", "start": 3, "end": 8},
    ],
)
def test_missing_blank_or_multi_word_term_is_rejected(body):
    response = client.post(URL, json=body)

    assert response.status_code == 400
    assert response.json() == {"error": "Expected a single word in term."}


@pytest.mark.parametrize(
    "body",
    [
        {"term": "write", "start": 3, "end": 8},
        {"term": "write", "sentence": "We write.", "end": 8},
        {"term": "write", "sentence": "We write.", "start": 0, "end": 5},
        {"term": "write", "sentence": "We write.", "start": 8, "end": 3},
        {"term": "write", "sentence": "We write.", "start": -1, "end": 4},
        {"term": "write", "sentence": "We write.", "start": 3, "end": 99},
        {"term": "write", "sentence": "We write.", "start": "3", "end": 8},
        {"term": "write", "sentence": "I 😀 write.", "start": 3, "end": 8},
    ],
)
def test_invalid_selection_is_rejected(body):
    response = client.post(URL, json=body)

    assert response.status_code == 400
    assert response.json() == {"error": "Invalid selection in sentence."}


def test_malformed_json_is_rejected():
    response = client.post(URL, content="{not json", headers={"Content-Type": "application/json"})

    assert response.status_code == 400


def test_cors_preflight_allows_local_vite_dev_server():
    response = client.options(
        URL,
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
