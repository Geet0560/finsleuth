from datetime import date

import pytest

from app.finance.metrics import calculate_metrics, safe_growth, safe_ratio
from app.schemas import FinancialFact


def fact(name, value, period, accession="0000000000-24-000001"):
    period_date = date.fromisoformat(period)
    return FinancialFact(
        fact_id=f"{name}-{period}",
        name=name,
        label=name,
        value=value,
        unit="USD",
        form="10-K",
        filing_date=date(2025, 2, 1),
        period_end=period_date,
        start_date=date(period_date.year, 1, 1),
        accession_number=accession,
        source_url="https://data.sec.gov/example",
    )


def test_safe_growth_and_ratio_guard_missing_or_zero_denominators():
    assert safe_growth(12, 0) is None
    assert safe_growth(None, 4) is None
    assert safe_ratio(5, 0) is None


def test_calculate_metrics_keeps_formula_and_input_provenance():
    facts = [
        fact("revenue", 100, "2023-12-31"),
        fact("revenue", 125, "2024-12-31", "0000000000-25-000001"),
        fact("net_income", 25, "2024-12-31", "0000000000-25-000001"),
        fact("operating_cash_flow", 30, "2024-12-31", "0000000000-25-000001"),
        fact("capex", 7, "2024-12-31", "0000000000-25-000001"),
    ]
    metrics = {item.name: item for item in calculate_metrics(facts)}
    assert metrics["Revenue YoY growth"].value == pytest.approx(0.25)
    assert len(metrics["Revenue YoY growth"].input_fact_ids) == 2
    assert metrics["Cash conversion"].value == pytest.approx(1.2)
    assert metrics["FCF proxy"].value == 23


def test_ratios_do_not_combine_different_periods():
    metrics = calculate_metrics([
        fact("operating_cash_flow", 30, "2024-12-31"),
        fact("net_income", 25, "2023-12-31"),
    ])
    cash_conversion = next(item for item in metrics if item.name == "Cash conversion")
    assert cash_conversion.value is None
