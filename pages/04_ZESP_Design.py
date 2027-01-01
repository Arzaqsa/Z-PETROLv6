# pages/04_ZESP_Design.py - ZESP v9.3 | Z-PETROL v9
# RULES:
# 1. Q Design = Q Target OIL (Engineer Choice), NOT Q Nodal forced.
# 2. Pump rate / BEP / friction / power use TOTAL LIQUID.
# 3. If well flows: default = Q_nodal. If dead: default = Q_test. NEVER 0.
# 4. Chain PI checked against THIS well_key.
# 5. PIP uses real SG_mix gradient, NOT 0.35 fixed.
# 6. TDH: No friction cap. Motor Eff applied ONCE.
# 7. Pump curve normalized /0.55, Head @ BEP = Head_per_Stage @ BEP.
# 8. Blind / no Z1: PI computed HERE via blind_pi() with this page's
#    own PVT choice. Never a stale PI from the well file.
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import vogel_q, vogel_pwf, vogel_aof, pvt_at, validate_well_inputs, get_model_recommendation, blind_pi, PVT_CORRELATIONS
from utils import check_password, sidebar_global_well, get_chain_pi, download_report, get_chain_nodal, chain_enabled

st.set_page_config(page_title="ZESP - ESP Design | Z-PETROL v9", layout="wide", page_icon="⚡")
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
Pwf_test = _f("Pwf_test", 0)
has_test = Q_test > 0 and Pwf_test > 0
GOR = _f("GOR", 800); API = _f("API", 35)
WC = _f("WC", 20); Depth = _f("Depth", 8000)
Tubing_ID_GW = _pos("Tubing_ID", 2.875)
THP_GW = _pos("THP", 150)
field = str(GW.get("field", "Alif"))
well_key = f"{field}|{active}"
T_res_gw = _pos("T_F", 180)
gas_gravity_gw = _pos("gas_gravity", 0.75)

errs = validate_well_inputs(Pr, Pb, Q_test, Pwf_test, GOR, API, WC, Depth)
has_error = any(l == "ERROR" for l, _ in errs)

# --- ZESP independent PVT choice (does not depend on Z1/Z2/ZPro) ---
with st.sidebar:
    st.header("ZESP - PVT")
    pvt_choice = st.radio(
        "PVT Correlation", list(PVT_CORRELATIONS) + ["Lab PVT (Bo/mu Manual)"],
        index=0, key=f"zesp_pvt_{well_key}",
        help="Correlation computes Bo/mu for any well. Lab uses Bo/mu from well file.")
    st.markdown("---")
pvt_corr = pvt_choice if pvt_choice in PVT_CORRELATIONS else "Vasquez-Beggs"
lab_Bo = _pos("Bo", 0) if pvt_choice.startswith("Lab") else None
lab_mu = _pos("mu_o", 0) if pvt_choice.startswith("Lab") else None

chain_pi = get_chain_pi(well_key=well_key)
chain_ok = chain_enabled() and st.session_state.get("chain_well_key") == well_key
# Tuned Chain PI only when a test point is present AND Z1 was run.
if has_test and chain_pi is not None and chain_pi > 0:
    PI_used = float(chain_pi)
    PI_source = "Z1 Tuned"
    S_tuned = float(st.session_state.get("chain_S_tuned", GW.get("S", 5.0))) if chain_ok else _f("S", 5.0)
else:
    kh = _f("kh", 1500)
    re_rw = _f("re_rw", 2000) if _f("re_rw", 2000) > 1 else 2000.0
    PI_used, Bo_pi, mu_pi, PI_source = blind_pi(
        Pr, Pb, kh, _f("S", 5.0), re_rw, T_res_gw, API, gas_gravity_gw, GOR,
        corr=pvt_corr, lab_Bo=lab_Bo, lab_mu=lab_mu)
    S_tuned = _f("S", 5.0)
model_name = get_model_recommendation(Pr, Pb)

_rec = get_chain_nodal(well_key, GW, pvt_choice, PI_used, has_test)
Q_nodal_raw = _rec["Q_nodal"] if _rec else None
Q_nodal = float(Q_nodal_raw) if Q_nodal_raw is not None else float(Q_test)
Pwf_nodal = float(_rec["Pwf_nodal"]) if _rec else float(Pwf_test)

if Q_nodal > 50:
    Q_default = float(Q_nodal)
    Q_source = f"From {_rec['source'] if _rec else 'Q_test'} Nodal ({Q_nodal:.0f}) - Well flows" if _rec else f"From Q_test ({Q_nodal:.0f}) - No valid Chain nodal"
else:
    Q_default = float(Q_test) if Q_test > 0 else 1200.0
    Q_source = f"From Q_test ({Q_default:.0f}) - Well DEAD naturally, ESP will lift it" if Q_test > 0 else "Default 1200 - No test / no nodal, enter your target"

def _kpi(label, value, sub):
    return f"<div style='background:white; border:1px solid #E2E8F0; border-radius:12px; padding:14px 16px; margin-bottom:10px; box-shadow:0 1px 3px rgba(15,23,42,0.06);'><div style='font-size:11px; letter-spacing:1px; color:#1E3A8A; font-weight:700; text-transform:uppercase;'>{label}</div><div style='font-size:28px; font-weight:800; color:#0F172A; margin:6px 0 2px 0; line-height:1.1;'>{value}</div><div style='font-size:12px; color:#64748B;'>{sub}</div></div>"

def _section(title):
    st.markdown(f"<div style='background:#1E3A8A; color:white; font-size:13px; font-weight:800; padding:8px 12px; border-radius:8px; margin:16px 0 10px 0;'>{title}</div>", unsafe_allow_html=True)

st.markdown(f"""
<div style="background: linear-gradient(135deg,#0F172A,#1E3A8A); padding:22px; border-radius:12px; color:white;">
  <div style="display:flex; justify-content:space-between; align-items:center;">
    <div>
      <h1 style="margin:0; font-size:28px;">ZESP - ESP Design</h1>
      <p style="margin:6px 0 0 0; opacity:0.85; font-size:14px;">Well: {active} | Field: {field} | PI Used: {PI_used:.3f} | Q Nodal: {Q_nodal:.0f} bpd</p>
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
  <b>Source:</b> {mode_chain} &nbsp;|&nbsp; <b>PI Source:</b> {PI_source} &nbsp;|&nbsp; <b>Q Design Source:</b> {Q_source} &nbsp;|&nbsp; <b>Model:</b> {model_name} &nbsp;|&nbsp; <b>Version:</b> v9.3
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

fw = max(0.0, min(1.0, WC / 100.0))
_esp_sig = (well_key, THP_GW, Tubing_ID_GW, round(Q_default), Depth, has_test, pvt_choice, round(PI_used, 3))
if st.session_state.get("esp_sig") != _esp_sig:
    st.session_state["esp_sig"] = _esp_sig
    st.session_state["esp_Q"] = float(Q_default)
    st.session_state["esp_pwh"] = float(THP_GW)
    st.session_state["esp_tub"] = float(Tubing_ID_GW)
    st.session_state["esp_pdepth"] = float(Depth * 0.9)
    st.session_state["esp_Tres"] = float(GW.get("T_F", 180.0))
    st.session_state["esp_gg"] = float(GW.get("gas_gravity", 0.75))
    st.session_state["esp_qbep"] = float(Q_default / max(1.0 - fw, 0.01) * 1.15)

with st.sidebar:
    st.header("ESP Design Inputs")
    T_res = st.number_input("T_res (F)", step=5.0, key="esp_Tres", help="From Global Well T_F, same as Z1/Z2/ZPro.")
    gas_gravity = st.number_input("Gas Gravity", step=0.01, key="esp_gg")
    Q_design = st.number_input("Q Design Oil / Q Target (bpd) - YOU Choose", step=50.0, key="esp_Q", help="Target OIL rate. Pump liquid rate = Q_oil/(1-WC).")
    st.caption(f"Default: {Q_source}. Change it if you want different target.")
    pump_depth = st.number_input("Pump Depth (ft)", step=100.0, key="esp_pdepth")
    pwh_input = st.number_input("Pwh / THP (psi)", step=10.0, key="esp_pwh")
    tubing_id = st.number_input("Tubing ID (in)", step=0.01, key="esp_tub")
    st.markdown("---")
    st.header("Pump - Approximate Curve")
    st.caption("Curve is approximate, NOT REDA catalog. Use vendor catalog for final selection.")
    head_at_BEP = st.number_input("Head per Stage @ BEP (ft)", value=25.0, step=1.0, key="esp_head")
    q_bep = st.number_input("Q @ BEP Liquid (bpd)", step=100.0, key="esp_qbep", help="Best practice: BEP ~ 10-20% above Q Liquid Design.")
    pump_eff = st.number_input("Pump Eff @ BEP", value=0.65, step=0.01, key="esp_peff")
    motor_eff = st.number_input("Motor Eff", value=0.90, step=0.01, key="esp_meff")
    motor_volt = st.number_input("Motor Voltage (V)", value=2000.0, step=100.0, key="esp_volt")
    motor_pf = st.number_input("Power Factor", value=0.85, step=0.01, key="esp_pf")
    st.caption("By Arzaq Altairy")

Q_liq_design = Q_design / max(1.0 - fw, 0.01)
Pwf_design = float(vogel_pwf(Pr, Pb, PI_used, Q_design)) if Q_design > 0 else float(Pr)
depth_perf = Depth
delta_depth = max(0.0, depth_perf - pump_depth)
gamma_o = 141.5 / (131.5 + API) if API > -131 else 0.85
SG_mix = (1 - fw) * gamma_o + fw * 1.0
grad_mix = 0.433 * SG_mix
PIP = max(50.0, Pwf_design - delta_depth * grad_mix)

pvt = pvt_at(PIP, T_res, API, gas_gravity, GOR, Pb=Pb, corr=pvt_corr)
Bo, mu_o = pvt["Bo"], pvt["mu_o"]
Rs_pip = pvt["Rs"]

def friction_ft(Q_liq, tubing_id, SG_mix, mu_o):
    if Q_liq <= 0:
        return 20.0
    D_ft = tubing_id / 12.0
    area = np.pi * (D_ft / 2.0) ** 2
    q_ft3s = Q_liq * 5.615 / 86400.0
    v = q_ft3s / max(area, 1e-6)
    rho_mix = SG_mix * 62.4
    mu_lbfts = max(mu_o, 0.2) * 0.000672
    Re = rho_mix * max(v, 0.01) * D_ft / max(mu_lbfts, 1e-6)
    if Re < 2000:
        f = max(64.0 / max(Re, 1.0), 0.02)
    else:
        f = max(min(0.316 * Re ** (-0.25), 0.05), 0.012)
    h_f = f * (pump_depth / D_ft) * (v ** 2 / (2 * 32.2))
    return float(h_f)

h_f = friction_ft(Q_liq_design, tubing_id, SG_mix, mu_o)
head_pwh = pwh_input / (0.433 * SG_mix) if SG_mix > 0 else 0
head_pip = PIP / (0.433 * SG_mix) if SG_mix > 0 else 0
TDH = max(0.0, head_pwh + pump_depth - head_pip + h_f)

def _pump_factor(x):
    return max(0.2, (1.15 - 0.35 * x - 0.25 * x ** 2) / 0.55)

x = Q_liq_design / max(q_bep, 1)
head_per_stage = head_at_BEP * _pump_factor(x)
n_stages = int(np.ceil(TDH / max(head_per_stage, 1))) if head_per_stage > 0 else 0
TDH_actual = n_stages * head_per_stage

Q_gpm = Q_liq_design * 42.0 / 1440.0
HHP = Q_gpm * TDH * SG_mix / 3960.0 if Q_liq_design > 0 else 0.0
BHP_shaft = HHP / max(pump_eff, 0.1) if pump_eff > 0 else 0.0
kW_elec = BHP_shaft * 0.746 / max(motor_eff, 0.1)
amps = (kW_elec * 1000) / (np.sqrt(3) * motor_volt * motor_pf) if motor_volt > 0 and motor_pf > 0 else 0.0

if chain_enabled():
    st.session_state["chain_ESP_Q"] = float(Q_design)
    st.session_state["chain_ESP_Q_liq"] = float(Q_liq_design)
    st.session_state["chain_ESP_TDH"] = float(TDH)
    st.session_state["chain_ESP_Stages"] = float(n_stages)
    st.session_state["chain_ESP_BHP"] = float(BHP_shaft)
    st.session_state["chain_ESP_kW"] = float(kW_elec)
    st.session_state["chain_ESP_well_key"] = well_key

_section("ESP DESIGN - RESULTS")
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(_kpi("Q Design Oil", f"{Q_design:,.0f}", f"bpd oil | Liquid {Q_liq_design:,.0f} bpd"), unsafe_allow_html=True)
with c2:
    st.markdown(_kpi("Pwf Design (IPR)", f"{Pwf_design:.0f}", "psi - Vogel IPR"), unsafe_allow_html=True)
with c3:
    st.markdown(_kpi("PIP", f"{PIP:.0f}", "psi - Pump Intake"), unsafe_allow_html=True)
with c4:
    st.markdown(_kpi("TDH", f"{TDH:,.0f}", "ft - Total Dynamic Head"), unsafe_allow_html=True)
c1b, c2b, c3b, c4b = st.columns(4)
with c1b:
    st.markdown(_kpi("Stages", f"{n_stages}", "TDH / Head per Stage"), unsafe_allow_html=True)
with c2b:
    st.markdown(_kpi("Head/Stage @ Q", f"{head_per_stage:.1f}", "ft - At Q Liquid Design"), unsafe_allow_html=True)
with c3b:
    st.markdown(_kpi("BHP Shaft", f"{BHP_shaft:.1f}", "HP - Shaft Power"), unsafe_allow_html=True)
with c4b:
    st.markdown(_kpi("Amps (Corrected)", f"{amps:.1f}", "A - Motor Current"), unsafe_allow_html=True)
st.caption(f"Friction = {h_f:.0f} ft (NO cap) | SG_mix={SG_mix:.2f} | Grad_mix={grad_mix:.3f} psi/ft | PVT {pvt_choice} | Bo={Bo:.3f} | mu={mu_o:.3f} | Rs@PIP={Rs_pip:.0f} | HHP={HHP:.1f} | kW elec={kW_elec:.1f} | Pump at {x*100:.0f}% of BEP | Source: {Q_source}")
if x < 0.6 or x > 1.2:
    st.warning(f"Pump operating at {x*100:.0f}% of BEP - Outside 60-120% range. Select different pump size.")
if amps > 100:
    st.warning(f"Amps {amps:.0f} A high - Check motor rating.")
if PIP < 100:
    st.warning(f"PIP {PIP:.0f} psi low - Risk of gas locking. Consider deeper pump setting or gas separator.")

_section("ESP PUMP CURVE")
Qc = np.linspace(0, q_bep * 1.6, 50)
head_c = head_at_BEP * np.array([_pump_factor(q / q_bep) for q in Qc]) * n_stages
fig = go.Figure()
fig.add_trace(go.Scatter(x=Qc, y=head_c, mode="lines", name=f"Pump Curve {n_stages} stages (Approx)", line=dict(color="#1E3A8A", width=3)))
fig.add_trace(go.Scatter(x=[Q_liq_design], y=[TDH], mode="markers", name=f"Design Liquid {Q_liq_design:.0f} @ {TDH:.0f} ft", marker=dict(color="#EF4444", size=14, symbol="star")))
fig.add_trace(go.Scatter(x=[q_bep], y=[head_at_BEP * n_stages], mode="markers", name=f"BEP {q_bep:.0f}", marker=dict(color="#10B981", size=12, symbol="diamond")))
fig.update_layout(title=f"ESP Pump Curve - {active} (Approximate)", xaxis_title="Q Liquid (bpd)", yaxis_title="Head (ft)", template="plotly_white", height=400, legend=dict(orientation="h", y=-0.15),
                  xaxis=dict(range=[0, float(Qc.max())]), yaxis=dict(range=[0, float(head_c.max()) * 1.1 if len(head_c) else TDH * 1.1]))
st.plotly_chart(fig, use_container_width=True)

_section("PUMP TABLE")
df = pd.DataFrame({"Q Liquid (bpd)": np.round(Qc, 0), "Head Available (ft)": np.round(head_c, 0)})
st.dataframe(df.iloc[::5], use_container_width=True, hide_index=True)
st.caption("Method: PIP from Vogel IPR (oil), pump rate = total liquid, TDH = (Pwh - PIP)/(0.433*SG) + Pump Depth + Friction, No Friction cap, Motor Eff once. For final selection use vendor catalog.")

results = {
    "Q_Design_bpd": float(Q_liq_design),
    "Q_Oil_Design_bpd": float(Q_design),
    "Q_Design_Source": Q_source,
    "Q_Nodal_from_ZPro_bpd": float(Q_nodal),
    "PI_from_Z1": float(PI_used),
    "PI_Source": PI_source,
    "PVT": pvt_choice,
    "Skin_Tuned": float(S_tuned),
    "Pwf_Design_psi": float(Pwf_design),
    "PIP_psi": float(PIP),
    "Pump_Depth_ft": float(pump_depth),
    "TDH_ft": float(TDH),
    "TDH_Actual_ft": float(TDH_actual),
    "Stages": float(n_stages),
    "Head_per_Stage_ft": float(head_per_stage),
    "SG_mix": float(SG_mix),
    "Grad_mix_psi_ft": float(grad_mix),
    "Bo_at_PIP": float(Bo),
    "mu_at_PIP": float(mu_o),
    "Rs_at_PIP": float(Rs_pip),
    "Friction_ft": float(h_f),
    "HHP": float(HHP),
    "BHP": float(BHP_shaft),
    "kW": float(kW_elec),
    "Amps": float(amps),
    "Pump_at_BEP_pct": float(x * 100),
    "Tubing_ID": float(tubing_id),
    "Pwh_THP": float(pwh_input),
    "Model": model_name,
}
GW_report = dict(GW)
GW_report["Pwf"] = float(Pwf_test)
GW_report["THP"] = float(pwh_input)
download_report(active, "ZESP", GW_report, results, df)
st.caption("© 2026 Eng. Arzaq Al-Tairy | ZESP v9.3 | Z-PETROL v9")
