from types import SimpleNamespace

import pytest

from app.evaluation import run_benchmarks
from tests.test_data_and_retrieval import make_evidence


def test_benchmark_scores_only_labeled_filing_chunks(monkeypatch):
    captured = {}

    class FakeRetriever:
        def __init__(self, evidence, _model_name):
            captured["evidence"] = evidence
            self.model = object()
            self.embedding_warning = None

        def search(self, _question, top_k=5, filters=None, mode="hybrid"):
            return captured["evidence"][:top_k]

    monkeypatch.setattr(run_benchmarks, "get_settings", lambda: SimpleNamespace(embedding_model="unused"))
    monkeypatch.setattr(run_benchmarks, "HybridRetriever", FakeRetriever)
    filing = make_evidence("filing-1", "0000000001", "Operating cash flow discussion.")
    xbrl = make_evidence("fact-1", "0000000001", "Operating cash flow fact.").model_copy(update={"kind": "xbrl"})

    result = run_benchmarks.evaluate(
        [
            {"question": "Operating cash flow?", "relevant_chunk_ids": ["filing-1"]},
            {"question": "Unanswerable question?", "relevant_chunk_ids": []},
        ],
        [filing, xbrl],
    )

    assert [item.evidence_id for item in captured["evidence"]] == ["filing-1"]
    assert result["hybrid_recall_at_5"] == 1
    assert result["hybrid_precision_at_5"] == pytest.approx(0.2)
    assert result["hybrid_mrr_at_10"] == 1
    assert result["questions_scored"] == 1
    assert result["questions_skipped_unanswerable"] == 1


def test_benchmark_rejects_labels_absent_from_retrieval_corpus(monkeypatch):
    monkeypatch.setattr(run_benchmarks, "get_settings", lambda: SimpleNamespace(embedding_model="unused"))
    with pytest.raises(ValueError, match="absent from the corpus"):
        run_benchmarks.evaluate(
            [{"question": "Question?", "relevant_chunk_ids": ["not-in-corpus"]}],
            [make_evidence("present", "0000000001", "Relevant filing text.")],
        )
