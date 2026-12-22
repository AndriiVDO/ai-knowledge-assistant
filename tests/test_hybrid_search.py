"""Unit tests for Reciprocal Rank Fusion and hybrid search."""

import pytest

from backend import hybrid_search as hs


def chunk(chunk_id: int, score: float = 0.5) -> dict:
    return {
        "chunk_id": chunk_id,
        "page": 1,
        "text": f"chunk {chunk_id}",
        "score": score,
    }


def test_rrf_marks_and_boosts_chunks_found_by_both_searches():
    results = hs.reciprocal_rank_fusion(
        semantic_results=[chunk(1), chunk(2)],
        keyword_results=[chunk(2), chunk(3)],
    )

    assert [item["chunk_id"] for item in results] == [2, 1, 3]
    assert results[0]["matched_by"] == ["semantic", "keyword"]
    assert results[1]["matched_by"] == ["semantic"]
    assert results[2]["matched_by"] == ["keyword"]
    assert results[0]["score"] == round(1 / 62 + 1 / 61, 6)


def test_rrf_uses_ranks_and_ignores_original_scores():
    results = hs.reciprocal_rank_fusion(
        semantic_results=[chunk(1, score=0.1), chunk(2, score=0.99)],
        keyword_results=[],
    )

    assert [item["chunk_id"] for item in results] == [1, 2]


def test_rrf_breaks_ties_by_chunk_id():
    results = hs.reciprocal_rank_fusion([chunk(7)], [chunk(3)])

    assert [item["chunk_id"] for item in results] == [3, 7]


def test_rrf_returns_empty_list_without_results():
    assert hs.reciprocal_rank_fusion([], []) == []


@pytest.mark.parametrize("k", [0, -1])
def test_rrf_rejects_non_positive_k(k):
    with pytest.raises(ValueError):
        hs.reciprocal_rank_fusion([], [], k=k)


def test_hybrid_search_requests_candidates_and_limits_results(monkeypatch):
    calls = {}

    def fake_semantic(document_id, query_embedding, top_k):
        calls["semantic"] = top_k
        return [chunk(1), chunk(2), chunk(3)]

    def fake_keyword(document_id, query, top_k):
        calls["keyword"] = (query, top_k)
        return [chunk(3)]

    monkeypatch.setattr(hs, "embed_query", lambda query: [0.0] * 384)
    monkeypatch.setattr(hs, "search_similar_chunks", fake_semantic)
    monkeypatch.setattr(hs, "search_keyword_chunks", fake_keyword)

    results = hs.hybrid_search("document", "Varianz", top_k=2)

    assert calls == {"semantic": 6, "keyword": ("Varianz", 6)}
    assert [item["chunk_id"] for item in results] == [3, 1]


@pytest.mark.parametrize(
    ("query", "top_k"),
    [("   ", 3), ("Varianz", 0), ("Varianz", 11)],
)
def test_hybrid_search_rejects_invalid_input(query, top_k):
    with pytest.raises(ValueError):
        hs.hybrid_search("document", query, top_k=top_k)
