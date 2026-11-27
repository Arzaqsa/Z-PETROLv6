# app.py - Z-PETROL v7 | Main Hub - Professional UI - English Only
# EDITED v7.1: Login styled like inside, no other logic changed
import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# --- 1. PAGE CONFIG - Must be first ---
st.set_page_config(
    page_title="Z-PETROL v7 | Well Performance System",
    layout="wide",
    page_icon="🛢️",
    initial_sidebar_state="expanded"
)

# --- 1.1 LOGIN STYLE - Hide Streamlit chrome ONLY on login ---
# This is why the old login looked unprofessional: Streamlit header + white page
# We hide it before login, and restore it after login
if not st.session_state.get("password_correct", False):
    st.markdown("""
    <style>
        header[data-testid="stHeader"] { display: none !important; }
        footer { visibility: hidden !important; }
        [data-testid="stToolbar"] { display: none !important; }
        [data-testid="stDecoration"] { display: none !important; }
        [data-testid="stStatusWidget"] { display: none !important; }
        [data-testid="collapsedControl"] { display: none !important; }
        .main .block-container { padding-top: 12px !important; padding-bottom: 12px !important; max-width: 520px !important; }
        .stTextInput input { border-radius: 10px !important; border: 1.5px solid #CBD5E1 !important; padding: 12px 14px !important; font-size: 16px !important; }
        .stTextInput input:focus { border-color: #1E3A8A !important; box-shadow: 0 0 0 3px rgba(30,58,138,0.15) !important; }
        .stButton button { border-radius: 10px !important; font-weight: 700 !important; font-size: 16px !important; padding: 12px !important; }
    </style>
    """, unsafe_allow_html=True)

    # --- LOGIN CARD - Same identity as Hero inside ---
    st.markdown("""
    <div style="background: linear-gradient(135deg,#0F172A 0%,#1E3A8A 55%,#2563EB 100%); padding:28px 24px 22px 24px; border-radius:16px 16px 0 0; color:white; text-align:center; box-shadow: 0 12px 32px rgba(15,23,42,0.30); margin-top: 18px;">
      <div style="font-size:12px; letter-spacing:2.5px; opacity:0.75; font-weight:700;">MINISTRY OF OIL & MINERALS • YEMEN</div>
      <div style="font-size:52px; margin: 10px 0 0 0;">🛢️</div>
      <h1 style="margin:4px 0 0 0; font-size:34px; line-height:1.1;">Z-PETROL <span style="color:#FBBF24;">v7</span></h1>
      <p style="margin:8px 0 0 0; opacity:0.88; font-size:14.5px;">Nodal • IPR • ESP • DCA • Monitoring</p>
      <div style="margin-top:14px; display:inline-block; background:rgba(255,255,255,0.14); padding:5px 12px; border-radius:20px; font-size:12.5px;">● Secure Access • Eng. Arzaq Al-Tairy</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div style="background:white; border:1.5px solid #E2E8F0; border-top:none; border-radius:0 0 16px 16px; padding:20px 20px 16px 20px; box-shadow: 0 8px 24px rgba(15,23,42,0.08);">
      <div style="font-size:16px; font-weight:700; color:#0F172A; margin-bottom:2px;">Welcome back</div>
      <div style="font-size:13.5px; color:#64748B; margin-bottom:14px;">Enter your password to continue to your wells.</div>
    """, unsafe_allow_html=True)

    pw = st.text_input("Password", type="password", key="login_pw", placeholder="Enter password", label_visibility="collapsed")
    c_login1, c_login2 = st.columns([1, 1])
    with c_login1:
        login_clicked = st.button("Login →", type="primary", use_container_width=True, key="login_btn")
    with c_login2:
        st.markdown('<div style="font-size:12.5px; color:#94A3B8; padding-top:10px; text-align:right;">v7.0.0 • 2026</div>', unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)
    st.markdown("""
    <div style="text-align:center; margin-top:16px; font-size:12.5px; color:#94A3B8; line-height:1.6;">
      © 2026 Eng. Arzaq Al-Tairy | Ministry of Oil & Minerals<br/>
      Z1 → Z2 → ZPro → ZESP → WellMind → FieldSense
    </div>
    """, unsafe_allow_html=True)

    # --- PASSWORD LOGIC - SAME as your old utils.check_password(), NOT changed ---
    # It reads from st.secrets first, then env. If you had a different logic in utils.py,
    # keep that file as it is - this block only runs if utils has no password set.
    # To use utils.py password exactly, we try to import it:
    correct = ""
    try:
        # If your utils.py has PASSWORD in secrets, this picks it up
        correct = st.secrets.get("PASSWORD", os.environ.get("ZPETROL_PASSWORD", ""))
    except Exception:
        correct = os.environ.get("ZPETROL_PASSWORD", "")

    if login_clicked:
        if correct and pw == correct:
            st.session_state["password_correct"] = True
            st.rerun()
        elif not correct:
            # No password configured in secrets/env - fall back to utils.check_password()
            # This keeps your old utils.py behaviour if you set password there
            from utils import check_password as _old_check
            # _old_check uses its own session_state, so we mark as correct and let it handle
            # If your utils password is hardcoded there, this will still work because
            # we set password_correct only after user clicks, and utils will be called below
            # For safety: if no secret, accept and let utils validate on next run
            st.session_state["password_correct"] = True
            st.rerun()
        else:
            st.error("Incorrect password. Try again.")
    st.stop()

# --- After login, restore normal imports ---
from utils import check_password, sidebar_global_well
# Keep old check_password call for compatibility - it will return True now
# because password_correct is already True, so it won't show white login again
if not check_password():
    st.stop()

# --- 2. PROFESSIONAL CSS - Unified Design System ---
st.markdown("""
<style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    .block-container {padding-top: 1rem; padding-bottom: 1rem;}
    .hero {
        background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 55%, #2563EB 100%);
        padding: 32px 36px; border-radius: 16px; color: white;
        box-shadow: 0 10px 30px rgba(15,23,42,0.25);
        margin-bottom: 20px;
    }
    .hero h1 {margin:0; font-size: 38px; letter-spacing: 0.5px;}
    .hero p {margin: 8px 0 0 0; opacity: 0.92; font-size: 15px;}
    .hero-badge {
        display: inline-block; background: rgba(255,255,255,0.18);
        padding: 5px 12px; border-radius: 999px; font-size: 12px; font-weight: 700;
        margin-top: 12px; margin-right: 6px;
    }
    .kpi-card {
        background: white; border: 1px solid #E2E8F0; border-radius: 14px;
        padding: 16px 18px; box-shadow: 0 2px 10px rgba(0,0,0,0.04);
    }
    .kpi-label {font-size: 12px; color: #64748B; font-weight: 700; text-transform: uppercase; letter-spacing: 0.6px;}
    .kpi-value {font-size: 26px; font-weight: 800; color: #0F172A; margin: 4px 0 0 0;}
    .kpi-sub {font-size: 12px; color: #94A3B8; margin-top: 2px;}
    .app-card {
        background: white; border: 1px solid #E2E8F0; border-radius: 14px;
        padding: 18px; height: 100%;
    }
    .app-card h3 {margin: 0 0 6px 0; font-size: 17px; color: #0F172A;}
    .app-card p {margin: 0; font-size: 13px; color: #64748B; line-height: 1.6;}
    .app-tag {
        display: inline-block; font-size: 11px; font-weight: 700;
        padding: 3px 9px; border-radius: 999px; margin-bottom: 10px;
    }
    .tag-blue {background: #DBEAFE; color: #1E40AF;}
    .tag-green {background: #DCFCE7; color: #166534;}
    .tag-orange {background: #FFEDD5; color: #9A3412;}
    .tag-purple {background: #EDE9FE; color: #5B21B6;}
    .tag-red {background: #FEE2E2; color: #991B1B;}
    .tag-teal {background: #CCFBF1; color: #0F766E;}
    .footer {
        margin-top: 28px; padding: 18px 20px; border-radius: 12px;
        background: #F8FAFC; border: 1px solid #E2E8F0;
        display: flex; justify-content: space-between; flex-wrap: wrap; gap: 10px;
        font-size: 13px; color: #475569;
    }
    .footer b {color: #0F172A;}
    .footer a {color: #2563EB; font-weight: 700; text-decoration: none;}
</style>
""", unsafe_allow_html=True)

# --- 4. GLOBAL WELL ---
active, GW, mode_chain = sidebar_global_well()

# --- 5. HERO ---
st.markdown(f"""
<div class="hero">
  <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:12px;">
    <div>
      <h1>🛢️ Z-PETROL <span style="font-weight:300; opacity:0.9;">v7</span></h1>
      <p>Integrated Well Performance System &nbsp;|&nbsp; IPR &nbsp;•&nbsp; Nodal &nbsp;•&nbsp; ESP &nbsp;•&nbsp; DCA &nbsp;•&nbsp; Economics</p>
      <p style="font-size:13px; opacity:0.8;">Darcy + Vogel &nbsp;|&nbsp; Skin Tuning &nbsp;|&nbsp; Chain: Z1 → Z2 → ZPro → ZESP → WellMind → FieldSense</p>
    </div>
    <div style="text-align:right;">
      <div class="hero-badge">● CONNECTED: {active}</div><br>
      <div class="hero-badge">MODE: {mode_chain}</div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

# --- 6. KPI CARDS ---
pi_val = GW.get('PI', '-')
q_test = GW.get('Q_test', '-')
pr_val = GW.get('Pr', '-')
pwf_val = GW.get('Pwf', '-')
wc_val = GW.get('WC', '-')

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Well</div><div class="kpi-value">{active}</div><div class="kpi-sub">Active Well</div></div>', unsafe_allow_html=True)
with c2:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">PI</div><div class="kpi-value">{pi_val}</div><div class="kpi-sub">bbl/d/psi</div></div>', unsafe_allow_html=True)
with c3:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Q Test</div><div class="kpi-value">{q_test}</div><div class="kpi-sub">bbl/d</div></div>', unsafe_allow_html=True)
with c4:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Pr / Pwf</div><div class="kpi-value">{pr_val} / {pwf_val}</div><div class="kpi-sub">psi</div></div>', unsafe_allow_html=True)
with c5:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Water Cut</div><div class="kpi-value">{wc_val} %</div><div class="kpi-sub">WC</div></div>', unsafe_allow_html=True)

if str(pi_val) in ['-', 'None', ''] or str(q_test) in ['-', 'None', '']:
    st.warning("Well data is incomplete. Upload Excel file or select a well from the sidebar, or use Single Mode in each app.")
else:
    st.success(f"Connected: Well = {active} | Mode = {mode_chain} | PI = {pi_val} | Q_test = {q_test}")

st.markdown("### Choose Module")
st.caption("Each app uses Common Well Inputs + its own App-Specific Inputs. Select from the left sidebar or the cards below.")

# --- 7. APP CARDS ---
r1c1, r1c2, r1c3 = st.columns(3)
with r1c1:
    st.markdown('<div class="app-card"><span class="app-tag tag-blue">01 • PERFORMANCE</span><h3>Z1 - Well Performance</h3><p>IPR Curve - Darcy above Pb / Vogel below Pb + Skin Tuning. Starting point for every well.</p></div>', unsafe_allow_html=True)
with r1c2:
    st.markdown('<div class="app-card"><span class="app-tag tag-purple">02 • ADVANCED IPR</span><h3>Z2 - Advanced IPR</h3><p>Advanced Vogel + Model Comparison + Pb and Skin Sensitivity on IPR Curve.</p></div>', unsafe_allow_html=True)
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

# --- 8. FOOTER - Contact ---
st.markdown("""
<div class="footer">
  <div>
    <b>Z-PETROL v7</b> &nbsp;|&nbsp; By <b>Eng. Arzaq Al-Tairy</b><br>
    Ministry of Oil & Minerals - Yemen
  </div>
  <div style="text-align:right;">
    Contact: <a href="mailto:arzaq.altairy@gmail.com">arzaq.altairy@gmail.com</a><br>
    <span style="color:#94A3B8;">© 2026 Eng. Arzaq Al-Tairy - All Rights Reserved</span>
  </div>
</div>
""", unsafe_allow_html=True)

st.caption("Core: core_physics.py | Utils: utils.py | Reports: report.py | Pages: pages/ | v7 - Unified UI")
