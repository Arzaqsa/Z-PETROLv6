# pages/04_ZESP_Design.py - ZESP V2.0 | Z-PETROL v6
# FIXED: No Factor 0.1-10, Motor Eff once, No Friction cap 800, PIP from IPR, Q from ZPro Nodal
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import vogel_q, vogel_pwf, vogel_aof, pvt_at
from utils import check_password, sidebar_global_well

st.set_page_config(page_title="ZESP - ESP Design | Z-PETROL v6", layout="wide", page_icon="⚡")
if not check_password():
    st.stop()

active, GW, mode_chain = sidebar_global_well()
Pr = float(GW.get("Pr", 3200)); Pb = float(GW.get("Pb", 2500))
Q_test = float(GW.get("Q_test", 0) or 0); Pwf_test = float(GW.get("Pwf", Pr*0.66) or Pr*0.66)
GOR = float(GW.get("GOR", 500) or 500); API = float(GW.get("API", 35) or 35)
WC = float(GW.get("WC", 0) or 0); Depth = float(GW.get("Depth", 8000) or 8000)
Tubing = float(GW.get("Tubing", 2.88) or 2.88); Pwh = float(GW.get("Pwh", 500) or 500)
field = str(GW.get("field", ""))

chain = st.session_state.get("chain_PI", {}).get(active, {})
PI_used = float(chain.get("PI", GW.get("PI", 0.8)))
nodal = st.session_state.get("chain_nodal", {}).get(active, {})
Q_nodal = float(nodal.get("Q_nodal", Q_test))
Pwf_nodal = float(nodal.get("Pwf_nodal", Pwf_test))

st.markdown(f"""
<div style="background: linear-gradient(180deg,#1E3A8A,#2563EB); padding:22px; border-radius:12px; color:white;">
  <h1 style="margin:0;">ZESP - ESP Design V2.0</h1>
  <p style="margin:8px 0 0 0;">Well: {active} | Field: {field} | PI from Z1: {PI_used:.2f} | Q Nodal from ZPro: {Q_nodal:.0f} bpd</p>
</div>
""", unsafe_allow_html=True)
st.markdown("---")

with st.sidebar:
    st.header("ESP Design Inputs")
    T_res = st.number_input("T_res (F)", 100.0, 350.0, float(80.0 + Depth*0.015), 5.0, key="esp_Tres")
    gas_gravity = st.number_input("Gas Gravity", 0.55, 1.0, 0.70, 0.01, key="esp_gg")
    Q_design = st.number_input("Q Design (bpd) - from ZPro Nodal", 0.0, 10000.0, float(Q_nodal), 50.0, key="esp_Q")
    pump_depth = st.number_input("Pump Depth (ft)", 1000.0, 12000.0, float(Depth*0.9), 100.0, key="esp_pdepth")
    pwh_input = st.number_input("Pwh (psi)", 0.0, 2000.0, float(Pwh), 10.0, key="esp_pwh")
    tubing_id = st.number_input("Tubing ID (in)", 1.0, 5.0, float(Tubing), 0.01, key="esp_tub")
    st.markdown("---")
    st.header("Pump - Approximate Curve")
    st.caption("Curve is approximate, NOT REDA catalog. Use vendor catalog for final selection.")
    head_at_BEP = st.number_input("Head per Stage @ BEP (ft)", 10.0, 60.0, 25.0, 1.0, key="esp_head")
    q_bep = st.number_input("Q @ BEP (bpd)", 500.0, 10000.0, 2500.0, 100.0, key="esp_qbep")
    pump_eff = st.number_input("Pump Eff @ BEP", 0.3, 0.85, 0.65, 0.01, key="esp_peff")
    motor_eff = st.number_input("Motor Eff", 0.7, 0.95, 0.90, 0.01, key="esp_meff")
    motor_volt = st.number_input("Motor Voltage (V)", 500.0, 4000.0, 2000.0, 100.0, key="esp_volt")
    motor_pf = st.number_input("Power Factor", 0.7, 0.95, 0.85, 0.01, key="esp_pf")
    st.caption("By Arzaq Altairy")

# --- PIP from IPR - NOT max(800, min(Pb*0.7, Pr*0.6)) ---
Pwf_design = float(vogel_pwf(Pr, Pb, PI_used, Q_design)) if Q_design > 0 else float(Pr)
# PIP = Pwf at pump depth, approx = Pwf at perforation + hydrostatic to pump
# If pump is above perforation, PIP < Pwf. Use hydrostatic correction.
depth_perf = Depth
delta_depth = max(0.0, depth_perf - pump_depth)
# Mixture gradient approx 0.35 psi/ft
PIP = max(50.0, Pwf_design - delta_depth*0.35)

# --- PVT at PIP ---
pvt = pvt_at(PIP, T_res, API, gas_gravity, GOR)
Bo, mu_o = pvt["Bo"], pvt["mu_o"]
fw = WC/100.0
SG_mix = (1-fw)*(141.5/(131.5+API)) + fw*1.0  # oil SG + water SG

# --- TDH - No cap ---
# TDH = (Pwh + friction - PIP) / (0.433*SG) + pump_depth
# Friction: Darcy-Weisbach, NO cap 800 ft
def friction_ft(Q, tubing_id, SG_mix):
    if Q <= 0: return 20.0
    area = np.pi*(tubing_id/12/2)**2
    q_ft3s = Q*5.615/86400.0
    v = q_ft3s / max(area, 1e-6)
    # Friction head ft = f * (L/D) * v^2/(2g)
    f = 0.02
    L = pump_depth
    h_f = f * (L/(tubing_id/12)) * (v**2/(2*32.2))
    return float(h_f)  # NO max 800 cap

h_f = friction_ft(Q_design, tubing_id, SG_mix)
# Head required
# Pwh to head: Pwh / (0.433*SG)
head_pwh = pwh_input / (0.433*SG_mix) if SG_mix>0 else 0
head_pip = PIP / (0.433*SG_mix) if SG_mix>0 else 0
TDH = max(0.0, head_pwh + pump_depth - head_pip + h_f)

# --- Pump Stages ---
# Head per stage at Q_design: factor = 1.15 -0.35*x -0.25*x^2, x=Q/Q_BEP
x = Q_design / max(q_bep, 1)
head_per_stage = head_at_BEP * max(0.2, (1.15 - 0.35*x - 0.25*x**2))
n_stages = int(np.ceil(TDH / max(head_per_stage, 1))) if head_per_stage>0 else 0
TDH_actual = n_stages * head_per_stage

# --- Power - Motor Eff ONCE ---
# Hydraulic HP = Q * TDH * SG / (3960 * pump_eff)
HHP = Q_design * TDH * SG_mix / 3960.0 if Q_design>0 else 0.0
# Shaft power = HHP / pump_eff
BHP_shaft = HHP / max(pump_eff, 0.1) if pump_eff>0 else 0.0
# Electrical power = Shaft / motor_eff
kW_elec = BHP_shaft * 0.746 / max(motor_eff, 0.1)
# Amps: P_elec = sqrt(3)*V*I*PF => I = P_elec / (sqrt3*V*PF)
# FIX: Do NOT divide by motor_eff again. BHP_shaft already / motor_eff in kW_elec.
amps = (kW_elec*1000) / (np.sqrt(3)*motor_volt*motor_pf) if motor_volt>0 else 0.0

c1,c2,c3,c4 = st.columns(4)
c1.metric("Q Design", f"{Q_design:.0f} bpd")
c2.metric("Pwf Design (IPR)", f"{Pwf_design:.0f} psi")
c3.metric("PIP", f"{PIP:.0f} psi")
c4.metric("TDH", f"{TDH:,.0f} ft")
c1b,c2b,c3b,c4b = st.columns(4)
c1b.metric("Stages", f"{n_stages}")
c2b.metric("Head/Stage @ Q", f"{head_per_stage:.1f} ft")
c3b.metric("BHP Shaft", f"{BHP_shaft:.1f} HP")
c4b.metric("Amps (Corrected)", f"{amps:.1f} A")
st.caption(f"Friction = {h_f:.0f} ft (NO cap) | SG_mix={SG_mix:.2f} | Bo={Bo:.3f} | HHP={HHP:.1f} | kW elec={kW_elec:.1f} | Pump operating at {x*100:.0f}% of BEP")
if x < 0.6 or x > 1.2:
    st.warning(f"⚠️ Pump operating at {x*100:.0f}% of BEP - Outside 60-120% range. Select different pump size.")
if amps > 100:
    st.warning(f"⚠️ Amps {amps:.0f} A high - Check motor rating.")

# Curve
Qc = np.linspace(0, q_bep*1.6, 50)
head_c = head_at_BEP * np.maximum(0.2, (1.15 - 0.35*(Qc/q_bep) - 0.25*(Qc/q_bep)**2)) * n_stages
fig = go.Figure()
fig.add_trace(go.Scatter(x=Qc, y=head_c, mode="lines", name=f"Pump Curve {n_stages} stages (Approx)", line=dict(color="#1E3A8A", width=3)))
fig.add_trace(go.Scatter(x=[Q_design], y=[TDH], mode="markers", name=f"Design {Q_design:.0f} @ {TDH:.0f} ft", marker=dict(color="#EF4444", size=14, symbol="star")))
fig.update_layout(title=f"ESP Pump Curve - {active} (Approximate)", xaxis_title="Q (bpd)", yaxis_title="Head (ft)", template="plotly_white", height=400)
st.plotly_chart(fig, use_container_width=True)
st.caption("Method: PIP from Vogel IPR, TDH = (Pwh + Friction - PIP)/(0.433*SG) + Depth, No Friction cap, Motor Eff once. For final selection use vendor catalog. Core: core_physics.py")
st.caption("© 2026 Eng. Arzaq Al-Tairy | ZESP V2.0 | Z-PETROL v6")
