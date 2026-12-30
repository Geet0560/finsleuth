# FinSleuth Multi-Company Retrieval Benchmark

**Run date:** 2026-12-30  
**Companies:** Apple (AAPL), Microsoft (MSFT), Amazon (AMZN), JPMorgan Chase (JPM)  
**Methods:** BM25-only, dense-only, and hybrid reciprocal-rank fusion

## Results

All figures are macro-averages over 45 answerable cases per company. Five candidate-unanswerable cases per company were excluded from retrieval scores. Dense embeddings loaded successfully for every run; no embedding fallback warning was reported.

| Company | Method | Recall@5 | Precision@5 | MRR@10 |
| --- | --- | ---: | ---: | ---: |
| AAPL | BM25 | 78.5% | 19.1% | 66.9% |
| AAPL | Dense | 69.6% | 19.1% | 38.7% |
| AAPL | Hybrid | 68.5% | 16.9% | 58.8% |
| MSFT | BM25 | 18.5% | 16.4% | 39.6% |
| MSFT | Dense | 18.8% | 19.1% | 40.1% |
| MSFT | Hybrid | 23.5% | 21.8% | 59.0% |
| AMZN | BM25 | 62.5% | 21.8% | 32.7% |
| AMZN | Dense | 32.2% | 12.9% | 19.9% |
| AMZN | Hybrid | 62.7% | 23.1% | 34.7% |
| JPM | BM25 | 33.7% | 24.0% | 46.6% |
| JPM | Dense | 15.2% | 12.9% | 27.0% |
| JPM | Hybrid | 37.9% | 26.2% | 50.8% |

## Interpretation and strategy

- Hybrid beat BM25 on all three metrics for MSFT, AMZN, and JPM; BM25 was stronger on AAPL. Hybrid also beat dense retrieval on MRR@10 for all four companies. No method wins every metric on every company.
- **Recommendation: keep hybrid as the primary retrieval path and BM25 as a required baseline for now. Do not make a strategy change from these runs alone.** The results support continuing to test hybrid, not declaring it universally superior.
- Dense-only was notably weaker than hybrid on AMZN and JPM. That argues against switching to dense-only as the primary strategy.
- The runs measure retrieval of labeled passages only. They do not test answer correctness, citation quality, abstention accuracy, or overall research quality.

## Precision@5: how concerning is it?

Precision@5 divides the number of labeled passages found in the first five results by five. With only one relevant passage labeled for a question, even retrieving that passage gives a maximum Precision@5 of 20% for that question. Therefore, a raw score near 20% can be natural for sparse labels and is not, by itself, proof of a retrieval defect.

Label density differs substantially across these datasets:

| Company | Answerable cases | Question-to-evidence labels | Mean labels per case | Ideal Precision@5 ceiling from label counts |
| --- | ---: | ---: | ---: | ---: |
| AAPL | 45 | 61 | 1.36 | 27.1% |
| MSFT | 45 | 227 | 5.04 | 72.4% |
| AMZN | 45 | 96 | 2.13 | 42.7% |
| JPM | 45 | 212 | 4.71 | 74.7% |

The ceiling is the best possible Precision@5 if all labeled passages that can fit in the top five are retrieved. AAPL's 19.1% BM25 Precision@5 is reasonably close to its sparse-label ceiling. The other three drafts contain many passages that repeat the same fact; their low precision scores are not explained by the fixed denominator alone. However, because those labels are assistant-generated and not yet human-reviewed, the counts may include redundant or overly broad passages. **Review and deduplicate the labels before using these scores to tune retrieval.**

## Data and label status

Each set has 50 cases: 45 answerable and 5 candidate-unanswerable. The five empty-label cases are counted as skipped; the runner does not score whether the system correctly abstains.

| Company | Filing chunks searched | Filing coverage |
| --- | ---: | --- |
| AAPL | 128 | Five filings |
| MSFT | 1,142 | Five filings |
| AMZN | 162 | Five filings |
| JPM | 965 | Four filings |

The AAPL labels were user-reviewed and approved. MSFT, AMZN, and JPM labels are **assistant-curated drafts, not yet user-reviewed**. Their evidence IDs were checked against the matching company, form, and period in each saved corpus, and their expected values were checked against the selected source excerpts. For these drafts, multiple same-period excerpts containing the target phrase and value were labeled as relevant; that can produce redundant gold passages and makes the new scores provisional. Review these files before treating the comparison as ground truth:

- [`questions.msft.draft.json`](./questions.msft.draft.json)
- [`questions.amzn.draft.json`](./questions.amzn.draft.json)
- [`questions.jpm.draft.json`](./questions.jpm.draft.json)

These are single-company SEC filing benchmarks, not a representative multi-company evaluation of FinSleuth's end-to-end research features. The corpora differ greatly in size and extracted content. Empty-label cases do not contribute to Recall@5, Precision@5, or MRR@10.

## Recommended next steps

1. Review the three draft label files, especially cases with many relevant IDs, and remove passages that do not independently support the answer or are redundant for the intended passage-level test.
2. Add and report a hit/success rate at 5 (whether at least one supporting passage appears) alongside the existing metrics. Consider nDCG or Precision@1 for ranking quality.
3. Re-run the same benchmark after label review. Inspect missed relevant passages per question before changing the retrieval weights, chunking, or adding a reranker.

Raw metrics are saved separately: [`AAPL`](./results.json), [`MSFT`](./results.msft.json), [`AMZN`](./results.amzn.json), and [`JPM`](./results.jpm.json).
