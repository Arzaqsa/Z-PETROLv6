# app.py - Z-PETROL v6 | Main - Linked to core_physics + utils + pages/
import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from utils import check_password, sidebar_global_well

st.set_page_config(page_title="Z-PETROL v6 | Arzaq Altairy", layout="wide", page_icon="🛢️")
if not check_password():
    st.stop()

active, GW, mode_chain = sidebar_global_well()

st.markdown("""
<div style="background: linear-gradient(180deg,#1E3A8A,#2563EB); padding:28px; border-radius:12px; color:white;">
  <h1 style="margin:0;">Z-PETROL v6</h1>
  <p style="margin:10px 0 0 0;">PROSPER Style | Darcy + Vogel | Skin Tuning | Chain Z1 -> Z2 -> ZPro -> ESP</p>
  <p style="margin:6px 0 0 0; opacity:0.9;">By Eng. Arzaq Al-Tairy | Ministry of Oil & Minerals - Yemen</p>
</div>
""", unsafe_allow_html=True)
st.markdown("---")

st.success(f"✅ Connected: Well = {active} | Mode = {mode_chain} | PI from Library = {GW.get('PI', '-')} | Q_test = {GW.get('Q_test', '-')}")

st.markdown("### Choose from Left Menu 👈")
st.markdown("""
- **01 Z1** - Well Performance - IPR Vogel + Skin Tuning
- **02 Z2** - Advanced IPR + Nodal - VLP
- **03 ZPro** - Nodal + Sensitivity
- **04 ZESP** - ESP Design - TDH / Stages / Amps
- **05 WellMind** - DCA + Faults + Arps
- **06 FieldSense** - Monitoring - Live vs Vogel
- **07 Assistant** - Ask about your well
""")
st.info("If Left Menu is empty: Check that folder is named exactly `pages/` and files start with `01_`, `02_`... and that `core_physics.py` has a dot.")
st.caption("Core: core_physics.py | Utils: utils.py | Pages: pages/ | © 2026 Eng. Arzaq Al-Tairy")
