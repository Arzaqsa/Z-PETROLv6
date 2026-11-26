# pages/06_ZFieldSense_Monitoring.py - FieldSense V2.0 | Z-PETROL v6
# FIXED: Vogel Qb+PI*Pb/1.8, Darcy -0.75, No Q_test overwrite, Ps from engineer, Pwf from Global
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import darcy_pi, vogel_q, vogel_pwf, vogel_aof, tune_skin, pvt_at
from utils import check_password, sidebar_global_well

st.set_page_config(page_title="Z FieldSense - Monitoring | Z-PETROL v6", layout="wide", page_icon="📡")
if not check_password():
    st.stop()

active, GW, mode_chain = sidebar_global_well()
Pr = float(GW.get("Pr", 3200)); Pb = float(GW.get("Pb", 2500))
Q_test = float(GW.get("Q_test", 0) or 0); Pwf_test = float(GW.get("Pwf", Pr*0.66) or Pr*0.66)
GOR = float(GW.get("GOR", 500) or 500); API = float(GW.get("API", 35) or 35)
WC = float(GW.get("WC", 0) or 0); Depth = float(GW.get("Depth", 8000) or 8000)
field = str(GW.get("field", ""))

chain = st.session_state.get("chain_PI", {}).get(active, {})
PI_used = float(chain.get("PI", GW.get("PI", 0.8)))
S_tuned = float(chain.get("S_tuned", GW.get("S", 5.0)))
nodal = st.session_state.get("chain_nodal", {}).get(active, {})
Q_nodal = float(nodal.get("Q_nodal", Q_test))

st.markdown(f"""
<div style="background: linear-gradient(180deg,#1E3A8A,#2563EB); padding:22px; border-radius:12px; color:white;">
  <h1 style="margin:0;">Z FieldSense - Field Monitoring V2.0</h1>
  <p style="margin:8px 0 0 0;">Well: {active} | Field: {field} | PI from Z1: {PI_used:.2f} | Q_test (Read Only): {Q_test:.0f} bpd</p>
</div>
""", unsafe_allow_html=True)
st.markdown("---")

with st.sidebar:
    st.header("Inputs - Engineer")
    T_res = st.number_input("T_res (F)", 100.0, 350.0, float(80.0 + Depth*0.015), 5.0, key="fs_Tres")
    gas_gravity = st.number_input("Gas Gravity", 0.55, 1.0, 0.70, 0.01, key="fs_gg")
    # FIX: Ps from engineer, NOT from Logistic 1.8
    Ps_input = st.number_input("Ps - Shut-in Pressure (psi) - Engineer Input", 500.0, 8000.0, float(Pr), 50.0, key="fs_Ps")
    # FIX: Pwf from Global, NOT 2800
    pwf_live = st.number_input("Pwf Live (psi)", 100.0, 6000.0, float(Pwf_test), 50.0, key="fs_pwf")
    q_live = st.number_input("Q Live (bpd)", 0.0, 10000.0, float(Q_nodal), 50.0, key="fs_q")
    re_rw = st.number_input("re/rw", 500.0, 5000.0, 2000.0, 100.0, key="fs_rerw")
    kh_input = st.number_input("kh (md-ft)", 100.0, 10000.0, float(GW.get("kh", 1500) or 1500), 100.0, key="fs_kh")
    S_input = st.number_input("Skin S", -5.0, 30.0, float(S_tuned), 0.5, key="fs_S")
    # FIX: GFR from field, NOT 4 fake
    n_wells = st.number_input("Wells in Field (for GFR)", 1, 200, 10, 1, key="fs_nw")
    st.caption("By Arzaq Altairy")

# PVT from Core
pvt = pvt_at(pwf_live, T_res, API, gas_gravity, GOR)
Bo, mu_o = pvt["Bo"], pvt["mu_o"]

# PI Darcy from Core - with -0.75
PI_darcy = darcy_pi(kh_input, Bo, mu_o, re_rw, S_input)
AOF = vogel_aof(Pr, Pb, PI_used)
Q_expected_vogel = float(vogel_q(Pr, Pb, PI_used, pwf_live))
Q_expected_darcy = float(PI_darcy * max(Pr - pwf_live, 0))

# Gap - Vogel is the reference, NOT Darcy
gap = Q_expected_vogel - q_live
gap_pct = gap / Q_expected_vogel * 100 if Q_expected_vogel>0 else 0
# Skin from live point - tune_skin, not factor
PI_live, S_live, tune_status = tune_skin(Pr, Pb, kh_input, Bo, mu_o, re_rw, S_input, q_live, pwf_live) if q_live>0 else (PI_used, S_input, "NO_LIVE")

# Status
if gap_pct < 10: status, scolor = "NORMAL", "#10B981"
elif gap_pct < 25: status, scolor = "WARNING - Check", "#F59E0B"
else: status, scolor = "CRITICAL - Action", "#EF4444"

c1,c2,c3,c4 = st.columns(4)
c1.metric("Q Live", f"{q_live:.0f} bpd")
c2.metric("Q Expected (Vogel)", f"{Q_expected_vogel:.0f} bpd")
c3.metric("Gap", f"{gap:+.0f} bpd ({gap_pct:+.0f}%)")
c4.metric("Status", status)
st.markdown(f'<div style="background:{scolor}; color:white; padding:10px; border-radius:8px; text-align:center; font-weight:700;">{status} - PI Live: {PI_live:.2f} | Skin Live: {S_live:.1f} | {tune_status}</div>', unsafe_allow_html=True)
st.caption(f"Q_test (Library) = {Q_test:.0f} bpd - Read Only, Never Overwritten | Ps (Engineer) = {Ps_input:.0f} psi | Pr = {Pr:.0f} psi | Drawdown Live = {Pr-pwf_live:.0f} psi | Bo={Bo:.3f} mu={mu_o:.2f}")

# GFR - Gas Flare Ratio - from field wells, NOT 4 fake
# GFR = Total Gas Flared / Total Oil, input per well
st.markdown("---")
st.subheader("GFR - Gas Flare Ratio (Field)")
with st.expander("GFR Inputs - Engineer"):
    gas_flared = st.number_input("Gas Flared Total (Mscf/d)", 0.0, 100000.0, 0.0, 100.0, key="fs_flare")
    oil_total = st.number_input("Oil Total Field (bpd)", 1.0, 100000.0, float(q_live*max(n_wells,1)), 100.0, key="fs_oiltot")
    st.caption("If you have no flare data, leave 0. Do NOT use 4 as default.")
gfr_val = (gas_flared*1000 / oil_total) if oil_total>0 else 0.0
st.metric("GFR", f"{gfr_val:.0f} scf/stb")
if gfr_val==0:
    st.caption("No flare data - GFR = 0 (No Data). Not 4.")
elif gfr_val>1000:
    st.warning("High GFR - Check flare / gas handling.")
else:
    st.caption("GFR within normal range.")

# IPR Live vs Expected
pwf_arr = np.linspace(0, Pr, 50)
q_exp_arr = np.array([vogel_q(Pr, Pb, PI_used, p) for p in pwf_arr])
fig = go.Figure()
fig.add_trace(go.Scatter(x=q_exp_arr, y=pwf_arr, mode="lines", name=f"Expected Vogel (PI={PI_used:.2f})", line=dict(color="#1E3A8A", width=3)))
if q_live>0:
    fig.add_trace(go.Scatter(x=[q_live], y=[pwf_live], mode="markers", name=f"Live {q_live:.0f} @ {pwf_live:.0f}", marker=dict(color="#EF4444", size=14, symbol="diamond")))
if Q_test>0:
    fig.add_trace(go.Scatter(x=[Q_test], y=[Pwf_test], mode="markers", name=f"Test {Q_test:.0f} @ {Pwf_test:.0f}", marker=dict(color="#10B981", size=12, symbol="circle")))
fig.add_trace(go.Scatter(x=[AOF], y=[0], mode="markers", name=f"AOF {AOF:.0f}", marker=dict(color="#F97316", size=10)))
fig.update_layout(title=f"FieldSense - {active} | Live vs Vogel", xaxis_title="Q (bpd)", yaxis_title="Pwf (psi)", template="plotly_white", height=420)
st.plotly_chart(fig, use_container_width=True)

# Table - No overwrite
df = pd.DataFrame({
    "Well": [active],
    "Q_test (Library)": [Q_test],
    "Q Live": [q_live],
    "Q Expected Vogel": [Q_expected_vogel],
    "Gap (bpd)": [gap],
    "Gap (%)": [round(gap_pct,1)],
    "PI Z1": [PI_used],
    "PI Live": [round(PI_live,2)],
    "Skin Live": [round(S_live,1)],
    "Ps Engineer": [Ps_input],
    "Status": [status]
})
st.dataframe(df, use_container_width=True, hide_index=True)
st.caption("Method: PI Darcy = kh/[141.2*Bo*mu*(ln(re/rw)-0.75+S)] | Vogel Qmax=Qb+PI*Pb/1.8 | PI Live by Skin Tuning, No Factor | Ps from Engineer, No Logistic | Core: core_physics.py")
st.caption("© 2026 Eng. Arzaq Al-Tairy | FieldSense V2.0 | Z-PETROL v6")
