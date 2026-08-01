"""
ui_components.py
-----------------
Reusable presentation-layer building blocks for the BI Platform dashboard.
These functions take plain Python values (numbers, dicts, DataFrames) —
they know nothing about data_processing / statistics_engine internals, so
you can call them from streamlit_app.py after your pipeline modules have
already produced results.
"""

from __future__ import annotations
import html
from typing import Optional, Sequence

import pandas as pd
import streamlit as st


# ---------------------------------------------------------------------------
# Section divider — the "signal tick" motif used to open every section
# ---------------------------------------------------------------------------
def section_header(label: str) -> None:
    st.markdown(
        f"""
        <div class="signal-divider">
            <div class="tick"></div>
            <div class="label">{html.escape(label)}</div>
            <div class="rule"></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# KPI cards
# ---------------------------------------------------------------------------
def kpi_card(
    label: str,
    value: str,
    delta: Optional[str] = None,
    delta_direction: str = "flat",  # "up" | "down" | "flat"
    status: str = "normal",  # "normal" | "warning" | "negative"
) -> str:
    """Returns the HTML string for a single KPI card (used internally by kpi_row)."""
    status_class = "" if status == "normal" else status
    delta_html = ""
    if delta:
        delta_html = f'<div class="kpi-delta {delta_direction}">{html.escape(delta)}</div>'

    return f"""
    <div class="kpi-card {status_class}">
        <div class="kpi-label">{html.escape(label)}</div>
        <div class="kpi-value">{html.escape(value)}</div>
        {delta_html}
    </div>
    """


def kpi_row(cards: Sequence[dict]) -> None:
    """
    Renders a responsive row of KPI cards.

    cards: list of dicts, each with keys:
        label (str), value (str), delta (str, optional),
        delta_direction ("up"|"down"|"flat", optional),
        status ("normal"|"warning"|"negative", optional)

    Example:
        kpi_row([
            {"label": "Rows", "value": f"{n_rows:,}"},
            {"label": "Missing Values", "value": f"{pct_missing:.1f}%",
             "status": "warning" if pct_missing > 5 else "normal"},
            {"label": "Duplicate Rows", "value": f"{n_dupes:,}",
             "delta": f"{dupe_pct:.1f}% of dataset", "delta_direction": "down"},
            {"label": "Data Quality Score", "value": f"{score}/100",
             "status": "negative" if score < 60 else "normal"},
        ])
    """
    cols = st.columns(len(cards))
    for col, card in zip(cols, cards):
        with col:
            st.markdown(
                kpi_card(
                    label=card["label"],
                    value=card["value"],
                    delta=card.get("delta"),
                    delta_direction=card.get("delta_direction", "flat"),
                    status=card.get("status", "normal"),
                ),
                unsafe_allow_html=True,
            )


# ---------------------------------------------------------------------------
# Executive summary panel
# ---------------------------------------------------------------------------
def executive_summary(title: str, bullet_points: Sequence[str]) -> None:
    """Dark narrative panel for the auto-generated insights summary."""
    items = "".join(f"<p>&bull;&nbsp; {html.escape(p)}</p>" for p in bullet_points)
    st.markdown(
        f"""
        <div class="exec-summary">
            <h4>{html.escape(title)}</h4>
            {items}
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Status badges (for data quality flags, validation results, etc.)
# ---------------------------------------------------------------------------
def badge(text: str, level: str = "good") -> str:
    """level: 'good' | 'warn' | 'bad'. Returns inline HTML — embed in markdown/tables."""
    return f'<span class="badge {level}">{html.escape(text)}</span>'


# ---------------------------------------------------------------------------
# Clean statistics table
# ---------------------------------------------------------------------------
def styled_stats_table(df: pd.DataFrame, caption: Optional[str] = None) -> None:
    """
    Renders a DataFrame of statistics with sensible formatting instead of
    st.write(dict). Expects columns like: column, dtype, missing_pct, mean,
    std, min, max, etc. Numeric columns are auto-formatted; missing_pct gets
    a colored badge.
    """
    display_df = df.copy()

    if "missing_pct" in display_df.columns:
        display_df["missing_pct"] = display_df["missing_pct"].apply(
            lambda v: f"{v:.1f}%"
        )

    numeric_cols = display_df.select_dtypes(include="number").columns
    for col in numeric_cols:
        display_df[col] = display_df[col].apply(
            lambda v: f"{v:,.2f}" if pd.notnull(v) else "—"
        )

    if caption:
        st.caption(caption)

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
    )


# ---------------------------------------------------------------------------
# Chart container — consistent framing for Plotly/Matplotlib figures
# ---------------------------------------------------------------------------
def chart_container(title: str, subtitle: Optional[str] = None):
    """
    Context-manager-like helper: call, then render your chart inside the
    `with` block using st.plotly_chart / st.pyplot as usual.

    Usage:
        with chart_container("Revenue by Region", "Monthly totals, last 12mo"):
            st.plotly_chart(fig, use_container_width=True)
    """
    st.markdown('<div class="bi-panel">', unsafe_allow_html=True)
    st.markdown(f"**{html.escape(title)}**")
    if subtitle:
        st.caption(subtitle)
    return _PanelClose()


class _PanelClose:
    """Lets chart_container be used as `with chart_container(...):`."""

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        st.markdown("</div>", unsafe_allow_html=True)
        return False
