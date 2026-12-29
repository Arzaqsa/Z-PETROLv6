# pages/01_Z1_Well_Performance.py - Z1 v9.0 | Z-PETROL
# RULES: 1. Tuning = Skin only. 2. Q_test measured, never overwritten.
# 3. No calc here, all from core_physics. 4. UI = Hero + KPI + Section Title.
# 5. Chart PROSPER Y inverted. 6. results = floats.
# v9.0: Zero respected (WC=0 stays 0). Widgets sync on well change.
# PVT for Darcy PI at reservoir pressure, calibrated to this well Pb/GOR.
# Chain saved only after tuning success, tagged with well identity.
# Blind mode: tuning OFF reads Chain PI of same physical well, never overwrites it.
import math
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import darcy_pi, vogel_q, vogel_aof, tune_skin, pvt_at, validate_well_inputs, get_model_recommendation
from utils import check_password, sidebar_global_well, set_chain_pi, get_chain_pi, download_report

st.set_page_config(page_title="Z1 - Well Performance | Z-PETROL v9", layout="wide", page_icon="🛢️")
if not check_password():
    st.stop()

active, GW, mode_chain = sidebar_global_well()

def _f(key, default):
    v = GW.get(key)
    return float(default if v is None or v == "" else v)

def _pos(key, default):
    v = _f(key, default)
    return float(v if v > 0 else default)

Pr = _f("Pr", 3200); Pb = _f("Pb", 2500)
kh = _f("kh", 1500); S_orig = _f("S", 5.0)
Q_test = _f("Q_test", 0)
Pwf_test = _f("Pwf_test", GW.get("Pwf", Pr * 0.66))
GOR = _f("GOR", 800); API = _f("API", 35)
WC = _f("WC", 20); Depth = _f("Depth", 8000)
field = str(GW.get("field", "Alif"))
well_key = f"{field}|{active}"

errs = validate_well_inputs(Pr, Pb, Q_test, Pwf_test, GOR, API, WC, Depth)
has_error = any(l == "ERROR" for l, _ in errs)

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

model_name = get_model_recommendation(Pr, Pb)
st.markdown(f"""
<div style="background:#F1F5F9; padding:10px 14px; border-radius:8px; border-left:4px solid #1E3A8A; font-size:13px; margin:0 0 12px 0;">
  <b>Source:</b> {mode_chain} &nbsp;|&nbsp; <b>Model:</b> {model_name} &nbsp;|&nbsp; <b>Pr:</b> {Pr:.0f} psi &nbsp;|&nbsp; <b>Pb:</b> {Pb:.0f} psi &nbsp;|&nbsp; <b>Q_test:</b> {Q_test:.0f} bpd (Measured, NOT overwritten)
</div>
""", unsafe_allow_html=True)

for level, msg in errs:
    if level == "ERROR":
        st.error(msg)
if has_error:
    st.stop()

# Sync widgets when well changes
_sync_sig = (well_key, mode_chain)
if st.session_state.get("z1_synced_sig") != _sync_sig:
    st.session_state["z1_synced_sig"] = _sync_sig
    st.session_state["z1_Tres"] = _pos("T_F", 180)
    st.session_state["z1_gg"] = _pos("gas_gravity", 0.75)
    st.session_state["z1_rerw"] = _f("re_rw", 2000) if _f("re_rw", 2000) > 1 else 2000.0

with st.sidebar:
    st.markdown("---")
    st.header("Z1 - PVT & Tuning")
    T_res = st.number_input("T_res (F)", step=5.0, key="z1_Tres")
    gas_gravity = st.number_input("Gas Gravity", step=0.01, key="z1_gg")
    re_rw = st.number_input("re/rw", step=100.0, key="z1_rerw", help="Must be > 1")
    st.markdown("---")
    st.caption(f"Q_test (Measured) = {Q_test:.0f} bpd - Never overwritten")
    st.caption(f"Pwf_test = {Pwf_test:.0f} psi")
    use_tuning = st.checkbox("Tune by Skin to Q_test (PROSPER)", value=True, key="z1_tune")
    st.caption("OFF = Blind: use Chain PI of this well, no recalibration.")
    use_lab_pvt = st.checkbox("Use Lab PVT (Bo / mu Manual)", value=False, key="z1_lab_pvt",
                              help="OFF = Vasquez-Beggs calibrated to Pb. ON = Bo/mu from Global Well Advanced.")
    st.caption("By Arzaq Altairy")

# PVT at reservoir condition for Darcy PI: at Pb if undersaturated, else at Pr
P_pvt = Pb if Pr > Pb else Pr
pvt = pvt_at(P_pvt, T_res, API, gas_gravity, GOR, Pb=Pb)
pvt_test = pvt_at(Pwf_test, T_res, API, gas_gravity, GOR, Pb=Pb)
Rs, Zf = pvt_test["Rs"], pvt_test["Z"]

with st.sidebar:
    if use_lab_pvt:
        Bo = _pos("Bo", pvt["Bo"]); mu_o = _pos("mu_o", pvt["mu_o"])
        st.success(f"Lab PVT ON: Bo={Bo:.3f} | mu_o={mu_o:.2f}")
    else:
        Bo, mu_o = pvt["Bo"], pvt["mu_o"]
        st.caption(f"Vasquez-Beggs at {P_pvt:.0f} psi: Bo={Bo:.3f} | mu_o={mu_o:.2f}")

PI_darcy = darcy_pi(kh, Bo, mu_o, re_rw, S_orig)
chain_pi = get_chain_pi(well_key=well_key)
if use_tuning and Q_test > 0:
    PI_used, S_tuned, tune_status = tune_skin(Pr, Pb, kh, Bo, mu_o, re_rw, S_orig, Q_test, Pwf_test)
elif chain_pi is not None and chain_pi > 0:
    # Blind: PI calibrated on another dataset of SAME physical well.
    # Skin shown is Darcy inverse of that PI, for display only.
    PI_used = float(chain_pi)
    S_tuned = kh / (141.2 * Bo * mu_o * PI_used) - math.log(re_rw) + 0.75 if re_rw > 1 else S_orig
    tune_status = "CHAIN_PI_BLIND"
else:
    PI_used, S_tuned, tune_status = PI_darcy, S_orig, "NO_TUNING_DARCY"

tune_status_display = {"TUNED_BY_SKIN": "Tuned by Skin", "NO_TUNING_DARCY": "No Tuning - Darcy",
                       "CHAIN_PI_BLIND": "Chain PI - Blind, No Tuning",
                       "NO_TEST": "No Test"}.get(str(tune_status), str(tune_status))

AOF = vogel_aof(Pr, Pb, PI_used)
Q_at_Pwf = vogel_q(Pr, Pb, PI_used, Pwf_test)
Qb = PI_used * (Pr - Pb) if Pr > Pb else 0.0
eff = (Q_test / AOF * 100.0) if AOF > 0 else 0.0
err_pct = abs(Q_at_Pwf - Q_test) / Q_test * 100.0 if Q_test > 0 else 0.0
flow_regime = "Darcy + Vogel (Composite) - Undersaturated" if Pr > Pb else "Pure Vogel - Saturated"

# Save chain ONLY after verified tuning, tagged with this well.
# Blind mode never writes chain, so calibration stays untouched.
tuning_ok = use_tuning and Q_test > 0 and PI_used > 0 and abs(Q_at_Pwf - Q_test) <= 1
if tuning_ok:
    set_chain_pi(float(PI_used), source="Z1", well_key=well_key)
    st.session_state["chain_S_tuned"] = float(S_tuned)
    st.session_state["chain_Bo"] = float(Bo)
    st.session_state["chain_mu"] = float(mu_o)
    st.session_state["chain_AOF"] = float(AOF)
    st.session_state["chain_T_res"] = float(T_res)
    st.session_state["chain_re_rw"] = float(re_rw)
    st.session_state["chain_well_key"] = well_key

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">PI Darcy (S_orig)</div><div class="kpi-value">{PI_darcy:.3f}</div><div class="kpi-sub">bpd/psi • Before Tuning</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">PI Used</div><div class="kpi-value">{PI_used:.3f}</div><div class="kpi-sub">bpd/psi • {tune_status_display}</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Skin Orig → Used</div><div class="kpi-value">{S_orig:.2f} → {S_tuned:.2f}</div><div class="kpi-sub">{tune_status_display}</div></div>', unsafe_allow_html=True)
with c4:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">AOF (Vogel)</div><div class="kpi-value">{AOF:,.0f}</div><div class="kpi-sub">bpd • Q at Pwf=0</div></div>', unsafe_allow_html=True)
st.caption(f"PVT at Pwf_test: Bo={pvt_test['Bo']:.3f} | mu_o={pvt_test['mu_o']:.2f} cp | Rs={Rs:.0f} scf/stb | Z={Zf:.3f} | Q at Pwf_test (Vogel) = {Q_at_Pwf:.0f} bpd vs Q_test = {Q_test:.0f} bpd | Error = {err_pct:.1f}%")
if use_tuning and Q_test > 0 and not tuning_ok:
    st.error("Tuning failed - Q_vogel != Q_test. Check inputs. PI was NOT saved to Chain.")

st.markdown('<div class="sec-title">IPR CURVE - PROSPER</div>', unsafe_allow_html=True)
pwf_arr = np.linspace(0, Pr, 50)
q_arr = np.array([vogel_q(Pr, Pb, PI_used, p) for p in pwf_arr])
q_darcy_arr = np.array([vogel_q(Pr, Pb, PI_darcy, p) for p in pwf_arr])
fig = go.Figure()
fig.add_trace(go.Scatter(x=q_arr, y=pwf_arr, mode="lines", name=f"IPR Used (S={S_tuned:.2f})", line=dict(color="#1E3A8A", width=3)))
fig.add_trace(go.Scatter(x=q_darcy_arr, y=pwf_arr, mode="lines", name=f"IPR Darcy (S={S_orig:.2f})", line=dict(color="#10B981", width=2, dash="dash")))
if Q_test > 0:
    fig.add_trace(go.Scatter(x=[Q_test], y=[Pwf_test], mode="markers", name="Test Point", marker=dict(color="#EF4444", size=12, symbol="diamond")))
fig.add_trace(go.Scatter(x=[AOF], y=[0], mode="markers", name=f"AOF {AOF:.0f}", marker=dict(color="#F97316", size=10)))
fig.add_hline(y=Pr, line_dash="dot", line_color="grey", annotation_text=f"Pr {Pr:.0f}")
fig.add_hline(y=Pb, line_dash="dot", line_color="orange", annotation_text=f"Pb {Pb:.0f}")
fig.update_layout(title=f"IPR - {active} | Vogel PROSPER", xaxis_title="Q Oil (bpd)", yaxis_title="Pwf (psi)",
                  template="plotly_white", height=450, legend=dict(orientation="h", y=-0.15),
                  yaxis=dict(autorange="reversed", range=[Pr, 0]))
st.plotly_chart(fig, use_container_width=True)

st.markdown('<div class="sec-title">IPR TABLE</div>', unsafe_allow_html=True)
df = pd.DataFrame({"Pwf (psi)": np.round(pwf_arr, 0), "Q Used (bpd)": np.round(q_arr, 0), "Q Darcy (bpd)": np.round(q_darcy_arr, 0)})
st.dataframe(df, use_container_width=True, hide_index=True)
st.caption("Method: Darcy PI = kh / [141.2 x Bo x mu x (ln(re/rw) - 0.75 + S)] | Vogel Composite | Tuning: Solve PI from Q_test, convert to Skin. No Factor. | PVT calibrated to this well Pb/GOR | Core v9")

df_report = pd.DataFrame({"Q (bpd)": np.round(q_arr, 0), "Pwf (psi)": np.round(pwf_arr, 0)})
results = {"PI_Darcy": float(PI_darcy), "PI_Tuned": float(PI_used), "PI_Used": float(PI_used),
           "Skin_Tuned": float(S_tuned), "AOF": float(AOF), "Qb": float(Qb),
           "Q_at_Pwf_test": float(Q_at_Pwf), "Q_test": float(Q_test), "Error_pct": float(err_pct),
           "Efficiency": float(eff), "Flow_Regime": flow_regime,
           "Tuning_Status": tune_status, "Bo_at_Pwf": float(pvt_test["Bo"]), "mu_o_at_Pwf": float(pvt_test["mu_o"]),
           "Rs_at_Pwf": float(Rs), "Z_at_Pwf": float(Zf), "T_res": float(T_res)}
download_report(active, "Z1", GW, results, df_report)
st.caption("© 2026 Eng. Arzaq Al-Tairy | Z1 v9.0 | Z-PETROL")
