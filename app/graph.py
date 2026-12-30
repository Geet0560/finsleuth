from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from app.finance.metrics import calculate_metrics
from app.finance.signals import receivables_revenue_signals
from app.rag.hybrid import reciprocal_rank_fusion
from app.schemas import Evidence, Finding, ResearchReport


class FinSleuthState(TypedDict, total=False):
    company: dict[str, Any]
    question: str
    coverage: list[dict[str, Any]]
    evidence: list[dict[str, Any]]
    facts: list[dict[str, Any]]
    research_plan: list[str]
    retrieved_evidence: list[dict[str, Any]]
    financial_metrics: list[dict[str, Any]]
    candidate_findings: list[dict[str, Any]]
    verified_findings: list[dict[str, Any]]
    warnings: list[str]
    final_report: dict[str, Any]


def build_graph(retriever, top_k: int = 5):
    def plan(state: FinSleuthState) -> dict[str, Any]:
        question = state["question"]
        return {"research_plan": [
            question,
            "Revenue, net sales, gross margin, operating income, net income, and period-over-period trends.",
            "Operating cash flow, liquidity, cash conversion, capital expenditures, and capital resources.",
            "Management's explanations for financial changes, principal risks, and liquidity constraints.",
        ]}

    def retrieve(state: FinSleuthState) -> dict[str, Any]:
        company = state["company"]
        ranked_lists = [
            retriever.search(
                question,
                top_k=max(top_k * 2, 10),
                filters={"cik": company["cik"], "kind": "filing"},
            )
            for question in state["research_plan"]
        ]
        rank_ids = reciprocal_rank_fusion([
            [item.evidence_id for item in ranking] for ranking in ranked_lists
        ])
        evidence_by_id = {item.evidence_id: item for ranking in ranked_lists for item in ranking}
        matches = [evidence_by_id[item_id] for item_id in rank_ids[:top_k]]
        return {"retrieved_evidence": [item.model_dump(mode="json") for item in matches]}

    def compute(state: FinSleuthState) -> dict[str, Any]:
        from app.schemas import FinancialFact

        facts = [FinancialFact.model_validate(item) for item in state.get("facts", [])]
        return {"financial_metrics": [item.model_dump(mode="json") for item in calculate_metrics(facts)]}

    def analyze(state: FinSleuthState) -> dict[str, Any]:
        metrics = state.get("financial_metrics", [])
        evidence = state.get("evidence", [])
        findings: list[dict[str, Any]] = []
        evidence_by_id = {item["evidence_id"]: item for item in evidence}
        company_cik = state["company"]["cik"]
        for metric in metrics:
            if metric["value"] is None:
                continue
            metric_ids = metric["input_fact_ids"]
            sources = [evidence_by_id.get(fact_id) for fact_id in metric_ids]
            if (
                not metric_ids
                or any(source is None for source in sources)
                or any(source["kind"] != "xbrl" or source["company_cik"] != company_cik for source in sources)
            ):
                continue
            findings.append(Finding(
                finding_id=f"metric-{metric['name'].lower().replace(' ', '-')}",
                severity="informational",
                claim=f"{metric['name']} was calculated as {metric['value']:.4g} {metric['unit']} for {metric['period']}.",
                evidence_ids=metric_ids,
                calculation={
                    "value": metric["value"],
                    "formula": metric["formula"],
                    "period": metric["period"],
                },
            ).model_dump(mode="json"))
        from app.schemas import FinancialFact

        facts = [FinancialFact.model_validate(item) for item in state.get("facts", [])]
        findings.extend(
            finding.model_dump(mode="json")
            for finding in receivables_revenue_signals(facts)
        )
        warnings = list(state.get("warnings", []))
        if not state.get("retrieved_evidence"):
            warnings.append("No relevant narrative filing passages were retrieved.")
        return {"candidate_findings": findings, "warnings": warnings}

    def verify(state: FinSleuthState) -> dict[str, Any]:
        evidence = [Evidence.model_validate(item) for item in state.get("evidence", [])]
        evidence_by_id = {item.evidence_id: item for item in evidence}
        metrics = {item["name"]: item for item in state.get("financial_metrics", [])}
        company_cik = state["company"]["cik"]
        verified = []
        for raw in state.get("candidate_findings", []):
            finding = Finding.model_validate(raw)
            sources = [evidence_by_id.get(evidence_id) for evidence_id in finding.evidence_ids]
            if (
                not finding.evidence_ids
                or any(source is None or source.company_cik != company_cik for source in sources)
            ):
                continue
            if finding.finding_id.startswith("metric-"):
                metric = next((
                    item for item in metrics.values()
                    if finding.finding_id == f"metric-{item['name'].lower().replace(' ', '-')}"
                ), None)
                if (
                    metric is None
                    or set(finding.evidence_ids) != set(metric["input_fact_ids"])
                    or any(source.kind != "xbrl" for source in sources)
                    or finding.calculation.get("formula") != metric["formula"]
                    or finding.calculation.get("period") != metric["period"]
                    or finding.calculation.get("value") != metric["value"]
                ):
                    continue
                expected_claim = (
                    f"{metric['name']} was calculated as {metric['value']:.4g} "
                    f"{metric['unit']} for {metric['period']}."
                )
                if finding.claim != expected_claim:
                    continue
            verified.append(finding.model_dump(mode="json"))
        return {"verified_findings": verified}

    def synthesize(state: FinSleuthState) -> dict[str, Any]:
        company = state["company"]
        evidence = [Evidence.model_validate(item) for item in state.get("evidence", [])]
        warnings = list(state.get("warnings", []))
        evidence_ids = {item["evidence_id"] for item in state.get("retrieved_evidence", [])}
        for finding in state.get("verified_findings", []):
            evidence_ids.update(finding["evidence_ids"])
        evidence_register = [item for item in evidence if item.evidence_id in evidence_ids]
        narrative_count = len(state.get("retrieved_evidence", []))
        verified_count = len(state.get("verified_findings", []))
        if narrative_count or verified_count:
            summary = (
                f"Reviewed {len(state.get('coverage', []))} SEC filings, retrieved "
                f"{narrative_count} narrative passages, and validated {verified_count} "
                "source-backed calculations or screening signals."
            )
        else:
            summary = (
                "No relevant narrative passages or source-supported calculations were found. "
                "The system abstained."
            )
        report = ResearchReport(
            company=company,
            question=state["question"],
            coverage=state.get("coverage", []),
            executive_summary=summary,
            financial_metrics=state.get("financial_metrics", []),
            findings=state.get("verified_findings", []),
            evidence_register=evidence_register,
            limitations=[
                "This prototype supports a limited set of consolidated US-GAAP XBRL tags.",
                "Financial screening indicators require human review and are not evidence of misconduct.",
                "No LLM-generated claims or investment recommendations are produced.",
                "Narrative contradiction analysis, transcript ingestion, and deployment are not implemented.",
            ],
            warnings=warnings,
        )
        return {"final_report": report.model_dump(mode="json")}

    workflow = StateGraph(FinSleuthState)
    workflow.add_node("plan_research", plan)
    workflow.add_node("retrieve_evidence", retrieve)
    workflow.add_node("compute_metrics", compute)
    workflow.add_node("analyze_signals", analyze)
    workflow.add_node("verify_claims", verify)
    workflow.add_node("synthesize_report", synthesize)
    workflow.add_edge(START, "plan_research")
    workflow.add_edge("plan_research", "retrieve_evidence")
    workflow.add_edge("retrieve_evidence", "compute_metrics")
    workflow.add_edge("compute_metrics", "analyze_signals")
    workflow.add_edge("analyze_signals", "verify_claims")
    workflow.add_edge("verify_claims", "synthesize_report")
    workflow.add_edge("synthesize_report", END)
    return workflow.compile()
