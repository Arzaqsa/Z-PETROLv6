# app.py - Z-PETROL v2.0
import streamlit as st
from utils import check_password, sidebar_global_well
from core_physics import vogel_aof

st.set_page_config(page_title="Z-PETROL - Digital Production Ecosystem", layout="wide", page_icon="🛢️")

if check_password():
    active, GW, mode_chain = sidebar_global_well()
    Pr = float(GW["Pr"]); Pb = float(GW["Pb"])
    PI = float(GW["PI"])  # PI من Z1 بعد Tuning بالـ Skin، مو محسوب هنا
    Pwf = float(GW.get("Pwf", Pr*0.66))
    Q_test = float(GW.get("Q_test", 0))
    # AOF الصح - من Core، مو PI*Pr
    AOF = vogel_aof(Pr, Pb, PI)
    DD = Pr - Pwf

    st.markdown(f"## 🛢️ Z-PETROL - Digital Production Ecosystem")
    st.markdown(f"**Active Well: {active} | Field: {GW.get('field','')} | Pr={Pr:.0f} | Pb={Pb:.0f} | PI={PI:.2f}**")
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Q_test (Measured)", f"{Q_test:,.0f} STB/d")
    c2.metric("AOF (Vogel)", f"{AOF:,.0f} STB/d")
    c3.metric("Drawdown", f"{DD:.0f} psi")
    c4.metric("Pb", f"{Pb:.0f} psi")
    st.caption(f"Single Source of Truth: Core = core_physics.py | AOF = Vogel PROSPER, not PI*Pr | Q_test never overwritten")
    st.caption(f"© 2026 Eng. Arzaq Al-Tairy | Z-PETROL Ecosystem")
