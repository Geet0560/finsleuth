# FinSleuth

FinSleuth is an educational research workbench for US public-company filings. It resolves SEC filers, retrieves filing passages, calculates selected financial indicators directly from XBRL facts, validates citation references, and produces a traceable JSON/Markdown brief.

It is a screening prototype, not investment, accounting, legal, audit, or fraud-detection advice. A screening signal is not evidence of misconduct. Financial facts and retrieved filing text are bounded to the source coverage shown in each report.

## Features

- SEC ticker/CIK lookup, submissions, 10-K/10-Q filing metadata, filing HTML and company facts.
- Cached SEC reads with a descriptive User-Agent, request pacing, timeouts, and retry behavior.
- Heading-aware filing chunks with filing date, period, section, accession, URL, and stable IDs.
- BM25 and sentence-transformer dense retrieval combined with reciprocal-rank fusion. FAISS is used when installed; a NumPy cosine-search fallback is available.
- Deterministic financial calculations with periods, formulas, source fact IDs, and caveats.
- Bounded LangGraph workflow with separate evidence verification and safe abstention.
- FastAPI JSON endpoints, a responsive multi-page Streamlit workbench, Markdown/JSON downloads, local traces, and a vector-only vs hybrid retrieval benchmark.

## Quick start (Windows PowerShell)

Python 3.12 is recommended. From the project directory:

```powershell
py -3.12 -m venv .venv312
.\.venv312\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `SEC_CONTACT_EMAIL` in `.env` to a real contact email before making SEC requests. The app refuses to make SEC requests with the example placeholder. Do not commit `.env`.

Run the UI and API in separate terminals:

```powershell
streamlit run app\streamlit_app.py
uvicorn app.api:app --reload
```

The API exposes `GET /health`, `GET /companies/{ticker}`, and `POST /research`. Run tests with `pytest`.

## Deploy with Streamlit Community Cloud

Streamlit Community Cloud is the simplest deployment target for this app because the
Streamlit entrypoint, SEC client, and in-process cache stay together.

1. Push this project to a public or private GitHub repository.
2. In Streamlit Community Cloud, choose **Create app**, select the repository and
   branch, and use `app/streamlit_app.py` as the main file.
3. Add this secret in the app's **Settings > Secrets**:

```toml
SEC_CONTACT_EMAIL = "your-real-email@example.com"
```

4. Use Python 3.12 if the cloud app offers a Python version setting, and keep
   `requirements.txt` at the repository root.
5. Deploy, then open the app and use the Benchmark Lab first. That page uses saved
   benchmark data and does not require a live SEC request.

Do not put `.env` or `.streamlit/secrets.toml` in GitHub. The repository ignores both
files. Live SEC research requires the real contact email and may take longer on a
free cloud instance when the embedding model is downloaded for the first time.

## Project layout

```text
app/
  api.py                 FastAPI endpoints
  config.py              Environment and path configuration
  graph.py               Typed, bounded LangGraph workflow
  research.py            SEC ingestion and investigation orchestration
  schemas.py             Validated report and source models
  streamlit_app.py       Multi-page Streamlit entrypoint
  ui/                    Overview, research workspace, benchmark lab, and methodology
  data/                  SEC client, filing parser, XBRL normalizer and cache
  finance/               Tag mapping and deterministic metrics/signals
  rag/                   Chunking, embeddings and hybrid retrieval
  evaluation/            Retrieval benchmark runner
tests/                   Offline unit and integration tests
```

## Data and limitations

- SEC's public submissions and company-facts APIs are read-only sources; access is paced and cached. Filing HTML is requested only from `www.sec.gov`.
- XBRL coverage intentionally uses a limited US-GAAP tag map, consolidated facts, and comparable annual/quarter durations. Custom tags, dimensions, restatements, and taxonomy differences can cause missing metrics.
- Neural embeddings require downloading the configured Sentence Transformers model the first time. If unavailable, the report records a warning and uses lexical retrieval; the warning is not hidden. FAISS is optional at runtime because Windows wheels can vary; NumPy cosine search is used if unavailable.
- The initial build has no LLM and makes no generated narrative claims. It uses deterministic summaries and abstains when the citation/evidence bundle is empty. This avoids presenting unverified model output as research.
- SEC's fair-access policy and current service terms apply. Do not make high-volume requests.

## Benchmark

Every completed investigation caches its full evidence corpus under `data/cache/evidence-<CIK>-<hash>.json` (ignored by Git); the Streamlit report also has a button to download it. These corpus files contain stable evidence IDs for manually labelling retrieval questions.

`python -m app.evaluation.run_benchmarks path\to\labelled_questions.json --evidence path\to\evidence.json` compares BM25-only, dense-only and hybrid Recall@5, Precision@5, and MRR@10 over narrative filing chunks (XBRL facts are filtered out, matching the app's retrieval corpus). The question dataset is a JSON list of objects with `question`, `relevant_chunk_ids`, and optional `filters` (`cik`, `form`, `period_end`); the evidence file is a JSON list of Evidence records. Use an empty `relevant_chunk_ids` list for an unanswerable question; these are excluded from retrieval metrics and counted separately (this runner does not score abstention accuracy). The runner rejects unknown evidence IDs instead of silently scoring them. The saved 50-case AAPL set has been user-reviewed. Treat results from new datasets as provisional until their labels are reviewed. The latest outputs are `data/benchmark/results.json` and `data/benchmark/report.md`.

Example question entry:

```json
{
  "question": "What did the filing report about operating cash flow?",
  "relevant_chunk_ids": ["ev-<copy-an-id-from-the-evidence-corpus>"],
  "filters": {"cik": "0000320193"}
}
```

`data/benchmark/questions.draft.json` is the user-reviewed, approved 50-case AAPL evaluation set tied to the saved corpus. Its `expected_answer`, `category`, and `review_note` fields are review aids and are ignored by the runner. This corpus is table-heavy and does not provide broad MD&A narrative coverage, so these results are not a complete evaluation of the roadmap's narrative-retrieval goals.

The MSFT, AMZN, and JPM `questions.<ticker>.draft.json` files are assistant-curated, unreviewed 50-case sets; their scores are preliminary until the labels are reviewed. See `data/benchmark/multi_company_report.md` for the comparison and label-density caveats.

## Current MVP boundary

The implementation does not include LLM-generated narrative analysis, transcript upload, multi-document contradiction analysis, hosted deployment, or a human-review workflow. It includes one user-approved 50-case AAPL retrieval benchmark and three preliminary assistant-labeled company datasets, not a validated multi-company benchmark. It surfaces a limited numeric receivables/revenue review signal and reports these gaps rather than implying those roadmap items are complete.

## Safety

Retrieved filing text is untrusted data. The application does not execute document instructions, arbitrary code, SQL, or unrestricted URLs. Citations refer to excerpts and SEC filing metadata; the app never invents page numbers. Reports should be reviewed by a human.
