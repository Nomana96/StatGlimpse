"""
theme.py
--------
Design tokens and CSS injection for the BI Platform Streamlit app.
"""

import streamlit as st


TOKENS = {
    "paper": "#F3F0E7",
    "panel": "#FFFEFA",
    "ink": "#182720",
    "slate": "#59665E",
    "signal": "#15745E",
    "amber": "#E7A23B",
    "coral": "#D8563F",
    "line": "#D9D5C9",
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


    /* ---------------- Field Notes Refresh ---------------- */

    .stApp {{
        background-color: var(--paper);
        background-image:
            linear-gradient(rgba(24, 39, 32, 0.035) 1px, transparent 1px),
            linear-gradient(90deg, rgba(24, 39, 32, 0.035) 1px, transparent 1px);
        background-size: 34px 34px;
    }}

    div[data-testid="stAppViewContainer"] .main .block-container {{
        max-width: 1440px;
        padding-top: 2rem;
        padding-bottom: 4rem;
    }}

    section[data-testid="stSidebar"] {{
        background: #182720;
        border-right: 1px solid rgba(255, 255, 255, 0.12);
    }}

    section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] {{
        border-radius: 4px;
        border-color: #D9D5C9;
    }}

    section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button {{
        background-color: #D8563F !important;
        border-radius: 3px;
    }}

    .report-masthead {{
        display: flex;
        align-items: stretch;
        justify-content: space-between;
        gap: 28px;
        min-height: 184px;
        margin: 0 0 22px 0;
        padding: 26px 32px;
        overflow: hidden;
        color: #F7F5EE;
        background: #182720;
        border-top: 7px solid #D8563F;
        box-shadow: 0 10px 24px rgba(24, 39, 32, 0.12);
    }}

    .masthead-brand {{
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        min-width: 0;
    }}

    .masthead-index,
    .masthead-label,
    .masthead-dataset small {{
        color: #E7A23B;
        font-family: 'IBM Plex Mono', monospace;
        font-size: 11px;
        line-height: 1.5;
        letter-spacing: 0.08em;
    }}

    .masthead-brand h1 {{
        margin: 12px 0 0 0;
        color: #F7F5EE;
        font-size: 42px;
        font-weight: 600;
        line-height: 1.08;
    }}

    .masthead-brand p {{
        margin: 8px 0 0 2px;
        color: #AFC0B4;
        font-family: 'IBM Plex Mono', monospace;
        font-size: 11px;
    }}

    .masthead-dataset {{
        display: flex;
        flex: 0 1 43%;
        flex-direction: column;
        justify-content: center;
        gap: 8px;
        min-width: 0;
        padding-left: 26px;
        border-left: 1px solid rgba(247, 245, 238, 0.24);
    }}

    .masthead-dataset strong {{
        overflow-wrap: anywhere;
        color: #F7F5EE;
        font-size: 19px;
        font-weight: 500;
        line-height: 1.3;
    }}

    .masthead-dataset small i {{
        padding: 0 5px;
        color: #D8563F;
        font-style: normal;
    }}

    .signal-divider {{
        gap: 10px;
        margin: 24px 0 14px;
    }}

    .signal-divider .tick {{
        width: 5px;
        height: 20px;
        border-radius: 0;
        background: #D8563F;
    }}

    .signal-divider .label {{
        color: #59665E;
        font-size: 11px;
        letter-spacing: 0.08em;
    }}

    .signal-divider .rule {{
        background: #C9C4B7;
    }}

    .quality-feature {{
        display: flex;
        min-height: 242px;
        flex-direction: column;
        justify-content: space-between;
        box-sizing: border-box;
        padding: 22px 24px;
        color: #F7F5EE;
        background: #15745E;
        border-radius: 4px;
        border-bottom: 6px solid #E7A23B;
    }}

    .quality-feature.review {{
        background: #A94734;
        border-bottom-color: #E7A23B;
    }}

    .quality-feature-top {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        color: rgba(247, 245, 238, 0.8);
        font-family: 'IBM Plex Mono', monospace;
        font-size: 10px;
        letter-spacing: 0.08em;
    }}

    .quality-feature-mark {{
        color: #E7A23B;
        font-size: 14px;
    }}

    .quality-feature-score {{
        display: flex;
        align-items: baseline;
        gap: 7px;
        margin-top: 18px;
        white-space: nowrap;
    }}

    .quality-feature-score strong {{
        color: #F7F5EE;
        font-family: 'IBM Plex Mono', monospace;
        font-size: 52px;
        font-weight: 600;
        line-height: 1;
    }}

    .quality-feature-score span {{
        color: rgba(247, 245, 238, 0.76);
        font-family: 'IBM Plex Mono', monospace;
        font-size: 14px;
    }}

    .quality-feature-rating {{
        margin-top: 9px;
        color: #F7F5EE;
        font-size: 15px;
        font-weight: 600;
    }}

    .quality-feature-rule {{
        height: 1px;
        margin: 15px 0 9px;
        background: rgba(247, 245, 238, 0.28);
    }}

    .quality-feature small {{
        color: rgba(247, 245, 238, 0.78);
        font-size: 11px;
    }}

    .kpi-card {{
        display: flex;
        min-height: 100px;
        flex-direction: column;
        justify-content: space-between;
        box-sizing: border-box;
        padding: 15px 17px;
        background: rgba(255, 254, 250, 0.96);
        border: 1px solid #D9D5C9;
        border-left: 4px solid #15745E;
        border-radius: 4px;
        box-shadow: 0 5px 14px rgba(24, 39, 32, 0.05);
    }}

    .kpi-card.warning {{
        border-left-color: #D8563F;
    }}

    .kpi-label {{
        font-size: 10px;
        letter-spacing: 0.08em;
    }}

    .kpi-value {{
        font-size: 25px;
        line-height: 1.2;
        white-space: nowrap;
    }}

    .exec-summary {{
        padding: 22px 25px;
        background: #182720;
        border: 1px solid rgba(24, 39, 32, 0.12);
        border-left: 6px solid #D8563F;
        border-radius: 4px;
    }}

    .exec-summary h4 {{
        color: #F7F5EE;
    }}

    .exec-summary p {{
        color: #D4DED5;
    }}

    [data-testid="stTabs"] [role="tablist"] {{
        gap: 7px;
        border-bottom: 1px solid #C9C4B7;
    }}

    [data-testid="stTabs"] button[role="tab"] {{
        color: #59665E;
        font-weight: 500;
    }}

    [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {{
        color: #182720;
        border-bottom-color: #D8563F;
    }}

    [data-testid="stDataFrame"] {{
        border: 1px solid #D9D5C9;
        border-radius: 4px;
    }}

    .stDownloadButton button {{
        background-color: #15745E;
        border-radius: 3px;
    }}

    .stDownloadButton button:hover {{
        background-color: #105D4C;
    }}

    @media (max-width: 760px) {{
        div[data-testid="stAppViewContainer"] .main .block-container {{
            padding: 1rem 1rem 3rem;
        }}

        .report-masthead {{
            min-height: 0;
            flex-direction: column;
            gap: 20px;
            padding: 21px 20px;
        }}

        .masthead-brand h1 {{
            font-size: 34px;
        }}

        .masthead-dataset {{
            flex-basis: auto;
            padding: 14px 0 0;
            border-top: 1px solid rgba(247, 245, 238, 0.24);
            border-left: 0;
        }}

        .quality-feature {{
            min-height: 195px;
            padding: 18px;
        }}

        .quality-feature-score strong {{
            font-size: 44px;
        }}

        .kpi-card {{
            min-height: 92px;
            padding: 13px;
        }}

        .kpi-value {{
            font-size: 22px;
        }}
    }}


    </style>
    """

    st.markdown(
        css,
        unsafe_allow_html=True
    )