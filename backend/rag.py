from typing import Literal

from backend.embeddings import embed_query
from backend.hybrid_search import hybrid_search
from backend.repository import search_similar_chunks


SearchMode = Literal["hybrid", "semantic"]


def retrieve_context(
    document_id: str,
    question: str,
    top_k: int = 3,
    min_score: float | None = None,
    search_mode: SearchMode = "hybrid",
) -> dict:
    """Retrieve relevant chunks and prepare LLM context."""

    if not question.strip():
        raise ValueError("Question cannot be empty")

    if search_mode == "hybrid":
        results = hybrid_search(
            document_id=document_id,
            query=question,
            top_k=top_k,
            min_score=min_score,
        )
    elif search_mode == "semantic":
        semantic_results = search_similar_chunks(
            document_id=document_id,
            query_embedding=embed_query(question),
            top_k=top_k,
            min_score=min_score,
        )
        results = [
            {
                **result,
                "similarity": result["score"],
                "matched_by": ["semantic"],
            }
            for result in semantic_results
        ]
    else:
        raise ValueError(f"Unsupported search mode: {search_mode}")

    context_parts = []
    sources = []

    for result in results:
        page = result["page"]
        chunk_id = result["chunk_id"]

        context_parts.append(
            f"[Source: page {page}, chunk {chunk_id}]\n"
            f"{result['text']}"
        )

        sources.append({
            "page": page,
            "chunk_id": chunk_id,
            # Cosine similarity, None when only the keyword search matched.
            "score": result["similarity"],
            "matched_by": result["matched_by"],
        })

    return {
        "question": question,
        "context": "\n\n---\n\n".join(context_parts),
        "sources": sources,
    }
