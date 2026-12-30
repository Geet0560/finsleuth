from collections import defaultdict
from datetime import date

from app.schemas import FinancialFact, Metric


def safe_growth(current: float | None, previous: float | None) -> float | None:
    if current is None or previous in (None, 0):
        return None
    return current / previous - 1


def safe_ratio(numerator: float | None, denominator: float | None) -> float | None:
    if numerator is None or denominator in (None, 0):
        return None
    return numerator / denominator


def _duration(fact: FinancialFact) -> int | None:
    return (fact.period_end - fact.start_date).days if fact.start_date else None


def _same_period(left: FinancialFact, right: FinancialFact) -> bool:
    left_duration, right_duration = _duration(left), _duration(right)
    return (
        left.period_end == right.period_end
        and left.form == right.form
        and left.unit == right.unit
        and ((left_duration is None and right_duration is None)
             or (left_duration is not None and right_duration is not None
                 and abs(left_duration - right_duration) <= 7))
    )


def _latest_aligned(grouped: dict[str, list[FinancialFact]], names: tuple[str, ...]):
    if any(not grouped.get(name) for name in names):
        return tuple(None for _ in names)
    candidates = sorted(grouped[names[0]], key=lambda fact: fact.period_end, reverse=True)
    for first in candidates:
        aligned = [first]
        for name in names[1:]:
            match = next((fact for fact in reversed(grouped[name]) if _same_period(first, fact)), None)
            if match is None:
                break
            aligned.append(match)
        if len(aligned) == len(names):
            return tuple(aligned)
    return tuple(None for _ in names)


def calculate_metrics(facts: list[FinancialFact]) -> list[Metric]:
    grouped: dict[str, list[FinancialFact]] = defaultdict(list)
    for fact in facts:
        grouped[fact.name].append(fact)
    for values in grouped.values():
        values.sort(key=lambda fact: fact.period_end)

    def latest(name: str) -> FinancialFact | None:
        values = grouped.get(name, [])
        return values[-1] if values else None

    output: list[Metric] = []
    revenue = grouped.get("revenue", [])
    if revenue:
        current = revenue[-1]
        current_duration = _duration(current)
        previous = next((
            fact for fact in reversed(revenue[:-1])
            if fact.unit == current.unit
            and fact.form == current.form
            and _duration(fact) is not None
            and current_duration is not None
            and abs(_duration(fact) - current_duration) <= 7
            and 350 <= (current.period_end - fact.period_end).days <= 380
        ), None)
        output.append(Metric(
            name="Revenue YoY growth",
            value=safe_growth(current.value, previous.value if previous else None),
            unit="ratio",
            period=current.period_end.isoformat(),
            formula="(revenue_current / revenue_previous) - 1",
            input_fact_ids=[current.fact_id, *([previous.fact_id] if previous else [])],
            caveat="Compare only equivalent fiscal durations; the selected facts may use different reporting periods.",
        ))

    ratio_specs = [
        ("Gross margin", "gross_profit", "revenue", "gross_profit / revenue", "Taxonomy mapping may vary."),
        ("Operating margin", "operating_income", "revenue", "operating_income / revenue", "One-off items can distort this ratio."),
        ("Net income margin", "net_income", "revenue", "net_income / revenue", "Tax and non-operating items affect the result."),
        ("Cash conversion", "operating_cash_flow", "net_income", "operating_cash_flow / net_income", "Unstable when net income is zero or negative."),
    ]
    for label, numerator_name, denominator_name, formula, caveat in ratio_specs:
        numerator, denominator = _latest_aligned(grouped, (numerator_name, denominator_name))
        output.append(Metric(
            name=label,
            value=safe_ratio(numerator.value if numerator else None, denominator.value if denominator else None),
            unit="ratio",
            period=(numerator or denominator).period_end.isoformat() if numerator or denominator else None,
            formula=formula,
            input_fact_ids=[fact.fact_id for fact in (numerator, denominator) if fact],
            caveat=caveat,
        ))

    cfo, capex = _latest_aligned(grouped, ("operating_cash_flow", "capex"))
    output.append(Metric(
        name="FCF proxy",
        value=(cfo.value - capex.value) if cfo and capex else None,
        unit=cfo.unit if cfo else "USD",
        period=cfo.period_end.isoformat() if cfo else None,
        formula="operating_cash_flow - capital_expenditure",
        input_fact_ids=[fact.fact_id for fact in (cfo, capex) if fact],
        caveat="Capex tag coverage and cash-flow sign convention may vary.",
    ))

    equity = latest("equity")
    short_debt = next((fact for fact in reversed(grouped.get("debt_short", []))
                       if equity and _same_period(fact, equity)), None)
    long_debt = next((fact for fact in reversed(grouped.get("debt_long", []))
                      if equity and _same_period(fact, equity)), None)
    debt_value = (short_debt.value if short_debt else 0) + (long_debt.value if long_debt else 0)
    output.append(Metric(
        name="Debt / equity",
        value=safe_ratio(debt_value, equity.value if equity else None) if short_debt or long_debt else None,
        unit="ratio",
        period=equity.period_end.isoformat() if equity else None,
        formula="(short_term_debt + long_term_debt) / equity",
        input_fact_ids=[fact.fact_id for fact in (short_debt, long_debt, equity) if fact],
        caveat="Debt mapping may be incomplete; ratio is unstable with zero or negative equity.",
    ))
    return output


def fact_evidence(facts: list[FinancialFact], company_cik: str):
    from app.schemas import Evidence

    return [
        Evidence(
            evidence_id=fact.fact_id,
            company_cik=company_cik,
            form=fact.form,
            filing_date=fact.filing_date,
            period_end=fact.period_end,
            section=f"XBRL fact: {fact.label}",
            excerpt=f"{fact.label} ({fact.name}) = {fact.value:g} {fact.unit} for period ending {fact.period_end}.",
            source_url=fact.source_url,
            accession_number=fact.accession_number,
            kind="xbrl",
        )
        for fact in facts
    ]
