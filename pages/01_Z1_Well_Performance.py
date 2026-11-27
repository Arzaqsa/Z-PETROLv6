# pages/01_Z1_Well_Performance.py - Z1 v7.6.1 | Z-PETROL v7
# PROSPER-Style: Darcy + Vogel + Skin Tuning + PVT from Core
# RULES:
# 1. No Factor tuning. Tuning = Skin only.
# 2. No overwrite of Q_test. Q_test is measured.
# 3. No calculation here. All physics from core_physics.py.
# 4. UI = app.py style: Hero + KPI Cards + Section Title. No st.metric.
# 5. Live Chart = PROSPER, Y inverted (0 top, Pr bottom), SAME as Report v7.6.1.
# 6. results = floats, NOT strings. Report formats them.
# 7. v7.6.1 FIX: Flow_Regime = ONE line only. Regime = Reservoir Regime from Pr vs Pb, NOT Pwf_test.
#    Old bug: Regime = Saturated if Pwf_test < Pb. That is Test Point Regime, not Reservoir Regime.
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import darcy_pi, vogel_q, vogel_aof, tune_skin, pvt_at, validate_well_inputs, get_model_recommendation
from utils import check_password, sidebar_global_well, set_chain_pi, download_report

st.set_page_config(page_title="Z1 - Well Performance | Z-PETROL v7", layout="wide", page_icon="🛢️")
if not check_password():
    st.stop()

active, GW, mode_chain = sidebar_global_well()

# --- Read Only - Never write to GW here ---
Pr = float(GW.get("Pr", 3200))
Pb = float(GW.get("Pb", 2500))
kh = float(GW.get("kh", 1500))
S_orig = float(GW.get("S", 5.0))
Q_test = float(GW.get("Q_test", 0) or 0)
Pwf_test = float(GW.get("Pwf", Pr * 0.66) or Pr * 0.66)
GOR = float(GW.get("GOR", 800) or 800)
API = float(GW.get("API", 35) or 35)
WC = float(GW.get("WC", 20) or 20)
Depth = float(GW.get("Depth", 8000) or 8000)
Tubing_ID = float(GW.get("Tubing_ID", 2.875) or 2.875)
THP = float(GW.get("THP", 150) or 150)
field = str(GW.get("field", "Alif"))

# --- Validation FIRST ---
errs = validate_well_inputs(Pr, Pb, Q_test, Pwf_test, GOR, API, WC, Depth)
has_error = any(l == "ERROR" for l, _ in errs)

# --- 1. HERO - SAME as app.py ---
st.markdown(f"""
<style>
    .kpi-card {{ background: white; border: 1px solid #E2E8F0; border-radius: 14px; padding: 16px 18px; box-shadow: 0 2px 10px rgba(0,0,0,0.04); }}
    .kpi-label {{ font-size: 12px; color: #64748B; font-weight: 700; text-transform: uppercase; letter-spacing: 0.6px; }}
    .kpi-value {{ font-size: 26px; font-weight: 800; color: #0F172A; margin: 4px 0 0 0; }}
    .kpi-sub {{ font-size: 12px; color: #94A3B8; margin-top: 2px; }}
    .sec-title {{ background: #1E3A8A; color: white; font-size: 13px; font-weight: 800; padding: 7px 10px; border-radius: 6px; margin: 18px 0 10px 0; }}
</style>
<div style="background: linear-gradient(135deg,#0F172A 0%,#1E3A8A 55%,#2563EB 100%); padding: 22px 28px; border-radius: 14px; color: white; margin-bottom: 14px;">
  <h1 style="margin:0; font-size: 28px;">Z1 - Well Performance</h1>
  <p style="margin: 6px 0 0 0; opacity: 0.9; font-size: 14px;">Darcy + Vogel PROSPER &nbsp;|&nbsp; Tuning by Skin &nbsp;|&nbsp; Well: {active} &nbsp;|&nbsp; Field: {field}</p>
</div>
""", unsafe_allow_html=True)

model_name = get_model_recommendation(Pr, Pb) if get_model_recommendation else ""
st.markdown(f"""
<div style="background:#F1F5F9; padding:10px 14px; border-radius:8px; border-left:4px solid #1E3A8A; font-size:13px; margin:0 0 12px 0;">
  <b>Source:</b> {mode_chain} &nbsp;|&nbsp; <b>Model:</b> {model_name} &nbsp;|&nbsp; <b>Pr:</b> {Pr:.0f} psi &nbsp;|&nbsp; <b>Pb:</b> {Pb:.0f} psi &nbsp;|&nbsp; <b>Q_test:</b> {Q_test:.0f} bpd (Measured, NOT overwritten)
</div>
""", unsafe_allow_html=True)

for level, msg in errs:
    if level == "ERROR":
        st.error(msg)
    elif level == "WARNING":
        st.warning(msg)
if has_error:
    st.stop()

# --- 2. PAGE-SPECIFIC INPUTS - Sidebar ---
with st.sidebar:
    st.markdown("---")
    st.header("Z1 - PVT & Tuning")
    T_res_default = float(GW.get("T_F", 80.0 + Depth * 0.015))
    T_res = st.number_input("T_res (F)", value=float(T_res_default), step=5.0, key="z1_Tres", help="From Global Well T_F. Gradient is fallback only if GW has no T.")
    gas_gravity = st.number_input("Gas Gravity", value=float(GW.get("gas_gravity", 0.75)), step=0.01, key="z1_gg")
    re_rw = st.number_input("re/rw", value=float(GW.get("re_rw", 2000.0)), step=100.0, key="z1_rerw", help="Must be > 1")
    st.markdown("---")
    st.caption(f"Q_test (Measured) = {Q_test:.0f} bpd - Never overwritten")
    st.caption(f"Pwf_test = {Pwf_test:.0f} psi")
    use_tuning = st.checkbox("Tune by Skin to Q_test (PROSPER)", value=True, key="z1_tune")
    st.caption("By Arzaq Altairy")

# --- PVT from Core - At Pwf_test ---
pvt = pvt_at(Pwf_test, T_res, API, gas_gravity, GOR)
Bo = pvt["Bo"]
mu_o = pvt["mu_o"]
Rs = pvt["Rs"]
Zf = pvt["Z"]

# --- Darcy + Tuning - From Core ONLY ---
PI_darcy = darcy_pi(kh, Bo, mu_o, re_rw, S_orig)
if use_tuning and Q_test > 0:
    PI_used, S_tuned, tune_status = tune_skin(Pr, Pb, kh, Bo, mu_o, re_rw, S_orig, Q_test, Pwf_test)
else:
    PI_used, S_tuned, tune_status = PI_darcy, S_orig, "NO_TUNING_DARCY"

AOF = vogel_aof(Pr, Pb, PI_used)
Q_at_Pwf = vogel_q(Pr, Pb, PI_used, Pwf_test)
Qb = PI_used * (Pr - Pb) if Pr > Pb else 0.0
eff = (Q_test / AOF * 100.0) if AOF > 0 else 0.0

# --- v7.6.1 FIX: Flow Regime = ONE line, from Pr vs Pb ONLY ---
# Reservoir Regime: Pr > Pb = Undersaturated, Pr <= Pb = Saturated.
# Pwf_test < Pb does NOT make the reservoir Saturated. It only means the test point is below Pb.
if Pr > Pb:
    flow_regime = "Darcy + Vogel (Composite) - Undersaturated"
else:
    flow_regime = "Pure Vogel - Saturated"

# --- CHAIN - Float, NOT dict ---
if use_tuning and Q_test > 0 and PI_used > 0:
    set_chain_pi(float(PI_used), source="Z1")
    st.session_state["chain_S_tuned"] = float(S_tuned)
    st.session_state["chain_Bo"] = float(Bo)
    st.session_state["chain_mu"] = float(mu_o)
    st.session_state["chain_AOF"] = float(AOF)
    st.session_state["chain_T_res"] = float(T_res)
    st.session_state["chain_re_rw"] = float(re_rw)

# --- 3. KPI - SAME cards as app.py, NO st.metric ---
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">PI Darcy (S_orig)</div><div class="kpi-value">{PI_darcy:.3f}</div><div class="kpi-sub">bpd/psi • Before Tuning</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">PI Used (Tuned)</div><div class="kpi-value">{PI_used:.3f}</div><div class="kpi-sub">bpd/psi • Feeds Z2 / ZPro / ZESP</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Skin Orig → Tuned</div><div class="kpi-value">{S_orig:.1f} → {S_tuned:.1f}</div><div class="kpi-sub">{tune_status}</div></div>', unsafe_allow_html=True)
with c4:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">AOF (Vogel)</div><div class="kpi-value">{AOF:,.0f}</div><div class="kpi-sub">bpd • Q at Pwf=0</div></div>', unsafe_allow_html=True)
st.caption(f"PVT at Pwf_test: Bo={Bo:.3f} | mu_o={mu_o:.2f} cp | Rs={Rs:.0f} scf/stb | Z={Zf:.3f} | Q at Pwf_test (Vogel) = {Q_at_Pwf:.0f} bpd vs Q_test = {Q_test:.0f} bpd")
if "WARN" in str(tune_status):
    st.warning(f"{tune_status} - Check Q_test / Pwf_test. Skin tuned is outside -5 to 20. Do NOT trust silently.")
if use_tuning and Q_test > 0 and abs(Q_at_Pwf - Q_test) > 1:
    st.error("Tuning failed - Q_vogel != Q_test. Check inputs. PI was NOT saved to Chain.")

# --- 4. CHART - PROSPER, Y INVERTED - SAME as Report v7.6.1 ---
st.markdown('<div class="sec-title">IPR CURVE - PROSPER</div>', unsafe_allow_html=True)
pwf_arr = np.linspace(0, Pr, 50)
q_arr = np.array([vogel_q(Pr, Pb, PI_used, p) for p in pwf_arr])
q_darcy_arr = np.array([vogel_q(Pr, Pb, PI_darcy, p) for p in pwf_arr])
fig = go.Figure()
fig.add_trace(go.Scatter(x=q_arr, y=pwf_arr, mode="lines", name=f"IPR Tuned (S={S_tuned:.1f})", line=dict(color="#1E3A8A", width=3)))
fig.add_trace(go.Scatter(x=q_darcy_arr, y=pwf_arr, mode="lines", name=f"IPR Darcy (S={S_orig:.1f})", line=dict(color="#10B981", width=2, dash="dash")))
if Q_test > 0:
    fig.add_trace(go.Scatter(x=[Q_test], y=[Pwf_test], mode="markers", name="Test Point", marker=dict(color="#EF4444", size=12, symbol="diamond")))
fig.add_trace(go.Scatter(x=[AOF], y=[0], mode="markers", name=f"AOF {AOF:.0f}", marker=dict(color="#F97316", size=10)))
fig.add_hline(y=Pr, line_dash="dot", line_color="grey", annotation_text=f"Pr {Pr:.0f}")
fig.add_hline(y=Pb, line_dash="dot", line_color="orange", annotation_text=f"Pb {Pb:.0f}")
fig.update_layout(
    title=f"IPR - {active} | Vogel PROSPER",
    xaxis_title="Q (bpd)", yaxis_title="Pwf (psi)",
    template="plotly_white", height=450,
    legend=dict(orientation="h", y=-0.15),
    # FIX v7.6: Y INVERTED - 0 at TOP, Pr at BOTTOM, like Report. Curve goes UP as Q increases.
    yaxis=dict(autorange="reversed", range=[Pr, 0]),
)
st.plotly_chart(fig, use_container_width=True)

# --- 5. TABLE ---
st.markdown('<div class="sec-title">IPR TABLE</div>', unsafe_allow_html=True)
df = pd.DataFrame({"Pwf (psi)": np.round(pwf_arr, 0), "Q Tuned (bpd)": np.round(q_arr, 0), "Q Darcy (bpd)": np.round(q_darcy_arr, 0)})
st.dataframe(df, use_container_width=True, hide_index=True)
st.caption("Method: Darcy PI = kh/[141.2*Bo*mu*(ln(re/rw)-0.75+S)] | Vogel: Qb=PI*(Pr-Pb), Qmax=Qb+PI*Pb/1.8 if Pr>Pb, else Pure Vogel on Pr | Tuning: Solve PI from Q_test, convert to Skin. No Factor. | Core: core_physics.py v7")

# --- 6. REPORT - Floats, NOT strings. Keys match utils v7.6.1 ---
# v7.6.1: NO "Regime" key. Only ONE "Flow_Regime" key. utils also drops Regime if it comes from an old page.
results = {
    "PI_Darcy": float(PI_darcy),
    "PI_Tuned": float(PI_used),
    "Skin_Tuned": float(S_tuned),
    "AOF": float(AOF),
    "Qb": float(Qb),
    "Efficiency": float(eff),
    "Flow_Regime": flow_regime,
    "Tuning_Status": tune_status,
    # PVT - Report puts these in 1.5 PVT automatically
    "Bo_at_Pwf": float(Bo),
    "mu_o_at_Pwf": float(mu_o),
    "Rs_at_Pwf": float(Rs),
    "Z_at_Pwf": float(Zf),
    "T_res": float(T_res),
}
download_report(active, "Z1", GW, results, df)
st.caption("© 2026 Eng. Arzaq Al-Tairy | Z1 v7.6.1 | Z-PETROL v7")
