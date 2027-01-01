import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import vogel_pwf, vogel_aof, vlp_pwf_segmented, validate_well_inputs, get_model_recommendation, blind_pi, PVT_CORRELATIONS
from utils import check_password, sidebar_global_well, get_chain_pi, download_report, set_chain_nodal, get_chain_nodal, chain_enabled
st.set_page_config(page_title="ZPro - Nodal + Sensitivity | Z-PETROL v9", layout="wide", page_icon="🎯")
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
errs = validate_well_inputs(Pr, Pb, Q_test, Pwf_test, GOR, API, WC, Depth)
has_error = any(l == "ERROR" for l, _ in errs)

# --- ZPro independent PVT choice (does not depend on Z1/Z2) ---
with st.sidebar:
    st.markdown("---")
    st.header("ZPro - PVT")
    pvt_choice = st.radio(
        "PVT Correlation", list(PVT_CORRELATIONS) + ["Lab PVT (Bo/mu Manual)"],
        index=0, key=f"zpro_pvt_{well_key}",
        help="Correlation computes Bo/mu for any well. Lab uses Bo/mu from well file.")
pvt_corr = pvt_choice if pvt_choice in PVT_CORRELATIONS else "Vasquez-Beggs"
lab_Bo = _pos("Bo", 0) if pvt_choice.startswith("Lab") else None
lab_mu = _pos("mu_o", 0) if pvt_choice.startswith("Lab") else None

chain_pi = get_chain_pi(well_key=well_key)
chain_ok = chain_enabled() and st.session_state.get("chain_well_key") == well_key
# Tuned Chain PI only when a test point is present AND Z1 was run.
# Otherwise this page computes untuned Darcy PI itself via blind_pi()
# - never a stale PI from the well file.
if has_test and chain_pi is not None and chain_pi > 0:
    PI_used, PI_source, PI_source_display = float(chain_pi), "Z1 Tuned", "Z1 Tuned"
    S_tuned = float(st.session_state.get("chain_S_tuned", GW.get("S", 5.0))) if chain_ok else _f("S", 5.0)
else:
    kh = _f("kh", 1500)
    re_rw = _f("re_rw", 2000) if _f("re_rw", 2000) > 1 else 2000.0
    PI_used, Bo_used, mu_used, PI_source = blind_pi(
        Pr, Pb, kh, _f("S", 5.0), re_rw, T_res, API, gas_gravity, GOR,
        corr=pvt_corr, lab_Bo=lab_Bo, lab_mu=lab_mu)
    PI_source_display = PI_source
    S_tuned = _f("S", 5.0)
model_name = get_model_recommendation(Pr, Pb)
_rec_prev = get_chain_nodal(well_key, GW, pvt_choice, PI_used, has_test)
Q_nodal_Z2 = _rec_prev["Q_nodal"] if _rec_prev and _rec_prev.get("source") == "Z2" else None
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
  <p style="margin: 6px 0 0 0; opacity: 0.9; font-size: 14px;">Well: {active} &nbsp;|&nbsp; Field: {field} &nbsp;|&nbsp; PI Used: {PI_used:.3f} &nbsp;|&nbsp; Skin: {S_tuned:.2f}</p>
</div>
""", unsafe_allow_html=True)
if Q_nodal_Z2 is not None:
    z2_txt = f"Z2 Q_nodal: {float(Q_nodal_Z2):.0f} bpd"
elif chain_enabled():
    z2_txt = "Z2 NOT run yet for this well"
else:
    z2_txt = "Standalone - Z2 Chain not used"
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
if has_test and PI_source != "Z1 Tuned":
    if chain_enabled():
        st.warning("Test point present but Z1 not run: PI is untuned Darcy. Run Z1 first for tuned PI.")
    else:
        st.warning("Standalone - Chain PI not used: PI is untuned Darcy computed on this page.")
if pwh_input <= 0:
    st.warning("THP = 0 is not physical. Correct it in section 3 in the sidebar.")
with st.sidebar:
    st.markdown("---")
    st.header("ZPro - VLP Boundary (Read Only)")
    st.caption(f"THP {pwh_input:.0f} psi | Tubing {tubing_id:.3f} in | MD {MD_ft:.0f} ft")
    st.caption(f"T_res {T_res:.0f} F | Gas Gravity {gas_gravity:.2f} | PVT {pvt_choice}")
    st.caption("Edit in section 3 above. Same values in Z2 / ZESP.")
    st.markdown("---")
    st.header("Sensitivity - Display Only")
    st.caption("Sensitivity shows curves, does NOT change operating point or PI.")
    pwh_list = st.multiselect("Pwh Curves (psi)", [100, 200, 400, 600, 800, 1000, 1200, 1400], default=[600, 1000, 1400], key="zpro_pwhlist")
    st.caption("By Arzaq Altairy")
def vlp_at_q_oil(q_oil, pwh):
    q_liq = q_oil / max(1.0 - WC / 100.0, 0.01)
    return vlp_pwf_segmented(q_liq, pwh, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id, MD_ft=MD_ft, Pb=Pb, corr=pvt_corr)
def solve_nodal(pwh):
    Q_grid = np.linspace(0, AOF if AOF > 0 else 100, 60)
    P_inflow = np.array([vogel_pwf(Pr, Pb, PI_used, q) for q in Q_grid])
    P_vlp = np.array([vlp_at_q_oil(q, pwh) for q in Q_grid])
    diff = P_inflow - P_vlp
    idx = np.where(np.diff(np.sign(diff)) != 0)[0]
    if len(idx) > 0:
        i = idx[-1]
        lo, hi = Q_grid[i], Q_grid[i + 1]
        f_lo = vogel_pwf(Pr, Pb, PI_used, lo) - vlp_at_q_oil(lo, pwh)
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            f_mid = vogel_pwf(Pr, Pb, PI_used, mid) - vlp_at_q_oil(mid, pwh)
            if f_lo * f_mid <= 0:
                hi = mid
            else:
                lo, f_lo = mid, f_mid
        Q_n = float(0.5 * (lo + hi))
        return Q_n, float(vogel_pwf(Pr, Pb, PI_used, Q_n)), "SOLVED - Intersection Found", Q_grid, P_inflow, P_vlp
    if np.all(diff < 0):
        return 0.0, float(Pr), "NO FLOW - VLP > IPR at all rates", Q_grid, P_inflow, P_vlp
    return float(Q_grid[-1]), float(P_inflow[-1]), "VLP < IPR at all rates - Check Pwh / Tubing", Q_grid, P_inflow, P_vlp
AOF = vogel_aof(Pr, Pb, PI_used)
Q_nodal, Pwf_nodal, nodal_status, Q_grid, P_inflow, P_vlp_base = solve_nodal(pwh_input)
P_vlp_test = float(vlp_at_q_oil(Q_test, pwh_input)) if has_test else 0.0
vlp_err_psi = P_vlp_test - Pwf_test if has_test else 0.0
Q_disp_max = 1.6 * max(Q_nodal, Q_test)
if Q_disp_max <= 0:
    Q_disp_max = AOF if AOF > 0 else 100.0
if AOF > 0:
    Q_disp_max = min(Q_disp_max, AOF)
Q_disp = np.linspace(0, Q_disp_max, 50)
P_in_disp = np.array([vogel_pwf(Pr, Pb, PI_used, q) for q in Q_disp])
P_vlp_disp = np.array([vlp_at_q_oil(q, pwh_input) for q in Q_disp])
_keep = P_vlp_disp <= Pr * 1.05
if _keep.sum() >= 5:
    _last = int(np.where(_keep)[0][-1])
    _keep[:_last + 2] = True
    Q_disp, P_in_disp, P_vlp_disp = Q_disp[_keep], P_in_disp[_keep], P_vlp_disp[_keep]
set_chain_nodal(well_key, GW, pvt_choice, PI_used, has_test,
                Q_nodal, Pwf_nodal, source="ZPro")
if chain_enabled():
    st.session_state["chain_VLP_Pwh"] = float(pwh_input)
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">PI Used</div><div class="kpi-value">{PI_used:.3f}</div><div class="kpi-sub">bpd/psi • {PI_source_display}</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">AOF</div><div class="kpi-value">{AOF:,.0f}</div><div class="kpi-sub">bpd oil • Vogel</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Q Nodal (Operating)</div><div class="kpi-value">{Q_nodal:,.0f}</div><div class="kpi-sub">bpd oil • IPR ∩ VLP</div></div>', unsafe_allow_html=True)
with c4:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Pwf Nodal</div><div class="kpi-value">{Pwf_nodal:.0f}</div><div class="kpi-sub">psi • Operating Point</div></div>', unsafe_allow_html=True)
gap = Q_nodal - Q_test if has_test else 0.0
if has_test:
    st.caption(f"Q_test={Q_test:.0f} @ {Pwf_test:.0f} psi | VLP at Q_test={P_vlp_test:.0f} psi (Error {vlp_err_psi:+.0f} psi) | Gap to Nodal: {gap:+.0f} bpd | Nodal: {nodal_status} | Tubing {tubing_id:.3f} in | Pwh {pwh_input:.0f} psi")
else:
    st.caption(f"No test point (Blind) | PI Source: {PI_source_display} | Nodal: {nodal_status} | Tubing {tubing_id:.3f} in | Pwh {pwh_input:.0f} psi")
if has_test and abs(vlp_err_psi) > 100:
    st.warning(f"WARN: VLP DOES NOT MATCH TEST POINT ({vlp_err_psi:+.0f} psi) - CHECK THP AT TEST TIME / TUBING / GOR")
if "NO FLOW" in nodal_status:
    st.warning("NO FLOW - VLP > IPR at all rates. Needs Artificial Lift. Go to ZESP / ZGasLift.")
elif "SOLVED" not in nodal_status:
    st.warning(f"Nodal: {nodal_status} - Check Pwh / Tubing.")
if Q_nodal_Z2 is not None and abs(float(Q_nodal_Z2) - Q_nodal) > 1:
    st.warning(f"ZPro Q_nodal ({Q_nodal:.0f}) differs from Z2 ({float(Q_nodal_Z2):.0f}). Check both pages use same PVT choice.")
st.markdown('<div class="sec-title">NODAL + SENSITIVITY - IPR vs VLP</div>', unsafe_allow_html=True)
fig = go.Figure()
fig.add_trace(go.Scatter(x=Q_disp[1:], y=P_in_disp[1:], mode="lines", name="IPR (Vogel)", line=dict(color="#1E3A8A", width=3)))
fig.add_trace(go.Scatter(x=Q_disp[1:], y=P_vlp_disp[1:], mode="lines", name=f"VLP (Pwh={pwh_input:.0f})", line=dict(color="#EF4444", width=3)))
for pwh_s in pwh_list:
    if abs(pwh_s - pwh_input) < 1:
        continue
    Pv = np.array([vlp_at_q_oil(q, pwh_s) for q in Q_disp])
    fig.add_trace(go.Scatter(x=Q_disp[1:], y=Pv[1:], mode="lines", name=f"VLP (Pwh={pwh_s}) - Sensitivity", line=dict(color="#9CA3AF", width=1, dash="dot")))
if Q_nodal > 0:
    fig.add_trace(go.Scatter(x=[Q_nodal], y=[Pwf_nodal], mode="markers", name=f"Operating {Q_nodal:.0f} @ {Pwf_nodal:.0f}", marker=dict(color="#10B981", size=14, symbol="star")))
if has_test:
    fig.add_trace(go.Scatter(x=[Q_test], y=[Pwf_test], mode="markers", name="Test Point", marker=dict(color="#F97316", size=12, symbol="diamond")))
fig.add_hline(y=Pr, line_dash="dot", line_color="grey", annotation_text=f"Pr {Pr:.0f}")
fig.add_hline(y=Pb, line_dash="dot", line_color="orange", annotation_text=f"Pb {Pb:.0f}")
fig.update_layout(title=f"ZPro Nodal - {active} | IPR vs VLP + Sensitivity", xaxis_title="Q Oil (bpd)", yaxis_title="Pwf (psi)", template="plotly_white", height=480, legend=dict(orientation="h", y=-0.15),
                  xaxis=dict(range=[0, float(Q_disp.max()) if len(Q_disp) else Q_disp_max]),
                  yaxis=dict(range=[0, Pr * 1.1]))
st.plotly_chart(fig, use_container_width=True)
st.markdown('<div class="sec-title">SENSITIVITY - Pwh vs Q NODAL (DISPLAY ONLY)</div>', unsafe_allow_html=True)
sens = []
for pwh_s in sorted(set([200, 400, 600, 800, 1000, 1200, 1400] + [int(pwh_input)] + [int(x) for x in pwh_list])):
    q_s, p_s, st_s, _, _, _ = solve_nodal(float(pwh_s))
    sens.append({"Pwh (psi)": int(pwh_s), "Q Nodal (bpd)": round(float(q_s), 0), "Pwf Nodal (psi)": round(float(p_s), 0), "Status": st_s})
df_sens = pd.DataFrame(sens)
st.dataframe(df_sens, use_container_width=True, hide_index=True)
st.caption("Sensitivity is display only. It does NOT change PI, Q_nodal base, or Chain.")
st.markdown('<div class="sec-title">NODAL TABLE</div>', unsafe_allow_html=True)
df = pd.DataFrame({"Q Oil (bpd)": np.round(Q_disp, 0), "P_Inflow Vogel (psi)": np.round(P_in_disp, 0), "P_VLP Base (psi)": np.round(P_vlp_disp, 0)})
st.dataframe(df.iloc[::3], use_container_width=True, hide_index=True)
st.caption(f"Method: IPR Vogel | PVT {pvt_choice} | VLP core_physics (Drift-Flux vertical / Beggs-Brill inclined), Q_liq = Q_oil/(1-WC) | Sensitivity display only")
results = {"PI_from_Z1": float(PI_used), "PI_Source": PI_source, "PVT": pvt_choice, "Skin_Tuned": float(S_tuned), "AOF": float(AOF), "Q_Nodal": float(Q_nodal), "Pwf_Nodal": float(Pwf_nodal), "Nodal_Status": nodal_status, "Gap_to_Test": float(gap), "VLP_at_Qtest_psi": float(P_vlp_test), "VLP_Error_psi": float(vlp_err_psi), "Tubing_ID": float(tubing_id), "Pwh_THP": float(pwh_input), "T_res": float(T_res), "Regime": "Darcy + Vogel (Composite) - Undersaturated" if Pr > Pb else "Pure Vogel - Saturated"}
GW_report = dict(GW)
GW_report["Pwf"] = float(Pwf_test)
GW_report["THP"] = float(pwh_input)
download_report(active, "ZPro", GW_report, results, df.iloc[1:].reset_index(drop=True))
st.download_button("Download Sensitivity Table (.csv)", data=df_sens.to_csv(index=False).encode("utf-8"), file_name=f"{active}_ZPro_Sensitivity.csv", mime="text/csv", use_container_width=True, key="dl_zpro_sens")
st.caption("© 2026 Eng. Arzaq Al-Tairy | ZPro v9.3 | Z-PETROL")
