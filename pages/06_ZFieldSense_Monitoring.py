# pages/06_ZFieldSense_Monitoring.py - FieldSense v7 | Z-PETROL v7
# RULES:
# 1. PI from Z1 Chain (float). Q_nodal from ZPro Chain (float). No dicts.
# 2. Q_test is Read Only, NEVER overwritten.
# 3. Ps from Engineer, NOT from Logistic.
# 4. Pwf Live from Global, NOT hardcoded.
# 5. Gap reference = Vogel, NOT Darcy.
# 6. GFR from field data, NOT 4 fake. 0 = No Data.
# 7. Professional Layout: Header + Audit + KPI + Chart + Table + Report
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import darcy_pi, vogel_q, vogel_pwf, vogel_aof, tune_skin, pvt_at, validate_well_inputs, get_model_recommendation
from utils import check_password, sidebar_global_well, get_chain_pi, download_report

st.set_page_config(page_title="Z FieldSense - Monitoring | Z-PETROL v7", layout="wide", page_icon="📡")
if not check_password():
    st.stop()

active, GW, mode_chain = sidebar_global_well()
Pr = float(GW.get("Pr", 3200)); Pb = float(GW.get("Pb", 2500))
Q_test = float(GW.get("Q_test", 0) or 0); Pwf_test = float(GW.get("Pwf", Pr * 0.66) or Pr * 0.66)
GOR = float(GW.get("GOR", 800) or 800); API = float(GW.get("API", 35) or 35)
WC = float(GW.get("WC", 20) or 20); Depth = float(GW.get("Depth", 8000) or 8000)
field = str(GW.get("field", "Alif"))

# --- Validation ---
errs = validate_well_inputs(Pr, Pb, Q_test, Pwf_test, GOR, API, WC, Depth)
has_error = any(l == "ERROR" for l, _ in errs)

# --- Chain - FIXED: Floats, NOT dicts ---
chain_pi = get_chain_pi()
if chain_pi is not None and chain_pi > 0:
    PI_used = float(chain_pi)
    PI_source = "Z1 Tuned"
else:
    PI_used = float(GW.get("PI", 0.8))
    PI_source = "GW Manual (Z1 NOT run)"
S_tuned = float(st.session_state.get("chain_S_tuned", GW.get("S", 5.0)))
# Q_nodal from ZPro (float) - Old code used chain_nodal dict
Q_nodal_raw = st.session_state.get("chain_Q_nodal", None)
Q_nodal = float(Q_nodal_raw) if Q_nodal_raw is not None else float(Q_test)
model_name = get_model_recommendation(Pr, Pb) if get_model_recommendation else ""

# --- 1. HEADER ---
st.markdown(f"""
<div style="background: linear-gradient(135deg,#0F172A,#1E3A8A); padding:22px; border-radius:12px; color:white;">
  <div style="display:flex; justify-content:space-between; align-items:center;">
    <div>
      <h1 style="margin:0; font-size:28px;">Z FieldSense - Field Monitoring</h1>
      <p style="margin:6px 0 0 0; opacity:0.85; font-size:14px;">Well: {active} | Field: {field} | PI from Z1: {PI_used:.3f} | Q_test (Read Only): {Q_test:.0f} bpd</p>
    </div>
    <div style="text-align:right; font-size:13px; opacity:0.9;">
      <div>Z-PETROL v7</div>
      <div>Eng. Arzaq Al-Tairy</div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

# --- 2. AUDIT BAR ---
st.markdown(f"""
<div style="background:#F1F5F9; padding:10px 14px; border-radius:8px; border-left:4px solid #1E3A8A; font-size:13px; margin:12px 0;">
  <b>Source:</b> {mode_chain} &nbsp;|&nbsp; <b>PI Source:</b> {PI_source} &nbsp;|&nbsp; <b>Q_nodal:</b> {Q_nodal:.0f} bpd &nbsp;|&nbsp; <b>Model:</b> {model_name} &nbsp;|&nbsp; <b>Q_test:</b> {Q_test:.0f} bpd (Read Only) &nbsp;|&nbsp; <b>Version:</b> v7.0.0
</div>
""", unsafe_allow_html=True)

for level, msg in errs:
    if level == "ERROR":
        st.error(msg)
    elif level == "WARNING":
        st.warning(msg)
if has_error:
    st.stop()

with st.sidebar:
    st.header("Inputs - Engineer")
    T_res = st.number_input("T_res (F)", value=float(80.0 + Depth * 0.015), step=5.0, key="fs_Tres", help="From Depth gradient, editable.")
    gas_gravity = st.number_input("Gas Gravity", value=float(GW.get("gas_gravity", 0.75)), step=0.01, key="fs_gg")
    # Ps from engineer, NOT from Logistic
    Ps_input = st.number_input("Ps - Shut-in Pressure (psi) - Engineer Input", value=float(Pr), step=50.0, key="fs_Ps", help="Measured shut-in pressure. NOT calculated from Logistic.")
    # Pwf from Global, NOT hardcoded
    pwf_live = st.number_input("Pwf Live (psi)", value=float(Pwf_test), step=50.0, key="fs_pwf")
    q_live = st.number_input("Q Live (bpd)", value=float(Q_nodal), step=50.0, key="fs_q", help="Default = Q_nodal from ZPro. Change if you measured a new live rate.")
    re_rw = st.number_input("re/rw", value=float(GW.get("re_rw", 2000.0)), step=100.0, key="fs_rerw")
    kh_input = st.number_input("kh (md-ft)", value=float(GW.get("kh", 1500) or 1500), step=100.0, key="fs_kh")
    S_input = st.number_input("Skin S", value=float(S_tuned), step=0.5, key="fs_S")
    n_wells = st.number_input("Wells in Field (for GFR)", value=10, step=1, key="fs_nw")
    st.caption("By Arzaq Altairy")

# PVT from Core
pvt = pvt_at(pwf_live, T_res, API, gas_gravity, GOR)
Bo, mu_o = pvt["Bo"], pvt["mu_o"]
Rs_live = pvt["Rs"]

# PI Darcy from Core - with -0.75
PI_darcy = darcy_pi(kh_input, Bo, mu_o, re_rw, S_input)
AOF = vogel_aof(Pr, Pb, PI_used)
Q_expected_vogel = float(vogel_q(Pr, Pb, PI_used, pwf_live))
Q_expected_darcy = float(PI_darcy * max(Pr - pwf_live, 0))

# Gap - Vogel is the reference, NOT Darcy
gap = Q_expected_vogel - q_live
gap_pct = gap / Q_expected_vogel * 100 if Q_expected_vogel > 0 else 0
# Skin from live point - tune_skin, not factor
if q_live > 0 and pwf_live < Pr:
    PI_live, S_live, tune_status = tune_skin(Pr, Pb, kh_input, Bo, mu_o, re_rw, S_input, q_live, pwf_live)
else:
    PI_live, S_live, tune_status = PI_used, S_input, "NO_LIVE"

# Status
if gap_pct < 10: status, scolor = "NORMAL", "#10B981"
elif gap_pct < 25: status, scolor = "WARNING - Check", "#F59E0B"
else: status, scolor = "CRITICAL - Action", "#EF4444"

# --- 3. KPI ---
c1, c2, c3, c4 = st.columns(4)
c1.metric("Q Live", f"{q_live:.0f} bpd")
c2.metric("Q Expected (Vogel)", f"{Q_expected_vogel:.0f} bpd")
c3.metric("Gap", f"{gap:+.0f} bpd ({gap_pct:+.0f}%)")
c4.metric("Status", status)
st.markdown(f'<div style="background:{scolor}; color:white; padding:10px; border-radius:8px; text-align:center; font-weight:700;">{status} - PI Live: {PI_live:.3f} | Skin Live: {S_live:.1f} | {tune_status}</div>', unsafe_allow_html=True)
st.caption(f"Q_test (Library) = {Q_test:.0f} bpd - Read Only, Never Overwritten | Ps (Engineer) = {Ps_input:.0f} psi | Pr = {Pr:.0f} psi | Drawdown Live = {Pr-pwf_live:.0f} psi | Bo={Bo:.3f} mu={mu_o:.2f} Rs={Rs_live:.0f}")
if "WARN" in tune_status:
    st.warning(f"{tune_status} - Skin Live outside -5 to 20. Check Q Live / Pwf Live.")
if gap_pct > 25:
    st.warning(f"Gap {gap_pct:.0f}% - Well is underperforming vs Vogel. Check WellMind for fault diagnosis. Do NOT ignore.")
elif gap_pct < -10:
    st.info(f"Gap {gap_pct:.0f}% - Well is producing ABOVE Vogel expected. Check if Pwf Live is correct, or if PI has improved (stimulation).")

# --- 4. GFR ---
st.markdown("---")
st.subheader("GFR - Gas Flare Ratio (Field)")
with st.expander("GFR Inputs - Engineer"):
    gas_flared = st.number_input("Gas Flared Total (Mscf/d)", value=0.0, step=100.0, key="fs_flare")
    oil_total = st.number_input("Oil Total Field (bpd)", value=float(q_live * max(n_wells, 1)), step=100.0, key="fs_oiltot")
    st.caption("If you have no flare data, leave 0. Do NOT use 4 as default.")
gfr_val = (gas_flared * 1000 / oil_total) if oil_total > 0 else 0.0
c_gfr1, c_gfr2 = st.columns(2)
c_gfr1.metric("GFR", f"{gfr_val:.0f} scf/stb")
c_gfr2.metric("Gas Flared", f"{gas_flared:.0f} Mscf/d")
if gfr_val == 0:
    st.caption("No flare data - GFR = 0 (No Data). Not 4.")
elif gfr_val > 1000:
    st.warning("High GFR - Check flare / gas handling.")
else:
    st.caption("GFR within normal range.")

# --- 5. CHART ---
pwf_arr = np.linspace(0, Pr, 50)
q_exp_arr = np.array([vogel_q(Pr, Pb, PI_used, p) for p in pwf_arr])
fig = go.Figure()
fig.add_trace(go.Scatter(x=q_exp_arr, y=pwf_arr, mode="lines", name=f"Expected Vogel (PI={PI_used:.3f})", line=dict(color="#1E3A8A", width=3)))
if q_live > 0:
    fig.add_trace(go.Scatter(x=[q_live], y=[pwf_live], mode="markers", name=f"Live {q_live:.0f} @ {pwf_live:.0f}", marker=dict(color="#EF4444", size=14, symbol="diamond")))
if Q_test > 0:
    fig.add_trace(go.Scatter(x=[Q_test], y=[Pwf_test], mode="markers", name=f"Test {Q_test:.0f} @ {Pwf_test:.0f}", marker=dict(color="#10B981", size=12, symbol="circle")))
fig.add_trace(go.Scatter(x=[AOF], y=[0], mode="markers", name=f"AOF {AOF:.0f}", marker=dict(color="#F97316", size=10)))
fig.add_hline(y=Pr, line_dash="dot", line_color="grey", annotation_text=f"Pr {Pr:.0f}")
fig.add_hline(y=Pb, line_dash="dot", line_color="orange", annotation_text=f"Pb {Pb:.0f}")
fig.update_layout(title=f"FieldSense - {active} | Live vs Vogel", xaxis_title="Q (bpd)", yaxis_title="Pwf (psi)", template="plotly_white", height=420, legend=dict(orientation="h", y=-0.15))
st.plotly_chart(fig, use_container_width=True)

# --- 6. TABLE ---
df = pd.DataFrame({
    "Well": [active],
    "Q_test (Library)": [Q_test],
    "Q Live": [q_live],
    "Q Expected Vogel": [Q_expected_vogel],
    "Gap (bpd)": [gap],
    "Gap (%)": [round(gap_pct, 1)],
    "PI Z1": [PI_used],
    "PI Live": [round(PI_live, 3)],
    "Skin Live": [round(S_live, 1)],
    "Ps Engineer": [Ps_input],
    "Status": [status]
})
st.dataframe(df, use_container_width=True, hide_index=True)
st.caption("Method: PI Darcy = kh/[141.2*Bo*mu*(ln(re/rw)-0.75+S)] | Vogel Qmax=Qb+PI*Pb/1.8 | PI Live by Skin Tuning, No Factor | Ps from Engineer, No Logistic | Core: core_physics.py v7")

# --- 7. REPORT + DOWNLOAD ---
results = {
    "Q_Live_bpd": f"{q_live:.0f}",
    "Q_Expected_Vogel_bpd": f"{Q_expected_vogel:.0f}",
    "Q_Test_Library_bpd": f"{Q_test:.0f}",
    "Gap_bpd": f"{gap:+.0f}",
    "Gap_pct": f"{gap_pct:+.0f}%",
    "Status": status,
    "PI_Z1_bpd_psi": f"{PI_used:.3f}",
    "PI_Live_bpd_psi": f"{PI_live:.3f}",
    "Skin_Live": f"{S_live:.1f}",
    "Skin_Tuned_Z1": f"{S_tuned:.1f}",
    "Pwf_Live_psi": f"{pwf_live:.0f}",
    "Ps_Engineer_psi": f"{Ps_input:.0f}",
    "AOF_bpd": f"{AOF:.0f}",
    "Bo_at_Pwf_Live": f"{Bo:.3f}",
    "mu_o_at_Pwf_Live": f"{mu_o:.2f}",
    "GFR_scf_stb": f"{gfr_val:.0f}",
    "Gas_Flared_Mscf_d": f"{gas_flared:.0f}",
    "Model": model_name,
}
df_curve = pd.DataFrame({"Pwf (psi)": np.round(pwf_arr, 0), "Q Expected Vogel (bpd)": np.round(q_exp_arr, 0)})
download_report(active, "FieldSense_Monitoring", GW, results, df_curve)
st.caption("© 2026 Eng. Arzaq Al-Tairy | FieldSense v7 | Z-PETROL v7")
