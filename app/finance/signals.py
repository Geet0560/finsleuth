from collections import defaultdict

from app.schemas import FinancialFact, Finding


def receivables_revenue_signals(facts: list[FinancialFact]) -> list[Finding]:
    by_name_period: dict[str, dict[tuple[str, str], FinancialFact]] = defaultdict(dict)
    for fact in facts:
        if fact.name in {"revenue", "receivables"}:
            by_name_period[fact.name][(fact.period_end.isoformat(), fact.form)] = fact
    revenue_by_period = by_name_period.get("revenue", {})
    receivables_by_period = by_name_period.get("receivables", {})
    shared = sorted(
        period for period in revenue_by_period
        if period in receivables_by_period
    )
    spreads: list[tuple[str, float, list[str]]] = []
    for period in shared:
        current_revenue = revenue_by_period[period]
        current_receivables = receivables_by_period[period]
        if current_revenue.unit != current_receivables.unit:
            continue
        previous_revenue = next((
            fact for (end, form), fact in revenue_by_period.items()
            if form == period[1]
            and 350 <= (current_revenue.period_end - fact.period_end).days <= 380
            and fact.unit == current_revenue.unit
            and fact.start_date is not None
            and current_revenue.start_date is not None
            and abs((fact.period_end - fact.start_date).days
                    - (current_revenue.period_end - current_revenue.start_date).days) <= 7
        ), None)
        previous_receivables = next((
            fact for (end, form), fact in receivables_by_period.items()
            if form == period[1]
            and 350 <= (current_receivables.period_end - fact.period_end).days <= 380
            and fact.unit == current_receivables.unit
        ), None)
        if not previous_revenue or not previous_receivables:
            continue
        if previous_revenue.unit != previous_receivables.unit:
            continue
        if previous_revenue.value == 0 or previous_receivables.value == 0:
            continue
        revenue_growth = current_revenue.value / previous_revenue.value - 1
        receivables_growth = current_receivables.value / previous_receivables.value - 1
        spreads.append((
            period[0],
            receivables_growth - revenue_growth,
            [current_revenue.fact_id, previous_revenue.fact_id,
             current_receivables.fact_id, previous_receivables.fact_id],
        ))

    flagged = [(period, spread, ids) for period, spread, ids in spreads if spread > 0.15]
    if not flagged:
        return []
    latest_period, latest_spread, latest_ids = flagged[-1]
    ids = latest_ids
    previous_flag = next((
        item for item in reversed(flagged[:-1])
        if item[0][1] == flagged[-1][0][1]
        and 350 <= (
            revenue_by_period[flagged[-1][0]].period_end
            - revenue_by_period[item[0]].period_end
        ).days <= 380
    ), None)
    repeated = previous_flag is not None
    if previous_flag:
        ids = list(dict.fromkeys([*previous_flag[2], *latest_ids]))
    return [Finding(
        finding_id="receivables-revenue-divergence",
        severity="medium" if repeated else "low",
        claim=(
            f"Receivables growth exceeded revenue growth by {latest_spread:.1%} "
            f"for the period ending {latest_period}."
        ),
        evidence_ids=ids,
        calculation={
            "receivables_revenue_growth_spread": latest_spread,
            "threshold": 0.15,
            "period_end": latest_period,
        },
        alternative_explanations=[
            "Acquisitions or divestitures may affect comparability.",
            "Changes in customer payment terms, billing timing, or seasonality may explain the divergence.",
        ],
    )]
