from datetime import date

from app.graph import build_graph
from app.finance.metrics import fact_evidence
from app.schemas import Evidence, FinancialFact, ResearchReport


def test_graph_abstains_when_no_retrieved_evidence():
    class EmptyRetriever:
        def search(self, *args, **kwargs):
            return []

    graph = build_graph(EmptyRetriever())
    result = graph.invoke({
        "company": {"cik": "0000000001", "name": "Example Inc.", "ticker": "EXM"},
        "question": "What are the liquidity risks?",
        "coverage": [],
        "evidence": [],
        "facts": [],
        "warnings": [],
    })
    assert result["final_report"]["findings"] == []
    assert "abstained" in result["final_report"]["executive_summary"]


def test_graph_cites_metric_facts_even_when_not_top_retrieval_hits():
    prior = FinancialFact(
        fact_id="revenue-prior",
        name="revenue",
        label="Revenue",
        value=100,
        unit="USD",
        form="10-K",
        filing_date=date(2024, 2, 1),
        period_end=date(2023, 12, 31),
        start_date=date(2023, 1, 1),
        accession_number="0000000001-24-000001",
        source_url="https://data.sec.gov/example",
    )
    current = FinancialFact(
        fact_id="revenue-current",
        name="revenue",
        label="Revenue",
        value=120,
        unit="USD",
        form="10-K",
        filing_date=date(2025, 2, 1),
        period_end=date(2024, 12, 31),
        start_date=date(2024, 1, 1),
        accession_number="0000000001-25-000001",
        source_url="https://data.sec.gov/example",
    )
    company = {"cik": "0000000001", "name": "Example Inc.", "ticker": "EXM"}
    narrative = Evidence(
        evidence_id="narrative-hit",
        company_cik=company["cik"],
        form="10-K",
        filing_date=date(2025, 2, 1),
        period_end=date(2024, 12, 31),
        section="Item 7",
        excerpt="Management discussed revenue growth and customer demand." * 3,
        source_url="https://www.sec.gov/Archives/example",
        accession_number=current.accession_number,
    )

    class NarrativeRetriever:
        def search(self, _query, top_k=5, filters=None):
            assert filters["kind"] == "filing"
            return [narrative][:top_k]

    xbrl_evidence = fact_evidence([prior, current], company["cik"])
    graph = build_graph(NarrativeRetriever())
    result = graph.invoke({
        "company": company,
        "question": "How did revenue change?",
        "coverage": [],
        "evidence": [narrative.model_dump(mode="json")] + [
            item.model_dump(mode="json") for item in xbrl_evidence
        ],
        "facts": [prior.model_dump(mode="json"), current.model_dump(mode="json")],
        "warnings": [],
    })

    report = ResearchReport.model_validate(result["final_report"])
    revenue_finding = next(item for item in report.findings if item.finding_id == "metric-revenue-yoy-growth")
    assert set(revenue_finding.evidence_ids) == {"revenue-prior", "revenue-current"}
    assert {item.evidence_id for item in report.evidence_register} >= {
        "narrative-hit", "revenue-prior", "revenue-current",
    }
    markdown = report.to_markdown()
    assert "Source fact IDs" in markdown
    assert "revenue-prior" in markdown
    assert "Compare only equivalent fiscal durations" in markdown


def test_graph_can_report_cited_metrics_without_narrative_retrieval():
    facts = [
        FinancialFact(
            fact_id=f"revenue-{period}",
            name="revenue",
            label="Revenue",
            value=value,
            unit="USD",
            form="10-K",
            filing_date=date(year + 1, 2, 1),
            period_end=date(year, 12, 31),
            start_date=date(year, 1, 1),
            accession_number=f"0000000001-{str(year + 1)[-2:]}-000001",
            source_url="https://data.sec.gov/example",
        )
        for year, value, period in [(2023, 100, "prior"), (2024, 120, "current")]
    ]
    company = {"cik": "0000000001", "name": "Example Inc.", "ticker": "EXM"}

    class EmptyRetriever:
        def search(self, *args, **kwargs):
            return []

    evidence = fact_evidence(facts, company["cik"])
    result = build_graph(EmptyRetriever()).invoke({
        "company": company,
        "question": "How did revenue change?",
        "coverage": [],
        "evidence": [item.model_dump(mode="json") for item in evidence],
        "facts": [item.model_dump(mode="json") for item in facts],
        "warnings": [],
    })
    report = ResearchReport.model_validate(result["final_report"])
    assert any(item.finding_id == "metric-revenue-yoy-growth" for item in report.findings)
    assert "0 narrative passages" in report.executive_summary
