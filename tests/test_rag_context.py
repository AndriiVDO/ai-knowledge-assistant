"""Unit tests for building the RAG context."""

import pytest

from backend import rag


def test_hybrid_mode_returns_similarity_and_match_type(monkeypatch):
    captured = {}

    def fake_hybrid_search(**kwargs):
        captured.update(kwargs)
        return [
            {
                "chunk_id": 4,
                "page": 2,
                "text": "Varianz",
                "score": 0.032787,
                "similarity": 0.89,
                "matched_by": ["semantic", "keyword"],
            },
            {
                "chunk_id": 6,
                "page": 3,
                "text": "Erwartungswert",
                "score": 0.016129,
                "similarity": None,
                "matched_by": ["keyword"],
            },
        ]

    monkeypatch.setattr(rag, "hybrid_search", fake_hybrid_search)

    result = rag.retrieve_context(
        "document", "Varianz?", top_k=2, search_mode="hybrid"
    )

    assert captured == {
        "document_id": "document",
        "query": "Varianz?",
        "top_k": 2,
        "min_score": None,
    }
    assert result["sources"] == [
        {
            "page": 2,
            "chunk_id": 4,
            "score": 0.89,
            "matched_by": ["semantic", "keyword"],
        },
        {
            "page": 3,
            "chunk_id": 6,
            "score": None,
            "matched_by": ["keyword"],
        },
    ]
    assert "[Page 2]\nVarianz" in result["context"]


def test_default_mode_uses_only_vector_search(monkeypatch):
    def fail(**kwargs):
        raise AssertionError("hybrid search must not run")

    monkeypatch.setattr(rag, "hybrid_search", fail)
    monkeypatch.setattr(rag, "embed_query", lambda question: [0.0] * 384)
    monkeypatch.setattr(
        rag,
        "search_similar_chunks",
        lambda **kwargs: [
            {"chunk_id": 1, "page": 1, "text": "Text", "score": 0.8}
        ],
    )

    result = rag.retrieve_context("document", "Varianz?")

    assert result["sources"] == [
        {
            "page": 1,
            "chunk_id": 1,
            "score": 0.8,
            "matched_by": ["semantic"],
        }
    ]


def test_unknown_search_mode_is_rejected():
    with pytest.raises(ValueError):
        rag.retrieve_context("document", "Varianz?", search_mode="magic")
