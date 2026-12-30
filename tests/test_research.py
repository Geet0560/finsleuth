import json
from datetime import date

from app.config import Settings
from app.schemas import Company, Filing, ResearchRequest


def test_research_pipeline_builds_report_and_private_trace(tmp_path, monkeypatch):
    import app.research as research_module

    company = Company(cik="0000000001", name="Example Inc.", ticker="EXM")
    filing = Filing(
        cik=company.cik,
        accession_number="0000000001-25-000001",
        form="10-K",
        filing_date=date(2025, 2, 20),
        period_end=date(2024, 12, 31),
        primary_document="annual.htm",
        source_url="https://www.sec.gov/Archives/edgar/data/example/annual.htm",
    )

    class FakeSecClient:
        def resolve_company(self, _query):
            return company

        def recent_filings(self, _company, _forms, _limit):
            return [filing]

        def get_text(self, _url):
            return (
                "<h2>Item 7. Management Discussion</h2>"
                "<p>Operating cash flow supported liquidity through the reporting period. " * 3
                + "</p>"
            )

        def company_facts(self, _company):
            return {
                "facts": {
                    "us-gaap": {
                        "RevenueFromContractWithCustomerExcludingAssessedTax": {
                            "label": "Revenue",
                            "units": {"USD": [{
                                "form": "10-K",
                                "accn": filing.accession_number,
                                "filed": "2025-02-20",
                                "start": "2024-01-01",
                                "end": "2024-12-31",
                                "val": 100,
                            }]},
                        }
                    }
                }
            }

    class FakeRetriever:
        def __init__(self, evidence, _model_name):
            self.evidence = evidence
            self.embedding_warning = None

        def search(self, _query, top_k=5, filters=None):
            filtered = [
                item for item in self.evidence
                if not filters
                or (
                    item.company_cik == filters["cik"]
                    and item.kind == filters["kind"]
                )
            ]
            return filtered[:top_k]

    monkeypatch.setattr(
        research_module, "get_settings",
        lambda: Settings(
            sec_contact_email="analyst@example.org",
            cache_dir=tmp_path,
            top_k=5,
            embedding_model="unused-in-test",
        ),
    )
    monkeypatch.setattr(research_module, "HybridRetriever", FakeRetriever)
    report = research_module.run_research(
        ResearchRequest(ticker="EXM", question="Summarize financial trends."),
        sec=FakeSecClient(),
    )

    assert report.company.ticker == "EXM"
    assert report.evidence_register
    assert report.diagnostics["filing_count"] == 1
    trace = json.loads((tmp_path / "traces.jsonl").read_text(encoding="utf-8"))
    assert trace["ticker"] == "EXM"
    assert "Summarize financial trends" not in json.dumps(trace)
    corpus_path = tmp_path / report.diagnostics["evidence_corpus"]
    assert corpus_path.exists()
    assert json.loads(corpus_path.read_text(encoding="utf-8"))
