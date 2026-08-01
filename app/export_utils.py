"""
export_utils.py
----------------
Turns the dashboard's executive summary + stats + charts into a
downloadable HTML report, and (optionally) a PDF via WeasyPrint.

Install for PDF support:
    pip install weasyprint

WeasyPrint needs system libraries (Pango/Cairo). If it's not available in
your deployment environment, the HTML download still works standalone —
it's a fully self-contained, styled HTML file that opens in any browser
and can be printed to PDF from there.
"""

from datetime import datetime
from typing import Sequence

REPORT_CSS = """
<style>
  body { font-family: 'IBM Plex Sans', Arial, sans-serif; color: #10182B;
         margin: 40px; background: #F7F8FA; }
  h1 { font-size: 22px; margin-bottom: 2px; }
  .meta { color: #5B6478; font-size: 12px; margin-bottom: 28px; }
  h2 { font-size: 14px; text-transform: uppercase; letter-spacing: 0.08em;
       color: #5B6478; border-left: 4px solid #0F8B8D; padding-left: 8px;
       margin-top: 30px; }
  table { width: 100%; border-collapse: collapse; margin-top: 10px; }
  th, td { text-align: left; padding: 6px 10px; border-bottom: 1px solid #E3E6EC;
           font-size: 12px; font-family: 'IBM Plex Mono', monospace; }
  th { color: #5B6478; font-weight: 600; text-transform: uppercase; font-size: 10px; }
  .kpi-strip { display: flex; gap: 14px; margin-top: 10px; }
  .kpi { border: 1px solid #E3E6EC; border-left: 4px solid #0F8B8D; border-radius: 6px;
         padding: 10px 14px; flex: 1; }
  .kpi .label { font-size: 10px; text-transform: uppercase; color: #5B6478;
                font-family: 'IBM Plex Mono', monospace; }
  .kpi .value { font-size: 20px; font-weight: 600; font-family: 'IBM Plex Mono', monospace; }
  .summary { background: #10182B; color: #E7E9F0; border-radius: 8px; padding: 18px 20px;
             border-left: 4px solid #0F8B8D; }
  .summary p { margin: 6px 0; font-size: 13px; line-height: 1.5; color: #C9CEDA; }
</style>
"""


def build_html_report(
    dataset_name: str,
    kpis: Sequence[dict],
    summary_points: Sequence[str],
    stats_df,
    chart_images_base64: Sequence[str] = (),
) -> str:
    """
    kpis: [{"label": str, "value": str}, ...]
    stats_df: pandas DataFrame (already formatted for display)
    chart_images_base64: list of base64 PNG strings (e.g. from
        fig.to_image(format="png") for Plotly, base64-encoded) to embed
        directly so the report is self-contained.
    """
    kpi_html = "".join(
        f'<div class="kpi"><div class="label">{k["label"]}</div>'
        f'<div class="value">{k["value"]}</div></div>'
        for k in kpis
    )
    summary_html = "".join(f"<p>&bull;&nbsp; {p}</p>" for p in summary_points)
    table_html = stats_df.to_html(index=False, border=0)
    charts_html = "".join(
        f'<img src="data:image/png;base64,{img}" style="width:100%;margin-top:14px;'
        f'border:1px solid #E3E6EC;border-radius:6px;" />'
        for img in chart_images_base64
    )

    generated = datetime.now().strftime("%B %d, %Y at %H:%M")

    return f"""
    <html><head><meta charset="utf-8">{REPORT_CSS}</head>
    <body>
        <h1>{dataset_name} — Analysis Report</h1>
        <div class="meta">Generated {generated}</div>

        <h2>Key Metrics</h2>
        <div class="kpi-strip">{kpi_html}</div>

        <h2>Executive Summary</h2>
        <div class="summary">{summary_html}</div>

        <h2>Statistics</h2>
        {table_html}

        {"<h2>Visualizations</h2>" + charts_html if charts_html else ""}
    </body></html>
    """


def html_report_to_pdf_bytes(html_str: str) -> bytes:
    """Converts the HTML report to PDF bytes using WeasyPrint.
    Raises ImportError with a clear message if WeasyPrint isn't installed."""
    try:
        from weasyprint import HTML
    except ImportError as e:
        raise ImportError(
            "PDF export requires WeasyPrint. Install with: pip install weasyprint "
            "(and its system dependencies — see https://doc.courtbouillon.org/weasyprint/stable/first_steps.html)"
        ) from e
    return HTML(string=html_str).write_pdf()
