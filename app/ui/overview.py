import streamlit as st

from app.ui import page_registry
from app.ui.shared import BENCHMARK_DIR, load_json, render_section_title


st.markdown(
    """
    <section class="hero-panel">
        <div>
            <div class="hero-kicker">Public filings, made navigable</div>
            <h1>Research the numbers.<br><span>Follow the evidence.</span></h1>
            <p class="hero-copy">
                An evidence-led workspace for exploring SEC filings, tracing
                financial indicators to source facts, and keeping uncertainty visible.
            </p>
            <div class="status-pill"><span class="status-dot"></span> Built for transparent financial research</div>
        </div>
        <div class="hero-art">
            <div class="hero-art-card">
                <div class="hero-art-label">Evidence trail</div>
                <div class="hero-art-number">Claim <span style="color:#c7f36b">→</span> source</div>
                <div class="hero-art-caption">Every finding stays connected to its filing context.</div>
                <svg class="hero-svg" viewBox="0 0 520 210" role="img" aria-label="Illustration of a financial trend linked to filing evidence">
                    <defs>
                        <linearGradient id="areaFill" x1="0" x2="0" y1="0" y2="1">
                            <stop offset="0%" stop-color="#b9edcf" stop-opacity=".32"/>
                            <stop offset="100%" stop-color="#b9edcf" stop-opacity="0"/>
                        </linearGradient>
                    </defs>
                    <path d="M20 168 C70 150 76 126 123 138 S185 121 219 112 S276 130 310 91 S367 103 399 65 S458 54 500 22 L500 190 L20 190 Z" fill="url(#areaFill)"/>
                    <path d="M20 168 C70 150 76 126 123 138 S185 121 219 112 S276 130 310 91 S367 103 399 65 S458 54 500 22" fill="none" stroke="#c7f36b" stroke-width="4" stroke-linecap="round"/>
                    <path d="M20 190 H500 M20 145 H500 M20 100 H500 M20 55 H500" stroke="#d7eee0" stroke-opacity=".14" stroke-width="1"/>
                    <circle class="hero-glow" cx="399" cy="65" r="7" fill="#f7fff8" stroke="#c7f36b" stroke-width="4"/>
                    <rect x="306" y="120" width="178" height="52" rx="12" fill="#f2faf4"/>
                    <circle cx="326" cy="139" r="5" fill="#3d9272"/>
                    <text x="341" y="143" fill="#23433a" font-size="12" font-family="system-ui">FY 2026 filing</text>
                    <text x="326" y="160" fill="#71827a" font-size="10" font-family="system-ui">Source passage · XBRL fact</text>
                    <path d="M399 73 L399 108 L378 120" fill="none" stroke="#c7f36b" stroke-width="2" stroke-dasharray="4 5"/>
                </svg>
            </div>
        </div>
    </section>
    """,
    unsafe_allow_html=True,
)

st.write("")
left, right = st.columns([1, 1], vertical_alignment="center")
with left:
    if page_registry.PAGES:
        st.page_link(
            page_registry.PAGES["research"],
            label="Start a research run",
            icon=":material/arrow_forward:",
        )
with right:
    st.page_link(
        page_registry.PAGES["methodology"],
        label="See how FinSleuth works",
        icon=":material/route:",
    )

render_section_title("A research process you can inspect", "From SEC filing to traceable evidence, without hiding the limits.")
steps = [
    ("01", "Select a filer", "Resolve a ticker or company name to its SEC identity."),
    ("02", "Retrieve filings", "Collect recent 10-K and 10-Q passages from SEC EDGAR."),
    ("03", "Verify signals", "Calculate supported indicators and check source references."),
    ("04", "Review the brief", "Inspect evidence, caveats, and coverage before drawing conclusions."),
]
step_columns = st.columns(4)
for column, (number, title, copy) in zip(step_columns, steps):
    with column:
        st.markdown(
            f"""
            <div class="workflow-step">
                <div class="workflow-number">{number}</div>
                <div class="workflow-label">{title}</div>
                <div class="workflow-copy">{copy}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

render_section_title("Designed for grounded analysis", "The interface emphasizes provenance, coverage, and readable financial context.")
features = [
    ("⌕", "Hybrid filing search", "Compare lexical and semantic retrieval while preserving the source passage behind each result."),
    ("↗", "Structured indicators", "Review selected XBRL-derived metrics with their formula, period, source facts, and caveats."),
    ("▤", "Evidence register", "Search source excerpts, open the SEC filing, and export the report or corpus for review."),
]
feature_columns = st.columns(3)
for column, (icon, title, copy) in zip(feature_columns, features):
    with column:
        st.markdown(
            f"""
            <div class="feature-card">
                <div class="feature-icon">{icon}</div>
                <div class="feature-title">{title}</div>
                <p class="feature-copy">{copy}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

render_section_title("A transparent benchmark snapshot", "A reviewed AAPL retrieval set is available; draft multi-company labels remain provisional.")
try:
    result = load_json(BENCHMARK_DIR / "results.json")
except (OSError, ValueError) as exc:
    st.warning(f"The saved benchmark snapshot could not be loaded: {exc}")
else:
    if result:
        columns = st.columns(4)
        columns[0].metric("Reviewed questions", result["questions_scored"])
        columns[1].metric("Filing passages", result["evidence_count"])
        columns[2].metric("BM25 Recall@5", f"{result['bm25_recall_at_5']:.1%}")
        columns[3].metric("BM25 MRR@10", f"{result['bm25_mrr_at_10']:.3f}")
        st.caption(
            "AAPL only · 45 answerable questions · Retrieval metrics, not answer accuracy."
        )

st.markdown(
    """
    <div class="disclaimer">
        <strong>Important:</strong> FinSleuth is an educational screening prototype.
        It is not investment, accounting, legal, audit, or fraud-detection advice.
        A screening signal is not evidence of misconduct; always inspect the cited filing.
    </div>
    <div class="page-footer">FinSleuth · SEC filing research workbench · Human review required</div>
    """,
    unsafe_allow_html=True,
)
