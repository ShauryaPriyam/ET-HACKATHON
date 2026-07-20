from __future__ import annotations

import streamlit as st

# ---------------------------------------------------------------------------
# Design tokens
#
# The subject is an operations console for tracking geopolitical shocks to
# India's crude oil supply chain — chokepoints, tankers, reserves, reroutes.
# That's a monitoring-room brief, not a report brief, so the palette leans
# into dark instrument-panel ink with a single oil-amber signal color and a
# monospace "telemetry" face for anything that reads like data: labels,
# coordinates, status, timestamps. Display type is a tight geometric grotesk;
# body copy stays in a plain humanist sans so long narrative text stays easy
# to read against the dark ground.
# ---------------------------------------------------------------------------

INK       = "#0a0e17"   # app background
PANEL     = "#111826"   # card / surface
PANEL_HI  = "#151d2e"   # slightly raised surface (hover, sidebar)
LINE      = "#232d40"   # hairline borders
TEXT      = "#e7ecf4"   # primary text
MUTED     = "#8d99b0"   # secondary text
FAINT     = "#5b6579"   # tertiary / disabled text
AMBER     = "#f2a341"   # signal accent — oil / attention
AMBER_DIM = "#8a5f24"   # amber used for borders/dim states
TEAL      = "#38d6ab"   # nominal / safe
RED       = "#ef5a5a"   # risk / disrupted

CLASSIC_UI_CSS = f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500;600&display=swap');

    :root {{
        --ink: {INK};
        --panel: {PANEL};
        --panel-hi: {PANEL_HI};
        --line: {LINE};
        --text: {TEXT};
        --muted: {MUTED};
        --faint: {FAINT};
        --amber: {AMBER};
        --amber-dim: {AMBER_DIM};
        --teal: {TEAL};
        --red: {RED};
        --radius-sm: 3px;
        --radius-md: 4px;
        --radius-lg: 8px;
        --space-xs: 0.5rem;
        --space-sm: 0.75rem;
        --space-md: 0.85rem;
        --space-lg: 1rem;
        --space-xl: 1.5rem;
    }}

    .stApp {{
        background: radial-gradient(1200px 600px at 12% -10%, #101a2c 0%, {INK} 55%), {INK};
        color: var(--text);
        font-family: 'Inter', -apple-system, sans-serif;
    }}

    .stApp, .stApp p, .stApp span, .stApp li, .stApp div, .stApp label, .stApp a,
    .stApp textarea, .stApp input, .stApp select {{
        color: var(--text) !important;
    }}

    .block-container {{
        padding-top: 1.1rem;
        padding-bottom: 2.5rem;
        max-width: 1360px;
    }}

    h1, h2, h3, h4, h5, h6 {{
        font-family: 'Space Grotesk', sans-serif;
        color: var(--text) !important;
        letter-spacing: -0.01em;
    }}

    .stMarkdown p, .stMarkdown li, .stCaption, .stText,
    .stRadio label, .stSelectbox label, .stTextInput label, .stTextArea label {{
        color: var(--muted) !important;
    }}
    .stApp [data-testid="stMarkdownContainer"] * {{ color: var(--text); }}

    /* ---------------- Sidebar / control rail ---------------- */
    .stSidebar, [data-testid="stSidebar"] {{
        background: var(--panel);
        border-right: 1px solid var(--line);
    }}
    [data-testid="stSidebar"] > div:first-child {{
        padding: 1.25rem 1rem;
    }}
    [data-testid="stSidebar"] .stMarkdown h3 {{
        font-family: 'IBM Plex Mono', monospace;
        font-size: 0.72rem;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        color: var(--amber) !important;
        border-bottom: 1px solid var(--line);
        padding-bottom: 0.5rem;
        margin-top: 0.6rem;
    }}

    /* ---------------- Hero ---------------- */
    .hero {{
        position: relative;
        background: linear-gradient(135deg, #0e1524 0%, #131c30 60%, #101a2c 100%);
        border: 1px solid var(--line);
        border-radius: 4px;
        padding: 1.4rem 1.6rem;
        margin-bottom: 1.5rem;
        overflow: hidden;
    }}
    .hero::before {{
        content: "";
        position: absolute;
        top: -40%;
        right: -10%;
        width: 480px;
        height: 480px;
        background: conic-gradient(from 90deg, transparent 0deg, rgba(242,163,65,0.10) 25deg, transparent 70deg, transparent 360deg);
        animation: sweep 6s linear infinite;
        pointer-events: none;
    }}
    @keyframes sweep {{
        from {{ transform: rotate(0deg); }}
        to {{ transform: rotate(360deg); }}
    }}
    @media (prefers-reduced-motion: reduce) {{
        .hero::before {{ animation: none; }}
    }}
    .hero-kicker {{
        display: flex;
        align-items: center;
        gap: 0.5rem;
        font-family: 'IBM Plex Mono', monospace;
        text-transform: uppercase;
        letter-spacing: 0.16em;
        font-size: 0.7rem;
        color: var(--amber);
        margin-bottom: 0.55rem;
        position: relative;
        z-index: 1;
    }}
    .live-dot {{
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: var(--teal);
        box-shadow: 0 0 0 0 rgba(56, 214, 171, 0.6);
        animation: pulse 1.8s ease-out infinite;
        display: inline-block;
    }}
    @keyframes pulse {{
        0%   {{ box-shadow: 0 0 0 0 rgba(56, 214, 171, 0.55); }}
        70%  {{ box-shadow: 0 0 0 8px rgba(56, 214, 171, 0); }}
        100% {{ box-shadow: 0 0 0 0 rgba(56, 214, 171, 0); }}
    }}
    .hero-title {{
        font-family: 'Space Grotesk', sans-serif;
        font-size: 2.4rem;
        line-height: 1.08;
        font-weight: 700;
        color: var(--text) !important;
        margin-bottom: 0.4rem;
        position: relative;
        z-index: 1;
    }}
    .hero-subtitle {{
        font-size: 0.97rem;
        color: var(--muted) !important;
        max-width: 900px;
        line-height: 1.55;
        position: relative;
        z-index: 1;
    }}

    /* ---------------- Status bar / summary cards ---------------- */
    .top-statusbar {{
        display: grid;
        grid-template-columns: 1.1fr 1fr 1.35fr;
        gap: 0.75rem;
        margin: 0.9rem 0 1.75rem 0;
    }}
    .top-status-item, .summary-card {{
        background: var(--panel);
        border: 1px solid var(--line);
        border-left: 2px solid var(--amber-dim);
        border-radius: 3px;
        padding: 0.85rem 1rem;
        transition: border-left-color 0.15s ease;
    }}
    .top-status-item:hover, .summary-card:hover {{
        border-left-color: var(--amber);
    }}
    .top-status-label, .summary-label {{
        font-family: 'IBM Plex Mono', monospace;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        font-size: 0.66rem;
        color: var(--faint) !important;
        margin-bottom: 0.4rem;
    }}
    .top-status-label {{
        color: rgba(91, 101, 121, 0.75) !important;
    }}
    .top-status-value, .summary-value {{
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1rem;
        color: var(--text) !important;
        font-weight: 600;
        margin-bottom: 0.2rem;
    }}
    .top-status-note, .summary-note {{
        font-size: 0.83rem;
        color: var(--muted) !important;
        line-height: 1.4;
    }}
    .summary-card.tone-done {{
        border-left-color: var(--teal);
    }}
    .summary-card.tone-done .summary-label {{
        color: var(--teal) !important;
    }}
    .summary-card.tone-current {{
        border-left-color: var(--amber);
    }}
    .summary-card.tone-current .summary-label {{
        color: var(--amber) !important;
    }}
    .summary-card.tone-pending {{
        border-left-color: var(--faint);
    }}
    .summary-card.tone-pending .summary-label {{
        color: var(--faint) !important;
    }}
    .summary-strip {{
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 0.75rem;
        margin: 0.9rem 0 1rem 0;
    }}
    .summary-strip .summary-card {{ min-height: 94px; }}

    /* ---------------- Section titles ---------------- */
    .section-title {{
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.08rem;
        font-weight: 600;
        color: var(--text) !important;
        margin-bottom: 0.15rem;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }}
    .section-title::before {{
        content: "";
        width: 3px;
        height: 1rem;
        background: var(--amber);
        display: inline-block;
        border-radius: 1px;
    }}
    .section-note {{
        color: var(--muted) !important;
        margin-bottom: 0.75rem;
        font-size: 0.88rem;
        margin-left: 0.85rem;
    }}

    /* ---------------- Map / corridor cards ---------------- */
    .map-card {{
        background: var(--panel);
        border: 1px solid var(--line);
        border-radius: var(--radius-md, 4px);
        padding: 0.75rem;
    }}
    .corridor-card {{
        background: var(--panel);
        border: 1px solid var(--line);
        border-radius: var(--radius-md, 4px);
        padding: 0.85rem 1rem;
    }}
    .corridor-card p, .corridor-card div {{
        margin-bottom: 0.5rem;
    }}
    iframe[data-testid="stIFrame"] {{
        border: 1px solid var(--line);
        border-radius: var(--radius-md, 4px);
        background: var(--panel);
    }}

    /* ---------------- Generic surfaces ---------------- */
    .stExpander {{
        background: var(--panel);
        border: 1px solid var(--line) !important;
        border-radius: 4px;
    }}
    [data-testid="stExpander"] summary {{
        color: var(--text) !important;
    }}

    [data-testid="stMetric"] {{
        background: var(--panel);
        border: 1px solid var(--line);
        border-radius: 3px;
        padding: 0.65rem 0.85rem;
    }}
    [data-testid="stMetricLabel"] {{
        color: var(--faint) !important;
        font-family: 'IBM Plex Mono', monospace;
        font-size: 0.72rem;
        text-transform: uppercase;
        letter-spacing: 0.08em;
    }}
    [data-testid="stMetricValue"] {{
        color: var(--text) !important;
        font-family: 'Space Grotesk', sans-serif;
        font-weight: 700;
    }}
    [data-testid="stMetricDelta"] {{ color: var(--teal) !important; }}

    /* ---------------- Tabs ---------------- */
    [data-baseweb="tab-list"] {{
        gap: 0.3rem;
        background: var(--panel);
        padding: 0.3rem;
        border-radius: 4px;
        border: 1px solid var(--line);
    }}
    [data-baseweb="tab"] {{
        background: transparent;
        border-radius: 3px;
        color: var(--muted) !important;
        font-family: 'IBM Plex Mono', monospace;
        font-size: 0.82rem;
        font-weight: 500;
    }}
    [data-baseweb="tab"]:hover {{ background: var(--panel-hi); color: var(--text) !important; }}
    [data-baseweb="tab"][aria-selected="true"] {{
        background: rgba(242, 163, 65, 0.12);
        color: var(--amber) !important;
    }}
    [data-baseweb="tab-highlight"] {{ background: var(--amber) !important; }}

    /* ---------------- Tables ---------------- */
    [data-testid="stDataFrame"] {{
        border: 1px solid var(--line);
        border-radius: 4px;
        overflow: hidden;
    }}

    /* ---------------- Alerts ---------------- */
    [data-testid="stAlert"] {{
        border-radius: 4px;
        border: 1px solid var(--line);
        background: var(--panel);
    }}

    /* ---------------- Buttons ---------------- */
    .stButton > button {{
        border-radius: 3px;
        border: 1px solid var(--amber-dim);
        background: transparent;
        color: var(--amber);
        font-family: 'IBM Plex Mono', monospace;
        font-size: 0.85rem;
        font-weight: 500;
        letter-spacing: 0.02em;
        transition: all 0.15s ease;
    }}
    .stButton > button:hover {{
        border-color: var(--amber);
        background: rgba(242, 163, 65, 0.1);
        color: var(--amber);
    }}
    .stButton > button[kind="primary"] {{
        background: var(--amber);
        color: #14100a;
        border-color: var(--amber);
        font-weight: 600;
    }}
    .stButton > button[kind="primary"]:hover {{
        background: #ffb654;
        border-color: #ffb654;
    }}

    /* ---------------- Inputs ---------------- */
    .stTextInput input, .stTextArea textarea, .stSelectbox [data-baseweb="select"] > div {{
        background: var(--panel) !important;
        border: 1px solid var(--line) !important;
        color: var(--text) !important;
        border-radius: 3px !important;
    }}

    hr {{ border-color: var(--line); }}
    footer, #MainMenu {{ visibility: hidden; }}

    /* ---------------- Responsive ---------------- */
    @media (max-width: 900px) {{
        .top-statusbar {{ grid-template-columns: 1fr; }}
        .summary-strip {{ grid-template-columns: 1fr; }}
        .hero-title {{ font-size: 1.5rem; }}
        .hero-subtitle {{ font-size: 0.9rem; }}
        .stHorizontalBlock {{ flex-direction: column; }}
        [data-testid="column"] {{ width: 100% !important; flex: 1 1 100% !important; }}
        .stButton > button {{ width: 100%; }}
    }}
</style>
"""


def inject_classic_ui() -> None:
    st.markdown(CLASSIC_UI_CSS, unsafe_allow_html=True)


def render_hero() -> None:
    st.markdown(
        """
        <div class="hero">
            <div class="hero-kicker"><span class="live-dot"></span> SIG-INTEL // ENERGY OPS CONSOLE</div>
            <div class="hero-title">Energy Supply Chain Resilience</div>
            <div class="hero-subtitle">
                A live instrument panel for signal extraction, corridor exposure mapping,
                disruption simulation, procurement rerouting, SPR support, and geospatial monitoring.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_title(title: str, note: str | None = None) -> None:
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)
    if note:
        st.markdown(f'<div class="section-note">{note}</div>', unsafe_allow_html=True)