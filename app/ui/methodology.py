import streamlit as st

from app.ui.shared import render_page_header, render_section_title


render_page_header(
    "Methodology & trust",
    "A transparent path from filing to finding",
    "FinSleuth is designed to make source coverage and uncertainty visible. It is an educational screening prototype, not an automated decision-maker.",
)

render_section_title("How an investigation works")
st.markdown(
    """
    <div class="workflow">
        <div class="workflow-step"><div class="workflow-number">01 · RESOLVE</div><div class="workflow-label">Identify the filer</div><div class="workflow-copy">Resolve a ticker or company name through SEC's public company directory.</div></div>
        <div class="workflow-step"><div class="workflow-number">02 · COLLECT</div><div class="workflow-label">Read recent filings</div><div class="workflow-copy">Retrieve selected 10-K and 10-Q documents and XBRL company facts.</div></div>
        <div class="workflow-step"><div class="workflow-number">03 · RETRIEVE</div><div class="workflow-label">Find supporting passages</div><div class="workflow-copy">Combine BM25 lexical ranking with sentence-transformer semantic retrieval.</div></div>
        <div class="workflow-step"><div class="workflow-number">04 · VERIFY</div><div class="workflow-label">Check and report</div><div class="workflow-copy">Validate evidence references and show calculations, caveats, and source links.</div></div>
    </div>
    """,
    unsafe_allow_html=True,
)

render_section_title("What the current prototype does well")
columns = st.columns(3)
cards = [
    ("Source traceability", "Evidence IDs, accession numbers, periods, and SEC URLs connect report claims to filing records."),
    ("Deterministic indicators", "Selected financial measures are computed from structured facts with formulas and caveats."),
    ("Visible uncertainty", "Missing facts, unsupported findings, parser warnings, and coverage limits are surfaced for review."),
]
for column, (title, copy) in zip(columns, cards):
    with column:
        st.markdown(
            f'<div class="feature-card"><div class="feature-title">{title}</div>'
            f'<p class="feature-copy">{copy}</p></div>',
            unsafe_allow_html=True,
        )

render_section_title("Interpret the evidence carefully")
with st.expander("Does a screening signal establish fraud or misconduct?"):
    st.write(
        "No. A numeric movement or filing passage is not evidence of intent or misconduct. "
        "Signals can have ordinary explanations and require expert and contextual review."
    )
with st.expander("What does a retrieval benchmark score measure?"):
    st.write(
        "It measures whether labeled evidence passages appear near the top of search results. "
        "It does not evaluate whether a narrative answer is factually correct or whether every citation is complete."
    )
with st.expander("Why can Precision@5 look low?"):
    st.write(
        "Precision@5 divides relevant results by five. If a question has one labeled passage, "
        "its maximum is 20%, even when that passage is retrieved. Inspect label density and Recall@5 together."
    )
with st.expander("What are the current coverage limits?"):
    st.write(
        "The parser and saved evidence corpora have stronger financial-table coverage than broad MD&A narrative coverage. "
        "The benchmark uses a small number of companies and does not test abstention accuracy or end-to-end answer correctness."
    )
with st.expander("How is SEC data handled?"):
    st.write(
        "The SEC client uses public submissions, company-facts, and filing archive endpoints; requests are paced, cached, "
        "and restricted to SEC hosts. The configured SEC contact email is sent in the User-Agent."
    )

st.markdown(
    """
    <div class="disclaimer">
        <strong>Educational use only.</strong> FinSleuth does not provide investment,
        accounting, legal, audit, or fraud-detection advice. Verify every conclusion in
        the original filing and consult qualified professionals where appropriate.
    </div>
    <div class="page-footer">Built around reproducible evidence, not unsupported certainty.</div>
    """,
    unsafe_allow_html=True,
)
