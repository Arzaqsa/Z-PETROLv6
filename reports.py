# reports.py - Z-PETROL v7 | Professional Reports + Plots
# Used by all pages: Z1, Z2, ZPro, ESP, WellMind, FieldSense
# Two report types: Single-App Report + Integrated Full Report
import io
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image as RLImage, PageBreak, HRFlowable, KeepTogether
)
from reportlab.lib.colors import HexColor

# --- Brand ---
NAVY = HexColor("#0F172A")
BLUE = HexColor("#1E3A8A")
LIGHT_BLUE = HexColor("#EFF6FF")
GREY = HexColor("#64748B")
GREEN = HexColor("#166534")
RED = HexColor("#991B1B")
ORANGE = HexColor("#9A3412")

STYLES = getSampleStyleSheet()
TITLE_STYLE = ParagraphStyle("TitleCustom", parent=STYLES["Title"], fontSize=22, textColor=NAVY, alignment=TA_LEFT, spaceAfter=2*mm)
H1_STYLE = ParagraphStyle("H1", parent=STYLES["Heading1"], fontSize=14, textColor=BLUE, spaceBefore=6*mm, spaceAfter=3*mm, keepWithNext=True)
H2_STYLE = ParagraphStyle("H2", parent=STYLES["Heading2"], fontSize=11, textColor=NAVY, spaceBefore=4*mm, spaceAfter=2*mm)
BODY_STYLE = ParagraphStyle("Body", parent=STYLES["Normal"], fontSize=9, leading=13, textColor=HexColor("#334155"))
SMALL_STYLE = ParagraphStyle("Small", parent=STYLES["Normal"], fontSize=7.5, textColor=GREY, alignment=TA_CENTER)
WARN_STYLE = ParagraphStyle("Warn", parent=STYLES["Normal"], fontSize=9, leading=13, textColor=RED, backColor=HexColor("#FEE2E2"), borderPadding=(6,6,6))

# --- Footer / Header on every page ---
def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(GREY)
    canvas.drawString(15*mm, 12*mm, "Z-PETROL v7 | Integrated Well Performance System | Eng. Arzaq Al-Tairy | Ministry of Oil & Minerals - Yemen")
    canvas.drawRightString(195*mm, 12*mm, f"Page {doc.page}")
    canvas.setStrokeColor(HexColor("#E2E8F0"))
    canvas.line(15*mm, 15*mm, 195*mm, 15*mm)
    canvas.restoreState()

def _kpi_table(kpi_dict):
    data = [["Parameter", "Value", "Unit / Note"]]
    for k, v in kpi_dict.items():
        if isinstance(v, tuple):
            data.append([str(k), str(v[0]), str(v[1])])
        else:
            data.append([str(k), str(v), ""])
    t = Table(data, colWidths=[60*mm, 50*mm, 50*mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BLUE),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BLUE]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t

def _df_table(df_table, max_rows=25):
    if df_table is None or len(df_table) == 0:
        return None
    df_show = df_table.head(max_rows).copy()
    header = [str(c) for c in df_show.columns]
    rows = []
    for row in df_show.values:
        rows.append([f"{v:.2f}" if isinstance(v, (int, float, np.floating)) else str(v) for v in row])
    t = Table([header] + rows)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BLUE),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BLUE]),
    ]))
    return t

# --- Plots - Professional Style ---
def make_ipr_plot_png(q_arr, pwf_arr, q_test, pwf_test, Pr=None, Pb=None, title="IPR - Darcy + Vogel"):
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.plot(q_arr, pwf_arr, linewidth=2.6, color="#1E3A8A", label="IPR Curve")
    if Pr is not None:
        ax.axhline(Pr, color="#64748B", linestyle="--", linewidth=1.1, alpha=0.7, label=f"Pr = {Pr:.0f} psi")
    if Pb is not None:
        ax.axhline(Pb, color="#F59E0B", linestyle="--", linewidth=1.3, alpha=0.9, label=f"Pb = {Pb:.0f} psi (Bubble Point)")
    if q_test and q_test > 0:
        ax.plot([q_test], [pwf_test], marker="D", markersize=9, color="#EF4444", markeredgecolor="white", markeredgewidth=1.2, label=f"Test Point ({q_test:.0f}, {pwf_test:.0f})", zorder=5)
    ax.set_xlabel("Q (bbl/d)", fontsize=10)
    ax.set_ylabel("Pwf (psi)", fontsize=10)
    ax.set_title(title, fontsize=12, fontweight="bold", color="#0F172A", loc="left")
    ax.grid(True, alpha=0.25, linestyle="--")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    ax.legend(fontsize=8, loc="best", framealpha=0.95)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=180, bbox_inches="tight")
    plt.close(fig); buf.seek(0)
    return buf

def make_nodal_plot_png(q_grid, p_inflow, p_vlp, q_nodal, pwf_nodal, title="Nodal Analysis - IPR vs VLP"):
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.plot(q_grid, p_inflow, linewidth=2.6, color="#1E3A8A", label="IPR (Inflow)")
    ax.plot(q_grid, p_vlp, linewidth=2.6, color="#EF4444", label="VLP (Outflow)")
    if q_nodal and q_nodal > 0:
        ax.plot([q_nodal], [pwf_nodal], marker="*", markersize=16, color="#10B981", markeredgecolor="white", markeredgewidth=1.2, label=f"Operating Point: {q_nodal:.0f} bbl/d @ {pwf_nodal:.0f} psi", zorder=5)
    ax.set_xlabel("Q (bbl/d)", fontsize=10)
    ax.set_ylabel("Pwf (psi)", fontsize=10)
    ax.set_title(title, fontsize=12, fontweight="bold", color="#0F172A", loc="left")
    ax.grid(True, alpha=0.25, linestyle="--")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    ax.legend(fontsize=8, loc="best", framealpha=0.95)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=180, bbox_inches="tight")
    plt.close(fig); buf.seek(0)
    return buf

def make_generic_plot_png(x, y, xlabel, ylabel, title, color="#1E3A8A"):
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.plot(x, y, linewidth=2.6, color=color)
    ax.set_xlabel(xlabel, fontsize=10)
    ax.set_ylabel(ylabel, fontsize=10)
    ax.set_title(title, fontsize=12, fontweight="bold", color="#0F172A", loc="left")
    ax.grid(True, alpha=0.25, linestyle="--")
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=180, bbox_inches="tight")
    plt.close(fig); buf.seek(0)
    return buf

# --- Single-App Report ---
def build_pdf_report(title, well, field, kpi_dict, df_table, plot_buf=None, method_note=None, recommendation=None):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=15*mm, bottomMargin=18*mm, leftMargin=15*mm, rightMargin=15*mm,
                            title=f"Z-PETROL v7 - {title}", author="Eng. Arzaq Al-Tairy")
    story = []
    story.append(Paragraph("Z-PETROL v7", ParagraphStyle("Brand", parent=BODY_STYLE, fontSize=9, textColor=BLUE, fontName="Helvetica-Bold")))
    story.append(Paragraph(title, TITLE_STYLE))
    story.append(Paragraph(f"Well: <b>{well}</b> &nbsp;|&nbsp; Field: <b>{field}</b> &nbsp;|&nbsp; Engineer: Eng. Arzaq Al-Tairy", BODY_STYLE))
    story.append(HRFlowable(width="100%", thickness=1, color=HexColor("#E2E8F0"), spaceAfter=4*mm))
    if method_note:
        story.append(Paragraph(f"<b>Method:</b> {method_note}", BODY_STYLE))
        story.append(Spacer(1, 2*mm))
    story.append(Paragraph("Key Performance Indicators", H1_STYLE))
    story.append(_kpi_table(kpi_dict))
    if plot_buf is not None:
        story.append(Paragraph("Plot", H1_STYLE))
        story.append(RLImage(plot_buf, width=165*mm, height=105*mm))
    if df_table is not None and len(df_table) > 0:
        story.append(Paragraph("Data Table", H1_STYLE))
        t = _df_table(df_table)
        if t is not None:
            story.append(t)
    if recommendation:
        story.append(Paragraph("Recommendation", H1_STYLE))
        story.append(Paragraph(recommendation, WARN_STYLE if "CRITICAL" in recommendation or "WARN" in recommendation else BODY_STYLE))
    story.append(Spacer(1, 6*mm))
    story.append(Paragraph("Method: Darcy + Vogel (PROSPER Style) | PVT: Vasquez-Beggs + DAK | Core: core_physics.py | Report: reports.py", SMALL_STYLE))
    story.append(Paragraph("Contact: arzaq.altairy@gmail.com | Ministry of Oil & Minerals - Yemen | © 2026 Eng. Arzaq Al-Tairy", SMALL_STYLE))
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    buf.seek(0)
    return buf

# --- Integrated Full Report ---
def build_integrated_pdf_report(well, field, sections):
    # sections: list of dicts {title, kpi_dict, plot_buf, df_table, recommendation, method_note}
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=15*mm, bottomMargin=18*mm, leftMargin=15*mm, rightMargin=15*mm,
                            title=f"Z-PETROL v7 - Integrated Report - {well}", author="Eng. Arzaq Al-Tairy")
    story = []
    story.append(Paragraph("Z-PETROL v7", ParagraphStyle("Brand2", parent=BODY_STYLE, fontSize=9, textColor=BLUE, fontName="Helvetica-Bold")))
    story.append(Paragraph(f"Integrated Well Report - {well}", TITLE_STYLE))
    story.append(Paragraph(f"Well: <b>{well}</b> &nbsp;|&nbsp; Field: <b>{field}</b> &nbsp;|&nbsp; Engineer: Eng. Arzaq Al-Tairy", BODY_STYLE))
    story.append(Paragraph("Chain: Z1 IPR → Z2 Advanced IPR → ZPro Nodal → ZESP Design → WellMind Forecast → FieldSense Economics", BODY_STYLE))
    story.append(HRFlowable(width="100%", thickness=1, color=HexColor("#E2E8F0"), spaceAfter=4*mm))
    for i, sec in enumerate(sections, start=1):
        story.append(Paragraph(f"{i}. {sec.get('title','Section')}", H1_STYLE))
        if sec.get('method_note'):
            story.append(Paragraph(f"<b>Method:</b> {sec['method_note']}", BODY_STYLE))
        if sec.get('kpi_dict'):
            story.append(Spacer(1, 2*mm))
            story.append(_kpi_table(sec['kpi_dict']))
        if sec.get('plot_buf') is not None:
            story.append(Spacer(1, 3*mm))
            story.append(RLImage(sec['plot_buf'], width=165*mm, height=105*mm))
        if sec.get('df_table') is not None and len(sec['df_table']) > 0:
            t = _df_table(sec['df_table'], max_rows=15)
            if t is not None:
                story.append(Spacer(1, 3*mm))
                story.append(t)
        if sec.get('recommendation'):
            story.append(Spacer(1, 2*mm))
            story.append(Paragraph(sec['recommendation'], BODY_STYLE))
        if i < len(sections):
            story.append(PageBreak())
    story.append(Paragraph("End of Integrated Report | Method: Darcy + Vogel (PROSPER Style) | Core: core_physics.py", SMALL_STYLE))
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    buf.seek(0)
    return buf

def build_excel_report(df_dict):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for name, df in df_dict.items():
            sheet = str(name)[:31]
            df.to_excel(w, sheet_name=sheet, index=False)
            ws = w.sheets[sheet]
            # Header style + freeze
            for cell in ws[1]:
                cell.fill = pd.io.excel.ExcelWriter  # placeholder, replaced below
            ws.freeze_panes = "A2"
            ws.sheet_properties.pageSetUpPr.fitToPage = True
    # Apply header fill correctly with openpyxl
    buf.seek(0)
    # Re-open to style headers (simple, safe)
    from openpyxl import load_workbook
    from openpyxl.styles import PatternFill, Font
    wb = load_workbook(buf)
    header_fill = PatternFill("solid", fgColor="1E3A8A")
    header_font = Font(color="FFFFFF", bold=True, size=10)
    for ws in wb.worksheets:
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
        ws.sheet_properties.pageSetUpPr.fitToPage = True
    out = io.BytesIO()
    wb.save(out)
    out.seek(0)
    return out
