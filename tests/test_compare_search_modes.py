"""Tests for the search mode comparison (no database, no model)."""

import json
from pathlib import Path

import pytest

from evaluation import compare_search_modes as cmp

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = ROOT / "evaluation" / "questions.german.json"


def fake_retrieve_context(document_id, question, top_k, search_mode):
    pages = [1, 2] if search_mode == "semantic" else [2, 1]
    return {
        "sources": [{"page": page, "score": 0.8} for page in pages[:top_k]]
    }


def test_compare_scores_both_modes(monkeypatch, capsys):
    monkeypatch.setattr("backend.rag.retrieve_context", fake_retrieve_context)
    questions = [
        {"question": "Frage", "type": "exact", "expected_pages": [2]},
        {"question": "Unbekannt", "expected_pages": []},
    ]

    rows = cmp.compare("document", questions, top_k=2)
    cmp.print_report(rows, top_k=2)

    assert rows[0]["semantic"]["rank"] == 2
    assert rows[0]["hybrid"]["rank"] == 1
    assert "[no answer] Unbekannt" in capsys.readouterr().out


def test_temporary_document_is_removed_after_an_error(monkeypatch):
    indexed, deleted = [], []

    def fail(*args, **kwargs):
        raise RuntimeError("search failed")

    monkeypatch.setattr(
        "backend.indexing.index_document",
        lambda document_id, **kwargs: indexed.append(document_id),
    )
    monkeypatch.setattr("backend.repository.delete_document", deleted.append)
    monkeypatch.setattr(cmp, "compare", fail)

    with pytest.raises(RuntimeError):
        cmp.main([str(QUESTIONS)])

    assert indexed and deleted == indexed


def test_load_questions_needs_an_answerable_question(tmp_path):
    path = tmp_path / "q.json"
    path.write_text(
        json.dumps(
            {"pdf": "a.pdf", "questions": [{"question": "x", "expected_pages": []}]}
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        cmp.load_questions(path)
