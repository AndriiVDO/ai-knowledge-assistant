"""Tests for the retrieval evaluation script.

A small hashing embedder replaces the real model, so these tests are fast
and need no model download. They check the scoring logic and that the whole
script runs on the sample PDF.
"""

import hashlib
import re
from pathlib import Path

import numpy as np
import pytest

from evaluation import evaluate_retrieval as ev

ROOT = Path(__file__).resolve().parents[1]
DIMENSIONS = 256


def _vector(text: str) -> np.ndarray:
    vector = np.zeros(DIMENSIONS, dtype=np.float32)

    for word in re.findall(r"[a-z0-9]+", text.lower()):
        if len(word) < 4:
            continue
        index = int(hashlib.md5(word.encode()).hexdigest(), 16) % DIMENSIONS
        vector[index] += 1.0

    norm = np.linalg.norm(vector)
    return vector / norm if norm else vector


@pytest.fixture
def fake_embeddings(monkeypatch):
    from backend import search

    monkeypatch.setattr(
        search, "embed_documents", lambda texts: np.array([_vector(t) for t in texts])
    )
    monkeypatch.setattr(search, "embed_query", _vector)


def test_score_question_first_result_is_correct():
    result = ev.score_question([2, 5, 1], [2])
    assert result == {"rank": 1, "hit": True, "hit_at_1": True, "reciprocal_rank": 1.0}


def test_score_question_correct_page_is_third():
    result = ev.score_question([4, 4, 3], [3])
    assert result["rank"] == 3
    assert result["hit"] is True
    assert result["hit_at_1"] is False
    assert result["reciprocal_rank"] == pytest.approx(1 / 3)


def test_score_question_miss():
    result = ev.score_question([1, 2, 3], [9])
    assert result["rank"] is None
    assert result["hit"] is False
    assert result["reciprocal_rank"] == 0.0


def test_score_question_accepts_several_expected_pages():
    assert ev.score_question([7, 3], [3, 4])["rank"] == 2


def test_summarize_averages_results():
    results = [
        ev.score_question([1], [1]),
        ev.score_question([2, 1], [1]),
        ev.score_question([5], [1]),
        ev.score_question([1], [1]),
    ]
    summary = ev.summarize(results)
    assert summary["questions"] == 4
    assert summary["hit_rate"] == pytest.approx(0.75)
    assert summary["hit_at_1"] == pytest.approx(0.5)
    assert summary["mrr"] == pytest.approx((1 + 0.5 + 0 + 1) / 4)


def test_summarize_rejects_empty_list():
    with pytest.raises(ValueError):
        ev.summarize([])


def test_load_questions_rejects_missing_expected_pages(tmp_path):
    path = tmp_path / "q.json"
    path.write_text('{"pdf": "a.pdf", "questions": [{"question": "x"}]}', encoding="utf-8")

    with pytest.raises(ValueError):
        ev.load_questions(path)


def test_script_runs_on_sample_pdf(fake_embeddings, monkeypatch, capsys):
    monkeypatch.chdir(ROOT)

    code = ev.main(["evaluation/questions.example.json", "--min-hit-rate", "0.75"])

    output = capsys.readouterr().out
    assert code == 0
    assert "Hit rate" in output
    assert "MRR" in output


def test_script_fails_when_hit_rate_is_too_low(fake_embeddings, monkeypatch, tmp_path):
    monkeypatch.chdir(ROOT)
    questions = tmp_path / "q.json"
    questions.write_text(
        '{"pdf": "evaluation/sample_handbook.pdf", '
        '"questions": [{"question": "descaling powder sachet", "expected_pages": [99]}]}',
        encoding="utf-8",
    )

    assert ev.main([str(questions), "--min-hit-rate", "0.5"]) == 1
