import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
st.set_page_config(page_title="Z-PETROL v9 | Well Performance System", layout="wide",
                   page_icon="🛢️", initial_sidebar_state="expanded")
from utils import check_password, sidebar_global_well, get_chain_pi
if not check_password():
    st.stop()
st.markdown("""
<style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    .block-container {padding-top: 1rem; padding-bottom: 1rem;}
    .hero {background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 55%, #2563EB 100%);
        padding: 32px 36px; border-radius: 16px; color: white;
        box-shadow: 0 10px 30px rgba(15,23,42,0.25); margin-bottom: 20px;}
    .hero h1 {margin:0; font-size: 38px;}
    .hero p {margin: 8px 0 0 0; opacity: 0.92; font-size: 15px;}
    .hero-badge {display: inline-block; background: rgba(255,255,255,0.18);
        padding: 5px 12px; border-radius: 999px; font-size: 12px; font-weight: 700;
        margin-top: 12px; margin-right: 6px;}
    .kpi-card {background: white; border: 1px solid #E2E8F0; border-radius: 14px;
        padding: 16px 18px; box-shadow: 0 2px 10px rgba(0,0,0,0.04);}
    .kpi-label {font-size: 12px; color: #64748B; font-weight: 700; text-transform: uppercase; letter-spacing: 0.6px;}
    .kpi-value {font-size: 26px; font-weight: 800; color: #0F172A; margin: 4px 0 0 0;}
    .kpi-sub {font-size: 12px; color: #94A3B8; margin-top: 2px;}
    .app-card {background: white; border: 1px solid #E2E8F0; border-radius: 14px; padding: 18px; height: 100%;}
    .app-card h3 {margin: 0 0 6px 0; font-size: 17px; color: #0F172A;}
    .app-card p {margin: 0; font-size: 13px; color: #64748B; line-height: 1.6;}
    .app-tag {display: inline-block; font-size: 11px; font-weight: 700;
        padding: 3px 9px; border-radius: 999px; margin-bottom: 10px;}
    .tag-blue {background: #DBEAFE; color: #1E40AF;}
    .tag-green {background: #DCFCE7; color: #166534;}
    .tag-orange {background: #FFEDD5; color: #9A3412;}
    .tag-purple {background: #EDE9FE; color: #5B21B6;}
    .tag-red {background: #FEE2E2; color: #991B1B;}
    .tag-teal {background: #CCFBF1; color: #0F766E;}
    .footer {margin-top: 28px; padding: 18px 20px; border-radius: 12px;
        background: #F8FAFC; border: 1px solid #E2E8F0;
        display: flex; justify-content: space-between; flex-wrap: wrap; gap: 10px;
        font-size: 13px; color: #475569;}
    .footer b {color: #0F172A;}
    .footer a {color: #2563EB; font-weight: 700; text-decoration: none;}
</style>
""", unsafe_allow_html=True)
active, GW, mode_chain = sidebar_global_well()

def _num(key):
    try:
        v = GW.get(key)
        return None if v in (None, "", "-", 0, "0") else float(v)
    except Exception:
        return None

GOR, API, WC = _num("GOR"), _num("API"), _num("WC")
Pr, Pb, Pwf, THP = _num("Pr"), _num("Pb"), _num("Pwf"), _num("THP")
has_well = bool(str(active).strip()) and Pr is not None and Pwf is not None

if not has_well or GOR is None:
    well_type = "UNKNOWN"
elif GOR < 2000:
    well_type = "OIL"
elif GOR <= 50000:
    well_type = "MIXED"
else:
    well_type = "GAS"
st.session_state["well_type"] = well_type

alerts = []
if has_well:
    if GOR is None:
        alerts.append(("WARNING", "WARN: GOR MISSING - WELL TYPE UNKNOWN"))
    if well_type == "OIL" and API is not None and API > 45:
        alerts.append(("WARNING", "WARN: TYPE CONFLICT - CHECK GOR/API"))
    if well_type == "GAS" and API is not None and API < 40:
        alerts.append(("WARNING", "WARN: TYPE CONFLICT - CHECK GOR/API"))
    if well_type == "GAS" and WC is not None and WC > 50:
        alerts.append(("WARNING", "WARN: HIGH WC IN GAS WELL"))
    if WC is not None and WC > 80:
        alerts.append(("WARNING", "WARN: VERY HIGH WC"))
    if Pwf >= Pr:
        alerts.append(("ERROR", "ERROR: Pwf >= Pr"))
    if THP is not None and THP >= Pwf:
        alerts.append(("ERROR", "ERROR: THP >= Pwf"))
    if Pb is not None and Pb > Pr:
        alerts.append(("WARNING", "WARN: Pb > Pr - SATURATED RESERVOIR"))

st.markdown(f"""
<div class="hero">
  <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:12px;">
    <div>
      <h1>🛢️ Z-PETROL <span style="font-weight:300; opacity:0.9;">v9</span></h1>
      <p>Integrated Well Performance System &nbsp;|&nbsp; IPR &nbsp;•&nbsp; Nodal &nbsp;•&nbsp; ESP &nbsp;•&nbsp; DCA &nbsp;•&nbsp; Economics</p>
      <p style="font-size:13px; opacity:0.8;">Darcy + Vogel &nbsp;|&nbsp; Skin Tuning &nbsp;|&nbsp; Chain: Z1 → Z2 → ZPro → ZESP → WellMind → FieldSense</p>
    </div>
    <div style="text-align:right;">
      <div class="hero-badge">● CONNECTED: {active}</div><br>
      <div class="hero-badge">WELL TYPE: {well_type}</div><br>
      <div class="hero-badge">MODE: {mode_chain}</div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

for level, msg in alerts:
    if level == "ERROR":
        st.error(msg)
    else:
        st.warning(msg)

well_key = f"{GW.get('field', '')}|{active}"
_chain_pi = get_chain_pi(well_key=well_key) if has_well else None
if _chain_pi is not None:
    pi_val, pi_source = float(_chain_pi), "Tuned (Z1)"
else:
    pi_val, pi_source = GW.get("PI_manual", GW.get("PI", "-")), "Manual"
try:
    pi_display = f"{float(pi_val):.3f}"
except Exception:
    pi_display = str(pi_val)
q_test = GW.get("Q_test", "-") if has_well else "-"
pr_val = GW.get("Pr", "-") if has_well else "-"
pwf_val = GW.get("Pwf", "-") if has_well else "-"
wc_val = GW.get("WC", "-") if has_well else "-"
gor_val = GW.get("GOR", "-") if has_well else "-"
if not has_well:
    pi_display = "-"
c1, c2, c3, c4, c5, c6 = st.columns(6)
with c1:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Well</div><div class="kpi-value">{active if has_well else "-"}</div><div class="kpi-sub">Active Well</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Well Type</div><div class="kpi-value">{well_type}</div><div class="kpi-sub">GOR {gor_val} scf/stb</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">PI</div><div class="kpi-value">{pi_display}</div><div class="kpi-sub">bbl/d/psi • {pi_source}</div></div>', unsafe_allow_html=True)
with c4:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Q Test</div><div class="kpi-value">{q_test}</div><div class="kpi-sub">bbl/d</div></div>', unsafe_allow_html=True)
with c5:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Pr / Pwf</div><div class="kpi-value">{pr_val} / {pwf_val}</div><div class="kpi-sub">psi</div></div>', unsafe_allow_html=True)
with c6:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Water Cut</div><div class="kpi-value">{wc_val} %</div><div class="kpi-sub">WC</div></div>', unsafe_allow_html=True)
if not has_well:
    st.warning("WARN: NO WELL LOADED")
elif str(pi_val) in ["-", "None", ""] or str(q_test) in ["-", "None", ""]:
    st.warning("WARN: INCOMPLETE WELL DATA")
else:
    st.success(f"Connected: Well = {active} | Type = {well_type} | Mode = {mode_chain} | PI = {pi_display} ({pi_source}) | Q_test = {q_test}")
st.markdown("### Choose Module")
st.caption("Each app uses Common Well Inputs + its own App-Specific Inputs. Select from the left sidebar or the cards below.")
r1c1, r1c2, r1c3 = st.columns(3)
with r1c1:
    st.markdown('<div class="app-card"><span class="app-tag tag-blue">01 • PERFORMANCE</span><h3>Z1 - Well Performance</h3><p>IPR Curve - Darcy above Pb / Vogel below Pb + Skin Tuning. Starting point for every well.</p></div>', unsafe_allow_html=True)
with r1c2:
    st.markdown('<div class="app-card"><span class="app-tag tag-purple">02 • ADVANCED IPR</span><h3>Z2 - Advanced IPR</h3><p>Advanced Vogel + Beggs-Brill VLP + Nodal Operating Point.</p></div>', unsafe_allow_html=True)
with r1c3:
    st.markdown('<div class="app-card"><span class="app-tag tag-orange">03 • NODAL</span><h3>ZPro - Nodal Analysis</h3><p>IPR vs VLP Intersection - Operating Point + Sensitivity Analysis.</p></div>', unsafe_allow_html=True)
r2c1, r2c2, r2c3 = st.columns(3)
with r2c1:
    st.markdown('<div class="app-card"><span class="app-tag tag-teal">04 • ARTIFICIAL LIFT</span><h3>ZESP - ESP Design</h3><p>ESP Design: TDH / Stages / Amps / Motor - If the well needs artificial lift.</p></div>', unsafe_allow_html=True)
with r2c2:
    st.markdown('<div class="app-card"><span class="app-tag tag-green">05 • FORECAST</span><h3>WellMind - DCA</h3><p>Production Forecast - Arps + Chan + Breakthrough - Upload historical production file.</p></div>', unsafe_allow_html=True)
with r2c3:
    st.markdown('<div class="app-card"><span class="app-tag tag-red">06 • ECONOMICS</span><h3>FieldSense - Workover</h3><p>Live vs Vogel - Workover Economic Evaluation - Is it worth it or not?</p></div>', unsafe_allow_html=True)
st.markdown("---")
st.markdown("### Assistant")
st.info("07 Assistant - Ask about your well. The Assistant reads results from all apps and gives one integrated recommendation.")
st.markdown("""
<div class="footer">
  <div><b>Z-PETROL v9</b> &nbsp;|&nbsp; By <b>Eng. Arzaq Al-Tairy</b><br>Ministry of Oil & Minerals - Yemen</div>
  <div style="text-align:right;">Contact: <a href="mailto:arzaq.altairy@gmail.com">arzaq.altairy@gmail.com</a><br>
  <span style="color:#94A3B8;">© 2026 Eng. Arzaq Al-Tairy - All Rights Reserved</span></div>
</div>
""", unsafe_allow_html=True)
st.caption("Core: core_physics.py | Utils: utils.py | Pages: pages/ | v9 - Unified UI")
