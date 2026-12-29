# pages/02_Z2_Advanced_IPR.py - Z2 v9.0 | Z-PETROL
# RULES: 1. NO Re-Tuning. PI from Chain, verified same well.
# 2. NO local VLP. Beggs-Brill from core_physics ONLY.
# 3. Q everywhere = OIL bpd. VLP receives Q_liq = Q_oil/(1-WC/100).
# v9.0: Zero respected. Chain well check. Bisection refine. Pb passed to VLP PVT.
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import vogel_pwf, vogel_aof, vlp_pwf_segmented, validate_well_inputs, get_model_recommendation
from utils import check_password, sidebar_global_well, get_chain_pi, download_report

st.set_page_config(page_title="Z2 - Advanced IPR + Nodal | Z-PETROL v9", layout="wide", page_icon="📈")
if not check_password():
    st.stop()

active, GW, mode_chain = sidebar_global_well()

def _f(key, default):
    v = GW.get(key)
    return float(default if v is None or v == "" else v)

Pr = _f("Pr", 3200); Pb = _f("Pb", 2500)
Q_test = _f("Q_test", 0); Pwf_test = _f("Pwf_test", GW.get("Pwf", Pr * 0.66))
GOR = _f("GOR", 800); API = _f("API", 35)
WC = _f("WC", 20); Depth = _f("Depth", 8000)
Tubing_ID_GW = _f("Tubing_ID", 2.875); THP_GW = _f("THP", 150)
field = str(GW.get("field", "Alif"))
well_key = f"{field}|{active}"

errs = validate_well_inputs(Pr, Pb, Q_test, Pwf_test, GOR, API, WC, Depth)
has_error = any(l == "ERROR" for l, _ in errs)

chain_pi = get_chain_pi(well_key=well_key)
if chain_pi is not None and chain_pi > 0:
    PI_used, PI_source, PI_source_display = float(chain_pi), "Z1 Tuned", "Z1 Tuned"
    S_tuned = float(st.session_state.get("chain_S_tuned", GW.get("S", 5.0)))
else:
    PI_used, PI_source, PI_source_display = _f("PI_manual", _f("PI", 0.8)), "GW Manual (Z1 NOT run)", "Manual - Run Z1 First"
    S_tuned = _f("S", 5.0)
model_name = get_model_recommendation(Pr, Pb)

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
  <p style="margin: 6px 0 0 0; opacity: 0.9; font-size: 14px;">Vogel + Beggs-Brill VLP &nbsp;|&nbsp; Well: {active} &nbsp;|&nbsp; Field: {field} &nbsp;|&nbsp; PI from Z1: {PI_used:.3f}</p>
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
    st.warning("Z1 not run for this well. PI is Manual. Run Z1 first for tuned PI.")

_sync_sig = (well_key, mode_chain, round(THP_GW, 1), round(Tubing_ID_GW, 3))
if st.session_state.get("z2_synced_sig") != _sync_sig:
    st.session_state["z2_synced_sig"] = _sync_sig
    st.session_state["z2_Tres"] = _f("T_F", 180)
    st.session_state["z2_gg"] = _f("gas_gravity", 0.75)
    st.session_state["z2_tub"] = float(Tubing_ID_GW)
    st.session_state["z2_pwh"] = float(THP_GW)
    st.session_state["z2_md"] = _f("MD", Depth)

with st.sidebar:
    st.markdown("---")
    st.header("Z2 - VLP Inputs")
    T_res = st.number_input("T_res (F)", step=5.0, key="z2_Tres")
    gas_gravity = st.number_input("Gas Gravity", step=0.01, key="z2_gg")
    tubing_id = st.number_input("Tubing ID (in)", step=0.01, key="z2_tub", help="Inner diameter, not OD.")
    pwh_input = st.number_input("Pwh / THP (psi)", step=10.0, key="z2_pwh")
    MD_ft = st.number_input("MD (ft) - = Depth if vertical", step=100.0, key="z2_md")
    st.caption("By Arzaq Altairy")

# --- Nodal: Q = OIL. VLP gets total liquid. ---
def vlp_at_q_oil(q_oil):
    q_liq = q_oil / max(1.0 - WC / 100.0, 0.01)
    return vlp_pwf_segmented(q_liq, pwh_input, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id,
                             MD_ft=MD_ft, Pb=Pb)

AOF = vogel_aof(Pr, Pb, PI_used)
Q_grid = np.linspace(0, AOF * 1.05 if AOF > 0 else 100, 60)
P_inflow = np.array([vogel_pwf(Pr, Pb, PI_used, q) for q in Q_grid])
P_vlp = np.array([vlp_at_q_oil(q) for q in Q_grid])
diff = P_inflow - P_vlp
idx = np.where(np.diff(np.sign(diff)) != 0)[0]
if len(idx) > 0:
    i = idx[-1]
    lo, hi = Q_grid[i], Q_grid[i + 1]
    f_lo = vogel_pwf(Pr, Pb, PI_used, lo) - vlp_at_q_oil(lo)
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        f_mid = vogel_pwf(Pr, Pb, PI_used, mid) - vlp_at_q_oil(mid)
        if f_lo * f_mid <= 0:
            hi = mid
        else:
            lo, f_lo = mid, f_mid
    Q_nodal = float(0.5 * (lo + hi))
    Pwf_nodal = float(vogel_pwf(Pr, Pb, PI_used, Q_nodal))
    nodal_status = "SOLVED - Intersection Found"
elif np.all(diff < 0):
    Q_nodal, Pwf_nodal = 0.0, float(Pr)
    nodal_status = "NO FLOW - VLP > IPR at all rates. Needs Artificial Lift (ESP / Gas Lift)."
else:
    Q_nodal, Pwf_nodal = float(Q_grid[-1]), float(P_inflow[-1])
    nodal_status = "VLP < IPR at all rates - Check Pwh / Tubing."

st.session_state["chain_Q_nodal"] = float(Q_nodal)
st.session_state["chain_Pwf_nodal"] = float(Pwf_nodal)
st.session_state["chain_VLP_Pwh"] = float(pwh_input)
st.session_state["chain_well_key"] = well_key

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">PI (from Z1)</div><div class="kpi-value">{PI_used:.3f}</div><div class="kpi-sub">bpd/psi • {PI_source_display}</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">AOF</div><div class="kpi-value">{AOF:,.0f}</div><div class="kpi-sub">bpd oil • Vogel</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Q Nodal (Operating)</div><div class="kpi-value">{Q_nodal:,.0f}</div><div class="kpi-sub">bpd oil • IPR ∩ VLP</div></div>', unsafe_allow_html=True)
with c4:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Pwf Nodal</div><div class="kpi-value">{Pwf_nodal:.0f}</div><div class="kpi-sub">psi • Operating Point</div></div>', unsafe_allow_html=True)
st.caption(f"Nodal: {nodal_status} | VLP: Beggs-Brill 50 seg, PVT calibrated to Pb | Q_test={Q_test:.0f} @ Pwf_test={Pwf_test:.0f} | Tubing {tubing_id:.3f} in | Pwh {pwh_input:.0f} psi")
if Q_test > 0 and Q_nodal > 0:
    _dev = abs(Q_nodal - Q_test) / max(Q_test, 1) * 100
    if _dev > 25:
        st.warning(f"Q Nodal ({Q_nodal:.0f}) deviates {_dev:.0f}% from Q_test ({Q_test:.0f}). Check THP at test time vs current THP {pwh_input:.0f} psi, or Tubing ID. Do NOT force Q_nodal to Test.")
if "NO FLOW" in nodal_status:
    st.warning("Well does not flow naturally. Go to ZESP / ZGasLift. Do NOT force Q_nodal.")
elif "SOLVED" not in nodal_status:
    st.warning(nodal_status)

st.markdown('<div class="sec-title">NODAL CURVE - IPR vs VLP</div>', unsafe_allow_html=True)
fig = go.Figure()
fig.add_trace(go.Scatter(x=Q_grid[1:], y=P_inflow[1:], mode="lines", name="IPR (Vogel)", line=dict(color="#1E3A8A", width=3)))
fig.add_trace(go.Scatter(x=Q_grid[1:], y=P_vlp[1:], mode="lines", name=f"VLP Beggs-Brill (Pwh={pwh_input:.0f})", line=dict(color="#EF4444", width=3)))
if Q_nodal > 0:
    fig.add_trace(go.Scatter(x=[Q_nodal], y=[Pwf_nodal], mode="markers", name=f"Operating {Q_nodal:.0f} @ {Pwf_nodal:.0f}", marker=dict(color="#10B981", size=14, symbol="star")))
if Q_test > 0:
    fig.add_trace(go.Scatter(x=[Q_test], y=[Pwf_test], mode="markers", name="Test Point", marker=dict(color="#F97316", size=12, symbol="diamond")))
fig.add_hline(y=Pr, line_dash="dot", line_color="grey", annotation_text=f"Pr {Pr:.0f}")
fig.add_hline(y=Pb, line_dash="dot", line_color="orange", annotation_text=f"Pb {Pb:.0f}")
fig.update_layout(title=f"Nodal - {active} | IPR vs VLP", xaxis_title="Q Oil (bpd)", yaxis_title="Pwf (psi)",
                  template="plotly_white", height=480, legend=dict(orientation="h", y=-0.15),
                  yaxis=dict(autorange="reversed", range=[max(P_vlp.max(), Pr), 0]))
st.plotly_chart(fig, use_container_width=True)

st.markdown('<div class="sec-title">NODAL TABLE</div>', unsafe_allow_html=True)
df = pd.DataFrame({"Q Oil (bpd)": np.round(Q_grid, 0), "P_Inflow Vogel (psi)": np.round(P_inflow, 0), "P_VLP (psi)": np.round(P_vlp, 0)})
st.dataframe(df.iloc[::3], use_container_width=True, hide_index=True)
st.caption("Method: IPR Vogel | VLP Beggs-Brill, Q_liq = Q_oil/(1-WC) | Operating = Intersection, bisection refined | Core v9")

results = {"PI_from_Z1": float(PI_used), "PI_Source": PI_source, "Skin_Tuned": float(S_tuned),
           "AOF": float(AOF), "Q_Nodal": float(Q_nodal), "Pwf_Nodal": float(Pwf_nodal),
           "Nodal_Status": nodal_status, "Tubing_ID": float(tubing_id), "Pwh_THP": float(pwh_input),
           "T_res": float(T_res),
           "Flow_Regime": "Darcy + Vogel (Composite) - Undersaturated" if Pr > Pb else "Pure Vogel - Saturated"}
download_report(active, "Z2", GW, results, df.iloc[1:].reset_index(drop=True))
st.caption("© 2026 Eng. Arzaq Al-Tairy | Z2 v9.0 | Z-PETROL")
