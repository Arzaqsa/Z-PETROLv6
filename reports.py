# reports.py - Z-PETROL v6 | Reports + Plots for PDF / Excel
# Used by all pages: Z1, Z2, ZPro, ESP, WellMind, FieldSense
import io
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors

def make_ipr_plot_png(q_arr, pwf_arr, q_test, pwf_test, title="IPR"):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(q_arr, pwf_arr, linewidth=2.5, color="#1E3A8A", label="IPR Vogel")
    if q_test and q_test > 0:
        ax.plot([q_test], [pwf_test], marker="D", markersize=9, color="#EF4444", label="Test Point")
    ax.set_xlabel("Q (bpd)"); ax.set_ylabel("Pwf (psi)")
    ax.set_title(title); ax.grid(True, alpha=0.3); ax.legend()
    buf = io.BytesIO(); fig.savefig(buf, format="png", dpi=150, bbox_inches="tight"); plt.close(fig); buf.seek(0)
    return buf

def make_nodal_plot_png(q_grid, p_inflow, p_vlp, q_nodal, pwf_nodal, title="Nodal"):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(q_grid, p_inflow, linewidth=2.5, color="#1E3A8A", label="IPR")
    ax.plot(q_grid, p_vlp, linewidth=2.5, color="#EF4444", label="VLP")
    if q_nodal and q_nodal > 0:
        ax.plot([q_nodal], [pwf_nodal], marker="*", markersize=14, color="#10B981", label=f"Operating {q_nodal:.0f}")
    ax.set_xlabel("Q (bpd)"); ax.set_ylabel("Pwf (psi)")
    ax.set_title(title); ax.grid(True, alpha=0.3); ax.legend()
    buf = io.BytesIO(); fig.savefig(buf, format="png", dpi=150, bbox_inches="tight"); plt.close(fig); buf.seek(0)
    return buf

def build_pdf_report(title, well, field, kpi_dict, df_table, plot_buf=None):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=15*mm, bottomMargin=15*mm)
    styles = getSampleStyleSheet()
    story = []
    story.append(Paragraph(f"<b>{title}</b>", styles["Title"]))
    story.append(Paragraph(f"Well: {well} | Field: {field} | Z-PETROL v6 | Eng. Arzaq Al-Tairy", styles["Normal"]))
    story.append(Spacer(1, 6*mm))
    # KPI Table
    kpi_data = [["Parameter", "Value"]] + [[str(k), str(v)] for k, v in kpi_dict.items()]
    t = Table(kpi_data, colWidths=[70*mm, 90*mm])
    t.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1E3A8A")), ("TEXTCOLOR", (0,0), (-1,0), colors.white), ("GRID", (0,0), (-1,-1), 0.5, colors.grey), ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#EFF6FF")])]))
    story.append(t); story.append(Spacer(1, 6*mm))
    if plot_buf is not None:
        story.append(RLImage(plot_buf, width=160*mm, height=100*mm)); story.append(Spacer(1, 6*mm))
    if df_table is not None and len(df_table) > 0:
        df_show = df_table.head(20).copy()
        header = [str(c) for c in df_show.columns]
        rows = [[f"{v:.0f}" if isinstance(v, (int, float, np.floating)) else str(v) for v in row] for row in df_show.values]
        t2 = Table([header] + rows)
        t2.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2563EB")), ("TEXTCOLOR", (0,0), (-1,0), colors.white), ("GRID", (0,0), (-1,-1), 0.5, colors.grey), ("FONTSIZE", (0,0), (-1,-1), 7)]))
        story.append(t2)
    story.append(Spacer(1, 6*mm))
    story.append(Paragraph("© 2026 Eng. Arzaq Al-Tairy | Z-PETROL v6 | Method: Darcy + Vogel PROSPER, Core: core_physics.py", styles["Normal"]))
    doc.build(story); buf.seek(0)
    return buf

def build_excel_report(df_dict):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for name, df in df_dict.items():
            df.to_excel(w, sheet_name=str(name)[:31], index=False)
    buf.seek(0)
    return buf
