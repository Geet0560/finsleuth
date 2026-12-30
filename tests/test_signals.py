from app.finance.signals import receivables_revenue_signals
from tests.test_metrics import fact


def test_receivables_divergence_is_low_review_signal_not_a_conclusion():
    revenue_prior = fact("revenue", 100, "2023-12-31")
    revenue_current = fact("revenue", 108, "2024-12-31", "0000000000-25-000001")
    ar_prior = fact("receivables", 50, "2023-12-31").model_copy(update={"start_date": None})
    ar_current = fact("receivables", 70, "2024-12-31", "0000000000-25-000001").model_copy(update={"start_date": None})
    finding = receivables_revenue_signals([
        revenue_prior, revenue_current, ar_prior, ar_current,
    ])[0]
    assert finding.severity == "low"
    assert len(finding.evidence_ids) == 4
    assert finding.calculation["receivables_revenue_growth_spread"] > 0.15
    assert "payment terms" in finding.alternative_explanations[1]
