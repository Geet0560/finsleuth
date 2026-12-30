from datetime import date
from typing import Any

from app.finance.tag_map import TAG_MAP
from app.schemas import Company, FinancialFact

FLOW_METRICS = {
    "revenue", "net_income", "operating_cash_flow", "operating_income", "gross_profit", "capex", "cost_of_revenue"
}


def _date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def normalize_company_facts(
    payload: dict[str, Any],
    company: Company,
    filing_accessions: set[str] | None = None,
) -> list[FinancialFact]:
    facts_root = payload.get("facts", {}).get(" us-gaap", payload.get("facts", {}).get("us-gaap", {}))
    output: list[FinancialFact] = []
    for metric, candidate_tags in TAG_MAP.items():
        for tag in candidate_tags:
            definition = facts_root.get(tag)
            if not definition:
                continue
            units = definition.get("units", {})
            for unit, entries in units.items():
                for entry in entries:
                    form = entry.get("form", "")
                    if form not in {"10-K", "10-Q"}:
                        continue
                    accession = entry.get("accn", "")
                    if filing_accessions and accession not in filing_accessions:
                        continue
                    if entry.get("segment") or entry.get("dimensions"):
                        continue
                    filed, end = _date(entry.get("filed")), _date(entry.get("end"))
                    start = _date(entry.get("start"))
                    if not filed or not end:
                        continue
                    if metric in FLOW_METRICS:
                        if not start:
                            continue
                        duration = (end - start).days
                        if form == "10-K" and not 330 <= duration <= 380:
                            continue
                        if form == "10-Q" and not 70 <= duration <= 110:
                            continue
                    if filing_accessions is None and form == "10-Q":
                        continue
                    try:
                        value = float(entry["val"])
                    except (KeyError, TypeError, ValueError):
                        continue
                    fact_id = f"fact:{tag}:{accession}:{end.isoformat()}:{unit}"
                    output.append(FinancialFact(
                        fact_id=fact_id,
                        name=metric,
                        label=definition.get("label", tag),
                        value=value,
                        unit=unit,
                        form=form,
                        filing_date=filed,
                        period_end=end,
                        start_date=start,
                        accession_number=accession,
                        source_url=f"https://data.sec.gov/api/xbrl/companyfacts/CIK{company.cik}.json",
                    ))
    unique: dict[tuple[str, str, str, str], FinancialFact] = {}
    for fact in output:
        key = (fact.name, fact.accession_number, str(fact.period_end), fact.unit)
        previous = unique.get(key)
        if previous is None or fact.filing_date > previous.filing_date:
            unique[key] = fact
    return sorted(unique.values(), key=lambda fact: (fact.period_end, fact.name))
