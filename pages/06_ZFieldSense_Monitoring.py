# pages/06_ZFieldSense_Monitoring.py - FieldSense v8.4 | Z-PETROL v9
# RULES:
# 1. PI: Z1 Tuned Chain for THIS well + test point only. Otherwise
#    computed HERE via blind_pi() with this page's PVT choice.
# 2. Live defaults: Test pair if present. Else Chain nodal pair
#    (same well + same mode), labelled Predicted, NOT Measured.
#    Else 0 @ Pr. Q+Pwf always a matched pair.
# 3. Q_test Read Only. Ps from Engineer. Gap reference = Vogel.
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import darcy_pi, vogel_q, vogel_pwf, vogel_aof, tune_skin, pvt_at, validate_well_inputs, get_model_recommendation, blind_pi, PVT_CORRELATIONS
from utils import check_password, sidebar_global_well, get_chain_pi, download_report

st.set_page_config(page_title="Z FieldSense - Monitoring | Z-PETROL v9", layout="wide", page_icon="📡")
if not check_password():
    st.stop()

active, GW, mode_chain = sidebar_global_well()
def _f(key, default=0.0):
    v = GW.get(key)
    return float(default if v is None or v == "" else v)
Pr = _f("Pr", 3200); Pb = _f("Pb", 2500)
Q_test = _f("Q_test", 0); Pwf_test = _f("Pwf_test", 0)
has_test = Q_test > 0 and Pwf_test > 0
GOR = _f("GOR", 800) or 800; API = _f("API", 35) or 35
WC = _f("WC", 20); Depth = _f("Depth", 8000) or 8000
field = str(GW.get("field", "Alif"))
well_key = f"{field}|{active}"
T_res_gw = _f("T_F", 180) or 180
gas_gravity_gw = _f("gas_gravity", 0.75) or 0.75

errs = validate_well_inputs(Pr, Pb, Q_test, Pwf_test, GOR, API, WC, Depth)
has_error = any(l == "ERROR" for l, _ in errs)

with st.sidebar:
    st.header("FieldSense - PVT")
    pvt_choice = st.radio(
        "PVT Correlation", list(PVT_CORRELATIONS) + ["Lab PVT (Bo/mu Manual)"],
        index=0, key=f"fs_pvt_{well_key}",
        help="Correlation computes Bo/mu for any well. Lab uses Bo/mu from well file.")
    st.markdown("---")
pvt_corr = pvt_choice if pvt_choice in PVT_CORRELATIONS else "Vasquez-Beggs"
lab_Bo = _f("Bo", 0) if pvt_choice.startswith("Lab") else None
lab_mu = _f("mu_o", 0) if pvt_choice.startswith("Lab") else None

chain_pi = get_chain_pi(well_key=well_key)
chain_ok = st.session_state.get("chain_well_key") == well_key
if has_test and chain_pi is not None and chain_pi > 0:
    PI_used, PI_source = float(chain_pi), "Z1 Tuned"
else:
    re_rw_gw = _f("re_rw", 2000) or 2000
    PI_used, _Bo, _mu, PI_source = blind_pi(
        Pr, Pb, _f("kh", 1500) or 1500, _f("S", 5.0),
        re_rw_gw if re_rw_gw > 1 else 2000.0, T_res_gw, API, gas_gravity_gw, GOR,
        corr=pvt_corr, lab_Bo=lab_Bo, lab_mu=lab_mu)
S_tuned = float(st.session_state.get("chain_S_tuned", GW.get("S", 5.0))) if chain_ok and has_test else _f("S", 5.0)
chain_mode_ok = chain_ok and st.session_state.get("chain_nodal_has_test", has_test) == has_test
Q_nodal_raw = st.session_state.get("chain_Q_nodal", None) if chain_mode_ok else None
Pwf_nodal_raw = st.session_state.get("chain_Pwf_nodal", None) if chain_mode_ok else None
Q_nodal = float(Q_nodal_raw) if Q_nodal_raw is not None else float(Q_test)
model_name = get_model_recommendation(Pr, Pb)

# Live defaults: matched pair, priority Test > Chain Nodal > none.
if has_test:
    q_live_default, pwf_live_default = float(Q_test), float(Pwf_test)
    live_source = "Test Point"
elif Q_nodal_raw is not None and Pwf_nodal_raw is not None and float(Q_nodal_raw) > 0:
    q_live_default, pwf_live_default = float(Q_nodal_raw), float(Pwf_nodal_raw)
    live_source = "Chain Nodal (Predicted, Blind)"
else:
    q_live_default, pwf_live_default = 0.0, float(Pr)
    live_source = "No Live Data"

def _kpi(label, value, sub):
    return f"<div style='background:white; border:1px solid #E2E8F0; border-radius:12px; padding:14px 16px; margin-bottom:10px; box-shadow:0 1px 3px rgba(15,23,42,0.06);'><div style='font-size:11px; letter-spacing:1px; color:#1E3A8A; font-weight:700; text-transform:uppercase;'>{label}</div><div style='font-size:28px; font-weight:800; color:#0F172A; margin:6px 0 2px 0; line-height:1.1;'>{value}</div><div style='font-size:12px; color:#64748B;'>{sub}</div></div>"

def _section(title):
    st.markdown(f"<div style='background:#1E3A8A; color:white; font-size:13px; font-weight:800; padding:8px 12px; border-radius:8px; margin:16px 0 10px 0;'>{title}</div>", unsafe_allow_html=True)

st.markdown(f"""
<div style="background: linear-gradient(135deg,#0F172A,#1E3A8A); padding:22px; border-radius:12px; color:white;">
  <div style="display:flex; justify-content:space-between; align-items:center;">
    <div>
      <h1 style="margin:0; font-size:28px;">Z FieldSense - Field Monitoring</h1>
      <p style="margin:6px 0 0 0; opacity:0.85; font-size:14px;">Well: {active} | Field: {field} | PI Used: {PI_used:.3f} | Q_test (Read Only): {Q_test:.0f} bpd</p>
    </div>
    <div style="text-align:right; font-size:13px; opacity:0.9;">
      <div>Z-PETROL v9</div>
      <div>Eng. Arzaq Al-Tairy</div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div style="background:#F1F5F9; padding:10px 14px; border-radius:8px; border-left:4px solid #1E3A8A; font-size:13px; margin:12px 0;">
  <b>Source:</b> {mode_chain} &nbsp;|&nbsp; <b>PI Source:</b> {PI_source} &nbsp;|&nbsp; <b>PVT:</b> {pvt_choice} &nbsp;|&nbsp; <b>Q_nodal:</b> {Q_nodal:.0f} bpd &nbsp;|&nbsp; <b>Live Source:</b> {live_source} &nbsp;|&nbsp; <b>Model:</b> {model_name} &nbsp;|&nbsp; <b>Version:</b> v8.4
</div>
""", unsafe_allow_html=True)

for level, msg in errs:
    if level == "ERROR":
        st.error(msg)
    elif level == "WARNING":
        st.warning(msg)
if has_error:
    st.stop()

_fs_sig = (active, round(Q_test), round(Pwf_test), round(Pr), pvt_choice, round(PI_used, 3),
           round(q_live_default), round(pwf_live_default), live_source)
if st.session_state.get("fs_sig") != _fs_sig:
    st.session_state["fs_sig"] = _fs_sig
    st.session_state["fs_Tres"] = float(T_res_gw)
    st.session_state["fs_gg"] = float(gas_gravity_gw)
    st.session_state["fs_Ps"] = float(Pr)
    st.session_state["fs_pwf"] = float(pwf_live_default)
    st.session_state["fs_q"] = float(q_live_default)
    st.session_state["fs_rerw"] = float(GW.get("re_rw", 2000.0) or 2000.0)
    st.session_state["fs_kh"] = float(GW.get("kh", 1500) or 1500)
    st.session_state["fs_S"] = float(S_tuned)
    st.session_state.pop("fs_oiltot", None)

with st.sidebar:
    st.header("Inputs - Engineer")
    T_res = st.number_input("T_res (F)", step=5.0, key="fs_Tres", help="From Global Well T_F, same as other pages.")
    gas_gravity = st.number_input("Gas Gravity", step=0.01, key="fs_gg")
    Ps_input = st.number_input("Ps - Shut-in Pressure (psi) - Engineer Input", step=50.0, key="fs_Ps", help="Measured shut-in pressure. NOT calculated.")
    pwf_live = st.number_input("Pwf Live (psi)", step=50.0, key="fs_pwf", help="Default from Live Source above. Change Q+Pwf together for a new measurement.")
    q_live = st.number_input("Q Live (bpd)", step=50.0, key="fs_q", help="Default from Live Source above. Change Q+Pwf together for a new measurement.")
    re_rw = st.number_input("re/rw", step=100.0, key="fs_rerw")
    kh_input = st.number_input("kh (md-ft)", step=100.0, key="fs_kh")
    S_input = st.number_input("Skin S", step=0.5, key="fs_S")
    n_wells = st.number_input("Wells in Field (for GFR)", value=10, step=1, key="fs_nw")
    st.caption("By Arzaq Altairy")

pvt = pvt_at(max(pwf_live, 50), T_res, API, gas_gravity, GOR, Pb=Pb, corr=pvt_corr)
if pvt_choice.startswith("Lab") and lab_Bo and lab_mu:
    Bo, mu_o = float(lab_Bo), float(lab_mu)
else:
    Bo, mu_o = pvt["Bo"], pvt["mu_o"]
Rs_live = pvt["Rs"]

PI_darcy = darcy_pi(kh_input, Bo, mu_o, re_rw, S_input)
AOF = vogel_aof(Pr, Pb, PI_used)
Q_expected_vogel = float(vogel_q(Pr, Pb, PI_used, pwf_live))
Q_expected_darcy = float(PI_darcy * max(Pr - pwf_live, 0))

gap = Q_expected_vogel - q_live
gap_pct = gap / Q_expected_vogel * 100 if Q_expected_vogel > 0 else 0
if q_live > 0 and pwf_live < Pr:
    PI_live, S_live, tune_status = tune_skin(Pr, Pb, kh_input, Bo, mu_o, re_rw, S_input, q_live, pwf_live)
else:
    PI_live, S_live, tune_status = PI_used, S_input, "NO_LIVE"

if q_live <= 0:
    status, scolor = "NO LIVE DATA - Enter Q + Pwf", "#64748B"
elif live_source.startswith("Chain") and abs(q_live - q_live_default) < 1 and abs(pwf_live - pwf_live_default) < 1:
    status, scolor = "PREDICTED - Chain Nodal, Not Measured", "#64748B"
elif gap_pct < 10: status, scolor = "NORMAL", "#10B981"
elif gap_pct < 25: status, scolor = "WARNING - Check", "#F59E0B"
else: status, scolor = "CRITICAL - Action", "#EF4444"

_section("FIELDSENSE - LIVE MONITORING")
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(_kpi("Q Live", f"{q_live:.0f}", f"bpd - {live_source}"), unsafe_allow_html=True)
with c2:
    st.markdown(_kpi("Q Expected (Vogel)", f"{Q_expected_vogel:.0f}", "bpd - Vogel Reference"), unsafe_allow_html=True)
with c3:
    st.markdown(_kpi("Gap", f"{gap:+.0f}", f"bpd ({gap_pct:+.0f}%) - vs Vogel"), unsafe_allow_html=True)
with c4:
    st.markdown(_kpi("Status", status, f"PI Live: {PI_live:.3f} | Skin: {S_live:.1f}"), unsafe_allow_html=True)
tune_status_display = "Tuned by Skin" if str(tune_status).upper() == "TUNED_BY_SKIN" else str(tune_status)
st.markdown(f'<div style="background:{scolor}; color:white; padding:10px; border-radius:8px; text-align:center; font-weight:700;">{status} - PI Live: {PI_live:.3f} | Skin Live: {S_live:.1f} | {tune_status_display}</div>', unsafe_allow_html=True)
st.caption(f"Live Source: {live_source} | Q_test (Library) = {Q_test:.0f} bpd - Read Only | Ps (Engineer) = {Ps_input:.0f} psi | Pr = {Pr:.0f} psi | Drawdown Live = {Pr-pwf_live:.0f} psi | PVT {pvt_choice} | Bo={Bo:.3f} mu={mu_o:.3f} Rs={Rs_live:.0f}")
if "WARN" in tune_status:
    st.warning(f"{tune_status} - Skin Live outside -5 to 20. Check Q Live / Pwf Live.")
if q_live > 0 and not status.startswith("PREDICTED") and gap_pct > 25:
    st.warning(f"Gap {gap_pct:.0f}% - Well is underperforming vs Vogel. Check WellMind for fault diagnosis.")
elif q_live > 0 and not status.startswith("PREDICTED") and gap_pct < -10:
    st.info(f"Gap {gap_pct:.0f}% - Well is producing ABOVE Vogel expected. Check Pwf Live, or PI improved.")

_section("GFR - GAS FLARE RATIO (FIELD)")
with st.expander("GFR Inputs - Engineer"):
    gas_flared = st.number_input("Gas Flared Total (Mscf/d)", value=0.0, step=100.0, key="fs_flare")
    oil_total = st.number_input("Oil Total Field (bpd)", value=float(q_live * max(n_wells, 1)), step=100.0, key="fs_oiltot")
    st.caption("If you have no flare data, leave 0. Do NOT use 4 as default.")
gfr_val = (gas_flared * 1000 / oil_total) if oil_total > 0 else 0.0
c_gfr1, c_gfr2 = st.columns(2)
with c_gfr1:
    st.markdown(_kpi("GFR", f"{gfr_val:.0f}", "scf/stb - Field"), unsafe_allow_html=True)
with c_gfr2:
    st.markdown(_kpi("Gas Flared", f"{gas_flared:.0f}", "Mscf/d - Field Total"), unsafe_allow_html=True)
if gfr_val == 0:
    st.caption("No flare data - GFR = 0 (No Data). Not 4.")
elif gfr_val > 1000:
    st.warning("High GFR - Check flare / gas handling.")
else:
    st.caption("GFR within normal range.")

_section("LIVE vs VOGEL - CHART")
pwf_arr = np.linspace(0, Pr, 50)
q_exp_arr = np.array([vogel_q(Pr, Pb, PI_used, p) for p in pwf_arr])
fig = go.Figure()
fig.add_trace(go.Scatter(x=q_exp_arr, y=pwf_arr, mode="lines", name=f"Expected Vogel (PI={PI_used:.3f})", line=dict(color="#1E3A8A", width=3)))
if q_live > 0:
    fig.add_trace(go.Scatter(x=[q_live], y=[pwf_live], mode="markers", name=f"Live {q_live:.0f} @ {pwf_live:.0f} ({live_source})", marker=dict(color="#EF4444", size=14, symbol="diamond")))
if has_test:
    fig.add_trace(go.Scatter(x=[Q_test], y=[Pwf_test], mode="markers", name=f"Test {Q_test:.0f} @ {Pwf_test:.0f}", marker=dict(color="#10B981", size=12, symbol="circle")))
fig.add_trace(go.Scatter(x=[AOF], y=[0], mode="markers", name=f"AOF {AOF:.0f}", marker=dict(color="#F97316", size=10)))
fig.add_hline(y=Pr, line_dash="dot", line_color="grey", annotation_text=f"Pr {Pr:.0f}")
fig.add_hline(y=Pb, line_dash="dot", line_color="orange", annotation_text=f"Pb {Pb:.0f}")
fig.update_layout(title=f"FieldSense - {active} | Live vs Vogel", xaxis_title="Q (bpd)", yaxis_title="Pwf (psi)", template="plotly_white", height=420, legend=dict(orientation="h", y=-0.15))
st.plotly_chart(fig, use_container_width=True)

_section("WELL TABLE")
df = pd.DataFrame({
    "Well": [active],
    "Q_test (Library)": [Q_test],
    "Q Live": [q_live],
    "Live Source": [live_source],
    "Q Expected Vogel": [Q_expected_vogel],
    "Gap (bpd)": [gap],
    "Gap (%)": [round(gap_pct, 1)],
    "PI Used": [PI_used],
    "PI Live": [round(PI_live, 3)],
    "Skin Live": [round(S_live, 1)],
    "Ps Engineer": [Ps_input],
    "Status": [status]
})
st.dataframe(df, use_container_width=True, hide_index=True)
st.caption(f"Method: PI Darcy = kh/[141.2*Bo*mu*(ln(re/rw)-0.75+S)] | PVT {pvt_choice} | Vogel Qmax=Qb+PI*Pb/1.8 | PI Live by Skin Tuning, No Factor | Ps from Engineer")

results = {
    "Q_Live_bpd": float(q_live),
    "Live_Source": live_source,
    "Q_Expected_Vogel_bpd": float(Q_expected_vogel),
    "Q_Test_Library_bpd": float(Q_test),
    "Gap_bpd": float(gap),
    "Gap_pct": float(gap_pct),
    "Status": status,
    "PI_Used": float(PI_used),
    "PI_Source": PI_source,
    "PVT": pvt_choice,
    "PI_Live_bpd_psi": float(PI_live),
    "Skin_Live": float(S_live),
    "Skin_Tuned_Z1": float(S_tuned),
    "Pwf_Live_psi": float(pwf_live),
    "Ps_Engineer_psi": float(Ps_input),
    "AOF_bpd": float(AOF),
    "Bo_at_Pwf_Live": float(Bo),
    "mu_o_at_Pwf_Live": float(mu_o),
    "GFR_scf_stb": float(gfr_val),
    "Gas_Flared_Mscf_d": float(gas_flared),
    "Model": model_name,
}
df_curve = pd.DataFrame({"Pwf (psi)": np.round(pwf_arr, 0), "Q Expected Vogel (bpd)": np.round(q_exp_arr, 0)})
download_report(active, "FieldSense_Monitoring", GW, results, df_curve)
st.caption("© 2026 Eng. Arzaq Al-Tairy | FieldSense v8.4 | Z-PETROL v9")
