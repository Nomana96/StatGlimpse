"""
theme.py
--------
Design tokens and CSS injection for the BI Platform Streamlit app.
"""

import streamlit as st


TOKENS = {
    "paper": "#F7F8FA",
    "panel": "#FFFFFF",
    "ink": "#10182B",
    "slate": "#5B6478",
    "signal": "#0F8B8D",
    "amber": "#E2A33D",
    "coral": "#D9534F",
    "line": "#E3E6EC",
}


FONT_CSS_IMPORT = (
    "https://fonts.googleapis.com/css2?"
    "family=IBM+Plex+Sans:wght@400;500;600;700&"
    "family=IBM+Plex+Mono:wght@400;500;600&display=swap"
)


def inject_custom_css():

    css = f"""
    <link href="{FONT_CSS_IMPORT}" rel="stylesheet">

    <style>

    :root {{
        --paper: {TOKENS['paper']};
        --panel: {TOKENS['panel']};
        --ink: {TOKENS['ink']};
        --slate: {TOKENS['slate']};
        --signal: {TOKENS['signal']};
        --amber: {TOKENS['amber']};
        --coral: {TOKENS['coral']};
        --line: {TOKENS['line']};
    }}


    /* ---------------- Main Application ---------------- */

    .stApp {{
        background-color: var(--paper);
        font-family: 'IBM Plex Sans', sans-serif;
        color: var(--ink);
    }}



    /* ---------------- Sidebar ---------------- */

    section[data-testid="stSidebar"] {{
        background-color: var(--ink);
    }}


    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] label {{
        color: #E7E9F0 !important;
    }}


    /* CSV uploader */

    section[data-testid="stSidebar"] [data-testid="stFileUploader"] {{
        background-color: transparent;
    }}


    section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] {{
        background-color: white !important;
        border-radius: 8px;
        border: 1px solid var(--line);
    }}


    section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] span {{
        color: var(--ink) !important;
    }}


    section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button {{
        background-color: var(--signal) !important;
        color: white !important;
        border-radius: 6px;
        border: none;
        font-weight: 600;
    }}


    section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button:hover {{
        background-color: #0C7274 !important;
    }}


    section[data-testid="stSidebar"] [data-testid="stFileUploaderFile"] {{
        background-color: white;
        border-radius: 6px;
    }}


    section[data-testid="stSidebar"] [data-testid="stFileUploaderFile"] span {{
        color: var(--ink) !important;
    }}



    /* ---------------- Headings ---------------- */

    h1, h2, h3, h4 {{
        font-family:'IBM Plex Sans', sans-serif;
        font-weight:600;
        color:var(--ink);
    }}



    /* ---------------- Section Divider ---------------- */

    .signal-divider {{
        display:flex;
        align-items:center;
        gap:8px;
        margin:25px 0 15px 0;
    }}


    .signal-divider .tick {{
        width:4px;
        height:18px;
        background:var(--signal);
        border-radius:2px;
    }}


    .signal-divider .label {{
        font-family:'IBM Plex Mono', monospace;
        font-size:12px;
        color:var(--slate);
        letter-spacing:1px;
    }}


    .signal-divider .rule {{
        flex:1;
        height:1px;
        background:var(--line);
    }}



    /* ---------------- KPI Cards ---------------- */

    .kpi-card {{
        background:white;
        border:1px solid var(--line);
        border-left:4px solid var(--signal);
        border-radius:8px;
        padding:16px;
        height:100%;
    }}


    .kpi-card.warning {{
        border-left-color:var(--amber);
    }}


    .kpi-card.negative {{
        border-left-color:var(--coral);
    }}


    .kpi-label {{
        font-family:'IBM Plex Mono', monospace;
        font-size:12px;
        color:var(--slate);
        text-transform:uppercase;
        letter-spacing:1px;
    }}


    .kpi-value {{
        font-family:'IBM Plex Mono', monospace;
        font-size:26px;
        font-weight:600;
        color:var(--ink);
    }}



    /* ---------------- Executive Summary ---------------- */

    .exec-summary {{
        background:var(--ink);
        color:white;
        padding:25px;
        border-radius:10px;
        border-left:5px solid var(--signal);
    }}


    .exec-summary h4 {{
        color:white;
    }}


    .exec-summary p {{
        color:#CED3DD;
        line-height:1.6;
    }}



    /* ---------------- Panels ---------------- */

    .bi-panel {{
        background:white;
        border:1px solid var(--line);
        border-radius:8px;
        padding:20px;
    }}



    /* ---------------- Tables ---------------- */

    [data-testid="stDataFrame"] {{
        border:1px solid var(--line);
        border-radius:8px;
    }}



    /* ---------------- Download Buttons ---------------- */

    .stDownloadButton button {{
        background-color:var(--signal);
        color:white;
        border-radius:6px;
        border:none;
        font-weight:600;
    }}


    .stDownloadButton button:hover {{
        background-color:#0C7274;
    }}


    </style>
    """

    st.markdown(
        css,
        unsafe_allow_html=True
    )