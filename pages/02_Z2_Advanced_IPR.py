# pages/02_Z2_Advanced_IPR.py - Z2 v7 | Z-PETROL v7
# RULES:
# 1. NO Re-Tuning. Z1 already tuned PI by Skin. Z2 reads PI from Chain.
# 2. Chain PI is float, NOT dict. Use utils.get_chain_pi().
# 3. VLP: Hydrostatic + Friction, 50 segments, PVT from Core, No cap.
# 4. Professional Layout: Header + Audit + 4 KPI + Chart + Table + Report
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import vogel_q, vogel_pwf, vogel_aof, pvt_at, validate_well_inputs, get_model_recommendation
from utils import check_password, sidebar_global_well, get_chain_pi, download_report

st.set_page_config(page_title="Z2 - Advanced IPR + Nodal | Z-PETROL v7", layout="wide", page_icon="📈")
if not check_password():
    st.stop()

active, GW, mode_chain = sidebar_global_well()

Pr = float(GW.get("Pr", 3200)); Pb = float(GW.get("Pb", 2500))
Q_test = float(GW.get("Q_test", 0) or 0)
Pwf_test = float(GW.get("Pwf", Pr * 0.66) or Pr * 0.66)
GOR = float(GW.get("GOR", 800) or 800); API = float(GW.get("API", 35) or 35)
WC = float(GW.get("WC", 20) or 20); Depth = float(GW.get("Depth", 8000) or 8000)
# FIX: GW keys are Tubing_ID / THP, not Tubing / Pwh
Tubing_ID_GW = float(GW.get("Tubing_ID", 2.875) or 2.875)
THP_GW = float(GW.get("THP", 150) or 150)
field = str(GW.get("field", "Alif"))

# --- Validation FIRST ---
errs = validate_well_inputs(Pr, Pb, Q_test, Pwf_test, GOR, API, WC, Depth)
has_error = any(l == "ERROR" for l, _ in errs)

# --- PI from Z1 Chain - NO RETUNING - FIXED ---
# Old code: chain = session_state["chain_PI"].get(active) -> broke in v7 (float, not dict)
# New code: get_chain_pi() returns float or None
chain_pi = get_chain_pi()
if chain_pi is not None and chain_pi > 0:
    PI_used = float(chain_pi)
    PI_source = "Z1 Tuned"
    tune_status = f"Z1_TUNED_PI={PI_used:.3f}"
else:
    PI_used = float(GW.get("PI", 0.8))
    PI_source = "GW Manual (Z1 NOT run)"
    tune_status = "Z1_NOT_RUN_USE_GW_PI"
S_tuned = float(st.session_state.get("chain_S_tuned", GW.get("S", 5.0)))
model_name = get_model_recommendation(Pr, Pb) if get_model_recommendation else ""

# --- 1. HEADER ---
st.markdown(f"""
<div style="background: linear-gradient(135deg,#0F172A,#1E3A8A); padding:22px; border-radius:12px; color:white;">
  <div style="display:flex; justify-content:space-between; align-items:center;">
    <div>
      <h1 style="margin:0; font-size:28px;">Z2 - Advanced IPR + Nodal</h1>
      <p style="margin:6px 0 0 0; opacity:0.85; font-size:14px;">Vogel + VLP | Well: {active} | Field: {field} | PI from Z1: {PI_used:.3f}</p>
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
  <b>Source:</b> {mode_chain} &nbsp;|&nbsp; <b>PI Source:</b> {PI_source} &nbsp;|&nbsp; <b>S_tuned:</b> {S_tuned:.1f} &nbsp;|&nbsp; <b>Model:</b> {model_name} &nbsp;|&nbsp; <b>Q_test:</b> {Q_test:.0f} bpd (NOT overwritten) &nbsp;|&nbsp; <b>Version:</b> v7.0.0
</div>
""", unsafe_allow_html=True)

for level, msg in errs:
    if level == "ERROR":
        st.error(msg)
    elif level == "WARNING":
        st.warning(msg)
if has_error:
    st.stop()
if "Z1_NOT_RUN" in tune_status:
    st.warning("Z1 not run yet. PI is from Library / Manual. Run Z1 first for tuned PI.")

# --- 3. PAGE INPUTS ---
with st.sidebar:
    st.markdown("---")
    st.header("Z2 - VLP Inputs")
    T_res = st.number_input("T_res (F)", value=float(80.0 + Depth * 0.015), step=5.0, key="z2_Tres", help="From Depth gradient, editable.")
    gas_gravity = st.number_input("Gas Gravity", value=float(GW.get("gas_gravity", 0.75)), step=0.01, key="z2_gg")
    tubing_id = st.number_input("Tubing ID (in)", value=float(Tubing_ID_GW), step=0.01, key="z2_tub", help="Inner diameter, not OD.")
    pwh_input = st.number_input("Pwh / THP (psi)", value=float(THP_GW), step=10.0, key="z2_pwh")
    st.caption("By Arzaq Altairy")

# --- VLP - Corrected Units ---
# Hydrostatic: rho_mix (lb/ft3) * dz (ft) / 144 = psi
# Friction: Darcy-Weisbach: dP = f * (L/D) * rho * v^2 / (2*g_c) / 144
# All in Field Units. No cap. 50 segments.
def vlp_pwf(Q, Pwh, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id):
    if Q < 0:
        Q = 0.0
    if tubing_id <= 0 or Depth <= 0:
        return float(Pwh)
    N = 50
    dz = Depth / N
    P = float(Pwh)
    T_surf = 80.0
    # Geometry - once
    D_ft = tubing_id / 12.0  # ft
    area_ft2 = np.pi * (D_ft / 2.0) ** 2
    fw = max(0.0, min(1.0, WC / 100.0))
    # Oil specific gravity
    gamma_o = 141.5 / (131.5 + API) if API > -131 else 0.85
    for i in range(N):
        depth_i = (i + 0.5) * dz
        T_i = T_surf + (T_res - T_surf) * (depth_i / Depth)
        pvt = pvt_at(max(P, 50), T_i, API, gas_gravity, GOR)
        Bo, Zf, mu_o = pvt["Bo"], pvt["Z"], pvt["mu_o"]
        Rs = pvt["Rs"]
        # Rates at condition i
        Qo = Q * (1 - fw)
        Qw = Q * fw
        # Liquid volume at condition (bpd -> ft3/s)
        # Oil: Qo * Bo, Water: Qw * 1.0, Gas free: simplified, ignored in velocity for screening
        q_liq_ft3s = (Qo * Bo + Qw * 1.0) * 5.615 / 86400.0
        v_mix = q_liq_ft3s / max(area_ft2, 1e-6)  # ft/s
        # Densities - lb/ft3
        # Oil density at condition: gamma_o * 62.4 / Bo (Bo expands oil, lowers density)
        rho_o = gamma_o * 62.4 / max(Bo, 1.0)
        rho_w = 62.4
        rho_mix = (1 - fw) * rho_o + fw * rho_w
        # Friction - Moody turbulent, f ~ 0.02 for tubing, Re correction simplified
        # Re = rho * v * D / mu - if low Re, f higher
        # mu_mix in cp -> lb/ft-s: 1 cp = 0.000672 lb/ft-s
        mu_mix_cps = max(mu_o * (1 - fw) + 1.0 * fw, 0.2)
        mu_lbfts = mu_mix_cps * 0.000672
        Re = rho_mix * max(v_mix, 0.01) * D_ft / max(mu_lbfts, 1e-6)
        if Re < 2000:
            f = max(64.0 / max(Re, 1.0), 0.02)
        else:
            # Blasius for smooth tubing
            f = 0.316 * Re ** (-0.25)
            f = max(min(f, 0.05), 0.012)
        # dP friction in psi
        # f * (dz / D) * rho * v^2 / (2 * g_c) / 144, g_c = 32.2 lbm-ft / lbf-s2
        dP_fric = f * (dz / D_ft) * rho_mix * v_mix ** 2 / (2 * 32.2) / 144.0
        dP_hydro = rho_mix * dz / 144.0
        P = P + dP_hydro + dP_fric
        if P > 15000:
            break
    return float(P)

# --- Nodal Solve: Vogel(Pwf) = VLP(Q) ---
AOF = vogel_aof(Pr, Pb, PI_used)
Q_grid = np.linspace(0, AOF * 1.05 if AOF > 0 else 100, 100)
P_inflow = np.array([vogel_pwf(Pr, Pb, PI_used, q) for q in Q_grid])
P_vlp = np.array([vlp_pwf(q, pwh_input, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id) for q in Q_grid])
diff = P_inflow - P_vlp
idx = np.where(np.diff(np.sign(diff)) != 0)[0]
if len(idx) > 0:
    i = idx[0]
    denom = abs(diff[i]) + abs(diff[i + 1])
    Q_nodal = float(Q_grid[i] + (Q_grid[i + 1] - Q_grid[i]) * abs(diff[i]) / denom if denom > 0 else Q_grid[i])
    Pwf_nodal = float(vogel_pwf(Pr, Pb, PI_used, Q_nodal))
    nodal_status = "SOLVED - Intersection Found"
else:
    # No crossing: VLP always above IPR -> well does not flow naturally
    if np.all(diff < 0):
        Q_nodal = 0.0
        Pwf_nodal = float(Pr)
        nodal_status = "NO FLOW - VLP > IPR at all rates. Needs Artificial Lift (ESP / Gas Lift)."
    else:
        Q_nodal = float(Q_grid[-1])
        Pwf_nodal = float(P_inflow[-1])
        nodal_status = "VLP < IPR at all rates - Check Pwh / Tubing."

# Save Nodal for ZPro / ZESP Chain
st.session_state["chain_Q_nodal"] = float(Q_nodal)
st.session_state["chain_Pwf_nodal"] = float(Pwf_nodal)
st.session_state["chain_VLP_Pwh"] = float(pwh_input)

# --- 4. KPI ---
c1, c2, c3, c4 = st.columns(4)
c1.metric("PI (from Z1)", f"{PI_used:.3f} bpd/psi")
c2.metric("AOF", f"{AOF:,.0f} bpd")
c3.metric("Q Nodal (Operating)", f"{Q_nodal:,.0f} bpd")
c4.metric("Pwf Nodal", f"{Pwf_nodal:.0f} psi")
st.caption(f"Status: {tune_status} | Nodal: {nodal_status} | VLP: 50 seg, Core PVT, No cap | Q_test={Q_test:.0f} @ Pwf_test={Pwf_test:.0f} | Tubing {tubing_id:.3f} in | Pwh {pwh_input:.0f} psi")
if "NO FLOW" in nodal_status:
    st.warning("Well does not flow naturally. Go to ZESP / ZGasLift for artificial lift design. Do NOT force Q_nodal.")
elif "SOLVED" not in nodal_status:
    st.warning(nodal_status)

# --- 5. CHART ---
fig = go.Figure()
fig.add_trace(go.Scatter(x=Q_grid, y=P_inflow, mode="lines", name="IPR (Vogel)", line=dict(color="#1E3A8A", width=3)))
fig.add_trace(go.Scatter(x=Q_grid, y=P_vlp, mode="lines", name=f"VLP (Pwh={pwh_input:.0f})", line=dict(color="#EF4444", width=3)))
if Q_nodal > 0:
    fig.add_trace(go.Scatter(x=[Q_nodal], y=[Pwf_nodal], mode="markers", name=f"Operating {Q_nodal:.0f} @ {Pwf_nodal:.0f}", marker=dict(color="#10B981", size=14, symbol="star")))
if Q_test > 0:
    fig.add_trace(go.Scatter(x=[Q_test], y=[Pwf_test], mode="markers", name="Test Point", marker=dict(color="#F97316", size=12, symbol="diamond")))
fig.add_hline(y=Pr, line_dash="dot", line_color="grey", annotation_text=f"Pr {Pr:.0f}")
fig.add_hline(y=Pb, line_dash="dot", line_color="orange", annotation_text=f"Pb {Pb:.0f}")
fig.update_layout(title=f"Nodal - {active} | IPR vs VLP", xaxis_title="Q (bpd)", yaxis_title="Pwf (psi)", template="plotly_white", height=480, legend=dict(orientation="h", y=-0.15))
st.plotly_chart(fig, use_container_width=True)

# --- 6. TABLE ---
df = pd.DataFrame({"Q (bpd)": np.round(Q_grid, 0), "P_Inflow Vogel (psi)": np.round(P_inflow, 0), "P_VLP (psi)": np.round(P_vlp, 0)})
st.dataframe(df.iloc[::5], use_container_width=True, hide_index=True)
st.caption("Method: IPR = Vogel from Core | VLP = Hydrostatic + Friction, 50 seg, PVT from core_physics.pvt_at() | Operating = Intersection | No Factor tuning in Z2 | Core: core_physics.py v7")

# --- 7. REPORT + DOWNLOAD ---
results = {
    "PI_from_Z1_bpd_psi": f"{PI_used:.3f}",
    "PI_Source": PI_source,
    "Skin_Tuned": f"{S_tuned:.1f}",
    "AOF_bpd": f"{AOF:.0f}",
    "Q_Nodal_bpd": f"{Q_nodal:.0f}",
    "Pwf_Nodal_psi": f"{Pwf_nodal:.0f}",
    "Nodal_Status": nodal_status,
    "Tubing_ID_in": f"{tubing_id:.3f}",
    "Pwh_TH P_psi": f"{pwh_input:.0f}",
    "T_res_F": f"{T_res:.0f}",
    "Model": model_name,
}
download_report(active, "Z2_Nodal", GW, results, df)
st.caption("© 2026 Eng. Arzaq Al-Tairy | Z2 v7 | Z-PETROL v7")
