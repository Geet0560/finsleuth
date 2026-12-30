from datetime import date, datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Company(BaseModel):
    cik: str = Field(pattern=r"^\d{10}$")
    name: str = Field(min_length=1)
    ticker: str = Field(min_length=1)


class Filing(BaseModel):
    cik: str
    accession_number: str
    form: str
    filing_date: date
    period_end: date | None = None
    primary_document: str
    source_url: str


class Evidence(BaseModel):
    evidence_id: str
    company_cik: str
    form: str
    filing_date: date
    period_end: date | None = None
    section: str | None = None
    excerpt: str = Field(min_length=1)
    source_url: str
    accession_number: str
    kind: Literal["filing", "xbrl", "transcript"] = "filing"


class FinancialFact(BaseModel):
    fact_id: str
    name: str
    label: str
    value: float
    unit: str
    form: str
    filing_date: date
    period_end: date
    start_date: date | None = None
    accession_number: str
    source_url: str


class Metric(BaseModel):
    name: str
    value: float | None
    unit: str
    period: str | None
    formula: str
    input_fact_ids: list[str]
    caveat: str | None = None


class Finding(BaseModel):
    finding_id: str
    severity: Literal["informational", "low", "medium", "high"]
    claim: str
    evidence_ids: list[str]
    calculation: dict[str, float | str | None] = Field(default_factory=dict)
    alternative_explanations: list[str] = Field(default_factory=list)
    status: Literal["supported", "insufficient_evidence"] = "supported"


class ResearchRequest(BaseModel):
    ticker: str = Field(min_length=1, max_length=120)
    question: str = Field(min_length=8, max_length=1000)
    forms: list[Literal["10-K", "10-Q"]] = Field(default_factory=lambda: ["10-K", "10-Q"])
    max_filings: int = Field(default=5, ge=1, le=10)

    @field_validator("ticker")
    @classmethod
    def normalize_ticker(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned or not any(character.isalnum() for character in cleaned):
            raise ValueError("Enter a ticker symbol or SEC company name.")
        return cleaned.upper()

    @field_validator("forms")
    @classmethod
    def require_forms(cls, value: list[str]) -> list[str]:
        if not value:
            raise ValueError("Select at least one filing form.")
        return list(dict.fromkeys(value))


class ResearchReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    company: Company
    question: str
    coverage: list[Filing]
    executive_summary: str
    financial_metrics: list[Metric]
    findings: list[Finding]
    evidence_register: list[Evidence]
    limitations: list[str]
    warnings: list[str]
    diagnostics: dict[str, str | int | float | None] = Field(default_factory=dict)
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    pipeline_version: str = "0.1.0"

    def to_markdown(self) -> str:
        lines = [
            f"# FinSleuth research brief: {self.company.name} ({self.company.ticker})",
            "",
            f"**CIK:** {self.company.cik}  ",
            f"**Question:** {self.question}",
            "",
            "> Educational screening output only. Not investment, accounting, legal, audit, or fraud-detection advice.",
            "",
            "## Executive summary",
            "",
            self.executive_summary,
            "",
            "## Financial metrics",
            "",
            "| Metric | Value | Period | Formula | Source fact IDs | Caveat |",
            "|---|---:|---|---|---|---|",
        ]
        for metric in self.financial_metrics:
            value = "Unavailable" if metric.value is None else f"{metric.value:,.4f} {metric.unit}"
            fact_ids = ", ".join(f"`{fact_id}`" for fact_id in metric.input_fact_ids) or "None"
            formula = metric.formula.replace("|", "\\|")
            caveat = (metric.caveat or "None").replace("|", "\\|")
            lines.append(
                f"| {metric.name} | {value} | {metric.period or 'N/A'} | "
                f"{formula} | {fact_ids} | {caveat} |"
            )
        lines.extend(["", "## Findings", ""])
        if not self.findings:
            lines.append("No evidence-supported findings were produced. Review coverage and warnings.")
        for finding in self.findings:
            lines.append(f"- **{finding.severity.title()} — {finding.status}:** {finding.claim}")
            if finding.evidence_ids:
                lines.append(f"  - Evidence: {', '.join(finding.evidence_ids)}")
            for alternative in finding.alternative_explanations:
                lines.append(f"  - Possible alternative: {alternative}")
        lines.extend(["", "## Evidence register", ""])
        for item in self.evidence_register:
            section = f" — {item.section}" if item.section else ""
            lines.append(
                f"- **{item.evidence_id}** ({item.form}, filed {item.filing_date}{section}) "
                f"[Source]({item.source_url}) (accession {item.accession_number})"
            )
            lines.append(f"  > {item.excerpt}")
        lines.extend(["", "## Coverage", ""])
        for filing in self.coverage:
            lines.append(
                f"- {filing.form}, filed {filing.filing_date}, period end "
                f"{filing.period_end or 'unknown'} — {filing.source_url}"
            )
        lines.extend(["", "## Limitations and warnings", ""])
        for item in [*self.limitations, *self.warnings]:
            lines.append(f"- {item}")
        if self.diagnostics:
            lines.extend(["", "## Diagnostics", ""])
            diagnostic_labels = {
                "elapsed_ms": "Elapsed time (ms)",
                "filing_count": "Filings reviewed",
                "evidence_count": "Evidence chunks indexed",
                "retrieved_count": "Narrative passages retrieved",
                "metric_count": "Metrics calculated",
                "tokens_used": "LLM tokens used",
            }
            for key, label in diagnostic_labels.items():
                if key in self.diagnostics:
                    lines.append(f"- **{label}:** {self.diagnostics[key]}")
        lines.extend(["", f"Generated: {self.generated_at.isoformat()}"])
        return "\n".join(lines)
