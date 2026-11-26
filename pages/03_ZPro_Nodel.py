# pages/03_ZPro_Nodal.py - ZPro V2.0 | Z-PETROL v6
# FIXED: No Triple Tuning, No hardcoded T_res/Gas Gravity, No Slider changing physics, VLP from Core
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import vogel_q, vogel_pwf, vogel_aof, pvt_at
from utils import check_password, sidebar_global_well

st.set_page_config(page_title="ZPro - Nodal + Sensitivity | Z-PETROL v6", layout="wide", page_icon="🎯")
if not check_password():
    st.stop()

active, GW, mode_chain = sidebar_global_well()

Pr = float(GW.get("Pr", 3200)); Pb = float(GW.get("Pb", 2500))
Q_test = float(GW.get("Q_test", 0) or 0); Pwf_test = float(GW.get("Pwf", Pr*0.66) or Pr*0.66)
GOR = float(GW.get("GOR", 500) or 500); API = float(GW.get("API", 35) or 35)
WC = float(GW.get("WC", 0) or 0); Depth = float(GW.get("Depth", 8000) or 8000)
Tubing = float(GW.get("Tubing", 2.88) or 2.88); Pwh = float(GW.get("Pwh", 500) or 500)
field = str(GW.get("field", ""))

# PI from Z1 - NO RETUNING
chain = st.session_state.get("chain_PI", {}).get(active, {})
PI_used = float(chain.get("PI", GW.get("PI", 0.8)))
S_tuned = float(chain.get("S_tuned", GW.get("S", 5.0)))

st.markdown(f"""
<div style="background: linear-gradient(180deg,#1E3A8A,#2563EB); padding:22px; border-radius:12px; color:white;">
  <h1 style="margin:0;">ZPro - Nodal + Sensitivity V2.0</h1>
  <p style="margin:8px 0 0 0;">Well: {active} | Field: {field} | PI from Z1: {PI_used:.2f} | S_tuned: {S_tuned:.1f}</p>
</div>
""", unsafe_allow_html=True)
st.markdown("---")

with st.sidebar:
    st.header("Nodal Inputs")
    T_res = st.number_input("T_res (F)", 100.0, 350.0, float(80.0 + Depth*0.015), 5.0, key="zpro_Tres")
    gas_gravity = st.number_input("Gas Gravity", 0.55, 1.0, 0.70, 0.01, key="zpro_gg")
    pwh_input = st.number_input("Pwh (psi)", 0.0, 2000.0, float(Pwh), 10.0, key="zpro_pwh")
    tubing_id = st.number_input("Tubing ID (in)", 1.0, 5.0, float(Tubing), 0.01, key="zpro_tub")
    st.markdown("---")
    st.header("Sensitivity - Display Only")
    st.caption("Sensitivity shows curves, does NOT change operating point.")
    pwh_list = st.multiselect("Pwh Curves (psi)", [200, 400, 600, 800, 1000], default=[400, 600], key="zpro_pwhlist")
    st.caption("By Arzaq Altairy")

def vlp_pwf(Q, Pwh, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id):
    if Q < 0: Q = 0.0
    N = 50; dz = Depth / N; P = float(Pwh); T_surf = 80.0
    for i in range(N):
        depth_i = (i+0.5)*dz
        T_i = T_surf + (T_res - T_surf)*(depth_i/Depth)
        pvt = pvt_at(max(P,50), T_i, API, gas_gravity, GOR)
        Bo, Zf = pvt["Bo"], pvt["Z"]
        fw = WC/100.0
        rho_o = 141.5/(131.5+API)*62.4; rho_w = 62.4
        rho_mix = (1-fw)*rho_o + fw*rho_w
        area = np.pi*(tubing_id/12/2)**2
        q_ft3s = (Q*(1-fw)*Bo + Q*fw*1.0)*5.615/86400.0
        v = q_ft3s / max(area, 1e-6)
        f = 0.02
        dP_fric = f * rho_mix * v**2 / (2*32.2*(tubing_id/12)) * dz / 144.0
        dP_hydro = rho_mix * dz / 144.0
        if P < 2000 and GOR > 1000:
            dP_hydro *= 0.9
        P += dP_hydro + dP_fric
        if P > 10000: break
    return float(P)

AOF = vogel_aof(Pr, Pb, PI_used)
Q_grid = np.linspace(0, AOF*1.1, 100)
P_inflow = np.array([vogel_pwf(Pr, Pb, PI_used, q) for q in Q_grid])
P_vlp_base = np.array([vlp_pwf(q, pwh_input, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id) for q in Q_grid])
diff = P_inflow - P_vlp_base
idx = np.where(np.diff(np.sign(diff)) != 0)[0]
if len(idx)>0:
    i = idx[0]
    Q_nodal = float(Q_grid[i] + (Q_grid[i+1]-Q_grid[i])*abs(diff[i])/(abs(diff[i])+abs(diff[i+1])))
    Pwf_nodal = float(vogel_pwf(Pr, Pb, PI_used, Q_nodal))
else:
    Q_nodal, Pwf_nodal = 0.0, float(Pr)

# Save nodal for ESP / FieldSense - read-only for them
st.session_state["chain_nodal"] = st.session_state.get("chain_nodal", {})
st.session_state["chain_nodal"][active] = {"Q_nodal": float(Q_nodal), "Pwf_nodal": float(Pwf_nodal), "Pwh": float(pwh_input), "PI": float(PI_used)}

c1,c2,c3,c4 = st.columns(4)
c1.metric("PI (Z1)", f"{PI_used:.2f}")
c2.metric("AOF", f"{AOF:,.0f} bpd")
c3.metric("Q Nodal", f"{Q_nodal:,.0f} bpd")
c4.metric("Pwf Nodal", f"{Pwf_nodal:.0f} psi")
st.caption(f"Q_test={Q_test:.0f} @ {Pwf_test:.0f} psi | Gap to Nodal: {Q_nodal - Q_test:+.0f} bpd")

fig = go.Figure()
fig.add_trace(go.Scatter(x=Q_grid, y=P_inflow, mode="lines", name="IPR Vogel", line=dict(color="#1E3A8A", width=3)))
fig.add_trace(go.Scatter(x=Q_grid, y=P_vlp_base, mode="lines", name=f"VLP Pwh={pwh_input:.0f}", line=dict(color="#EF4444", width=3)))
for pwh_s in pwh_list:
    if pwh_s == pwh_input: continue
    Pv = np.array([vlp_pwf(q, pwh_s, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id) for q in Q_grid])
    fig.add_trace(go.Scatter(x=Q_grid, y=Pv, mode="lines", name=f"VLP Pwh={pwh_s}", line=dict(color="#9CA3AF", width=1, dash="dot")))
if Q_nodal>0:
    fig.add_trace(go.Scatter(x=[Q_nodal], y=[Pwf_nodal], mode="markers", name=f"Operating {Q_nodal:.0f}", marker=dict(color="#10B981", size=14, symbol="star")))
fig.update_layout(title=f"ZPro Nodal - {active}", xaxis_title="Q (bpd)", yaxis_title="Pwf (psi)", template="plotly_white", height=480)
st.plotly_chart(fig, use_container_width=True)

# Sensitivity Table - Pwh vs Q
sens = []
for pwh_s in sorted(set([200,400,600,800,1000] + [pwh_input])):
    Pv = np.array([vlp_pwf(q, pwh_s, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id) for q in Q_grid])
    d = P_inflow - Pv
    ii = np.where(np.diff(np.sign(d))!=0)[0]
    q_s = float(Q_grid[ii[0]]) if len(ii)>0 else 0.0
    sens.append({"Pwh (psi)": pwh_s, "Q Nodal (bpd)": round(q_s,0)})
st.dataframe(pd.DataFrame(sens), use_container_width=True, hide_index=True)
st.caption("Method: IPR Vogel Core | VLP 50 seg, PVT Core | Operating = Intersection | Sensitivity is display only, does not change PI | Core: core_physics.py")
st.caption("© 2026 Eng. Arzaq Al-Tairy | ZPro V2.0 | Z-PETROL v6")
