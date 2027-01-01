import math
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import darcy_pi, vogel_q, vogel_aof, tune_skin, pvt_at, validate_well_inputs, get_model_recommendation, PVT_CORRELATIONS
from utils import check_password, sidebar_global_well, set_chain_pi, download_report, chain_enabled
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
Pwf_test = _f("Pwf_test", 0)
GOR = _f("GOR", 800); API = _f("API", 35)
WC = _f("WC", 20); Depth = _f("Depth", 8000)
THP = _f("THP", _f("Pwh", 0))
field = str(GW.get("field", "Alif"))
well_key = f"{field}|{active}"
T_res = _pos("T_F", 180)
gas_gravity = _pos("gas_gravity", 0.75)
re_rw = _f("re_rw", 2000) if _f("re_rw", 2000) > 1 else 2000.0
has_test = Q_test > 0 and Pwf_test > 0

if GOR < 2000:
    well_type = "OIL"
elif GOR <= 50000:
    well_type = "MIXED"
else:
    well_type = "GAS"
st.session_state["well_type"] = well_type

alerts = []
if well_type == "OIL" and API > 45:
    alerts.append("WARN: TYPE CONFLICT - CHECK GOR/API")
if well_type == "GAS" and API < 40:
    alerts.append("WARN: TYPE CONFLICT - CHECK GOR/API")
if well_type == "GAS" and WC > 50:
    alerts.append("WARN: HIGH WC IN GAS WELL")
if WC > 80:
    alerts.append("WARN: VERY HIGH WC")
if well_type != "GAS":
    if Pb > Pr:
        alerts.append("WARN: Pb > Pr - SATURATED RESERVOIR")
    elif has_test and Pwf_test < Pb:
        alerts.append("WARN: Pwf < Pb - TWO-PHASE FLOW")
    elif has_test:
        alerts.append("INFO: UNDERSATURATED - SINGLE PHASE")
if has_test and THP > 0 and THP >= Pwf_test:
    alerts.append("ERROR: THP >= Pwf")
if not has_test:
    alerts.append("WARN: NO TEST POINT - UNCALIBRATED")

errs = validate_well_inputs(Pr, Pb, Q_test, Pwf_test, GOR, API, WC, Depth)
has_error = any(l == "ERROR" for l, _ in errs) or any(a.startswith("ERROR") for a in alerts)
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
  <p style="margin: 6px 0 0 0; opacity: 0.9; font-size: 14px;">Well Type: {well_type} &nbsp;|&nbsp; Well: {active} &nbsp;|&nbsp; Field: {field}</p>
</div>
""", unsafe_allow_html=True)
if well_type == "GAS":
    model_name = "Backpressure (Gas)"
elif well_type == "MIXED":
    model_name = "Vogel Composite + GOR/WC Check (Mixed)"
else:
    model_name = get_model_recommendation(Pr, Pb)
st.markdown(f"""
<div style="background:#F1F5F9; padding:10px 14px; border-radius:8px; border-left:4px solid #1E3A8A; font-size:13px; margin:0 0 12px 0;">
  <b>Source:</b> {mode_chain} &nbsp;|&nbsp; <b>Well Type:</b> {well_type} &nbsp;|&nbsp; <b>Model:</b> {model_name} &nbsp;|&nbsp; <b>Pr:</b> {Pr:.0f} psi &nbsp;|&nbsp; <b>Pb:</b> {Pb:.0f} psi &nbsp;|&nbsp; <b>GOR:</b> {GOR:.0f} &nbsp;|&nbsp; <b>Q_test:</b> {Q_test:.0f} (Measured, NOT overwritten)
</div>
""", unsafe_allow_html=True)
for level, msg in errs:
    if well_type == "GAS" and "Vogel" in msg:
        continue
    if level == "ERROR":
        st.error(msg)
    elif level == "WARNING":
        st.warning(msg)
for a in alerts:
    if a.startswith("ERROR"):
        st.error(a)
    elif a.startswith("INFO"):
        st.info(a)
    else:
        st.warning(a)
if has_error:
    st.stop()
with st.sidebar:
    st.markdown("---")
    st.header("Z1 - PVT & Tuning")
    st.caption(f"T_res {T_res:.0f} F | Gas Gravity {gas_gravity:.2f} | re/rw {re_rw:.0f}")
    st.caption("Edit T_res / Gas Gravity in section 3, re/rw in section 2 Advanced.")
    st.markdown("---")
    st.caption(f"Q_test (Measured) = {Q_test:.0f} - Never overwritten")
    st.caption(f"Pwf_test = {Pwf_test:.0f} psi")
    use_tuning = st.checkbox("Tune by Skin to Q_test (PROSPER)", value=True, key="z1_tune")
    st.caption("OFF = Blind: use untuned Darcy PI (kh, Skin orig). Chain PI is NOT used.")
    # Independent PVT choice, same options as Z2/ZPro/ZESP
    pvt_choice = st.radio(
        "PVT Correlation", list(PVT_CORRELATIONS) + ["Lab PVT (Bo/mu Manual)"],
        index=0, key=f"z1_pvt_{well_key}",
        help="Correlation computes Bo/mu for any well. Lab uses Bo/mu from Global Well Advanced.")
    n_gas = st.number_input("Gas exponent n", 0.5, 1.0, 0.85, 0.01, key="z1_n_gas") if well_type == "GAS" else 0.85
    st.caption("By Arzaq Altairy")
pvt_corr = pvt_choice if pvt_choice in PVT_CORRELATIONS else "Vasquez-Beggs"
use_lab_pvt = pvt_choice.startswith("Lab")

if well_type == "GAS":
    Bo, mu_o, Rs, Zf = 1.0, 0.02, GOR, 0.90
    pvt_test = {"Bo": Bo, "mu_o": mu_o}
else:
    P_pvt = Pb if Pr > Pb else Pr
    pvt = pvt_at(P_pvt, T_res, API, gas_gravity, GOR, Pb=Pb, corr=pvt_corr)
    pvt_test = pvt_at(Pwf_test if has_test else P_pvt, T_res, API, gas_gravity, GOR, Pb=Pb, corr=pvt_corr)
    Rs, Zf = pvt_test["Rs"], pvt_test["Z"]
    with st.sidebar:
        if use_lab_pvt:
            Bo = _pos("Bo", pvt["Bo"]); mu_o = _pos("mu_o", pvt["mu_o"])
            st.success(f"Lab PVT ON: Bo={Bo:.3f} | mu_o={mu_o:.2f}")
        else:
            Bo, mu_o = pvt["Bo"], pvt["mu_o"]
            st.caption(f"{pvt_corr} at {P_pvt:.0f} psi: Bo={Bo:.3f} | mu_o={mu_o:.3f}")

PI_darcy = darcy_pi(kh, Bo, mu_o, re_rw, S_orig) if well_type != "GAS" else 0.0
C_gas = 0.0
if well_type == "GAS":
    denom = max(Pr**2 - Pwf_test**2, 1.0) if has_test else max(Pr**2, 1.0)
    if use_tuning and has_test:
        C_gas = Q_test / (denom ** n_gas)
        tune_status = "TUNED_BY_SKIN"
    else:
        C_gas = kh / (1422.0 * (T_res + 460.0) * 0.02 * Zf * (math.log(re_rw) - 0.75 + S_orig))
        tune_status = "NO_TUNING_DARCY"
    PI_used, S_tuned = 0.0, S_orig
    AOF = C_gas * (Pr**2) ** n_gas
    Q_at_Pwf = C_gas * denom ** n_gas if has_test else 0.0
    Qb = 0.0
    flow_regime = "Backpressure - Gas"
elif use_tuning and has_test:
    PI_used, S_tuned, tune_status = tune_skin(Pr, Pb, kh, Bo, mu_o, re_rw, S_orig, Q_test, Pwf_test)
    AOF = vogel_aof(Pr, Pb, PI_used)
    Q_at_Pwf = vogel_q(Pr, Pb, PI_used, Pwf_test)
    Qb = PI_used * (Pr - Pb) if Pr > Pb else 0.0
    flow_regime = "Darcy + Vogel (Composite) - Undersaturated" if Pr > Pb else "Pure Vogel - Saturated"
else:
    PI_used, S_tuned, tune_status = PI_darcy, S_orig, "NO_TUNING_DARCY"
    AOF = vogel_aof(Pr, Pb, PI_used)
    Q_at_Pwf = vogel_q(Pr, Pb, PI_used, Pwf_test) if has_test else 0.0
    Qb = PI_used * (Pr - Pb) if Pr > Pb else 0.0
    flow_regime = "Darcy + Vogel (Composite) - Undersaturated" if Pr > Pb else "Pure Vogel - Saturated"

if well_type != "GAS" and not (-5 <= S_tuned <= 50):
    st.warning("WARN: SKIN OUT OF RANGE")
elif well_type != "GAS" and S_tuned < -2:
    st.warning("WARN: NEGATIVE SKIN - CHECK kh/Q_test")
tune_status_display = {"TUNED_BY_SKIN": "Tuned to Q_test", "NO_TUNING_DARCY": "No Tuning - Darcy (Blind)", "NO_TEST": "No Test"}.get(str(tune_status), str(tune_status))
eff = (Q_test / AOF * 100.0) if AOF > 0 else 0.0
err_pct = abs(Q_at_Pwf - Q_test) / Q_test * 100.0 if Q_test > 0 else 0.0
tuning_ok = use_tuning and has_test and abs(Q_at_Pwf - Q_test) <= 1
if chain_enabled() and tuning_ok and well_type != "GAS" and PI_used > 0:
    set_chain_pi(float(PI_used), source="Z1", well_key=well_key)
    st.session_state["chain_S_tuned"] = float(S_tuned)
    st.session_state["chain_Bo"] = float(Bo)
    st.session_state["chain_mu"] = float(mu_o)
    st.session_state["chain_AOF"] = float(AOF)
    st.session_state["chain_T_res"] = float(T_res)
    st.session_state["chain_re_rw"] = float(re_rw)
    st.session_state["chain_well_key"] = well_key
if chain_enabled() and tuning_ok and well_type == "GAS":
    st.session_state["chain_C_gas"] = float(C_gas)
    st.session_state["chain_n_gas"] = float(n_gas)
    st.session_state["chain_AOF"] = float(AOF)
    st.session_state["chain_well_key"] = well_key
if chain_enabled() and not tuning_ok:
    if st.session_state.get("chain_well_key") == well_key:
        for _k in ["chain_PI", "chain_PI_source", "chain_S_tuned",
                   "chain_Bo", "chain_mu", "chain_AOF", "chain_T_res",
                   "chain_re_rw", "chain_C_gas", "chain_n_gas",
                   "chain_nodal_record", "chain_Q_nodal",
                   "chain_Pwf_nodal", "chain_VLP_Pwh",
                   "chain_nodal_has_test"]:
            st.session_state.pop(_k, None)

q_unit = "Mscf/d" if well_type == "GAS" else "bpd"
c1, c2, c3, c4 = st.columns(4)
with c1:
    v = f"{C_gas:.6f}" if well_type == "GAS" else f"{PI_darcy:.3f}"
    lbl = "C (Backpressure)" if well_type == "GAS" else "PI Darcy (S_orig)"
    sub = tune_status_display if well_type == "GAS" else f"{well_type} • {pvt_choice}"
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">{lbl}</div><div class="kpi-value">{v}</div><div class="kpi-sub">{sub}</div></div>', unsafe_allow_html=True)
with c2:
    v = f"{n_gas:.2f}" if well_type == "GAS" else f"{PI_used:.3f}"
    lbl = "Exponent n" if well_type == "GAS" else "PI Used"
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">{lbl}</div><div class="kpi-value">{v}</div><div class="kpi-sub">{tune_status_display}</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Skin Orig → Used</div><div class="kpi-value">{S_orig:.2f} → {S_tuned:.2f}</div><div class="kpi-sub">{tune_status_display}</div></div>', unsafe_allow_html=True)
with c4:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">AOF</div><div class="kpi-value">{AOF:,.0f}</div><div class="kpi-sub">{q_unit} • Q at Pwf=0</div></div>', unsafe_allow_html=True)
st.caption(f"PVT: {pvt_choice} | Q at Pwf_test = {Q_at_Pwf:.0f} {q_unit} vs Q_test = {Q_test:.0f} {q_unit} | Error = {err_pct:.1f}% | Bo={pvt_test['Bo']:.3f} | mu={pvt_test['mu_o']:.3f} cp | Rs={Rs:.0f} | Z={Zf:.3f}")
if use_tuning and has_test and not tuning_ok:
    st.error("ERROR: TUNING FAILED - Q_model != Q_test. NOT SAVED TO CHAIN.")
st.markdown('<div class="sec-title">IPR CURVE</div>', unsafe_allow_html=True)
pwf_arr = np.linspace(0, Pr, 50)
if well_type == "GAS":
    q_arr = np.array([C_gas * max(Pr**2 - p**2, 0.0) ** n_gas for p in pwf_arr])
    q_darcy_arr = np.array([C_gas * max(Pr**2 - p**2, 0.0) ** 1.0 / max(Pr**2, 1.0) ** (1.0 - n_gas) for p in pwf_arr])
else:
    q_arr = np.array([vogel_q(Pr, Pb, PI_used, p) for p in pwf_arr])
    q_darcy_arr = np.array([vogel_q(Pr, Pb, PI_darcy, p) for p in pwf_arr])
fig = go.Figure()
fig.add_trace(go.Scatter(x=q_arr, y=pwf_arr, mode="lines", name="IPR Used", line=dict(color="#1E3A8A", width=3)))
fig.add_trace(go.Scatter(x=q_darcy_arr, y=pwf_arr, mode="lines", name="IPR Reference", line=dict(color="#10B981", width=2, dash="dash")))
if has_test:
    fig.add_trace(go.Scatter(x=[Q_test], y=[Pwf_test], mode="markers", name="Test Point", marker=dict(color="#EF4444", size=12, symbol="diamond")))
fig.add_hline(y=Pr, line_dash="dot", line_color="grey", annotation_text=f"Pr {Pr:.0f}")
if well_type != "GAS":
    fig.add_hline(y=Pb, line_dash="dot", line_color="orange", annotation_text=f"Pb {Pb:.0f}")
x_ref = max(Q_test, Q_at_Pwf, Qb)
x_max = x_ref * 1.4 if x_ref > 0 else (AOF if AOF > 0 else 1.0)
if AOF > 0:
    x_max = min(x_max, AOF)
if 0 < AOF <= x_max:
    fig.add_trace(go.Scatter(x=[AOF], y=[0], mode="markers", name=f"AOF {AOF:.0f}", marker=dict(color="#F97316", size=10)))
fig.update_layout(title=f"IPR - {active} | {well_type} | {model_name}", xaxis_title=f"Q ({q_unit})", yaxis_title="Pwf (psi)", template="plotly_white", height=450, legend=dict(orientation="h", y=-0.15),
                  xaxis=dict(range=[0, x_max]), yaxis=dict(range=[0, Pr * 1.05]))
st.plotly_chart(fig, use_container_width=True)
st.markdown('<div class="sec-title">IPR TABLE</div>', unsafe_allow_html=True)
df = pd.DataFrame({"Pwf (psi)": np.round(pwf_arr, 0), f"Q Used ({q_unit})": np.round(q_arr, 0), f"Q Reference ({q_unit})": np.round(q_darcy_arr, 0)})
st.dataframe(df, use_container_width=True, hide_index=True)
df_report = pd.DataFrame({f"Q ({q_unit})": np.round(q_arr, 0), "Pwf (psi)": np.round(pwf_arr, 0)})
results = {"Well_Type": well_type, "Model": model_name, "PVT": pvt_choice, "Alerts": " | ".join(alerts), "PI_Darcy": float(PI_darcy), "PI_Used": float(PI_used), "C_gas": float(C_gas), "n_gas": float(n_gas), "Skin_Tuned": float(S_tuned), "AOF": float(AOF), "Qb": float(Qb), "Q_at_Pwf_test": float(Q_at_Pwf), "Q_test": float(Q_test), "Gap_Pct": float(err_pct), "Efficiency": float(eff), "Regime": flow_regime, "Tuning_Status": tune_status, "Bo_at_Pwf": float(pvt_test["Bo"]), "mu_at_Pwf": float(pvt_test["mu_o"]), "Rs_at_Pwf": float(Rs), "Z_at_Pwf": float(Zf), "T_res": float(T_res)}
GW_report = dict(GW)
GW_report["Pwf"] = float(Pwf_test)
GW_report["THP"] = float(THP)
download_report(active, "Z1", GW_report, results, df_report)
st.caption("© 2026 Eng. Arzaq Al-Tairy | Z1 v9.4 | Z-PETROL")
