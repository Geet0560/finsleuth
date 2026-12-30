import html
import json
from pathlib import Path
from typing import Any

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[2]
BENCHMARK_DIR = ROOT_DIR / "data" / "benchmark"


def escape_html(value: object) -> str:
    return html.escape(str(value), quote=True)


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def inject_styles() -> None:
    st.markdown(
        """
        <style>
        :root {
            --ink: #142b2b;
            --muted: #637575;
            --paper: #f4f7f5;
            --card: #ffffff;
            --line: #dce6e1;
            --forest: #174b43;
            --forest-dark: #0d2828;
            --mint: #b9edcf;
            --lime: #c7f36b;
            --amber: #e5a74d;
        }
        html, body, [class*="css"] {
            font-family: Inter, ui-sans-serif, system-ui, -apple-system,
                BlinkMacSystemFont, "Segoe UI", sans-serif;
        }
        .stApp {
            color: var(--ink);
            background:
                radial-gradient(ellipse at 12% 0%, rgba(197, 229, 212, .25), transparent 36%),
                var(--paper);
        }
        [data-testid="stTopNavSection"] {
            color: var(--forest-dark) !important;
        }
        [data-testid="stTopNavSection"] p,
        [data-testid="stTopNavSection"] span,
        [data-testid="stTopNavSection"] svg {
            color: var(--forest-dark) !important;
            fill: var(--forest-dark) !important;
        }
        [data-testid="stTopNavSection"]:hover {
            background: #e5f0e9 !important;
        }
        [data-testid="stNavigation"] button,
        [data-testid="stNavigation"] button p,
        [data-testid="stNavigation"] button span {
            color: var(--forest-dark) !important;
        }
        [data-testid="stNavigation"] button:hover {
            background: #e5f0e9 !important;
        }
        .st-key-compact-navigation {
            display: none;
        }
        [data-testid="stPageLink-NavLink"] {
            padding: .72rem 1rem;
            border: 1px solid var(--line) !important;
            border-radius: 12px;
            color: var(--forest) !important;
            background: #eaf3ec !important;
            font-weight: 650;
            text-decoration: none !important;
            transition: transform .18s ease, box-shadow .18s ease, background .18s ease;
        }
        [data-testid="stPageLink-NavLink"] p,
        [data-testid="stPageLink-NavLink"] span {
            color: inherit !important;
        }
        [data-testid="stPageLink-NavLink"]:focus-visible {
            outline: 3px solid rgba(71, 135, 116, .32) !important;
            outline-offset: 2px;
        }
        [data-testid="stPageLink-NavLink"][aria-current="page"] {
            border-color: #a6c4b2 !important;
            color: var(--forest-dark) !important;
            background: #dceee3 !important;
            box-shadow: inset 0 -2px 0 #87b398;
        }
        [href="/methodology"][data-testid="stPageLink-NavLink"],
        [href="/benchmarks"][data-testid="stPageLink-NavLink"],
        [href="/research"][data-testid="stPageLink-NavLink"],
        [href=""][data-testid="stPageLink-NavLink"] {
            text-decoration: none;
        }
        [data-testid="stPageLink-NavLink"]:hover {
            transform: translateY(-1px);
            border-color: #a6c4b2 !important;
            background: #dceee3 !important;
            box-shadow: 0 8px 20px rgba(18, 55, 48, .08);
        }
        [data-testid="stHeader"] {
            background: rgba(244, 247, 245, .92);
        }
        [data-testid="stMainBlockContainer"] {
            max-width: 1460px;
            padding: 1.4rem clamp(1rem, 4vw, 3.5rem) 4rem;
        }
        [data-testid="stSidebar"] {
            background: #eaf1ed;
            border-right: 1px solid var(--line);
        }
        [data-testid="stSidebar"] > div:first-child {
            padding-top: 1.1rem;
        }
        [data-testid="stSidebarNav"] {
            display: none;
        }
        [data-testid="stMarkdownContainer"] p {
            line-height: 1.65;
        }
        h1, h2, h3 {
            color: var(--ink);
            letter-spacing: -.035em;
        }
        h1 { font-weight: 720; }
        h2 { font-weight: 680; }
        .stButton > button, .stDownloadButton > button {
            min-height: 2.75rem;
            border-radius: 11px;
            border: 1px solid #c9d8d1;
            font-weight: 650;
            transition: transform .18s ease, box-shadow .18s ease, background .18s ease;
        }
        .stButton > button:hover, .stDownloadButton > button:hover {
            transform: translateY(-1px);
            box-shadow: 0 8px 20px rgba(18, 55, 48, .12);
            border-color: #83ac98;
        }
        .stButton > button[kind="primary"] {
            color: #f8fff9;
            background: var(--forest);
            border-color: var(--forest);
        }
        .stButton > button[kind="primary"]:hover {
            color: #ffffff;
            background: #103a34;
            border-color: #103a34;
        }
        .stDownloadButton > button {
            color: var(--forest-dark) !important;
            background: #edf5f0 !important;
            border-color: #b8cfc1 !important;
        }
        .stDownloadButton > button:hover {
            color: #0d2828 !important;
            background: #dceee3 !important;
        }
        [data-testid="stMetric"] {
            padding: 1rem 1.1rem;
            background: var(--card);
            border: 1px solid var(--line);
            border-radius: 15px;
            box-shadow: 0 6px 18px rgba(21, 52, 45, .035);
        }
        [data-testid="stMetricLabel"] {
            color: var(--muted);
            font-size: .82rem;
            font-weight: 600;
        }
        [data-testid="stMetricValue"] {
            color: var(--forest-dark);
            font-weight: 720;
        }
        [data-testid="stTabs"] [data-baseweb="tab-list"] {
            gap: .4rem;
            border-bottom: 1px solid var(--line);
        }
        [data-testid="stTabs"] button[role="tab"] {
            border-radius: 10px 10px 0 0;
        }
        [data-testid="stExpander"] {
            border: 1px solid var(--line);
            border-radius: 12px;
            background: rgba(255, 255, 255, .76);
        }
        [data-testid="stExpander"] summary {
            color: var(--ink) !important;
        }
        [data-testid="stExpander"] summary p,
        [data-testid="stExpander"] summary span {
            color: var(--ink) !important;
        }
        [data-testid="stDataFrame"] {
            border: 1px solid var(--line);
            border-radius: 12px;
            overflow: hidden;
        }
        .brand-lockup {
            display: flex;
            align-items: center;
            gap: .75rem;
            padding: .2rem 0 1rem;
            color: var(--forest-dark);
        }
        .brand-mark {
            display: grid;
            place-items: center;
            width: 2.6rem;
            height: 2.6rem;
            border-radius: 10px;
            color: var(--lime);
            background: var(--forest-dark);
            font-size: 1.25rem;
            font-weight: 800;
        }
        .brand-name {
            font-size: .94rem;
            font-weight: 780;
            letter-spacing: .11em;
        }
        .brand-subtitle {
            margin-top: .12rem;
            color: var(--muted);
            font-size: .72rem;
            letter-spacing: .06em;
            text-transform: uppercase;
        }
        .page-eyebrow, .hero-kicker {
            color: #337565;
            font-size: .75rem;
            font-weight: 750;
            letter-spacing: .14em;
            text-transform: uppercase;
        }
        .page-heading {
            margin: .3rem 0 .35rem;
            font-size: clamp(2rem, 4vw, 3.3rem);
            line-height: 1.08;
            letter-spacing: -.055em;
        }
        .page-subtitle {
            max-width: 800px;
            margin: 0 0 1.5rem;
            color: var(--muted);
            font-size: 1.05rem;
        }
        .hero-panel {
            position: relative;
            display: grid;
            grid-template-columns: 1.1fr .9fr;
            gap: 2.5rem;
            min-height: 420px;
            overflow: hidden;
            padding: clamp(2rem, 5vw, 4.5rem);
            border: 1px solid rgba(207, 236, 218, .16);
            border-radius: 28px;
            color: #f3faf5;
            background:
                radial-gradient(circle at 84% 15%, rgba(140, 215, 175, .2), transparent 32%),
                linear-gradient(128deg, #0c2929 0%, #174b43 58%, #24604f 100%);
            box-shadow: 0 24px 60px rgba(20, 60, 50, .15);
        }
        .hero-panel h1 {
            max-width: 690px;
            margin: 1.15rem 0 1rem;
            color: #f4faf5;
            font-size: clamp(2.5rem, 5.2vw, 5.05rem);
            line-height: .99;
            letter-spacing: -.065em;
        }
        .hero-panel h1 span { color: var(--lime); }
        .hero-copy {
            max-width: 560px;
            color: #d3e4db;
            font-size: 1.08rem;
            line-height: 1.7;
        }
        .hero-kicker { color: #bcecc9; }
        .hero-art {
            align-self: center;
            min-width: 0;
            animation: rise-in .7s ease-out both;
        }
        .hero-art-card {
            padding: 1.2rem;
            border: 1px solid rgba(225, 247, 231, .19);
            border-radius: 20px;
            background: rgba(8, 32, 30, .3);
            backdrop-filter: blur(12px);
        }
        .hero-art-label {
            color: #c5ddd0;
            font-size: .76rem;
            letter-spacing: .08em;
            text-transform: uppercase;
        }
        .hero-art-number {
            margin-top: .35rem;
            color: white;
            font-size: 2rem;
            font-weight: 720;
            letter-spacing: -.045em;
        }
        .hero-art-caption {
            margin-top: .2rem;
            color: #c5ddd0;
            font-size: .82rem;
        }
        .hero-svg { width: 100%; height: auto; margin-top: .8rem; }
        .hero-glow {
            animation: glow 3s ease-in-out infinite alternate;
        }
        .section-title {
            margin: 2.4rem 0 .25rem;
            color: var(--ink);
            font-size: 1.45rem;
            font-weight: 720;
            letter-spacing: -.035em;
        }
        .section-copy { margin: 0 0 1rem; color: var(--muted); }
        .feature-card, .surface-card {
            height: 100%;
            padding: 1.3rem 1.35rem;
            border: 1px solid var(--line);
            border-radius: 17px;
            background: var(--card);
            box-shadow: 0 7px 22px rgba(21, 52, 45, .04);
        }
        .feature-icon {
            display: grid;
            place-items: center;
            width: 2.55rem;
            height: 2.55rem;
            margin-bottom: .9rem;
            border-radius: 11px;
            color: var(--forest);
            background: #e5f3ea;
            font-size: 1.25rem;
            font-weight: 700;
        }
        .feature-title { margin: 0 0 .45rem; font-size: 1.04rem; font-weight: 720; }
        .feature-copy { margin: 0; color: var(--muted); font-size: .91rem; line-height: 1.55; }
        .workflow {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: .8rem;
        }
        .workflow-step {
            padding: 1rem;
            border: 1px solid var(--line);
            border-radius: 14px;
            background: rgba(255,255,255,.76);
        }
        .workflow-number { color: #478774; font-size: .72rem; font-weight: 800; letter-spacing: .12em; }
        .workflow-label { margin-top: .35rem; color: var(--ink); font-weight: 700; }
        .workflow-copy { margin-top: .3rem; color: var(--muted); font-size: .82rem; line-height: 1.5; }
        .status-pill {
            display: inline-flex;
            align-items: center;
            gap: .4rem;
            padding: .38rem .7rem;
            border: 1px solid rgba(202, 234, 212, .2);
            border-radius: 99px;
            color: #d9f3df;
            background: rgba(232, 255, 238, .08);
            font-size: .75rem;
            font-weight: 650;
        }
        .status-dot {
            width: .48rem;
            height: .48rem;
            border-radius: 50%;
            background: #9ce2ae;
            box-shadow: 0 0 0 4px rgba(156,226,174,.12);
        }
        .callout {
            padding: 1rem 1.1rem;
            border-left: 3px solid #8bbd92;
            border-radius: 0 12px 12px 0;
            color: #36554b;
            background: #eaf4ec;
            line-height: 1.6;
        }
        .disclaimer {
            margin-top: 2rem;
            padding: 1rem 1.15rem;
            border: 1px solid #ead9b8;
            border-radius: 13px;
            color: #6b552f;
            background: #fbf6eb;
            font-size: .88rem;
            line-height: 1.6;
        }
        .page-footer {
            margin-top: 3rem;
            padding-top: 1rem;
            border-top: 1px solid var(--line);
            color: var(--muted);
            font-size: .78rem;
        }
        @keyframes rise-in {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }
        @keyframes glow {
            from { opacity: .65; }
            to { opacity: 1; }
        }
        @media (max-width: 850px) {
            [data-testid="stHeader"] {
                height: 60px !important;
            }
            [data-testid="stToolbar"] {
                display: none !important;
            }
            [data-testid="stSidebar"] {
                display: none !important;
            }
            [data-testid="stSidebarHeader"],
            [data-testid="stBaseButton-headerNoPadding"] {
                display: none !important;
            }
            [data-testid="stNavigation"] { display: none !important; }
            .st-key-compact-navigation {
                display: block;
                margin-top: 1.25rem;
                margin-bottom: 1rem;
            }
            .st-key-compact-navigation [data-testid="stHorizontalBlock"] {
                display: grid !important;
                grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
                gap: .55rem !important;
            }
            .st-key-compact-navigation [data-testid="stColumn"] {
                width: 100% !important;
                min-width: 0 !important;
            }
            .st-key-compact-navigation [data-testid="stPageLink-NavLink"] {
                justify-content: center;
                min-height: 2.6rem;
                padding: .55rem .35rem;
                font-size: .82rem;
                text-align: center;
            }
            .hero-panel { grid-template-columns: 1fr; gap: 1.3rem; min-height: unset; }
            .hero-art { max-width: 640px; width: 100%; }
            .workflow { grid-template-columns: repeat(2, 1fr); }
        }
        @media (max-width: 560px) {
            [data-testid="stMainBlockContainer"] { padding-left: .9rem; padding-right: .9rem; }
            .hero-panel { padding: 1.5rem; border-radius: 20px; }
            .workflow { grid-template-columns: 1fr; }
        }
        @media (prefers-reduced-motion: reduce) {
            *, *::before, *::after {
                animation-duration: .01ms !important;
                animation-iteration-count: 1 !important;
                scroll-behavior: auto !important;
                transition-duration: .01ms !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_brand() -> None:
    st.markdown(
        """
        <div class="brand-lockup">
            <div class="brand-mark">F</div>
            <div>
                <div class="brand-name">FINSLEUTH</div>
                <div class="brand-subtitle">Filing intelligence</div>
            </div>
        </div>
        <div class="callout">
            Evidence-led research from public company filings.
        </div>
        <div style="height: 1rem"></div>
        <div class="status-pill" style="color:#315c4d;border-color:#cadfd1;background:#f5fbf6">
            <span class="status-dot"></span> SEC EDGAR data
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.sidebar.caption("Educational screening prototype · Human review required")


def render_page_header(eyebrow: str, title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="page-eyebrow">{escape_html(eyebrow)}</div>
        <h1 class="page-heading">{escape_html(title)}</h1>
        <p class="page-subtitle">{escape_html(subtitle)}</p>
        """,
        unsafe_allow_html=True,
    )


def render_section_title(title: str, description: str = "") -> None:
    description_html = (
        f'<p class="section-copy">{escape_html(description)}</p>' if description else ""
    )
    st.markdown(
        f'<h2 class="section-title">{escape_html(title)}</h2>{description_html}',
        unsafe_allow_html=True,
    )
