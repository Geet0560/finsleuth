import pandas as pd
import streamlit as st

from app.ui import page_registry
from app.ui.shared import BENCHMARK_DIR, load_json, render_page_header, render_section_title

DATASETS = {
    "AAPL": {
        "name": "Apple",
        "labels": "questions.draft.json",
        "results": "results.json",
        "evidence": "evidence-0000320193-b8e49bf480f1631a.json",
        "reviewed": True,
    },
    "MSFT": {
        "name": "Microsoft",
        "labels": "questions.msft.draft.json",
        "results": "results.msft.json",
        "evidence": "evidence-0000789019-0ad55c3ecf066f9e.json",
        "reviewed": False,
    },
    "AMZN": {
        "name": "Amazon",
        "labels": "questions.amzn.draft.json",
        "results": "results.amzn.json",
        "evidence": "evidence-0001018724-8894dd4af2d56af9.json",
        "reviewed": False,
    },
    "JPM": {
        "name": "JPMorgan Chase",
        "labels": "questions.jpm.draft.json",
        "results": "results.jpm.json",
        "evidence": "evidence-0000019617-9c74e2aa09543d75.json",
        "reviewed": False,
    },
}
METHODS = {"bm25": "BM25", "dense": "Dense", "hybrid": "Hybrid"}
METRICS = {
    "recall_at_5": "Recall@5",
    "precision_at_5": "Precision@5",
    "mrr_at_10": "MRR@10",
}


render_page_header(
    "Benchmark lab",
    "Measure retrieval, not guesswork",
    "Compare lexical, semantic, and hybrid retrieval against labeled SEC filing passages. Results are scoped to each saved corpus.",
)

company = st.selectbox(
    "Choose a benchmark corpus",
    list(DATASETS),
    format_func=lambda ticker: f"{ticker} · {DATASETS[ticker]['name']}",
)
config = DATASETS[company]
try:
    results = load_json(BENCHMARK_DIR / config["results"])
    labels = load_json(BENCHMARK_DIR / config["labels"])
except (OSError, ValueError) as exc:
    st.error(f"Benchmark files could not be loaded: {exc}")
    st.stop()

if not config["reviewed"]:
    st.warning(
        "These labels are assistant-curated drafts and have not been user-reviewed. "
        "Treat the displayed scores as provisional."
    )
else:
    st.success("This AAPL label set was user-reviewed and approved.")

scored = results["questions_scored"]
skipped = results["questions_skipped_unanswerable"]
labels_per_question = [
    len(set(item.get("relevant_chunk_ids", [])))
    for item in labels
    if item.get("relevant_chunk_ids")
]
average_labels = (
    sum(labels_per_question) / len(labels_per_question) if labels_per_question else 0
)

metric_columns = st.columns(4)
metric_columns[0].metric("Cases scored", scored)
metric_columns[1].metric("Unanswerable skipped", skipped)
metric_columns[2].metric("Filing passages", results["evidence_count"])
metric_columns[3].metric("Avg. labeled passages / case", f"{average_labels:.2f}")

if not results.get("dense_embeddings_available"):
    st.error(results.get("embedding_warning") or "Dense embeddings were not available.")

score_tab, dataset_tab, interpretation_tab = st.tabs(
    ["Method comparison", "Dataset profile", "How to read this"]
)

with score_tab:
    render_section_title(
        f"{company} retrieval comparison",
        "Every method is scored on the same answerable questions and the same filing corpus.",
    )
    table_rows = []
    for method, label in METHODS.items():
        table_rows.append(
            {
                "Method": label,
                "Recall@5": results[f"{method}_recall_at_5"],
                "Precision@5": results[f"{method}_precision_at_5"],
                "MRR@10": results[f"{method}_mrr_at_10"],
            }
        )
    score_frame = pd.DataFrame(table_rows).set_index("Method")
    st.dataframe(
        score_frame.style.format("{:.1%}"),
        use_container_width=True,
    )
    st.bar_chart(score_frame, use_container_width=True, height=330)
    st.caption(
        f"Corpus: {config['evidence']} · Labels: {config['labels']} · "
        "XBRL records are excluded from narrative retrieval scoring."
    )

with dataset_tab:
    render_section_title(
        "Label and coverage profile",
        "A question may have one or more supporting passage IDs; repeated passages affect recall and precision ceilings.",
    )
    case_rows = [
        {
            "Case": item.get("case_id", ""),
            "Category": item.get("category", ""),
            "Question": item.get("question", ""),
            "Supporting passages": len(set(item.get("relevant_chunk_ids", []))),
            "Status": "Answerable" if item.get("relevant_chunk_ids") else "Candidate unanswerable",
        }
        for item in labels
    ]
    st.dataframe(
        pd.DataFrame(case_rows),
        use_container_width=True,
        hide_index=True,
        column_config={
            "Question": st.column_config.TextColumn("Question", width="large"),
        },
    )
    distribution = pd.Series(labels_per_question, name="Cases").value_counts().sort_index()
    if not distribution.empty:
        distribution_frame = distribution.rename_axis("Labeled passages").to_frame()
        st.bar_chart(distribution_frame, use_container_width=True)

with interpretation_tab:
    render_section_title("Metric definitions")
    st.markdown(
        """
        - **Recall@5**: the fraction of a question's labeled evidence IDs present in the first five results.
        - **Precision@5**: relevant results in the first five divided by five. Sparse labels naturally constrain this score.
        - **MRR@10**: reciprocal rank of the first relevant result among the first ten; zero if none appears.
        """
    )
    st.markdown(
        """
        <div class="callout">
            Empty-label cases are skipped by this runner. These scores do not measure
            abstention accuracy, answer correctness, citation completeness, or overall research quality.
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.page_link(
        page_registry.PAGES["methodology"],
        label="Open methodology",
        icon=":material/open_in_new:",
    )

render_section_title("Export this run")
download_columns = st.columns(3)
with download_columns[0]:
    st.download_button(
        "Download metrics JSON",
        data=(BENCHMARK_DIR / config["results"]).read_text(encoding="utf-8"),
        file_name=config["results"],
        mime="application/json",
        use_container_width=True,
    )
with download_columns[1]:
    st.download_button(
        "Download label set",
        data=(BENCHMARK_DIR / config["labels"]).read_text(encoding="utf-8"),
        file_name=config["labels"],
        mime="application/json",
        use_container_width=True,
    )
with download_columns[2]:
    report_path = BENCHMARK_DIR / "multi_company_report.md"
    if report_path.exists():
        st.download_button(
            "Download analysis report",
            data=report_path.read_text(encoding="utf-8"),
            file_name=report_path.name,
            mime="text/markdown",
            use_container_width=True,
        )
