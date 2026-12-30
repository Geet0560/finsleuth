import hashlib
import re
from html import unescape

from bs4 import BeautifulSoup, Tag

from app.schemas import Evidence, Filing

ITEM_HEADING = re.compile(r"^(?:item\s+\d+[a-z]?[\.\s:—-]*|part\s+[ivx]+\b)", re.IGNORECASE)


def _clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", unescape(value)).strip()


def parse_filing_html(html: str, filing: Filing, company_name: str, max_chars: int = 1800) -> list[Evidence]:
    parser = "lxml-xml" if re.match(r"\s*<\?xml\b", html, re.IGNORECASE) else "lxml"
    soup = BeautifulSoup(html, parser)
    for element in soup(["script", "style", "noscript", "ix:header"]):
        element.decompose()
    elements = soup.find_all(["h1", "h2", "h3", "h4", "p", "table"])
    current_section = "Filing text"
    chunks: list[str] = []
    results: list[Evidence] = []

    def flush() -> None:
        nonlocal chunks
        text = _clean_text(" ".join(chunks))
        chunks = []
        if len(text) < 80:
            return
        for offset in range(0, len(text), max_chars):
            excerpt = text[offset:offset + max_chars].strip()
            if len(excerpt) < 80:
                continue
            digest = hashlib.sha256(
                f"{filing.accession_number}|{current_section}|{excerpt}".encode("utf-8")
            ).hexdigest()[:16]
            results.append(Evidence(
                evidence_id=f"ev-{digest}",
                company_cik=filing.cik,
                form=filing.form,
                filing_date=filing.filing_date,
                period_end=filing.period_end,
                section=current_section,
                excerpt=excerpt,
                source_url=filing.source_url,
                accession_number=filing.accession_number,
            ))

    for element in elements:
        text = _clean_text(element.get_text(" ", strip=True))
        if not text:
            continue
        if element.name in {"h1", "h2", "h3", "h4"} or ITEM_HEADING.match(text):
            flush()
            current_section = text[:180]
            continue
        if element.name == "table":
            rows = []
            for row in element.find_all("tr"):
                cells = [_clean_text(cell.get_text(" ", strip=True)) for cell in row.find_all(["th", "td"])]
                if cells:
                    rows.append(" | ".join(cells))
            text = "Table: " + " ; ".join(rows)
        chunks.append(text)
        if sum(map(len, chunks)) >= max_chars:
            flush()
    flush()
    if not results:
        plain = _clean_text(soup.get_text(" ", strip=True))
        if plain:
            digest = hashlib.sha256(plain.encode("utf-8")).hexdigest()[:16]
            results.append(Evidence(
                evidence_id=f"ev-{digest}",
                company_cik=filing.cik,
                form=filing.form,
                filing_date=filing.filing_date,
                period_end=filing.period_end,
                section="Filing text",
                excerpt=plain[:max_chars],
                source_url=filing.source_url,
                accession_number=filing.accession_number,
            ))
    return results
