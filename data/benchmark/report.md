# FinSleuth AAPL Retrieval Benchmark

**Run date:** 2026-12-30  
**Dataset:** User-approved `questions.draft.json`  
**Corpus:** Saved AAPL evidence corpus `evidence-0000320193-b8e49bf480f1631a.json`

## Summary

The run scored 45 answerable questions and skipped 5 candidate-unanswerable questions. It searched 128 filing chunks drawn from five AAPL filings (two 10-Ks and three 10-Qs). Dense embeddings loaded successfully; the runner reported no embedding fallback warning.

| Retrieval method | Recall@5 | Precision@5 | MRR@10 |
| --- | ---: | ---: | ---: |
| BM25 | 78.5% | 19.1% | 66.9% |
| Dense | 69.6% | 19.1% | 38.7% |
| Hybrid | 68.5% | 16.9% | 58.8% |

## Interpretation

- **BM25 performed best overall** on this set, with the highest Recall@5 and MRR@10. Its Recall@5 was 10.0 percentage points above hybrid.
- **Dense retrieval found more of the labeled evidence in the top five than hybrid**, but its first relevant result ranked lower on average, reflected in its lower MRR@10.
- **Hybrid did not improve on BM25 here**: it had lower Recall@5, Precision@5, and MRR@10. This is a result for this corpus and these questions, not evidence that hybrid retrieval will underperform generally.
- Precision@5 is relatively low for all three methods: on average, fewer than one of the five returned passages was labeled relevant per question. This indicates that relevant passages are not consistently concentrated in the first five results, even where Recall@5 is comparatively high.

## Method

For each answerable question, the runner retrieved up to 10 passages in BM25-only, dense-only, and hybrid modes. The reported metrics are macro-averages across the 45 scored questions:

- **Recall@5:** fraction of that question's labeled evidence IDs present in the first five results.
- **Precision@5:** relevant results among the first five, divided by five.
- **MRR@10:** reciprocal rank of the first relevant result within the first ten; zero when none appears.

The five cases with empty `relevant_chunk_ids` were excluded from these retrieval scores. This run does **not** measure whether the system correctly abstains on unanswerable questions. The runner's exact measurements are saved in [`results.json`](./results.json).

## Scope and caveats

This is a single-company, 50-case retrieval evaluation over the current cached AAPL corpus, not a general financial-research benchmark. The corpus is table-heavy and its extracted passages do not provide broad MD&A narrative coverage. The results therefore primarily reflect financial-table lookup and trend questions; they should not be treated as a complete evaluation of narrative retrieval, answer correctness, citation quality, or end-to-end research quality. The `expected_answer` fields are not evaluated by this retrieval runner.
