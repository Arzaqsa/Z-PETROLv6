# pages/02_Z2_Advanced_IPR.py - Z2 V2.0 | Z-PETROL v6
# FIXED: No Double Tuning, No Factor 0.5-2.0, VLP from Core PVT, Nodal solved, No Q_test overwrite
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import vogel_q, vogel_pwf, vogel_aof, pvt_at
from utils import check_password, sidebar_global_well

st.set_page_config(page_title="Z2 - Advanced IPR + Nodal | Z-PETROL v6", layout="wide", page_icon="📈")
if not check_password():
    st.stop()

active, GW, mode_chain = sidebar_global_well()

Pr = float(GW.get("Pr", 3200)); Pb = float(GW.get("Pb", 2500))
Q_test = float(GW.get("Q_test", 0) or 0)
Pwf_test = float(GW.get("Pwf", Pr*0.66) or Pr*0.66)
GOR = float(GW.get("GOR", 500) or 500); API = float(GW.get("API", 35) or 35)
WC = float(GW.get("WC", 0) or 0); Depth = float(GW.get("Depth", 8000) or 8000)
Tubing = float(GW.get("Tubing", 2.88) or 2.88); Pwh = float(GW.get("Pwh", 500) or 500)
field = str(GW.get("field", ""))

# --- PI from Z1 Chain - NO RETUNING ---
# Z1 already tuned by Skin. Z2 reads it. If Z1 not run, fallback to GW PI.
chain = st.session_state.get("chain_PI", {}).get(active, {})
PI_used = float(chain.get("PI", GW.get("PI", 0.8)))
S_tuned = float(chain.get("S_tuned", GW.get("S", 5.0)))
tune_status = chain.get("status", "Z1_NOT_RUN_USE_GW_PI")

st.markdown(f"""
<div style="background: linear-gradient(180deg,#1E3A8A,#2563EB); padding:22px; border-radius:12px; color:white;">
  <h1 style="margin:0;">Z2 - Advanced IPR + Nodal V2.0</h1>
  <p style="margin:8px 0 0 0;">Vogel + VLP | Well: {active} | Field: {field} | PI from Z1: {PI_used:.2f} | S_tuned: {S_tuned:.1f}</p>
</div>
""", unsafe_allow_html=True)
st.markdown("---")
if "Z1_NOT_RUN" in tune_status:
    st.warning("⚠️ Z1 not run yet. PI is from Library. Run Z1 first for tuned PI.")

with st.sidebar:
    st.header("VLP - Inputs")
    T_res = st.number_input("T_res (F)", 100.0, 350.0, float(80.0 + Depth*0.015), 5.0, key="z2_Tres")
    gas_gravity = st.number_input("Gas Gravity", 0.55, 1.0, 0.70, 0.01, key="z2_gg")
    tubing_id = st.number_input("Tubing ID (in)", 1.0, 5.0, float(Tubing), 0.01, key="z2_tub")
    # FIX: No Slider that changes physics. Pwh is input, not sensitivity to pick operating point.
    pwh_input = st.number_input("Pwh (psi)", 0.0, 2000.0, float(Pwh), 10.0, key="z2_pwh")
    st.caption("By Arzaq Altairy")

# --- VLP - One Method, from Core PVT ---
# Hagedorn-Brown simplified: hydrostatic + friction, 50 segments, NO cap 200/500
# Uses same pvt_at() as Z1, not a second PVT.
def vlp_pwf(Q, Pwh, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id):
    if Q < 0: Q = 0.0
    N = 50
    dz = Depth / N
    P = float(Pwh)
    T_surf = 80.0
    for i in range(N):
        depth_i = (i+0.5)*dz
        T_i = T_surf + (T_res - T_surf)*(depth_i/Depth)
        pvt = pvt_at(max(P, 50), T_i, API, gas_gravity, GOR)
        Bo, Zf, mu_o = pvt["Bo"], pvt["Z"], pvt["mu_o"]
        # Mixture properties
        fw = WC/100.0
        # Oil rate + water rate
        Qo = Q*(1-fw); Qw = Q*fw
        # Liquid density - oil + water
        rho_o = 141.5/(131.5+API) * 62.4  # lb/ft3 approx
        rho_w = 62.4
        # Gas in solution reduces oil density, simplified
        rho_mix = (1-fw)*rho_o + fw*rho_w
        # Gas density
        rho_g = 28.8*gas_gravity*max(P,50) / (Zf*(T_i+460)) * 0.016018  # to lb/ft3 approx
        # Holdup - simplified: liquid fraction, increases with Q
        # No magic cap. Friction from Darcy-Weisbach with Moody approx.
        v_mix = 0.0
        if tubing_id > 0:
            area_ft2 = np.pi*(tubing_id/12/2)**2
            # Bbl/d to ft3/s: 1 bbl = 5.615 ft3, /86400
            q_ft3s = (Qo*Bo + Qw*1.0) * 5.615 / 86400.0
            v_mix = q_ft3s / max(area_ft2, 1e-6)
        # Friction gradient psi/ft - 0.001 * rho * v^2 / D, capped by physics not by 200
        f = 0.02  # Moody turbulent approx for tubing
        dP_fric = f * rho_mix * v_mix**2 / (2*32.2*(tubing_id/12)) * dz / 144.0
        dP_hydro = rho_mix * dz / 144.0
        # Gas reduces hydrostatic slightly when free gas present
        if P < 2000 and GOR > 1000:
            dP_hydro *= 0.9
        P = P + dP_hydro + dP_fric
        if P > 10000:
            break
    return float(P)

# --- Nodal Solve: Vogel(Pwf) = VLP(Q) ---
Q_grid = np.linspace(0, vogel_aof(Pr, Pb, PI_used)*1.1, 100)
P_inflow = np.array([vogel_pwf(Pr, Pb, PI_used, q) for q in Q_grid])
P_vlp = np.array([vlp_pwf(q, pwh_input, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id) for q in Q_grid])
# Find crossing: P_inflow - P_vlp changes sign
diff = P_inflow - P_vlp
idx = np.where(np.diff(np.sign(diff)) != 0)[0]
if len(idx) > 0:
    i = idx[0]
    # Linear interp
    Q_nodal = float(Q_grid[i] + (Q_grid[i+1]-Q_grid[i]) * abs(diff[i])/(abs(diff[i])+abs(diff[i+1])))
    Pwf_nodal = float(vogel_pwf(Pr, Pb, PI_used, Q_nodal))
else:
    Q_nodal = 0.0; Pwf_nodal = float(Pr)
    if np.all(diff > 0):
        Q_nodal = float(Q_grid[-1]); Pwf_nodal = float(P_inflow[-1])

AOF = vogel_aof(Pr, Pb, PI_used)

c1,c2,c3,c4 = st.columns(4)
c1.metric("PI (from Z1)", f"{PI_used:.2f} bpd/psi")
c2.metric("AOF", f"{AOF:,.0f} bpd")
c3.metric("Q Nodal (Operating)", f"{Q_nodal:,.0f} bpd")
c4.metric("Pwf Nodal", f"{Pwf_nodal:.0f} psi")
st.caption(f"Status: {tune_status} | VLP: 50 seg Hagedorn-Brown simplified, Core PVT, No cap | Q_test={Q_test:.0f} @ Pwf_test={Pwf_test:.0f}")

fig = go.Figure()
fig.add_trace(go.Scatter(x=Q_grid, y=P_inflow, mode="lines", name="IPR (Vogel)", line=dict(color="#1E3A8A", width=3)))
fig.add_trace(go.Scatter(x=Q_grid, y=P_vlp, mode="lines", name=f"VLP (Pwh={pwh_input:.0f})", line=dict(color="#EF4444", width=3)))
if Q_nodal > 0:
    fig.add_trace(go.Scatter(x=[Q_nodal], y=[Pwf_nodal], mode="markers", name=f"Operating {Q_nodal:.0f} @ {Pwf_nodal:.0f}", marker=dict(color="#10B981", size=14, symbol="star")))
if Q_test > 0:
    fig.add_trace(go.Scatter(x=[Q_test], y=[Pwf_test], mode="markers", name="Test Point", marker=dict(color="#F97316", size=12, symbol="diamond")))
fig.update_layout(title=f"Nodal - {active} | IPR vs VLP", xaxis_title="Q (bpd)", yaxis_title="Pwf (psi)", template="plotly_white", height=480)
st.plotly_chart(fig, use_container_width=True)

# Table
df = pd.DataFrame({"Q (bpd)": Q_grid, "P_inflow Vogel (psi)": P_inflow, "P_VLP (psi)": P_vlp})
st.dataframe(df.iloc[::10], use_container_width=True, hide_index=True)
st.caption("Method: IPR = Vogel from Core | VLP = Hydrostatic + Friction, 50 seg, PVT from core_physics.pvt_at() | Operating = Intersection | No Factor tuning in Z2 | Core: core_physics.py")
st.caption("© 2026 Eng. Arzaq Al-Tairy | Z2 V2.0 | Z-PETROL v6")
