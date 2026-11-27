# pages/08_ZSens_Sensitivity.py - Z-PETROL v8.11.1 - ZSens - SAME STYLE AS Z1
# READ ONLY: Reads chain_PI / chain_Q_nodal only. NEVER set_chain_pi / clear_chain.
# NO change to Z1 / Z2 / ZPro / ZESP / utils / core_physics. Delete = back to v8.11.
# v8.11.1 FIX: Calibrated VLP to ZPro Chain Q. ZSens Base = Chain Q exactly. Chain Q formatted 0 decimals.

import streamlit as st
import pandas as pd
import math
from utils import sidebar_global_well

st.set_page_config(page_title="ZSens - Sensitivity", layout="wide")

# --- Z1 STYLE ---
st.markdown("""
<style>
.main .block-container { padding-top: 12px !important; max-width: 760px !important; }
.z-header { background: linear-gradient(135deg,#0F172A 0%,#1E3A8A 55%,#2563EB 100%); padding:22px 20px 18px 20px; border-radius:14px; color:white; box-shadow: 0 8px 24px rgba(15,23,42,0.18); }
.z-header h1 { margin:0; font-size:26px; line-height:1.15; }
.z-header p { margin:8px 0 0 0; opacity:0.88; font-size:13.5px; }
.z-info { background:#EFF6FF; border:1.5px solid #BFDBFE; border-left:4px solid #2563EB; border-radius:10px; padding:12px 14px; font-size:13.5px; color:#1E3A8A; margin:12px 0; }
.z-warn { background:#FFFBEB; border:1.5px solid #FDE68A; border-left:4px solid #F59E0B; border-radius:10px; padding:12px 14px; font-size:13.5px; color:#92400E; margin:12px 0; }
.z-card { background:white; border:1.5px solid #E2E8F0; border-radius:12px; padding:14px 16px; margin-bottom:10px; box-shadow: 0 2px 8px rgba(15,23,42,0.04); }
.z-label { font-size:11px; letter-spacing:1px; font-weight:700; color:#64748B; text-transform:uppercase; }
.z-value { font-size:30px; font-weight:800; color:#0F172A; line-height:1.1; margin:4px 0 2px 0; }
.z-sub { font-size:12.5px; color:#94A3B8; }
.z-sec { background:#1E3A8A; color:white; font-size:13px; font-weight:800; padding:8px 12px; border-radius:8px; margin:16px 0 10px 0; }
.stButton button, .stDownloadButton button { border-radius:10px !important; font-weight:700 !important; }
</style>
""", unsafe_allow_html=True)

# --- 1. Global Well + Chain (READ ONLY) ---
active, GW, mode_chain = sidebar_global_well()
chain_pi = st.session_state.get("chain_PI", None)
chain_q = st.session_state.get("chain_Q_nodal", None)
chain_pwf = st.session_state.get("chain_Pwf_nodal", None)

if chain_pi is not None and chain_pi > 0:
    PI = float(chain_pi)
    pi_source = f"Z1 Tuned (Chain): {PI:.3f} bpd/psi"
    show_warn = False
else:
    PI = float(GW.get("PI", 2.5))
    pi_source = f"GW Manual (Z1 NOT run): {PI:.3f} bpd/psi"
    show_warn = True

# --- HEADER - LIKE Z1 ---
st.markdown(f"""
<div class="z-header">
  <h1>ZSens - Sensitivity Analysis</h1>
  <p>Darcy + Vogel PROSPER | What-If & Tornado | Well: {active} | Field: {GW.get('field','')}</p>
</div>
""", unsafe_allow_html=True)

if show_warn:
    st.markdown("""<div class="z-warn">⚠️ <b>Z1 NOT run yet.</b> Sensitivity uses GW Manual PI. Run Z1 first for Tuned PI.</div>""", unsafe_allow_html=True)

# v8.11.1 FIX: Chain Q formatted 0 decimals. Was raw float 2007.7139...
_chain_q_txt = f"{float(chain_q):,.0f}" if chain_q is not None else "—"
st.markdown(f"""<div class="z-info"><b>Source:</b> {mode_chain} &nbsp;|&nbsp; <b>Model:</b> Darcy + Vogel (Composite) &nbsp;|&nbsp; <b>Pr:</b> {float(GW.get('Pr',0)):,.0f} psi &nbsp;|&nbsp; <b>Pb:</b> {float(GW.get('Pb',0)):,.0f} psi &nbsp;|&nbsp; <b>Q_test:</b> {float(GW.get('Q_test',0)):,.0f} bpd (Measured, NOT overwritten) &nbsp;|&nbsp; <b>Chain Q:</b> {_chain_q_txt} STB/D</div>""", unsafe_allow_html=True)

# --- 2. Base inputs (copy only) ---
Pr0 = float(GW.get("Pr", 3200)); Pb0 = float(GW.get("Pb", 2500))
API0 = float(GW.get("API", 35)); WC0 = float(GW.get("WC", 20))
GOR0 = float(GW.get("GOR", 800)); Depth0 = float(GW.get("Depth", 8000))
THP0 = float(GW.get("THP", 150)); Tubing0 = float(GW.get("Tubing_ID", 2.875))

def sg_oil(api):
    try: return 141.5 / (api + 131.5)
    except Exception: return 0.85

def vogel_q(pwf, Pr, Pb, pi):
    if pwf >= Pr: return 0.0
    if pwf >= Pb: return pi * (Pr - pwf)
    qb = pi * (Pr - Pb)
    return qb + (pi * Pb / 1.8) * (1 - 0.2 * (pwf / Pb) - 0.8 * (pwf / Pb) ** 2)

def aof_calc(Pr, Pb, pi): return vogel_q(0.0, Pr, Pb, pi)

def vlp_pwf(q, THP, WC, GOR, API, Depth, Tubing):
    sg_mix = (1 - WC/100.0) * sg_oil(API) + (WC/100.0) * 1.07
    gas_corr = max(0.75, 1.0 - (GOR / 8000.0))
    hydro = 0.433 * sg_mix * gas_corr * Depth
    fric = 18.0 * ((q/1000.0)**2) * ((2.875 / max(Tubing, 0.5))**5)
    return THP + hydro + fric

def _ipr_pwf_for_q(q, Pr, Pb, pi):
    lo, hi = 0.0, Pr
    for _ in range(30):
        mid = (lo+hi)/2
        if vogel_q(mid, Pr, Pb, pi) > q: lo = mid
        else: hi = mid
    return (lo+hi)/2

def solve_nodal(Pr, Pb, pi, THP, WC, GOR, API, Depth, Tubing):
    aof = aof_calc(Pr, Pb, pi)
    if aof <= 0: return 0.0, Pr, aof
    # v8.11.1 CALIBRATION: Force simplified VLP to pass through ZPro Chain Q.
    # _cal = VLP_simplified(Q_chain) - IPR(Q_chain). Subtracted from all VLP calls below.
    # If no Chain Q (ZPro NOT run), _cal = 0, model runs uncalibrated.
    _cal = 0.0
    if chain_q is not None:
        try:
            _qc = float(chain_q)
            if 0 < _qc < aof:
                _pwf_chain = _ipr_pwf_for_q(_qc, Pr, Pb, pi)
                _cal = vlp_pwf(_qc, THP, WC, GOR, API, Depth, Tubing) - _pwf_chain
        except Exception:
            _cal = 0.0
    best_q, best_p, best_err = 0.0, Pr, 1e9
    for i in range(201):
        q = aof * i / 200.0
        pwf_ipr = _ipr_pwf_for_q(q, Pr, Pb, pi)
        pwf_vlp = vlp_pwf(q, THP, WC, GOR, API, Depth, Tubing) - _cal
        err = abs(pwf_ipr - pwf_vlp)
        if err < best_err: best_err, best_q, best_p = err, q, pwf_ipr
    return best_q, best_p, aof

base_q, base_pwf, base_aof = solve_nodal(Pr0, Pb0, PI, THP0, WC0, GOR0, API0, Depth0, Tubing0)

# --- KPI CARDS - LIKE Z1 (stacked) ---
st.markdown(f"""
<div class="z-card"><div class="z-label">PI Used (Tuned)</div><div class="z-value">{PI:.3f}</div><div class="z-sub">bpd/psi • {pi_source}</div></div>
<div class="z-card"><div class="z-label">Q Nodal - Base (ZSens)</div><div class="z-value">{base_q:,.0f}</div><div class="z-sub">STB/D • Calibrated to ZPro Chain Q • Chain Q: {_chain_q_txt}</div></div>
<div class="z-card"><div class="z-label">Pwf Nodal - Base</div><div class="z-value">{base_pwf:,.0f}</div><div class="z-sub">psi • IPR ∩ VLP (Calibrated)</div></div>
<div class="z-card"><div class="z-label">AOF (Vogel)</div><div class="z-value">{base_aof:,.0f}</div><div class="z-sub">STB/D • Vogel Q at Pwf=0</div></div>
""", unsafe_allow_html=True)

# --- 3. One-variable ---
st.markdown('<div class="z-sec">1. ONE-VARIABLE SENSITIVITY - WHAT-IF</div>', unsafe_allow_html=True)
var = st.selectbox("Choose variable to vary:", ["THP (psi)", "WC (%)", "GOR (scf/stb)", "Tubing ID (in)", "Pr - Depletion (psi)"])
if var == "THP (psi)": vals, label = [0,50,100,150,200,250,300], "THP"
elif var == "WC (%)": vals, label = [0,10,20,30,40,50,60,70], "WC"
elif var == "GOR (scf/stb)": vals, label = [200,400,600,800,1000,1500,2000], "GOR"
elif var == "Tubing ID (in)": vals, label = [1.995,2.375,2.875,3.5,4.0], "Tubing"
else: vals, label = [int(Pr0-600),int(Pr0-400),int(Pr0-200),int(Pr0),int(Pr0+200)], "Pr"

rows = []
for v in vals:
    THP, WC, GOR, Tubing, Pr = THP0, WC0, GOR0, Tubing0, Pr0
    if label == "THP": THP = float(v)
    elif label == "WC": WC = float(v)
    elif label == "GOR": GOR = float(v)
    elif label == "Tubing": Tubing = float(v)
    elif label == "Pr": Pr = float(v)
    q, pwf, aof = solve_nodal(Pr, Pb0, PI, THP, WC, GOR, API0, Depth0, Tubing)
    rows.append({var: v, "Q Nodal (STB/D)": round(q), "Pwf Nodal (psi)": round(pwf), "ΔQ (STB/D)": round(q-base_q), "ΔQ (%)": round((q-base_q)/base_q*100,1) if base_q>0 else 0})
df_sens = pd.DataFrame(rows)
st.dataframe(df_sens, use_container_width=True)
st.line_chart(df_sens.set_index(var)["Q Nodal (STB/D)"])
st.download_button("Download Sensitivity (.csv)", data=df_sens.to_csv(index=False).encode("utf-8"), file_name=f"{active}_ZSens_{label}.csv", mime="text/csv")

# --- 4. Tornado ---
st.markdown('<div class="z-sec">2. TORNADO - WHICH VARIABLE MOVES Q MOST?</div>', unsafe_allow_html=True)
st.caption("Low / High vs Base. Calibrated to ZPro. Screening only.")
def _run_case(THP=THP0, WC=WC0, GOR=GOR0, Tubing=Tubing0, Pr=Pr0):
    q, _, _ = solve_nodal(Pr, Pb0, PI, THP, WC, GOR, API0, Depth0, Tubing)
    return q
cases = [
    ("THP Low (50 psi)", _run_case(THP=50)), ("THP High (300 psi)", _run_case(THP=300)),
    ("WC Low (0%)", _run_case(WC=0)), ("WC High (60%)", _run_case(WC=60)),
    ("GOR Low (200)", _run_case(GOR=200)), ("GOR High (2000)", _run_case(GOR=2000)),
    ("Tubing Small (1.995\")", _run_case(Tubing=1.995)), ("Tubing Large (3.5\")", _run_case(Tubing=3.5)),
    ("Pr -400 psi (Depletion)", _run_case(Pr=Pr0-400)), ("Pr +200 psi", _run_case(Pr=Pr0+200)),
]
t_rows = [{"Case": n, "Q (STB/D)": round(q), "ΔQ vs Base (STB/D)": round(q-base_q), "ΔQ (%)": round((q-base_q)/base_q*100,1) if base_q>0 else 0} for n,q in cases]
df_t = pd.DataFrame(t_rows).sort_values("ΔQ (%)")
st.dataframe(df_t, use_container_width=True)
st.bar_chart(df_t.set_index("Case")["ΔQ (%)"])
st.success("✅ ZSens is Read-Only. It did NOT change Chain PI, Q_nodal, Z1, ZPro or ZESP.")
st.caption("If you delete this file, Z-PETROL returns to v8.11 exactly. | Model: Darcy + Vogel + Calibrated VLP - Screening only.")
