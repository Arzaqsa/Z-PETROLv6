# app.py - Z-PETROL v7 | Main Hub - Professional UI
import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from utils import check_password, sidebar_global_well

# --- 1. PAGE CONFIG ---
st.set_page_config(
    page_title="Z-PETROL v7 | Well Performance System",
    layout="wide",
    page_icon="🛢️",
    initial_sidebar_state="expanded"
)

# --- 2. PROFESSIONAL CSS - Unified Design System ---
st.markdown("""
<style>
    /* Hide Streamlit default menu */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Main container */
    .block-container {padding-top: 1rem; padding-bottom: 1rem;}
    
    /* Hero Header */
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
    /* Status Cards */
    .kpi-card {
        background: white; border: 1px solid #E2E8F0; border-radius: 14px;
        padding: 16px 18px; box-shadow: 0 2px 10px rgba(0,0,0,0.04);
    }
    .kpi-label {font-size: 12px; color: #64748B; font-weight: 700; text-transform: uppercase; letter-spacing: 0.6px;}
    .kpi-value {font-size: 26px; font-weight: 800; color: #0F172A; margin: 4px 0 0 0;}
    .kpi-sub {font-size: 12px; color: #94A3B8; margin-top: 2px;}
    
    /* App Cards */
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
    
    /* Footer */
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

# --- 3. PASSWORD ---
if not check_password():
    st.stop()

# --- 4. GLOBAL WELL (from utils) ---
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

# --- 6. KPI CARDS - Well Summary ---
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

# Warning if data missing
if str(pi_val) in ['-', 'None', ''] or str(q_test) in ['-', 'None', '']:
    st.warning("⚠️ بيانات البئر غير مكتملة. ارفع ملف Excel أو اختر بئر من القائمة الجانبية، أو اشتغل بوضع Single في كل تطبيق.")
else:
    st.success(f"✅ Connected: Well = {active} | Mode = {mode_chain} | PI = {pi_val} | Q_test = {q_test}")

st.markdown("### 🗂️ Choose Module - اختر التطبيق")
st.caption("كل تطبيق له مدخلاته المشتركة من البئر + مدخلاته الإضافية الخاصة به. اختر من القائمة اليسرى أو من الكروت بالأسفل.")

# --- 7. APP CARDS ---
r1c1, r1c2, r1c3 = st.columns(3)
with r1c1:
    st.markdown('<div class="app-card"><span class="app-tag tag-blue">01 • PERFORMANCE</span><h3>Z1 - Well Performance</h3><p>IPR Curve - Darcy فوق Pb / Vogel تحت Pb + Skin Tuning. نقطة البداية لكل بئر.</p></div>', unsafe_allow_html=True)
with r1c2:
    st.markdown('<div class="app-card"><span class="app-tag tag-purple">02 • ADVANCED IPR</span><h3>Z2 - Advanced IPR</h3><p>Vogel المتقدم + مقارنة الموديلات + حساسية Pb و Skin على منحنى IPR.</p></div>', unsafe_allow_html=True)
with r1c3:
    st.markdown('<div class="app-card"><span class="app-tag tag-orange">03 • NODAL</span><h3>ZPro - Nodal Analysis</h3><p>تقاطع IPR مع VLP - نقطة التشغيل Operating Point + Sensitivity.</p></div>', unsafe_allow_html=True)

r2c1, r2c2, r2c3 = st.columns(3)
with r2c1:
    st.markdown('<div class="app-card"><span class="app-tag tag-teal">04 • ARTIFICIAL LIFT</span><h3>ZESP - ESP Design</h3><p>تصميم المضخة: TDH / Stages / Amps / Motor - إذا البئر يحتاج رفع صناعي.</p></div>', unsafe_allow_html=True)
with r2c2:
    st.markdown('<div class="app-card"><span class="app-tag tag-green">05 • FORECAST</span><h3>WellMind - DCA</h3><p>التنبؤ بالإنتاج - Arps + Chan + Breakthrough - ارفع ملف الإنتاج التاريخي.</p></div>', unsafe_allow_html=True)
with r2c3:
    st.markdown('<div class="app-card"><span class="app-tag tag-red">06 • ECONOMICS</span><h3>FieldSense - Workover</h3><p>Live vs Vogel - الجدوى الاقتصادية للـ Workover - هل يستاهل ولا لا؟</p></div>', unsafe_allow_html=True)

st.markdown("---")
st.markdown("### 🤖 Assistant")
st.info("**07 Assistant** - اسأل عن بئرك بالعربي أو الإنجليزي. المساعد يقرأ نتيجة كل التطبيقات ويعطيك توصية واحدة مترابطة، مو إجابة منفصلة لكل تطبيق.")

# --- 8. FOOTER - Contact ---
st.markdown("""
<div class="footer">
  <div>
    <b>Z-PETROL v7</b> &nbsp;|&nbsp; By <b>Eng. Arzaq Al-Tairy</b><br>
    Ministry of Oil & Minerals - Yemen
  </div>
  <div style="text-align:right;">
    📧 للتواصل: <a href="mailto:arzaq.altairy@gmail.com">arzaq.altairy@gmail.com</a><br>
    <span style="color:#94A3B8;">© 2026 Eng. Arzaq Al-Tairy - All Rights Reserved</span>
  </div>
</div>
""", unsafe_allow_html=True)

st.caption("Core: core_physics.py | Utils: utils.py | Reports: report.py | Pages: pages/ | v7 - Unified UI")
