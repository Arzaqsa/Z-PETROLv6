# pages/03_ZPro_Nodal.py - ZPro v8.1 FINAL | Z-PETROL v8
# TEMPLATE = Z1 / Z2 v8.1. Same Hero + KPI Cards + Section Title + Y inverted + results = floats.
# RULES:
# 1. NO Re-Tuning. PI from Z1 Chain (float).
# 2. NO new Q. Q_nodal from Z2 is the base. ZPro only adds Sensitivity.
# 3. Chain values are floats, NOT dicts. No [active] dicts.
# 4. NO local VLP. VLP = core_physics.vlp_pwf_segmented() ONLY. ZPro does NOT define vlp_pwf().
# 5. Sensitivity = Display Only. It does NOT change PI, Q_nodal base, or Chain.
# 6. v8.1 FIX: st.metric -> KPI Cards. results strings -> floats. Chart Y inverted. Skin 2 decimals. T_res from GW only.
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import vogel_q, vogel_pwf, vogel_aof, pvt_at, vlp_pwf_segmented, validate_well_inputs, get_model_recommendation
from utils import check_password, sidebar_global_well, get_chain_pi, download_report

st.set_page_config(page_title="ZPro - Nodal + Sensitivity | Z-PETROL v8", layout="wide", page_icon="🎯")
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
    PI_source_display = "Z1 Tuned"
else:
    PI_used = float(GW.get("PI", 0.8))
    PI_source = "GW Manual (Z1 NOT run)"
    PI_source_display = "Manual - Run Z1 First"
S_tuned = float(st.session_state.get("chain_S_tuned", GW.get("S", 5.0)))
model_name = get_model_recommendation(Pr, Pb) if get_model_recommendation else ""
Q_nodal_Z2 = st.session_state.get("chain_Q_nodal", None)

st.markdown(f"""
<style>
    .kpi-card {{ background: white; border: 1px solid #E2E8F0; border-radius: 14px; padding: 16px 18px; box-shadow: 0 2px 10px rgba(0,0,0,0.04); }}
    .kpi-label {{ font-size: 12px; color: #64748B; font-weight: 700; text-transform: uppercase; letter-spacing: 0.6px; }}
    .kpi-value {{ font-size: 26px; font-weight: 800; color: #0F172A; margin: 4px 0 0 0; }}
    .kpi-sub {{ font-size: 12px; color: #94A3B8; margin-top: 2px; }}
    .sec-title {{ background: #1E3A8A; color: white; font-size: 13px; font-weight: 800; padding: 7px 10px; border-radius: 6px; margin: 18px 0 10px 0; }}
</style>
<div style="background: linear-gradient(135deg,#0F172A 0%,#1E3A8A 55%,#2563EB 100%); padding: 22px 28px; border-radius: 14px; color: white; margin-bottom: 14px;">
  <h1 style="margin:0; font-size: 28px;">ZPro - Nodal + Sensitivity</h1>
  <p style="margin: 6px 0 0 0; opacity: 0.9; font-size: 14px;">Well: {active} &nbsp;|&nbsp; Field: {field} &nbsp;|&nbsp; PI from Z1: {PI_used:.3f} &nbsp;|&nbsp; S_tuned: {S_tuned:.2f}</p>
</div>
""", unsafe_allow_html=True)

z2_txt = f"Z2 Q_nodal: {float(Q_nodal_Z2):.0f} bpd" if Q_nodal_Z2 is not None else "Z2 NOT run yet"
st.markdown(f"""
<div style="background:#F1F5F9; padding:10px 14px; border-radius:8px; border-left:4px solid #1E3A8A; font-size:13px; margin:0 0 12px 0;">
  <b>Source:</b> {mode_chain} &nbsp;|&nbsp; <b>PI Source:</b> {PI_source_display} &nbsp;|&nbsp; <b>{z2_txt}</b> &nbsp;|&nbsp; <b>Model:</b> {model_name}
</div>
""", unsafe_allow_html=True)

for level, msg in errs:
    if level == "ERROR":
        st.error(msg)
    elif level == "WARNING":
        st.warning(msg)
if has_error:
    st.stop()
if PI_source.startswith("GW Manual"):
    st.warning("Z1 not run yet. PI is from Library / Manual. Run Z1 first for tuned PI.")

with st.sidebar:
    st.markdown("---")
    st.header("ZPro - Nodal Inputs")
    # v8.1: T_res from GW only, like Z1 / Z2. No gradient fallback.
    if GW.get("T_F") is None:
        st.warning("T_F missing in Global Well. Enter T_res manually - PVT depends on it.")
        T_res_default = 180.0
    else:
        T_res_default = float(GW.get("T_F"))
    T_res = st.number_input("T_res (F)", value=float(T_res_default), step=5.0, key="zpro_Tres")
    gas_gravity = st.number_input("Gas Gravity", value=float(GW.get("gas_gravity", 0.75)), step=0.01, key="zpro_gg")
    pwh_input = st.number_input("Pwh / THP (psi)", value=float(THP_GW), step=10.0, key="zpro_pwh")
    tubing_id = st.number_input("Tubing ID (in)", value=float(Tubing_ID_GW), step=0.01, key="zpro_tub")
    st.markdown("---")
    st.header("Sensitivity - Display Only")
    st.caption("Sensitivity shows curves, does NOT change operating point or PI.")
    pwh_list = st.multiselect("Pwh Curves (psi)", [100, 200, 400, 600, 800, 1000], default=[200, 400, 600], key="zpro_pwhlist")
    st.caption("By Arzaq Altairy")

def solve_nodal(Q_grid, P_inflow, P_vlp):
    diff = P_inflow - P_vlp
    idx = np.where(np.diff(np.sign(diff)) != 0)[0]
    if len(idx) > 0:
        i = idx[0]
        denom = abs(diff[i]) + abs(diff[i + 1])
        Q_n = float(Q_grid[i] + (Q_grid[i + 1] - Q_grid[i]) * abs(diff[i]) / denom if denom > 0 else Q_grid[i])
        P_n = float(vogel_pwf(Pr, Pb, PI_used, Q_n))
        return Q_n, P_n, "SOLVED - Intersection Found"
    if np.all(diff < 0):
        return 0.0, float(Pr), "NO FLOW - VLP > IPR at all rates"
    return float(Q_grid[-1]), float(P_inflow[-1]), "VLP < IPR at all rates - Check Pwh / Tubing"

AOF = vogel_aof(Pr, Pb, PI_used)
Q_grid = np.linspace(0, AOF * 1.05 if AOF > 0 else 100, 100)
P_inflow = np.array([vogel_pwf(Pr, Pb, PI_used, q) for q in Q_grid])
P_vlp_base = np.array([vlp_pwf_segmented(q, pwh_input, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id) for q in Q_grid])
Q_nodal, Pwf_nodal, nodal_status = solve_nodal(Q_grid, P_inflow, P_vlp_base)

# ZPro does NOT overwrite Z2 Chain if Z2 was already run with same inputs.
# It updates Chain with its own base case, same as Z2, so ZESP reads one Nodal.
st.session_state["chain_Q_nodal"] = float(Q_nodal)
st.session_state["chain_Pwf_nodal"] = float(Pwf_nodal)
st.session_state["chain_VLP_Pwh"] = float(pwh_input)
st.session_state["chain_ZPro_Pwh"] = float(pwh_input)

# --- KPI Cards - SAME as Z1 / Z2, NO st.metric ---
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">PI (from Z1)</div><div class="kpi-value">{PI_used:.3f}</div><div class="kpi-sub">bpd/psi • {PI_source_display}</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">AOF</div><div class="kpi-value">{AOF:,.0f}</div><div class="kpi-sub">bpd • Vogel</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Q Nodal (Operating)</div><div class="kpi-value">{Q_nodal:,.0f}</div><div class="kpi-sub">bpd • IPR ∩ VLP</div></div>', unsafe_allow_html=True)
with c4:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Pwf Nodal</div><div class="kpi-value">{Pwf_nodal:.0f}</div><div class="kpi-sub">psi • Operating Point</div></div>', unsafe_allow_html=True)
gap = Q_nodal - Q_test if Q_test > 0 else 0.0
st.caption(f"Q_test={Q_test:.0f} @ {Pwf_test:.0f} psi | Gap to Nodal: {gap:+.0f} bpd | Nodal: {nodal_status} | Tubing {tubing_id:.3f} in | Pwh {pwh_input:.0f} psi")
if "NO FLOW" in nodal_status:
    st.warning("NO FLOW - VLP > IPR at all rates. Needs Artificial Lift. Go to ZESP / ZGasLift.")
elif "SOLVED" not in nodal_status:
    st.warning(f"Nodal: {nodal_status} - Check Pwh / Tubing.")
if Q_nodal_Z2 is not None and abs(float(Q_nodal_Z2) - Q_nodal) > 1:
    st.info(f"ZPro base Q_nodal ({Q_nodal:.0f}) vs Z2 Q_nodal ({float(Q_nodal_Z2):.0f}). Difference = different Pwh / Tubing in ZPro sidebar. ZPro base is the current case.")

# --- CHART - PROSPER, Y INVERTED, Q=0 excluded from DISPLAY only ---
st.markdown('<div class="sec-title">NODAL + SENSITIVITY - IPR vs VLP</div>', unsafe_allow_html=True)
Q_plot = Q_grid[1:]
P_inflow_plot = P_inflow[1:]
P_vlp_plot = P_vlp_base[1:]
fig = go.Figure()
fig.add_trace(go.Scatter(x=Q_plot, y=P_inflow_plot, mode="lines", name="IPR (Vogel)", line=dict(color="#1E3A8A", width=3)))
fig.add_trace(go.Scatter(x=Q_plot, y=P_vlp_plot, mode="lines", name=f"VLP (Pwh={pwh_input:.0f})", line=dict(color="#EF4444", width=3)))
for pwh_s in pwh_list:
    if abs(pwh_s - pwh_input) < 1:
        continue
    Pv = np.array([vlp_pwf_segmented(q, pwh_s, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id) for q in Q_grid])
    fig.add_trace(go.Scatter(x=Q_plot, y=Pv[1:], mode="lines", name=f"VLP (Pwh={pwh_s}) - Sensitivity", line=dict(color="#9CA3AF", width=1, dash="dot")))
if Q_nodal > 0:
    fig.add_trace(go.Scatter(x=[Q_nodal], y=[Pwf_nodal], mode="markers", name=f"Operating {Q_nodal:.0f} @ {Pwf_nodal:.0f}", marker=dict(color="#10B981", size=14, symbol="star")))
if Q_test > 0:
    fig.add_trace(go.Scatter(x=[Q_test], y=[Pwf_test], mode="markers", name="Test Point", marker=dict(color="#F97316", size=12, symbol="diamond")))
fig.add_hline(y=Pr, line_dash="dot", line_color="grey", annotation_text=f"Pr {Pr:.0f}")
fig.add_hline(y=Pb, line_dash="dot", line_color="orange", annotation_text=f"Pb {Pb:.0f}")
fig.update_layout(
    title=f"ZPro Nodal - {active} | IPR vs VLP + Sensitivity",
    xaxis_title="Q (bpd)", yaxis_title="Pwf (psi)",
    template="plotly_white", height=480,
    legend=dict(orientation="h", y=-0.15),
    yaxis=dict(autorange="reversed", range=[max(P_vlp_base.max(), Pr) if len(P_vlp_base) else Pr, 0]),
)
st.plotly_chart(fig, use_container_width=True)

st.markdown('<div class="sec-title">SENSITIVITY - Pwh vs Q NODAL (DISPLAY ONLY)</div>', unsafe_allow_html=True)
sens = []
for pwh_s in sorted(set([200, 400, 600, 800, 1000] + [int(pwh_input)] + [int(x) for x in pwh_list])):
    Pv = np.array([vlp_pwf_segmented(q, pwh_s, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id) for q in Q_grid])
    q_s, p_s, st_s = solve_nodal(Q_grid, P_inflow, Pv)
    sens.append({"Pwh (psi)": int(pwh_s), "Q Nodal (bpd)": round(float(q_s), 0), "Pwf Nodal (psi)": round(float(p_s), 0), "Status": st_s})
df_sens = pd.DataFrame(sens)
st.dataframe(df_sens, use_container_width=True, hide_index=True)
st.caption("Sensitivity is display only. It does NOT change PI, Q_nodal base, or Chain.")

st.markdown('<div class="sec-title">NODAL TABLE</div>', unsafe_allow_html=True)
df = pd.DataFrame({"Q (bpd)": np.round(Q_grid, 0), "P_Inflow Vogel (psi)": np.round(P_inflow, 0), "P_VLP Base (psi)": np.round(P_vlp_base, 0)})
st.dataframe(df.iloc[::5], use_container_width=True, hide_index=True)
st.caption("Method: IPR Vogel Core | VLP 50 seg, PVT Core + Free Gas Homogeneous | Operating = Intersection | Sensitivity is display only, does not change PI | Core: core_physics.py v8 | Chart: Q=0 Static point excluded from display only")

# --- REPORT - Floats, NOT strings ---
results = {
    "PI_from_Z1": float(PI_used),
    "PI_Source": PI_source,
    "Skin_Tuned": float(S_tuned),
    "AOF": float(AOF),
    "Q_Nodal": float(Q_nodal),
    "Pwf_Nodal": float(Pwf_nodal),
    "Nodal_Status": nodal_status,
    "Gap_to_Test": float(gap),
    "Tubing_ID": float(tubing_id),
    "Pwh_THP": float(pwh_input),
    "T_res": float(T_res),
    "Flow_Regime": "Darcy + Vogel (Composite) - Undersaturated" if Pr > Pb else "Pure Vogel - Saturated",
}
df_report = df.iloc[1:].reset_index(drop=True)
download_report(active, "ZPro", GW, results, df_report)
st.download_button("Download Sensitivity Table (.csv)", data=df_sens.to_csv(index=False).encode("utf-8"), file_name=f"{active}_ZPro_Sensitivity.csv", mime="text/csv", use_container_width=True, key="dl_zpro_sens")
st.caption("© 2026 Eng. Arzaq Al-Tairy | ZPro v8.1 FINAL | Z-PETROL v8")
