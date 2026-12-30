import logging
import time
from uuid import uuid4

from app.config import get_settings
from app.data.cache import write_evidence_corpus
from app.data.html_parser import parse_filing_html
from app.data.sec_client import SecClient
from app.finance.metrics import fact_evidence
from app.finance.xbrl import normalize_company_facts
from app.graph import build_graph
from app.observability import append_trace, trace_record
from app.rag.hybrid import HybridRetriever
from app.schemas import ResearchRequest, ResearchReport

logger = logging.getLogger(__name__)


def run_research(request: ResearchRequest, sec: SecClient | None = None) -> ResearchReport:
    started = time.perf_counter()
    run_id = str(uuid4())
    settings = get_settings()
    sec = sec or SecClient(settings)
    company = sec.resolve_company(request.ticker)
    filings = sec.recent_filings(company, request.forms, request.max_filings)
    if not filings:
        raise LookupError(f"No recent {', '.join(request.forms)} filings were found for {company.ticker}.")

    evidence = []
    warnings = []
    for filing in filings:
        try:
            parsed = parse_filing_html(sec.get_text(filing.source_url), filing, company.name)
            if not parsed:
                warnings.append(f"Filing {filing.accession_number} produced no parseable evidence chunks.")
            evidence.extend(parsed)
        except Exception as exc:
            warnings.append(f"Could not parse filing {filing.accession_number}: {type(exc).__name__}.")

    facts = []
    try:
        facts_payload = sec.company_facts(company)
        facts = normalize_company_facts(facts_payload, company, {filing.accession_number for filing in filings})
        if not facts:
            warnings.append("No supported consolidated XBRL facts matched the selected filings.")
        evidence.extend(fact_evidence(facts, company.cik))
    except Exception as exc:
        warnings.append(f"Structured XBRL facts are unavailable: {type(exc).__name__}.")

    evidence_corpus_name = write_evidence_corpus(settings.cache_path, company.cik, evidence)
    retrieval_evidence = [item for item in evidence if item.kind == "filing"]
    retriever = HybridRetriever(retrieval_evidence, settings.embedding_model)
    if retriever.embedding_warning:
        warnings.append(retriever.embedding_warning)
    graph = build_graph(retriever, settings.top_k)
    result = graph.invoke({
        "company": company.model_dump(mode="json"),
        "question": request.question,
        "coverage": [filing.model_dump(mode="json") for filing in filings],
        "evidence": [item.model_dump(mode="json") for item in evidence],
        "facts": [item.model_dump(mode="json") for item in facts],
        "warnings": warnings,
    })
    report = ResearchReport.model_validate(result["final_report"])
    retrieved_count = len(result.get("retrieved_evidence", []))
    elapsed_ms = (time.perf_counter() - started) * 1000
    report.diagnostics = {
        "run_id": run_id,
        "elapsed_ms": round(elapsed_ms, 2),
        "filing_count": len(filings),
        "evidence_count": len(evidence),
        "retrieved_count": retrieved_count,
        "metric_count": len(report.financial_metrics),
        "tokens_used": None,
        "evidence_corpus": evidence_corpus_name,
    }
    try:
        append_trace(
            settings.cache_path / "traces.jsonl",
            trace_record(
                run_id,
                company.ticker,
                company.cik,
                elapsed_ms,
                len(filings),
                len(evidence),
                retrieved_count,
                len(report.financial_metrics),
                len(report.warnings),
            ),
        )
    except OSError:
        logger.exception("Unable to write local FinSleuth trace.")
        report.warnings.append("The local diagnostics trace could not be written.")
    return report
