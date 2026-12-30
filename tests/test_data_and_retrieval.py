from datetime import date

from app.data.html_parser import parse_filing_html
from app.rag.hybrid import HybridRetriever, reciprocal_rank_fusion
from app.schemas import Evidence, Filing


def make_evidence(identifier, cik, excerpt, form="10-K", period="2024-12-31"):
    return Evidence(
        evidence_id=identifier,
        company_cik=cik,
        form=form,
        filing_date=date(2025, 2, 1),
        period_end=date.fromisoformat(period),
        section="Item 7",
        excerpt=excerpt,
        source_url="https://www.sec.gov/Archives/example",
        accession_number="0000000000-25-000001",
    )


def test_html_parser_preserves_section_and_source_metadata():
    filing = Filing(
        cik="0000000001",
        accession_number="0000000001-25-000001",
        form="10-K",
        filing_date="2025-02-01",
        period_end="2024-12-31",
        primary_document="annual.htm",
        source_url="https://www.sec.gov/Archives/edgar/data/example",
    )
    text = "Revenue grew with strong demand. " * 12
    parsed = parse_filing_html(f"<h2>Item 7. Management Discussion</h2><p>{text}</p>", filing, "Example")
    assert parsed and parsed[0].section.startswith("Item 7")
    assert parsed[0].accession_number == filing.accession_number
    assert parsed[0].source_url == filing.source_url


def test_html_parser_uses_xml_mode_for_xhtml_filings():
    filing = Filing(
        cik="0000000001",
        accession_number="0000000001-25-000001",
        form="10-K",
        filing_date="2025-02-01",
        period_end="2024-12-31",
        primary_document="annual.htm",
        source_url="https://www.sec.gov/Archives/edgar/data/example",
    )
    text = "Operating cash flow supported liquidity. " * 8
    document = f'<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml"><body><h2>Item 7. MD&amp;A</h2><p>{text}</p></body></html>'
    parsed = parse_filing_html(document, filing, "Example")
    assert parsed
    assert parsed[0].section.startswith("Item 7")
    assert "Operating cash flow" in parsed[0].excerpt


def test_retriever_filters_company_and_rrf_combines_rankings():
    evidence = [
        make_evidence("a", "0000000001", "Operating cash flow and liquidity discussion."),
        make_evidence("b", "0000000002", "Operating cash flow discussion for another issuer."),
        make_evidence("fact-a", "0000000001", "Operating cash flow = 100 USD.", period="2024-12-31").model_copy(
            update={"kind": "xbrl"}
        ),
    ]
    retriever = HybridRetriever(evidence, "model-not-loaded")
    results = retriever.search("operating cash flow", filters={"cik": "0000000001"})
    assert [item.evidence_id for item in results] == ["a", "fact-a"]
    narrative = retriever.search("operating cash flow", filters={"cik": "0000000001", "kind": "filing"})
    assert [item.evidence_id for item in narrative] == ["a"]
    assert retriever.search("unrelated astronomy question") == []
    assert reciprocal_rank_fusion([["x", "y"], ["y", "x"]])[0] == "x"
