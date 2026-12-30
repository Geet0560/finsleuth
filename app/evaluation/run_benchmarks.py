import argparse
import json
from pathlib import Path
from typing import Any

from app.config import get_settings
from app.rag.hybrid import HybridRetriever
from app.schemas import Evidence


def evaluate(items: list[dict], evidence: list[Evidence]) -> dict[str, Any]:
    evidence = [item for item in evidence if item.kind == "filing"]
    if not evidence:
        raise ValueError("The evidence corpus has no narrative filing chunks.")
    known_ids = {item.evidence_id for item in evidence}
    answerable_items = []
    questions_skipped = 0
    for index, item in enumerate(items):
        question = item.get("question")
        if not isinstance(question, str) or not question.strip():
            raise ValueError(f"Benchmark item {index} is missing a non-empty question.")
        labels = item.get("relevant_chunk_ids", [])
        if not isinstance(labels, list):
            raise ValueError(f"Benchmark item {index} relevant_chunk_ids must be a list.")
        relevant = set(labels)
        if not relevant:
            questions_skipped += 1
            continue
        unknown_ids = relevant - known_ids
        if unknown_ids:
            raise ValueError(
                f"Benchmark item {index} labels evidence IDs absent from the corpus: "
                f"{', '.join(sorted(unknown_ids))}"
            )
        answerable_items.append((question, relevant, item.get("filters")))
    if not answerable_items:
        raise ValueError("No answerable, labelled benchmark questions were provided.")
    settings = get_settings()
    retriever = HybridRetriever(evidence, settings.embedding_model)
    baselines = ("bm25", "dense", "hybrid")
    totals = {
        f"{baseline}_{metric}": 0.0
        for baseline in baselines
        for metric in ("recall_at_5", "precision_at_5", "mrr_at_10")
    }
    for question, relevant, filters in answerable_items:
        for baseline in baselines:
            ranked = retriever.search(question, top_k=10, filters=filters, mode=baseline)
            ranked_ids = [doc.evidence_id for doc in ranked]
            relevant_at_5 = len(relevant.intersection(ranked_ids[:5]))
            totals[f"{baseline}_recall_at_5"] += relevant_at_5 / len(relevant)
            totals[f"{baseline}_precision_at_5"] += relevant_at_5 / 5
            first_relevant_rank = next(
                (rank for rank, evidence_id in enumerate(ranked_ids[:10], 1) if evidence_id in relevant),
                None,
            )
            if first_relevant_rank is not None:
                totals[f"{baseline}_mrr_at_10"] += 1 / first_relevant_rank
    questions_scored = len(answerable_items)
    return {
        **{key: value / questions_scored for key, value in totals.items()},
        "questions_scored": questions_scored,
        "questions_skipped_unanswerable": questions_skipped,
        "evidence_count": len(evidence),
        "dense_embeddings_available": retriever.model is not None,
        "embedding_warning": retriever.embedding_warning,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate labelled retrieval questions against cached evidence.")
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--evidence", type=Path, required=True, help="JSON list of Evidence objects")
    parser.add_argument("--output", type=Path, default=Path("data/benchmark/results.json"))
    args = parser.parse_args()
    items = json.loads(args.dataset.read_text(encoding="utf-8"))
    evidence = [Evidence.model_validate(item) for item in json.loads(args.evidence.read_text(encoding="utf-8"))]
    result = evaluate(items, evidence)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
