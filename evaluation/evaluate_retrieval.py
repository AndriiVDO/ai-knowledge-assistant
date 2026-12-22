"""Measure how well retrieval finds the right PDF page.

The script uses the same steps as the application (PDF text extraction,
page-aware chunking, embeddings and cosine ranking) but keeps everything in
memory, so it needs neither PostgreSQL nor Ollama.

Usage from the repository root:

    python -m evaluation.evaluate_retrieval evaluation/questions.example.json
    python -m evaluation.evaluate_retrieval my_questions.json --top-k 5 --min-hit-rate 0.8
    python -m evaluation.evaluate_retrieval my_questions.json --chunk-size 500 --overlap 100

Question file format (JSON):

    {
      "pdf": "path/to/document.pdf",
      "questions": [
        {"question": "...", "expected_pages": [3]}
      ]
    }

A question is a hit when at least one of the top-k chunks comes from an
expected page. Page numbers start at 1, as in the application.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def score_question(retrieved_pages: list[int], expected_pages: list[int]) -> dict:
    """Score one question from the ranked list of retrieved page numbers."""

    expected = set(expected_pages)
    rank = None

    for position, page in enumerate(retrieved_pages, start=1):
        if page in expected:
            rank = position
            break

    return {
        "rank": rank,
        "hit": rank is not None,
        "hit_at_1": rank == 1,
        "reciprocal_rank": 1 / rank if rank else 0.0,
    }


def summarize(results: list[dict]) -> dict:
    """Aggregate per-question scores."""

    total = len(results)

    if total == 0:
        raise ValueError("No questions to evaluate")

    return {
        "questions": total,
        "hit_rate": sum(r["hit"] for r in results) / total,
        "hit_at_1": sum(r["hit_at_1"] for r in results) / total,
        "mrr": sum(r["reciprocal_rank"] for r in results) / total,
    }


def load_questions(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))

    if not data.get("pdf") or not data.get("questions"):
        raise ValueError("Question file needs a 'pdf' path and a 'questions' list")

    for item in data["questions"]:
        if not item.get("question") or not item.get("expected_pages"):
            raise ValueError(
                "Every question needs 'question' and a non-empty 'expected_pages'"
            )

    return data


def evaluate(
    data: dict,
    base_dir: Path,
    top_k: int,
    chunk_size: int,
    overlap: int,
) -> tuple[list[dict], dict, int]:
    # Imported here so the scoring helpers can be used without the ML stack.
    from backend.chunking import chunk_pages
    from backend.pdf_processor import extract_pdf_text
    from backend.search import semantic_search

    pdf_path = Path(data["pdf"])

    if not pdf_path.is_absolute():
        pdf_path = base_dir / pdf_path

    extracted = extract_pdf_text(pdf_path)
    chunks = chunk_pages(
        extracted["pages"], chunk_size=chunk_size, overlap=overlap
    )

    results = []

    for item in data["questions"]:
        found = semantic_search(item["question"], chunks, top_k=top_k)
        pages = [chunk["page"] for chunk in found]
        scored = score_question(pages, item["expected_pages"])

        results.append({
            "question": item["question"],
            "expected_pages": item["expected_pages"],
            "retrieved_pages": pages,
            "top_score": found[0]["score"] if found else None,
            **scored,
        })

    return results, summarize(results), len(chunks)


def print_report(results: list[dict], summary: dict, chunk_count: int, args) -> None:
    print(
        f"Chunks: {chunk_count} (size {args.chunk_size}, overlap {args.overlap}), "
        f"top-k: {args.top_k}"
    )
    print()

    for number, r in enumerate(results, start=1):
        mark = "OK  " if r["hit"] else "MISS"
        rank = r["rank"] if r["rank"] else "-"
        print(
            f"{mark} #{number:<2} rank={rank!s:<2} "
            f"expected={r['expected_pages']} got={r['retrieved_pages']}  "
            f"{r['question']}"
        )

    print()
    print(f"Questions : {summary['questions']}")
    print(f"Hit rate  : {summary['hit_rate']:.0%}  (expected page in top {args.top_k})")
    print(f"Hit@1     : {summary['hit_at_1']:.0%}  (expected page is the first result)")
    print(f"MRR       : {summary['mrr']:.3f}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("questions", type=Path, help="JSON question file")
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--chunk-size", type=int, default=800)
    parser.add_argument("--overlap", type=int, default=150)
    parser.add_argument(
        "--min-hit-rate",
        type=float,
        default=None,
        help="Exit with code 1 when the hit rate is lower than this (0-1)",
    )
    parser.add_argument("--json", type=Path, help="Also write the results to a JSON file")
    args = parser.parse_args(argv)

    data = load_questions(args.questions)
    base_dir = Path.cwd()

    results, summary, chunk_count = evaluate(
        data, base_dir, args.top_k, args.chunk_size, args.overlap
    )

    print_report(results, summary, chunk_count, args)

    if args.json:
        args.json.write_text(
            json.dumps({"summary": summary, "results": results}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    if args.min_hit_rate is not None and summary["hit_rate"] < args.min_hit_rate:
        print(f"\nFAILED: hit rate is below {args.min_hit_rate:.0%}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
