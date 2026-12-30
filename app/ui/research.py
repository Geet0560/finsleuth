import json
from collections import Counter
from pathlib import Path

import pandas as pd
import streamlit as st

from app.config import get_settings
from app.research import run_research
from app.schemas import ResearchReport, ResearchRequest
from app.ui.shared import escape_html, render_page_header, render_section_title


render_page_header(
    "Research workspace",
    "Investigate a public company",
    "Choose a filer and question. FinSleuth will retrieve recent SEC filings, calculate supported indicators, and assemble a reviewable evidence brief.",
)

with st.form("research"):
    company_column, coverage_column = st.columns([1.35, 1])
    with company_column:
        ticker = st.text_input(
            "Ticker or SEC company name",
            value="AAPL",
            max_chars=120,
            help="Examples: AAPL, MSFT, Amazon, or JPMorgan Chase.",
        )
    with coverage_column:
        max_filings = st.slider(
            "Recent filings to review",
            min_value=1,
            max_value=10,
            value=5,
            help="The latest matching 10-K and 10-Q filings returned by SEC EDGAR.",
        )
    question = st.text_area(
        "Research question",
        value="Summarize recent financial trends and cash-flow indicators.",
        max_chars=1000,
        height=100,
        help="Ask a focused question. The current prototype relies on filings and deterministic indicators.",
    )
    forms = st.multiselect(
        "Filing types",
        ["10-K", "10-Q"],
        default=["10-K", "10-Q"],
        help="Select at least one filing type.",
    )
    submitted = st.form_submit_button(
        "Run investigation",
        type="primary",
        icon=":material/search:",
        use_container_width=True,
    )

if submitted:
    st.session_state.pop("report", None)
    try:
        request = ResearchRequest(
            ticker=ticker,
            question=question,
            forms=forms,
            max_filings=max_filings,
        )
        with st.spinner("Retrieving SEC filings and building the evidence brief..."):
            report = run_research(request)
        st.session_state["report"] = report.model_dump(mode="json")
        st.success(
            f"Research brief ready for {report.company.name} ({report.company.ticker})."
        )
    except Exception as exc:
        st.error(f"The investigation could not be completed: {exc}")

if "report" not in st.session_state:
    st.markdown(
        """
        <div class="callout">
            <strong>Before you run:</strong> Set a real <code>SEC_CONTACT_EMAIL</code> in
            <code>.env</code>. SEC requests are paced and cached locally.
        </div>
        """,
        unsafe_allow_html=True,
    )
    render_section_title("What you will receive")
    columns = st.columns(3)
    summaries = [
        ("Filing coverage", "Forms, periods, filing dates, and source links."),
        ("Financial indicators", "Selected deterministic metrics with formulas and fact IDs."),
        ("Evidence register", "Searchable excerpts, citations, and downloadable research artifacts."),
    ]
    for column, (title, copy) in zip(columns, summaries):
        with column:
            st.markdown(
                f'<div class="feature-card"><div class="feature-title">{title}</div>'
                f'<p class="feature-copy">{copy}</p></div>',
                unsafe_allow_html=True,
            )
else:
    report = st.session_state["report"]
    company = report["company"]
    st.markdown(
        f"### {escape_html(company['name'])} "
        f"<span style='color:#478774'>({escape_html(company['ticker'])})</span>",
        unsafe_allow_html=True,
    )

    coverage = report.get("coverage", [])
    metrics = report.get("financial_metrics", [])
    findings = report.get("findings", [])
    evidence = report.get("evidence_register", [])
    diagnostics = report.get("diagnostics", {})

    metric_columns = st.columns(4)
    metric_columns[0].metric("Filings reviewed", len(coverage))
    metric_columns[1].metric("Evidence records", diagnostics.get("evidence_count", len(evidence)))
    metric_columns[2].metric("Financial metrics", len(metrics))
    metric_columns[3].metric("Findings", len(findings))

    if report.get("warnings"):
        for warning in report["warnings"]:
            st.warning(warning)

    overview_tab, financial_tab, findings_tab, evidence_tab = st.tabs(
        ["Executive brief", "Financial analysis", "Findings", "Evidence & coverage"]
    )

    with overview_tab:
        render_section_title("Executive summary")
        st.write(report["executive_summary"])
        st.markdown(
            '<div class="disclaimer"><strong>Screening output only.</strong> '
            'Interpret signals in context; the report does not establish misconduct.</div>',
            unsafe_allow_html=True,
        )
        if report.get("limitations"):
            render_section_title("Coverage limitations")
            for limitation in report["limitations"]:
                st.markdown(f"- {limitation}")
        with st.expander("Run diagnostics"):
            st.json(diagnostics)

    with financial_tab:
        render_section_title(
            "Financial indicators",
            "Values are calculated from supported XBRL facts. Check each formula, period, source ID, and caveat.",
        )
        if metrics:
            frame = pd.DataFrame(metrics)
            st.dataframe(
                frame[["name", "value", "unit", "period", "formula", "input_fact_ids", "caveat"]],
                use_container_width=True,
                hide_index=True,
                column_config={
                    "name": st.column_config.TextColumn("Metric"),
                    "value": st.column_config.NumberColumn("Value", format="%.4f"),
                    "input_fact_ids": st.column_config.ListColumn("Source fact IDs"),
                },
            )
            chartable = [
                metric
                for metric in metrics
                if metric.get("value") is not None and metric.get("unit")
            ]
            units = sorted({metric["unit"] for metric in chartable})
            if units:
                selected_unit = st.selectbox(
                    "Visualize metrics by unit",
                    units,
                    key="metric_unit_chart",
                    help="Metrics with different units are kept in separate charts.",
                )
                chart_data = pd.DataFrame(
                    [
                        {"Metric": metric["name"], "Value": metric["value"]}
                        for metric in chartable
                        if metric["unit"] == selected_unit
                    ]
                )
                if not chart_data.empty:
                    st.bar_chart(
                        chart_data.set_index("Metric"),
                        horizontal=True,
                        use_container_width=True,
                    )
        else:
            st.info("No supported financial metrics were calculated for this filing set.")

    with findings_tab:
        render_section_title(
            "Evidence-supported findings",
            "Findings include their evidence IDs, calculations, and alternative explanations.",
        )
        if findings:
            severity_counts = Counter(item.get("severity", "unknown") for item in findings)
            st.bar_chart(
                pd.DataFrame(
                    [{"Severity": key.title(), "Count": value} for key, value in severity_counts.items()]
                ).set_index("Severity"),
                use_container_width=True,
            )
            for finding in findings:
                title = f"{finding['severity'].title()} · {finding['claim']}"
                with st.expander(title):
                    st.caption(
                        f"Status: {finding['status']} · Finding ID: {finding['finding_id']}"
                    )
                    if finding.get("evidence_ids"):
                        st.markdown(
                            "**Evidence IDs:** "
                            + ", ".join(f"`{item}`" for item in finding["evidence_ids"])
                        )
                    st.json(finding.get("calculation", {}))
                    if finding.get("alternative_explanations"):
                        st.markdown("**Alternative explanations**")
                        for alternative in finding["alternative_explanations"]:
                            st.markdown(f"- {alternative}")
        else:
            st.info("No evidence-supported findings were produced. Review coverage and warnings.")

    with evidence_tab:
        render_section_title(
            "Evidence register",
            "Filter passages and source facts, then open the original filing to review context.",
        )
        filter_column, search_column = st.columns([1, 2])
        kinds = ["All evidence", "Filing passages", "XBRL facts"]
        with filter_column:
            kind_filter = st.selectbox("Evidence type", kinds)
        with search_column:
            search_text = st.text_input("Search evidence text or ID", placeholder="Try revenue, debt, or an evidence ID")
        filtered = evidence
        if kind_filter == "Filing passages":
            filtered = [item for item in filtered if item.get("kind") == "filing"]
        elif kind_filter == "XBRL facts":
            filtered = [item for item in filtered if item.get("kind") == "xbrl"]
        if search_text:
            query = search_text.casefold()
            filtered = [
                item for item in filtered
                if query in item.get("excerpt", "").casefold()
                or query in item.get("evidence_id", "").casefold()
                or query in (item.get("section") or "").casefold()
            ]
        st.caption(f"Showing {len(filtered)} of {len(evidence)} evidence records.")
        if not filtered:
            st.info("No evidence matched these filters.")
        for item in filtered:
            section = item.get("section") or item.get("kind", "Evidence")
            title = f"{item['form']} · {item['filing_date']} · {section}"
            with st.expander(title):
                st.text(item["excerpt"])
                source_column, id_column = st.columns([1, 2])
                with source_column:
                    st.link_button("Open SEC source", item["source_url"], icon=":material/open_in_new:")
                with id_column:
                    st.caption(
                        f"Evidence ID: {item['evidence_id']} · Accession: {item['accession_number']}"
                    )

        render_section_title("Filing coverage")
        if coverage:
            coverage_frame = pd.DataFrame(coverage)
            st.dataframe(
                coverage_frame[["form", "filing_date", "period_end", "accession_number", "source_url"]],
                use_container_width=True,
                hide_index=True,
                column_config={
                    "form": st.column_config.TextColumn("Form"),
                    "filing_date": st.column_config.DateColumn("Filed"),
                    "period_end": st.column_config.DateColumn("Period end"),
                    "source_url": st.column_config.LinkColumn("SEC filing"),
                },
            )

    markdown = ResearchReport.model_validate(report).to_markdown()
    json_column, markdown_column, corpus_column = st.columns(3)
    with json_column:
        st.download_button(
            "Download JSON brief",
            json.dumps(report, indent=2),
            file_name=f"finsleuth-{company['ticker'].lower()}-report.json",
            mime="application/json",
            use_container_width=True,
        )
    with markdown_column:
        st.download_button(
            "Download Markdown brief",
            markdown,
            file_name=f"finsleuth-{company['ticker'].lower()}-report.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with corpus_column:
        corpus_name = diagnostics.get("evidence_corpus")
        if corpus_name and corpus_name == Path(corpus_name).name:
            corpus_path = get_settings().cache_path / corpus_name
            if corpus_path.exists():
                st.download_button(
                    "Download evidence corpus",
                    corpus_path.read_text(encoding="utf-8"),
                    file_name=corpus_name,
                    mime="application/json",
                    use_container_width=True,
                    help="Use the full corpus when creating retrieval benchmark labels.",
                )
