import sys
from pathlib import Path

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.ui import page_registry
from app.ui.shared import inject_styles, render_sidebar_brand


st.set_page_config(
    page_title="FinSleuth | Evidence-led filing research",
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="collapsed",
)
inject_styles()

overview_page = st.Page(
    "ui/overview.py",
    title="Overview",
    icon=":material/space_dashboard:",
    default=True,
)
research_page = st.Page(
    "ui/research.py",
    title="Research workspace",
    icon=":material/troubleshoot:",
)
benchmark_page = st.Page(
    "ui/benchmarks.py",
    title="Benchmark lab",
    icon=":material/monitoring:",
)
methodology_page = st.Page(
    "ui/methodology.py",
    title="Methodology",
    icon=":material/menu_book:",
)

page_registry.PAGES = {
    "overview": overview_page,
    "research": research_page,
    "benchmarks": benchmark_page,
    "methodology": methodology_page,
}

with st.sidebar:
    render_sidebar_brand()

navigation = st.navigation(
    {
        "FinSleuth": [overview_page, research_page],
        "Explore": [benchmark_page, methodology_page],
    },
    position="top",
)
with st.container(key="compact-navigation"):
    navigation_columns = st.columns(4)
    compact_pages = [
        (overview_page, "Overview"),
        (research_page, "Research"),
        (benchmark_page, "Benchmarks"),
        (methodology_page, "Methodology"),
    ]
    for column, (page, label) in zip(navigation_columns, compact_pages):
        with column:
            st.page_link(page, label=label, use_container_width=True)

navigation.run()
