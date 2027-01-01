import math
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import vogel_pwf, vogel_aof, vlp_pwf_segmented, validate_well_inputs, get_model_recommendation, darcy_pi, pvt_at
from utils import check_password, sidebar_global_well, get_chain_pi, download_report
st.set_page_config(page_title="Z2 - Advanced IPR + Nodal | Z-PETROL v9", layout="wide", page_icon="📈")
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
Q_test = _f("Q_test", 0)
# FIX: no invented Pwf. Zero = no test point (blind run).
Pwf_test = _f("Pwf_test", 0)
has_test = Q_test > 0 and Pwf_test > 0
GOR = _f("GOR", 800); API = _f("API", 35)
WC = _f("WC", 20); Depth = _f("Depth", 8000)
field = str(GW.get("field", "Alif"))
well_key = f"{field}|{active}"
T_res = _pos("T_F", 180)
gas_gravity = _pos("gas_gravity", 0.75)
tubing_id = _pos("Tubing_ID", 2.875)
pwh_input = _pos("THP", 150)
MD_ft = _pos("MD", Depth)
# FIX: Pwf_test = 0 is a valid blind run, not "no well loaded".
if not str(active).strip() or Pr <= 0:
    st.markdown(f"""
    <style>
        .kpi-card {{ background: white; border: 1px solid #E2E8F0; border-radius: 14px; padding: 16px 18px; box-shadow: 0 2px 10px rgba(0,0,0,0.04); }}
        .kpi-label {{ font-size: 12px; color: #64748B; font-weight: 700; text-transform: uppercase; letter-spacing: 0.6px; }}
        .kpi-value {{ font-size: 26px; font-weight: 800; color: #0F172A; margin: 4px 0 0 0; }}
        .kpi-sub {{ font-size: 12px; color: #94A3B8; margin-top: 2px; }}
    </style>
    <div style="background: linear-gradient(135deg,#0F172A 0%,#1E3A8A 55%,#2563EB 100%); padding: 22px 28px; border-radius: 14px; color: white; margin-bottom: 14px;">
      <h1 style="margin:0; font-size: 28px;">Z2 - Advanced IPR + Nodal</h1>
      <p style="margin: 6px 0 0 0; opacity: 0.9; font-size: 14px;">Well: {active} &nbsp;|&nbsp; Field: {field}</p>
    </div>
    <div style="background:#F1F5F9; padding:10px 14px; border-radius:8px; border-left:4px solid #1E3A8A; font-size:13px; margin:0 0 12px 0;">
      <b>Source:</b> {mode_chain} &nbsp;|&nbsp; <b>Q_test:</b> {Q_test:.0f}
    </div>
    """, unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)
    for col, lbl, sub in [(c1, "PI (from Z1)", "No well loaded"), (c2, "AOF", "bpd"), (c3, "Q Nodal (Operating)", "bpd"), (c4, "Pwf Nodal", "psi")]:
        with col:
            st.markdown(f'<div class="kpi-card"><div class="kpi-label">{lbl}</div><div class="kpi-value">0</div><div class="kpi-sub">{sub}</div></div>', unsafe_allow_html=True)
    st.error("ERROR: NO WELL LOADED - LOAD DEFAULT WELL OR ENTER DATA")
    st.stop()

# --- Well type classification ---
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
    else:
        alerts.append("WARN: NO TEST POINT - BLIND / UNCALIBRATED")
# FIX: only compare THP to Pwf when a test point exists
if has_test and pwh_input >= Pwf_test:
    alerts.append("ERROR: THP >= Pwf")

errs = validate_well_inputs(Pr, Pb, Q_test, Pwf_test, GOR, API, WC, Depth)
has_error = any(l == "ERROR" for l, _ in errs) or any(a.startswith("ERROR") for a in alerts)

# --- Z2 independent PVT toggle (does not depend on Z1) ---
with st.sidebar:
    st.markdown("---")
    st.header("Z2 - PVT")
    use_lab_pvt = st.checkbox(
        "Use Lab PVT (Bo / mu Manual)", value=False,
        key=f"z2_lab_pvt_{well_key}",
        help="OFF = Vasquez-Beggs calibrated to Pb. ON = Bo/mu from well file.")

chain_pi = get_chain_pi(well_key=well_key)
chain_ok = st.session_state.get("chain_well_key") == well_key
# Chain (tuned) PI is used ONLY when a test point is present and
# Z1 was run. Blind run computes untuned Darcy PI here,
# independently, respecting this page's own Lab PVT toggle.
if has_test and chain_pi is not None and chain_pi > 0 and well_type != "GAS":
    PI_used, PI_source, PI_source_display = float(chain_pi), "Z1 Tuned", "Z1 Tuned"
    S_tuned = float(st.session_state.get("chain_S_tuned", GW.get("S", 5.0))) if chain_ok else _f("S", 5.0)
elif not has_test and well_type != "GAS":
    kh = _f("kh", 1500)
    re_rw = _f("re_rw", 2000) if _f("re_rw", 2000) > 1 else 2000.0
    pvt = pvt_at(Pb if Pr > Pb else Pr, T_res, API, gas_gravity, GOR, Pb=Pb)
    if use_lab_pvt:
        Bo = _pos("Bo", pvt["Bo"]); mu_o = _pos("mu_o", pvt["mu_o"])
        pvt_src = "Lab PVT"
    else:
        Bo, mu_o = pvt["Bo"], pvt["mu_o"]
        pvt_src = "Vasquez-Beggs"
    PI_used = darcy_pi(kh, Bo, mu_o, re_rw, _f("S", 5.0))
    PI_source = PI_source_display = f"Blind - Darcy PI ({pvt_src}: Bo={Bo:.3f}, mu={mu_o:.3f})"
    S_tuned = _f("S", 5.0)
else:
    PI_used, PI_source, PI_source_display = _f("PI_manual", _f("PI", 0.8)), "GW Manual (Z1 NOT run)", "Manual - Run Z1 First"
    S_tuned = _f("S", 5.0)
C_gas = float(st.session_state.get("chain_C_gas", 0.0)) if chain_ok and has_test else 0.0
n_gas = float(st.session_state.get("chain_n_gas", 0.85)) if chain_ok else 0.85
if well_type == "GAS" and C_gas > 0:
    PI_source_display = "Z1 Tuned"
if well_type == "GAS" and C_gas <= 0:
    if has_test and Pr > Pwf_test:
        C_gas = Q_test / (max(Pr**2 - Pwf_test**2, 1.0) ** n_gas)
        PI_source_display = "Test Point - Run Z1 First"
    else:
        alerts.append("ERROR: NO GAS TEST POINT - RUN Z1 FIRST")
        has_error = True
if well_type == "GAS":
    model_name = "Backpressure + Gas VLP"
elif well_type == "MIXED":
    model_name = "Vogel + Beggs-Brill (Mixed)"
else:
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
  <p style="margin: 6px 0 0 0; opacity: 0.9; font-size: 14px;">Well Type: {well_type} &nbsp;|&nbsp; {model_name} &nbsp;|&nbsp; Well: {active} &nbsp;|&nbsp; Field: {field}</p>
</div>
""", unsafe_allow_html=True)
st.markdown(f"""
<div style="background:#F1F5F9; padding:10px 14px; border-radius:8px; border-left:4px solid #1E3A8A; font-size:13px; margin:0 0 12px 0;">
  <b>Source:</b> {mode_chain} &nbsp;|&nbsp; <b>Well Type:</b> {well_type} &nbsp;|&nbsp; <b>PI Source:</b> {PI_source_display} &nbsp;|&nbsp; <b>S_tuned:</b> {S_tuned:.2f} &nbsp;|&nbsp; <b>Model:</b> {model_name} &nbsp;|&nbsp; <b>Q_test:</b> {Q_test:.0f} (NOT overwritten)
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
if well_type != "GAS" and PI_source.startswith("GW Manual"):
    st.warning("WARN: Z1 NOT RUN - UNCALIBRATED PI")
with st.sidebar:
    st.markdown("---")
    st.header("Z2 - VLP Boundary (Read Only)")
    st.caption(f"THP {pwh_input:.0f} psi | Tubing {tubing_id:.3f} in | MD {MD_ft:.0f} ft")
    st.caption(f"T_res {T_res:.0f} F | Gas Gravity {gas_gravity:.2f}")
    st.caption("Edit in section 3 above. Same values in ZPro / ZESP.")
    st.caption("By Arzaq Altairy")

def inflow_pwf(q):
    if well_type == "GAS":
        return math.sqrt(max(Pr**2 - (q / C_gas) ** (1.0 / n_gas), 0.0)) if C_gas > 0 else Pr
    return vogel_pwf(Pr, Pb, PI_used, q)

def vlp_at_q(q):
    if well_type == "GAS":
        T_avg_R = T_res + 460.0 - 40.0
        s = 0.0375 * gas_gravity * Depth / (T_avg_R * 0.90)
        k_fric = 0.002 * (2.875 / tubing_id) ** 5 * (Depth / 8000.0)
        return math.sqrt(pwh_input**2 * math.exp(s) + k_fric * q**2)
    q_liq = q / max(1.0 - WC / 100.0, 0.01)
    return vlp_pwf_segmented(q_liq, pwh_input, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id, MD_ft=MD_ft, Pb=Pb)

AOF = C_gas * (Pr**2) ** n_gas if well_type == "GAS" else vogel_aof(Pr, Pb, PI_used)
Q_grid = np.linspace(0, AOF if AOF > 0 else 100, 60)
P_inflow = np.array([inflow_pwf(q) for q in Q_grid])
P_vlp = np.array([vlp_at_q(q) for q in Q_grid])
diff = P_inflow - P_vlp
idx = np.where(np.diff(np.sign(diff)) != 0)[0]
if len(idx) > 0:
    i = idx[-1]
    lo, hi = Q_grid[i], Q_grid[i + 1]
    f_lo = inflow_pwf(lo) - vlp_at_q(lo)
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        f_mid = inflow_pwf(mid) - vlp_at_q(mid)
        if f_lo * f_mid <= 0:
            hi = mid
        else:
            lo, f_lo = mid, f_mid
    Q_nodal = float(0.5 * (lo + hi))
    Pwf_nodal = float(inflow_pwf(Q_nodal))
    nodal_status = "SOLVED"
elif np.all(diff < 0):
    Q_nodal, Pwf_nodal = 0.0, float(Pr)
    nodal_status = "NO FLOW"
else:
    Q_nodal, Pwf_nodal = float(Q_grid[-1]), float(P_inflow[-1])
    nodal_status = "NO INTERSECTION - CHECK THP/TUBING"
P_vlp_test = float(vlp_at_q(Q_test)) if has_test else 0.0
vlp_err_psi = P_vlp_test - Pwf_test if has_test else 0.0
Q_disp_max = 1.6 * max(Q_nodal, Q_test)
if Q_disp_max <= 0:
    Q_disp_max = AOF if AOF > 0 else 100.0
if AOF > 0:
    Q_disp_max = min(Q_disp_max, AOF)
Q_disp = np.linspace(0, Q_disp_max, 50)
P_in_disp = np.array([inflow_pwf(q) for q in Q_disp])
P_vlp_disp = np.array([vlp_at_q(q) for q in Q_disp])
_keep = P_vlp_disp <= Pr * 1.05
if _keep.sum() >= 5:
    _last = int(np.where(_keep)[0][-1])
    _keep[:_last + 2] = True
    Q_disp, P_in_disp, P_vlp_disp = Q_disp[_keep], P_in_disp[_keep], P_vlp_disp[_keep]
st.session_state["chain_Q_nodal"] = float(Q_nodal)
st.session_state["chain_Pwf_nodal"] = float(Pwf_nodal)
st.session_state["chain_VLP_Pwh"] = float(pwh_input)
st.session_state["chain_well_key"] = well_key
# FIX: tag nodal result so ZESP knows if it came from a blind run
st.session_state["chain_nodal_has_test"] = bool(has_test)
q_unit = "Mscf/d" if well_type == "GAS" else "bpd"
c1, c2, c3, c4 = st.columns(4)
with c1:
    v = f"{C_gas:.6f}" if well_type == "GAS" else f"{PI_used:.3f}"
    lbl = "C (from Z1)" if well_type == "GAS" else "PI Used"
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">{lbl}</div><div class="kpi-value">{v}</div><div class="kpi-sub">{PI_source_display}</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">AOF</div><div class="kpi-value">{AOF:,.0f}</div><div class="kpi-sub">{q_unit} • {well_type}</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Q Nodal (Operating)</div><div class="kpi-value">{Q_nodal:,.0f}</div><div class="kpi-sub">{q_unit} • IPR ∩ VLP</div></div>', unsafe_allow_html=True)
with c4:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Pwf Nodal</div><div class="kpi-value">{Pwf_nodal:.0f}</div><div class="kpi-sub">psi • Operating Point</div></div>', unsafe_allow_html=True)
if has_test:
    st.caption(f"Nodal: {nodal_status} | Q_test={Q_test:.0f} @ Pwf_test={Pwf_test:.0f} | VLP at Q_test={P_vlp_test:.0f} psi (Error {vlp_err_psi:+.0f} psi) | Tubing {tubing_id:.3f} in | THP {pwh_input:.0f} psi")
else:
    st.caption(f"Nodal: {nodal_status} | No test point (Blind) | PI Source: {PI_source_display} | Tubing {tubing_id:.3f} in | THP {pwh_input:.0f} psi")
if has_test and abs(vlp_err_psi) > 100:
    st.warning(f"WARN: VLP DOES NOT MATCH TEST POINT ({vlp_err_psi:+.0f} psi) - CHECK THP AT TEST TIME / TUBING / GOR")
if has_test and Q_nodal > 0:
    _dev = abs(Q_nodal - Q_test) / max(Q_test, 1) * 100
    if _dev > 25:
        st.warning(f"WARN: Q_NODAL DEVIATES {_dev:.0f}% FROM Q_TEST - CHECK THP/TUBING")
if Q_nodal > 0 and Pwf_nodal < 0.2 * Pr:
    st.warning("WARN: EXTREME DRAWDOWN - CHECK THP / LIQUID LOADING")
if nodal_status == "NO FLOW":
    st.warning("WARN: NO NATURAL FLOW - ARTIFICIAL LIFT REQUIRED")
elif nodal_status != "SOLVED":
    st.warning(f"WARN: {nodal_status}")
st.markdown('<div class="sec-title">NODAL CURVE - IPR vs VLP</div>', unsafe_allow_html=True)
fig = go.Figure()
fig.add_trace(go.Scatter(x=Q_disp[1:], y=P_in_disp[1:], mode="lines", name="IPR", line=dict(color="#1E3A8A", width=3)))
fig.add_trace(go.Scatter(x=Q_disp[1:], y=P_vlp_disp[1:], mode="lines", name=f"VLP (THP={pwh_input:.0f})", line=dict(color="#EF4444", width=3)))
if Q_nodal > 0:
    fig.add_trace(go.Scatter(x=[Q_nodal], y=[Pwf_nodal], mode="markers", name=f"Operating {Q_nodal:.0f} @ {Pwf_nodal:.0f}", marker=dict(color="#10B981", size=14, symbol="star")))
if has_test:
    fig.add_trace(go.Scatter(x=[Q_test], y=[Pwf_test], mode="markers", name="Test Point", marker=dict(color="#F97316", size=12, symbol="diamond")))
fig.add_hline(y=Pr, line_dash="dot", line_color="grey", annotation_text=f"Pr {Pr:.0f}")
if well_type != "GAS":
    fig.add_hline(y=Pb, line_dash="dot", line_color="orange", annotation_text=f"Pb {Pb:.0f}")
fig.update_layout(title=f"Nodal - {active} | {well_type} | IPR vs VLP", xaxis_title=f"Q ({q_unit})", yaxis_title="Pwf (psi)", template="plotly_white", height=480, legend=dict(orientation="h", y=-0.15),
                  xaxis=dict(range=[0, float(Q_disp.max()) if len(Q_disp) else Q_disp_max]),
                  yaxis=dict(range=[0, Pr * 1.1]))
st.plotly_chart(fig, use_container_width=True)
st.markdown('<div class="sec-title">NODAL TABLE</div>', unsafe_allow_html=True)
df = pd.DataFrame({f"Q ({q_unit})": np.round(Q_disp, 0), "P_Inflow (psi)": np.round(P_in_disp, 0), "P_VLP (psi)": np.round(P_vlp_disp, 0)})
st.dataframe(df.iloc[::3], use_container_width=True, hide_index=True)
results = {"Well_Type": well_type, "Model": model_name, "Alerts": " | ".join(alerts), "PI_from_Z1": float(PI_used), "C_gas": float(C_gas), "n_gas": float(n_gas), "PI_Source": PI_source, "Skin_Tuned": float(S_tuned), "AOF": float(AOF), "Q_Nodal": float(Q_nodal), "Pwf_Nodal": float(Pwf_nodal), "Nodal_Status": nodal_status, "VLP_at_Qtest_psi": float(P_vlp_test), "VLP_Error_psi": float(vlp_err_psi), "Tubing_ID": float(tubing_id), "Pwh_THP": float(pwh_input), "T_res": float(T_res)}
GW_report = dict(GW)
GW_report["Pwf"] = float(Pwf_test)
GW_report["THP"] = float(pwh_input)
download_report(active, "Z2", GW_report, results, df.iloc[1:].reset_index(drop=True))
st.caption("© 2026 Eng. Arzaq Al-Tairy | Z2 v9.5 | Z-PETROL")
