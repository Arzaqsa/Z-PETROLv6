# pages/02_Z2_Advanced_IPR.py - Z2 v8.2 FINAL | Z-PETROL v8
# TEMPLATE = Z1 v8.1. Same Hero + KPI Cards + Section Title + Y inverted + results = floats.
# RULES:
# 1. NO Re-Tuning. Z1 already tuned PI by Skin. Z2 reads PI from Chain.
# 2. Chain PI is float, NOT dict. Use utils.get_chain_pi().
# 3. NO local VLP. VLP = core_physics.vlp_pwf_segmented() ONLY. Z2 does NOT define vlp_pwf().
# 4. v8.1 FIX: st.metric -> KPI Cards. results strings -> floats. Chart Y inverted. Skin 2 decimals. T_res from GW only.
# 5. v8.2 FIX: Sync VLP widgets (T_res/gg/Tubing/THP) when active well changes.
#    Streamlit ignores value= after first render when key= is set,
#    so THP stayed on previous well (Blind2 kept Blind1 THP 1193).
#    No calculation changed. IPR/VLP/Nodal untouched.
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import vogel_q, vogel_pwf, vogel_aof, pvt_at, vlp_pwf_segmented, validate_well_inputs, get_model_recommendation
from utils import check_password, sidebar_global_well, get_chain_pi, download_report

st.set_page_config(page_title="Z2 - Advanced IPR + Nodal | Z-PETROL v8", layout="wide", page_icon="📈")
if not check_password():
    st.stop()

active, GW, mode_chain = sidebar_global_well()

Pr = float(GW.get("Pr", 3200)); Pb = float(GW.get("Pb", 2500))
Q_test = float(GW.get("Q_test", 0) or 0)
Pwf_test = float(GW.get("Pwf", Pr * 0.66) or Pr * 0.66)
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

st.markdown(f"""
<style>
    .kpi-card {{ background: white; border: 1px solid #E2E8F0; border-radius: 14px; padding: 16px 18px; box-shadow: 0 2px 10px rgba(0,0,0,0.04); }}
    .kpi-label {{ font-size: 12px; color: #64748B; font-weight: 700; text-transform: uppercase; letter-spacing: 0.6px; }}
    .kpi-value {{ font-size: 26px; font-weight: 800; color: #0F172A; margin: 4px 0 0 0; }}
    .kpi-sub {{ font-size: 12px; color: #94A3B8; margin-top: 2px; }}
    .sec-title {{ background: #1E3A8A; color: white; font-size: 13px; font-weight: 800; padding: 7px 10px; border-radius: 6px; margin: 18px 0 10px 0; }}
</style>
<div style="background: linear-gradient(135deg,#0F172A 0%,#1E3A8A 55%,#2563EB 100%); padding: 22px 28px; border-radius: 14px; color: white; margin-bottom: 14px;">
  <h1 style="margin:0; font-size: 28px;">Z2 - Advanced IPR + Nodal</h1>
  <p style="margin: 6px 0 0 0; opacity: 0.9; font-size: 14px;">Vogel + VLP &nbsp;|&nbsp; Well: {active} &nbsp;|&nbsp; Field: {field} &nbsp;|&nbsp; PI from Z1: {PI_used:.3f}</p>
</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div style="background:#F1F5F9; padding:10px 14px; border-radius:8px; border-left:4px solid #1E3A8A; font-size:13px; margin:0 0 12px 0;">
  <b>Source:</b> {mode_chain} &nbsp;|&nbsp; <b>PI Source:</b> {PI_source_display} &nbsp;|&nbsp; <b>S_tuned:</b> {S_tuned:.2f} &nbsp;|&nbsp; <b>Model:</b> {model_name} &nbsp;|&nbsp; <b>Q_test:</b> {Q_test:.0f} bpd (NOT overwritten)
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

# v8.2 FIX: Sync VLP widgets when active well changes.
_sync_sig = (active, mode_chain, round(THP_GW, 1), round(Tubing_ID_GW, 3))
if st.session_state.get("z2_synced_sig") != _sync_sig:
    st.session_state["z2_synced_sig"] = _sync_sig
    st.session_state["z2_Tres"] = float(GW.get("T_F", 180) or 180)
    st.session_state["z2_gg"] = float(GW.get("gas_gravity", 0.75) or 0.75)
    st.session_state["z2_tub"] = float(Tubing_ID_GW)
    st.session_state["z2_pwh"] = float(THP_GW)

with st.sidebar:
    st.markdown("---")
    st.header("Z2 - VLP Inputs")
    # v8.1: T_res from GW only, like Z1. No gradient fallback.
    if GW.get("T_F") is None:
        st.warning("T_F missing in Global Well. Enter T_res manually - PVT depends on it.")
        T_res_default = 180.0
    else:
        T_res_default = float(GW.get("T_F"))
    T_res = st.number_input("T_res (F)", value=float(T_res_default), step=5.0, key="z2_Tres")
    gas_gravity = st.number_input("Gas Gravity", value=float(GW.get("gas_gravity", 0.75)), step=0.01, key="z2_gg")
    tubing_id = st.number_input("Tubing ID (in)", value=float(Tubing_ID_GW), step=0.01, key="z2_tub", help="Inner diameter, not OD.")
    pwh_input = st.number_input("Pwh / THP (psi)", value=float(THP_GW), step=10.0, key="z2_pwh")
    st.caption("By Arzaq Altairy")

# --- Nodal Solve: Vogel(Pwf) = VLP(Q) - Calculation uses full grid incl. Q=0 ---
AOF = vogel_aof(Pr, Pb, PI_used)
Q_grid = np.linspace(0, AOF * 1.05 if AOF > 0 else 100, 100)
P_inflow = np.array([vogel_pwf(Pr, Pb, PI_used, q) for q in Q_grid])
P_vlp = np.array([vlp_pwf_segmented(q, pwh_input, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id) for q in Q_grid])
diff = P_inflow - P_vlp
idx = np.where(np.diff(np.sign(diff)) != 0)[0]
if len(idx) > 0:
    i = idx[-1]  # Stable operating point = LAST crossing (VLP U-shape has 2 intersections)
    denom = abs(diff[i]) + abs(diff[i + 1])
    Q_nodal = float(Q_grid[i] + (Q_grid[i + 1] - Q_grid[i]) * abs(diff[i]) / denom if denom > 0 else Q_grid[i])
    Pwf_nodal = float(vogel_pwf(Pr, Pb, PI_used, Q_nodal))
    nodal_status = "SOLVED - Intersection Found"
else:
    if np.all(diff < 0):
        Q_nodal = 0.0
        Pwf_nodal = float(Pr)
        nodal_status = "NO FLOW - VLP > IPR at all rates. Needs Artificial Lift (ESP / Gas Lift)."
    else:
        Q_nodal = float(Q_grid[-1])
        Pwf_nodal = float(P_inflow[-1])
        nodal_status = "VLP < IPR at all rates - Check Pwh / Tubing."

st.session_state["chain_Q_nodal"] = float(Q_nodal)
st.session_state["chain_Pwf_nodal"] = float(Pwf_nodal)
st.session_state["chain_VLP_Pwh"] = float(pwh_input)

# --- KPI Cards - SAME as Z1, NO st.metric ---
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">PI (from Z1)</div><div class="kpi-value">{PI_used:.3f}</div><div class="kpi-sub">bpd/psi • {PI_source_display}</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">AOF</div><div class="kpi-value">{AOF:,.0f}</div><div class="kpi-sub">bpd • Vogel</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Q Nodal (Operating)</div><div class="kpi-value">{Q_nodal:,.0f}</div><div class="kpi-sub">bpd • IPR ∩ VLP</div></div>', unsafe_allow_html=True)
with c4:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Pwf Nodal</div><div class="kpi-value">{Pwf_nodal:.0f}</div><div class="kpi-sub">psi • Operating Point</div></div>', unsafe_allow_html=True)
st.caption(f"Nodal: {nodal_status} | VLP: 50 seg, Core PVT + Free Gas, No cap | Q_test={Q_test:.0f} @ Pwf_test={Pwf_test:.0f} | Tubing {tubing_id:.3f} in | Pwh {pwh_input:.0f} psi")
if Q_test > 0 and Q_nodal > 0:
    _dev = abs(Q_nodal - Q_test) / max(Q_test, 1) * 100
    if _dev > 25:
        st.warning(f"Q Nodal ({Q_nodal:.0f}) deviates {_dev:.0f}% from Q_test ({Q_test:.0f}). Check THP at test time vs current THP {pwh_input:.0f} psi, or Tubing ID. Do NOT force Q_nodal to Test.")
if "NO FLOW" in nodal_status:
    st.warning("Well does not flow naturally. Go to ZESP / ZGasLift for artificial lift design. Do NOT force Q_nodal.")
elif "SOLVED" not in nodal_status:
    st.warning(nodal_status)

# --- CHART - PROSPER, Y INVERTED, Q=0 excluded from DISPLAY only ---
st.markdown('<div class="sec-title">NODAL CURVE - IPR vs VLP</div>', unsafe_allow_html=True)
Q_plot = Q_grid[1:]
P_inflow_plot = P_inflow[1:]
P_vlp_plot = P_vlp[1:]
fig = go.Figure()
fig.add_trace(go.Scatter(x=Q_plot, y=P_inflow_plot, mode="lines", name="IPR (Vogel)", line=dict(color="#1E3A8A", width=3)))
fig.add_trace(go.Scatter(x=Q_plot, y=P_vlp_plot, mode="lines", name=f"VLP (Pwh={pwh_input:.0f})", line=dict(color="#EF4444", width=3)))
if Q_nodal > 0:
    fig.add_trace(go.Scatter(x=[Q_nodal], y=[Pwf_nodal], mode="markers", name=f"Operating {Q_nodal:.0f} @ {Pwf_nodal:.0f}", marker=dict(color="#10B981", size=14, symbol="star")))
if Q_test > 0:
    fig.add_trace(go.Scatter(x=[Q_test], y=[Pwf_test], mode="markers", name="Test Point", marker=dict(color="#F97316", size=12, symbol="diamond")))
fig.add_hline(y=Pr, line_dash="dot", line_color="grey", annotation_text=f"Pr {Pr:.0f}")
fig.add_hline(y=Pb, line_dash="dot", line_color="orange", annotation_text=f"Pb {Pb:.0f}")
fig.update_layout(
    title=f"Nodal - {active} | IPR vs VLP",
    xaxis_title="Q (bpd)", yaxis_title="Pwf (psi)",
    template="plotly_white", height=480,
    legend=dict(orientation="h", y=-0.15),
    yaxis=dict(autorange="reversed", range=[max(P_vlp.max(), Pr) if len(P_vlp) else Pr, 0]),
)
st.plotly_chart(fig, use_container_width=True)

st.markdown('<div class="sec-title">NODAL TABLE</div>', unsafe_allow_html=True)
df = pd.DataFrame({"Q (bpd)": np.round(Q_grid, 0), "P_Inflow Vogel (psi)": np.round(P_inflow, 0), "P_VLP (psi)": np.round(P_vlp, 0)})
st.dataframe(df.iloc[::5], use_container_width=True, hide_index=True)
st.caption("Method: IPR = Vogel from Core | VLP = Hydrostatic + Friction, 50 seg, PVT from core_physics.pvt_at() + Free Gas Homogeneous | Operating = Intersection | No Factor tuning in Z2 | Core: core_physics.py v8 | Chart: Q=0 Static point excluded from display only")

# --- REPORT - Floats, NOT strings ---
results = {
    "PI_from_Z1": float(PI_used),
    "PI_Source": PI_source,
    "Skin_Tuned": float(S_tuned),
    "AOF": float(AOF),
    "Q_Nodal": float(Q_nodal),
    "Pwf_Nodal": float(Pwf_nodal),
    "Nodal_Status": nodal_status,
    "Tubing_ID": float(tubing_id),
    "Pwh_THP": float(pwh_input),
    "T_res": float(T_res),
    "Flow_Regime": "Darcy + Vogel (Composite) - Undersaturated" if Pr > Pb else "Pure Vogel - Saturated",
}
df_report = df.iloc[1:].reset_index(drop=True)
download_report(active, "Z2", GW, results, df_report)
st.caption("© 2026 Eng. Arzaq Al-Tairy | Z2 v8.2 FINAL | Z-PETROL v8")
