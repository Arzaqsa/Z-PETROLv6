# pages/03_ZPro_Nodal.py - ZPro v7 | Z-PETROL v7
# RULES:
# 1. NO Re-Tuning. PI from Z1 Chain (float).
# 2. NO new Q. Q_nodal from Z2 is the base. ZPro only adds Sensitivity.
# 3. Chain values are floats, NOT dicts. No [active] dicts.
# 4. VLP: Hydrostatic + Friction, 50 seg, PVT from Core, No cap.
# 5. Professional Layout: Header + Audit + 4 KPI + Chart + Table + Report
# FIX v7.4.4: VLP includes Free Gas (Homogeneous) - SAME as Z2. No Factor.
# FIX v7.4.5: T_res from GW['T_F'] + Chart hides Q=0 Static point - SAME as Z2.
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import vogel_q, vogel_pwf, vogel_aof, pvt_at, validate_well_inputs, get_model_recommendation
from utils import check_password, sidebar_global_well, get_chain_pi, download_report

st.set_page_config(page_title="ZPro - Nodal + Sensitivity | Z-PETROL v7", layout="wide", page_icon="🎯")
if not check_password():
    st.stop()

active, GW, mode_chain = sidebar_global_well()

Pr = float(GW.get("Pr", 3200)); Pb = float(GW.get("Pb", 2500))
Q_test = float(GW.get("Q_test", 0) or 0); Pwf_test = float(GW.get("Pwf", Pr * 0.66) or Pr * 0.66)
GOR = float(GW.get("GOR", 800) or 800); API = float(GW.get("API", 35) or 35)
WC = float(GW.get("WC", 20) or 20); Depth = float(GW.get("Depth", 8000) or 8000)
Tubing_ID_GW = float(GW.get("Tubing_ID", 2.875) or 2.875)
THP_GW = float(GW.get("THP", 150) or 150)
field = str(GW.get("field", "Alif"))

errs = validate_well_inputs(Pr, Pb, Q_test, Pwf_test, GOR, API, WC, Depth)
has_error = any(l == "ERROR" for l, _ in errs)

chain_pi = get_chain_pi()
if chain_pi is not None and chain_pi > 0:
    PI_used = float(chain_pi)
    PI_source = "Z1 Tuned"
else:
    PI_used = float(GW.get("PI", 0.8))
    PI_source = "GW Manual (Z1 NOT run)"
S_tuned = float(st.session_state.get("chain_S_tuned", GW.get("S", 5.0)))
model_name = get_model_recommendation(Pr, Pb) if get_model_recommendation else ""
Q_nodal_Z2 = st.session_state.get("chain_Q_nodal", None)

st.markdown(f"""
<div style="background: linear-gradient(135deg,#0F172A,#1E3A8A); padding:22px; border-radius:12px; color:white;">
  <div style="display:flex; justify-content:space-between; align-items:center;">
    <div>
      <h1 style="margin:0; font-size:28px;">ZPro - Nodal + Sensitivity</h1>
      <p style="margin:6px 0 0 0; opacity:0.85; font-size:14px;">Well: {active} | Field: {field} | PI from Z1: {PI_used:.3f} | S_tuned: {S_tuned:.1f}</p>
    </div>
    <div style="text-align:right; font-size:13px; opacity:0.9;">
      <div>Z-PETROL v7</div>
      <div>Eng. Arzaq Al-Tairy</div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

z2_txt = f"Z2 Q_nodal: {float(Q_nodal_Z2):.0f} bpd" if Q_nodal_Z2 is not None else "Z2 NOT run yet"
st.markdown(f"""
<div style="background:#F1F5F9; padding:10px 14px; border-radius:8px; border-left:4px solid #1E3A8A; font-size:13px; margin:12px 0;">
  <b>Source:</b> {mode_chain} &nbsp;|&nbsp; <b>PI Source:</b> {PI_source} &nbsp;|&nbsp; <b>{z2_txt}</b> &nbsp;|&nbsp; <b>Model:</b> {model_name} &nbsp;|&nbsp; <b>Version:</b> v7.0.0
</div>
""", unsafe_allow_html=True)

for level, msg in errs:
    if level == "ERROR":
        st.error(msg)
    elif level == "WARNING":
        st.warning(msg)
if has_error:
    st.stop()

# --- 3. PAGE INPUTS ---
with st.sidebar:
    st.markdown("---")
    st.header("ZPro - Nodal Inputs")
    # FIX v7.4.5: SAME as Z2 - T_res from GW['T_F'] first, Gradient fallback only.
    T_res_default = float(GW.get("T_F", 80.0 + Depth * 0.015))
    T_res = st.number_input("T_res (F)", value=float(T_res_default), step=5.0, key="zpro_Tres", help="From Global Well T_F. Gradient is fallback only.")
    gas_gravity = st.number_input("Gas Gravity", value=float(GW.get("gas_gravity", 0.75)), step=0.01, key="zpro_gg")
    pwh_input = st.number_input("Pwh / THP (psi)", value=float(THP_GW), step=10.0, key="zpro_pwh")
    tubing_id = st.number_input("Tubing ID (in)", value=float(Tubing_ID_GW), step=0.01, key="zpro_tub")
    st.markdown("---")
    st.header("Sensitivity - Display Only")
    st.caption("Sensitivity shows curves, does NOT change operating point or PI.")
    pwh_list = st.multiselect("Pwh Curves (psi)", [100, 200, 400, 600, 800, 1000], default=[200, 400, 600], key="zpro_pwhlist")
    st.caption("By Arzaq Altairy")

# --- VLP - FIX v7.4.4: SAME AS Z2 - Homogeneous WITH Free Gas ---
# Old bug in ZPro: rho_mix = oil+water only, gas ignored -> Hydrostatic +750 psi -> Q_nodal 364 vs Z2 967
# New: V_g = Qo*(GOR-Rs)*Bg, rho_mix = (V_o*rho_o + V_w*rho_w + V_g*rho_g) / V_total
def vlp_pwf(Q, Pwh, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id):
    if Q < 0:
        Q = 0.0
    if tubing_id <= 0 or Depth <= 0:
        return float(Pwh)
    N = 50
    dz = Depth / N
    P = float(Pwh)
    T_surf = 80.0
    D_ft = tubing_id / 12.0
    area_ft2 = np.pi * (D_ft / 2.0) ** 2
    fw = max(0.0, min(1.0, WC / 100.0))
    gamma_o = 141.5 / (131.5 + API) if API > -131 else 0.85
    for i in range(N):
        depth_i = (i + 0.5) * dz
        T_i = T_surf + (T_res - T_surf) * (depth_i / Depth)
        pvt = pvt_at(max(P, 50), T_i, API, gas_gravity, GOR)
        Bo, Zf, mu_o = pvt["Bo"], pvt["Z"], pvt["mu_o"]
        Rs = pvt["Rs"]
        Qo = Q * (1 - fw)
        Qw = Q * fw
        V_o = Qo * Bo
        V_w = Qw * 1.0
        GOR_free = max(GOR - Rs, 0.0)
        T_R = T_i + 460.0
        Bg = 0.00504 * max(Zf, 0.1) * T_R / max(P, 50.0)
        V_g = Qo * GOR_free * Bg / 5.615 if Qo > 0 else 0.0
        V_total = V_o + V_w + V_g
        rho_o = gamma_o * 62.4 / max(Bo, 1.0)
        rho_w = 62.4
        rho_g = 2.684 * gas_gravity * max(P, 50.0) / (max(Zf, 0.1) * T_R)
        if V_total > 1e-9:
            rho_mix = (V_o * rho_o + V_w * rho_w + V_g * rho_g) / V_total
        else:
            rho_mix = (1 - fw) * rho_o + fw * rho_w
        q_total_ft3s = V_total * 5.615 / 86400.0
        v_mix = q_total_ft3s / max(area_ft2, 1e-6)
        mu_mix_cps = max(mu_o * (1 - fw) + 1.0 * fw, 0.2)
        mu_lbfts = mu_mix_cps * 0.000672
        Re = rho_mix * max(v_mix, 0.01) * D_ft / max(mu_lbfts, 1e-6)
        if Re < 2000:
            f = max(64.0 / max(Re, 1.0), 0.02)
        else:
            f = max(min(0.316 * Re ** (-0.25), 0.05), 0.012)
        dP_fric = f * (dz / D_ft) * rho_mix * v_mix ** 2 / (2 * 32.2) / 144.0
        dP_hydro = rho_mix * dz / 144.0
        P = P + dP_hydro + dP_fric
        if P > 15000:
            break
    return float(P)

def solve_nodal(Q_grid, P_inflow, P_vlp):
    diff = P_inflow - P_vlp
    idx = np.where(np.diff(np.sign(diff)) != 0)[0]
    if len(idx) > 0:
        i = idx[0]
        denom = abs(diff[i]) + abs(diff[i + 1])
        Q_n = float(Q_grid[i] + (Q_grid[i + 1] - Q_grid[i]) * abs(diff[i]) / denom if denom > 0 else Q_grid[i])
        P_n = float(vogel_pwf(Pr, Pb, PI_used, Q_n))
        return Q_n, P_n, "SOLVED"
    if np.all(diff < 0):
        return 0.0, float(Pr), "NO_FLOW"
    return float(Q_grid[-1]), float(P_inflow[-1]), "NO_CROSS"

AOF = vogel_aof(Pr, Pb, PI_used)
Q_grid = np.linspace(0, AOF * 1.05 if AOF > 0 else 100, 100)
P_inflow = np.array([vogel_pwf(Pr, Pb, PI_used, q) for q in Q_grid])
P_vlp_base = np.array([vlp_pwf(q, pwh_input, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id) for q in Q_grid])
Q_nodal, Pwf_nodal, nodal_status = solve_nodal(Q_grid, P_inflow, P_vlp_base)

st.session_state["chain_Q_nodal"] = float(Q_nodal)
st.session_state["chain_Pwf_nodal"] = float(Pwf_nodal)
st.session_state["chain_VLP_Pwh"] = float(pwh_input)
st.session_state["chain_ZPro_Pwh"] = float(pwh_input)

c1, c2, c3, c4 = st.columns(4)
c1.metric("PI (Z1)", f"{PI_used:.3f} bpd/psi")
c2.metric("AOF", f"{AOF:,.0f} bpd")
c3.metric("Q Nodal", f"{Q_nodal:,.0f} bpd")
c4.metric("Pwf Nodal", f"{Pwf_nodal:.0f} psi")
gap = Q_nodal - Q_test if Q_test > 0 else 0
st.caption(f"Q_test={Q_test:.0f} @ {Pwf_test:.0f} psi | Gap to Nodal: {gap:+.0f} bpd | Nodal: {nodal_status} | Tubing {tubing_id:.3f} in | Pwh {pwh_input:.0f} psi")
if nodal_status == "NO_FLOW":
    st.warning("NO FLOW - VLP > IPR at all rates. Needs Artificial Lift. Go to ZESP / ZGasLift.")
elif nodal_status != "SOLVED":
    st.warning(f"Nodal: {nodal_status} - Check Pwh / Tubing.")

# --- 5. CHART - FIX v7.4.5: Display from Q>0 only, SAME as Z2 ---
Q_plot = Q_grid[1:]
P_inflow_plot = P_inflow[1:]
P_vlp_plot = P_vlp_base[1:]
fig = go.Figure()
fig.add_trace(go.Scatter(x=Q_plot, y=P_inflow_plot, mode="lines", name="IPR Vogel", line=dict(color="#1E3A8A", width=3)))
fig.add_trace(go.Scatter(x=Q_plot, y=P_vlp_plot, mode="lines", name=f"VLP Pwh={pwh_input:.0f}", line=dict(color="#EF4444", width=3)))
for pwh_s in pwh_list:
    if abs(pwh_s - pwh_input) < 1:
        continue
    Pv = np.array([vlp_pwf(q, pwh_s, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id) for q in Q_grid])
    fig.add_trace(go.Scatter(x=Q_plot, y=Pv[1:], mode="lines", name=f"VLP Pwh={pwh_s}", line=dict(color="#9CA3AF", width=1, dash="dot")))
if Q_nodal > 0:
    fig.add_trace(go.Scatter(x=[Q_nodal], y=[Pwf_nodal], mode="markers", name=f"Operating {Q_nodal:.0f}", marker=dict(color="#10B981", size=14, symbol="star")))
if Q_test > 0:
    fig.add_trace(go.Scatter(x=[Q_test], y=[Pwf_test], mode="markers", name="Test Point", marker=dict(color="#F97316", size=12, symbol="diamond")))
fig.add_hline(y=Pr, line_dash="dot", line_color="grey", annotation_text=f"Pr {Pr:.0f}")
fig.add_hline(y=Pb, line_dash="dot", line_color="orange", annotation_text=f"Pb {Pb:.0f}")
fig.update_layout(title=f"ZPro Nodal - {active}", xaxis_title="Q (bpd)", yaxis_title="Pwf (psi)", template="plotly_white", height=480, legend=dict(orientation="h", y=-0.15))
st.plotly_chart(fig, use_container_width=True)

sens = []
for pwh_s in sorted(set([200, 400, 600, 800, 1000] + [pwh_input] + list(pwh_list))):
    Pv = np.array([vlp_pwf(q, pwh_s, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id) for q in Q_grid])
    q_s, _, st_s = solve_nodal(Q_grid, P_inflow, Pv)
    sens.append({"Pwh (psi)": pwh_s, "Q Nodal (bpd)": round(q_s, 0), "Status": st_s})
df_sens = pd.DataFrame(sens)
st.subheader("Sensitivity - Pwh vs Q Nodal")
st.dataframe(df_sens, use_container_width=True, hide_index=True)
st.caption("Sensitivity is display only. It does NOT change PI, Q_nodal base, or Chain.")

df = pd.DataFrame({"Q (bpd)": np.round(Q_grid, 0), "P_Inflow Vogel (psi)": np.round(P_inflow, 0), "P_VLP Base (psi)": np.round(P_vlp_base, 0)})
st.dataframe(df.iloc[::5], use_container_width=True, hide_index=True)
st.caption("Method: IPR Vogel Core | VLP 50 seg, PVT Core + Free Gas Homogeneous | Operating = Intersection | Sensitivity is display only, does not change PI | Core: core_physics.py v7 | Chart: Q=0 Static excluded from display only")

results = {
    "PI_from_Z1_bpd_psi": f"{PI_used:.3f}",
    "PI_Source": PI_source,
    "Skin_Tuned": f"{S_tuned:.1f}",
    "AOF_bpd": f"{AOF:.0f}",
    "Q_Nodal_bpd": f"{Q_nodal:.0f}",
    "Pwf_Nodal_psi": f"{Pwf_nodal:.0f}",
    "Nodal_Status": nodal_status,
    "Gap_to_Test_bpd": f"{gap:+.0f}",
    "Tubing_ID_in": f"{tubing_id:.3f}",
    "Pwh_TH P_psi": f"{pwh_input:.0f}",
    "T_res_F": f"{T_res:.0f}",
    "Model": model_name,
}
df_report = df.iloc[1:].reset_index(drop=True)
download_report(active, "ZPro_Nodal", GW, results, df_report)
st.download_button("Download Sensitivity Table (.csv)", data=df_sens.to_csv(index=False).encode("utf-8"), file_name=f"{active}_ZPro_Sensitivity.csv", mime="text/csv", use_container_width=True, key="dl_zpro_sens")
st.caption("© 2026 Eng. Arzaq Al-Tairy | ZPro v7 | Z-PETROL v7")
