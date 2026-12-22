
from backend.embeddings import embed_query
from backend.repository import (
    search_keyword_chunks,
    search_similar_chunks,
)


def reciprocal_rank_fusion(
    semantic_results: list[dict],
    keyword_results: list[dict],
    k: int = 60,
) -> list[dict]:
    """Combine semantic and keyword rankings using RRF.

    "score" is the RRF score and only orders results within one query.
    "similarity" is the cosine similarity, or None for keyword-only matches.
    """

    if k <= 0:
        raise ValueError("k must be positive")

    combined = {}

    for search_type, results in (
        ("semantic", semantic_results),
        ("keyword", keyword_results),
    ):
        for rank, result in enumerate(results, start=1):
            chunk_id = result["chunk_id"]

            if chunk_id not in combined:
                combined[chunk_id] = {
                    "chunk_id": chunk_id,
                    "page": result["page"],
                    "text": result["text"],
                    "score": 0.0,
                    "similarity": None,
                    "matched_by": [],
                }

            combined[chunk_id]["score"] += 1.0 / (k + rank)
            combined[chunk_id]["matched_by"].append(search_type)

            if search_type == "semantic":
                combined[chunk_id]["similarity"] = result["score"]

    ranked = sorted(
        combined.values(),
        key=lambda item: (-item["score"], item["chunk_id"]),
    )

    for result in ranked:
        result["score"] = round(result["score"], 6)

    return ranked


def hybrid_search(
    document_id: str,
    query: str,
    top_k: int = 3,
    min_score: float | None = None,
) -> list[dict]:
    """Retrieve and combine semantic and keyword search results.

    When min_score is set, only chunks whose cosine similarity reaches it are
    returned. Keyword matches can then improve the order but not add chunks.
    """

    if not query.strip():
        raise ValueError("Search query cannot be empty")

    if not 1 <= top_k <= 10:
        raise ValueError("top_k must be between 1 and 10")

    candidate_count = min(top_k * 3, 10)

    query_embedding = embed_query(query)

    semantic_results = search_similar_chunks(
        document_id=document_id,
        query_embedding=query_embedding,
        top_k=candidate_count,
        min_score=min_score,
    )

    keyword_results = search_keyword_chunks(
        document_id=document_id,
        query=query,
        top_k=candidate_count,
    )

    fused_results = reciprocal_rank_fusion(
        semantic_results,
        keyword_results,
    )

    if min_score is not None:
        fused_results = [
            result
            for result in fused_results
            if result["similarity"] is not None
        ]

    return fused_results[:top_k]
