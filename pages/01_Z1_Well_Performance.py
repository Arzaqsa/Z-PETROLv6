# pages/01_Z1_Well_Performance.py - Z1 V2.0 | Z-PETROL v6
# FIXED: Vogel from Core, Tuning by Skin NOT Factor, PVT from Core,
# No overwrite Q_test, No hardcoded T_res / Gas Gravity, No Bo/mu overwrite
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import darcy_pi, vogel_q, vogel_pwf, vogel_aof, tune_skin, pvt_at
from utils import check_password, sidebar_global_well

st.set_page_config(page_title="Z1 - Well Performance | Z-PETROL v6", layout="wide", page_icon="🛢️")
if not check_password():
    st.stop()

active, GW, mode_chain = sidebar_global_well()

# --- Read Only - Never write to GW here ---
Pr = float(GW.get("Pr", 3200))
Pb = float(GW.get("Pb", 2500))
kh = float(GW.get("kh", 1500))
S_orig = float(GW.get("S", 5.0))
Q_test = float(GW.get("Q_test", 0) or 0)
Pwf_test = float(GW.get("Pwf", Pr*0.66) or Pr*0.66)
GOR = float(GW.get("GOR", 500) or 500)
API = float(GW.get("API", 35) or 35)
WC = float(GW.get("WC", 0) or 0)
Depth = float(GW.get("Depth", 8000) or 8000)
Tubing = float(GW.get("Tubing", 2.88) or 2.88)
Pwh = float(GW.get("Pwh", 500) or 500)
field = str(GW.get("field", ""))

st.markdown(f"""
<div style="background: linear-gradient(180deg,#1E3A8A,#2563EB); padding:22px; border-radius:12px; color:white;">
  <h1 style="margin:0;">Z1 - Well Performance V2.0</h1>
  <p style="margin:8px 0 0 0;">Darcy + Vogel PROSPER | Tuning by Skin | Well: {active} | Field: {field}</p>
</div>
""", unsafe_allow_html=True)
st.markdown("---")

# --- Sidebar - Inputs, NOT Global overwrite ---
with st.sidebar:
    st.header("PVT - Inputs (Not Hardcoded)")
    # FIX: T_res from Depth gradient, editable. Old code used 220F fixed.
    T_res_default = 80.0 + Depth * 0.015  # ~1.5F/100ft, editable
    T_res = st.number_input("T_res (F)", 100.0, 350.0, float(T_res_default), 5.0, key="z1_Tres")
    gas_gravity = st.number_input("Gas Gravity", 0.55, 1.0, 0.70, 0.01, key="z1_gg")
    re_rw = st.number_input("re/rw", 500.0, 5000.0, 2000.0, 100.0, key="z1_rerw")
    st.markdown("---")
    st.header("Test Point")
    st.caption(f"Q_test (Measured) = {Q_test:.0f} bpd - Never overwritten")
    st.caption(f"Pwf_test = {Pwf_test:.0f} psi")
    use_tuning = st.checkbox("Tune by Skin to Q_test (PROSPER)", value=True, key="z1_tune")
    st.markdown("---")
    st.header("Sensitivity")
    Pwf_min = st.number_input("Pwf Min (psi)", 100.0, 2000.0, 500.0, 100.0, key="z1_pwfmin")
    st.caption("By Arzaq Altairy")

# --- PVT from Core - Calculated, NOT stored over GW ---
pvt = pvt_at(Pwf_test, T_res, API, gas_gravity, GOR)
Bo = pvt["Bo"]; mu_o = pvt["mu_o"]; Rs = pvt["Rs"]; Zf = pvt["Z"]
# Water / Mix - for VLP later, not for PI
# PI Darcy uses oil mu/Bo at test condition (PROSPER style)
PI_darcy = darcy_pi(kh, Bo, mu_o, re_rw, S_orig)

# --- Tuning by Skin ---
if use_tuning and Q_test > 0:
    PI_used, S_tuned, tune_status = tune_skin(Pr, Pb, kh, Bo, mu_o, re_rw, S_orig, Q_test, Pwf_test)
else:
    PI_used, S_tuned, tune_status = PI_darcy, S_orig, "NO_TUNING_DARCY"

AOF = vogel_aof(Pr, Pb, PI_used)
Q_at_Pwf = vogel_q(Pr, Pb, PI_used, Pwf_test)

# --- Save ONLY PI_used / S_tuned for Chain, NOT Q_test / Bo / mu ---
# Z2/ZPro/ESP/FieldSense will read PI_used from here.
# We store in session_state, not overwrite GW["Q_test"]
if "chain_PI" not in st.session_state:
    st.session_state["chain_PI"] = {}
st.session_state["chain_PI"][active] = {"PI": float(PI_used), "S_tuned": float(S_tuned), "Bo": float(Bo), "mu": float(mu_o), "status": tune_status}
# Also update wells dict PI only - Q_test stays
if "wells" in st.session_state and active in st.session_state["wells"]:
    st.session_state["wells"][active]["PI"] = float(PI_used)
    st.session_state["wells"][active]["S_tuned"] = float(S_tuned)
    # NEVER: wells[active]["Q_test"] = ... / ["Bo"] = ... / ["mu"] = ...

# --- KPIs ---
c1,c2,c3,c4 = st.columns(4)
c1.metric("PI Darcy (S_orig)", f"{PI_darcy:.2f} bpd/psi")
c2.metric("PI Used (Tuned)", f"{PI_used:.2f} bpd/psi")
c3.metric("Skin Orig -> Tuned", f"{S_orig:.1f} -> {S_tuned:.1f}")
c4.metric("AOF (Vogel)", f"{AOF:,.0f} bpd")
st.caption(f"Tuning Status: {tune_status} | PVT at Pwf_test: Bo={Bo:.3f} | mu_o={mu_o:.2f} cp | Rs={Rs:.0f} scf/stb | Z={Zf:.3f} | Q at Pwf_test (Vogel) = {Q_at_Pwf:.0f} bpd vs Q_test = {Q_test:.0f} bpd")
if "WARN" in tune_status:
    st.warning(f"⚠️ {tune_status} - Check Q_test / Pwf_test. Skin tuned is outside -5 to 20. Do NOT trust silently.")
if abs(Q_at_Pwf - Q_test) > 1 and use_tuning:
    st.error("Tuning failed - Q_vogel != Q_test. Check inputs.")

# --- IPR Curve ---
pwf_arr = np.linspace(0, Pr, 50)
q_arr = np.array([vogel_q(Pr, Pb, PI_used, p) for p in pwf_arr])
q_darcy_arr = np.array([vogel_q(Pr, Pb, PI_darcy, p) for p in pwf_arr])
fig = go.Figure()
fig.add_trace(go.Scatter(x=q_arr, y=pwf_arr, mode="lines", name=f"IPR Tuned (S={S_tuned:.1f})", line=dict(color="#1E3A8A", width=3)))
fig.add_trace(go.Scatter(x=q_darcy_arr, y=pwf_arr, mode="lines", name=f"IPR Darcy (S={S_orig:.1f})", line=dict(color="#10B981", width=2, dash="dash")))
if Q_test > 0:
    fig.add_trace(go.Scatter(x=[Q_test], y=[Pwf_test], mode="markers", name="Test Point", marker=dict(color="#EF4444", size=12, symbol="diamond")))
    fig.add_trace(go.Scatter(x=[AOF], y=[0], mode="markers", name=f"AOF {AOF:.0f}", marker=dict(color="#F97316", size=10)))
fig.update_layout(title=f"IPR - {active} | Vogel PROSPER", xaxis_title="Q (bpd)", yaxis_title="Pwf (psi)", template="plotly_white", height=450)
st.plotly_chart(fig, use_container_width=True)

# --- Table ---
df = pd.DataFrame({"Pwf (psi)": pwf_arr, "Q Tuned (bpd)": q_arr, "Q Darcy (bpd)": q_darcy_arr})
st.dataframe(df, use_container_width=True, hide_index=True)
st.caption("Method: Darcy PI = kh/[141.2*Bo*mu*(ln(re/rw)-0.75+S)] | Vogel: Qb=PI*(Pr-Pb), Qmax=Qb+PI*Pb/1.8 | Tuning: Solve PI from Q_test, convert to Skin. No Factor. | Core: core_physics.py")
st.caption("© 2026 Eng. Arzaq Al-Tairy | Z1 V2.0 | Z-PETROL v6")
