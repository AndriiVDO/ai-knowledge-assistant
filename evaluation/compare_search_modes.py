"""Compare semantic and hybrid retrieval on the same questions.

Unlike evaluate_retrieval, this script uses the real PostgreSQL database,
because the keyword part of hybrid search runs there. The PDF is indexed as a
temporary document and removed again at the end. Ollama is not needed.

Usage from the repository root:

    python -m evaluation.compare_search_modes evaluation/questions.german.json
    python -m evaluation.compare_search_modes evaluation/questions.german.json --top-k 1

Questions with an empty "expected_pages" list have no answer in the document.
They do not count towards the retrieval scores and only show how similar
unrelated text looks to the embedding model.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from uuid import uuid4

from evaluation.evaluate_retrieval import score_question, summarize

MODES = ("semantic", "hybrid")


def load_questions(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))

    if not data.get("pdf") or not data.get("questions"):
        raise ValueError("Question file needs a 'pdf' path and a 'questions' list")

    for item in data["questions"]:
        if not item.get("question") or "expected_pages" not in item:
            raise ValueError("Every question needs 'question' and 'expected_pages'")

    if not any(item["expected_pages"] for item in data["questions"]):
        raise ValueError("At least one question needs an expected page")

    return data


def compare(document_id: str, questions: list[dict], top_k: int) -> list[dict]:
    """Run every question in both modes and score the returned pages."""

    from backend.rag import retrieve_context

    rows = []

    for item in questions:
        row = {
            "question": item["question"],
            "type": item.get("type", "other"),
            "expected_pages": item["expected_pages"],
        }

        for mode in MODES:
            sources = retrieve_context(
                document_id, item["question"], top_k=top_k, search_mode=mode
            )["sources"]
            pages = [source["page"] for source in sources]
            row[mode] = {
                "pages": pages,
                "top_similarity": max(
                    (s["score"] for s in sources if s["score"] is not None),
                    default=None,
                ),
                **score_question(pages, item["expected_pages"]),
            }

        rows.append(row)

    return rows


def print_report(rows: list[dict], top_k: int) -> None:
    answerable = [row for row in rows if row["expected_pages"]]
    unanswerable = [row for row in rows if not row["expected_pages"]]

    print(f"\nRank of the expected page (top {top_k}, '-' = not found)\n")
    print("semantic  hybrid  question")

    for row in answerable:
        ranks = [str(row[mode]["rank"] or "-") for mode in MODES]
        print(f"{ranks[0]:>8}  {ranks[1]:>6}  [{row['type']}] {row['question']}")

    groups = {"all": answerable}
    for row in answerable:
        groups.setdefault(row["type"], []).append(row)

    print(f"\n{'group':<12} {'mode':<9} {'n':>3} {'hit rate':>9} {'hit@1':>6} {'MRR':>6}")

    for name, group in groups.items():
        for mode in MODES:
            s = summarize([row[mode] for row in group])
            print(
                f"{name:<12} {mode:<9} {s['questions']:>3} {s['hit_rate']:>9.0%} "
                f"{s['hit_at_1']:>6.0%} {s['mrr']:>6.3f}"
            )

    if unanswerable:
        print("\nHighest cosine similarity (semantic mode)")
        lowest = min(row["semantic"]["top_similarity"] for row in answerable)
        print(f"{lowest:.4f}  lowest value among answerable questions")
        for row in unanswerable:
            value = row["semantic"]["top_similarity"]
            print(f"{value:.4f}  [no answer] {row['question']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("questions", type=Path, help="JSON question file")
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--json", type=Path, help="Also write the results to a JSON file")
    args = parser.parse_args(argv)

    from backend.indexing import index_document
    from backend.repository import delete_document

    data = load_questions(args.questions)
    document_id = str(uuid4())
    pdf_path = Path(data["pdf"])

    try:
        index_document(
            document_id=document_id,
            filename=f"evaluation-{pdf_path.name}",
            file_path=pdf_path,
        )
        rows = compare(document_id, data["questions"], args.top_k)
    finally:
        delete_document(document_id)

    print_report(rows, args.top_k)

    if args.json:
        args.json.write_text(
            json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
