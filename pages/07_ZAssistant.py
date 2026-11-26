# pages/07_ZAssistant.py - ZAssistant V2.0 | Z-PETROL v6
# FIXED: Reads from Core only, No own Vogel/Darcy/PVT, No hardcoded T_res/Gas Gravity, No Global overwrite
import streamlit as st
import numpy as np
import pandas as pd
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import vogel_q, vogel_pwf, vogel_aof, pvt_at
from utils import check_password, sidebar_global_well

st.set_page_config(page_title="Z Assistant | Z-PETROL v6", layout="wide", page_icon="🤖")
if not check_password():
    st.stop()

active, GW, mode_chain = sidebar_global_well()
Pr = float(GW.get("Pr", 3200)); Pb = float(GW.get("Pb", 2500))
Q_test = float(GW.get("Q_test", 0) or 0); Pwf_test = float(GW.get("Pwf", Pr*0.66) or Pr*0.66)
GOR = float(GW.get("GOR", 500) or 500); API = float(GW.get("API", 35) or 35)
WC = float(GW.get("WC", 0) or 0); Depth = float(GW.get("Depth", 8000) or 8000)
field = str(GW.get("field", ""))

# --- Read from Chain - NEVER calculate own physics ---
chain = st.session_state.get("chain_PI", {}).get(active, {})
PI_used = float(chain.get("PI", GW.get("PI", 0.8)))
S_tuned = float(chain.get("S_tuned", GW.get("S", 5.0)))
nodal = st.session_state.get("chain_nodal", {}).get(active, {})
Q_nodal = float(nodal.get("Q_nodal", Q_test))
Pwf_nodal = float(nodal.get("Pwf_nodal", Pwf_test))
AOF = vogel_aof(Pr, Pb, PI_used)
Q_at_test = float(vogel_q(Pr, Pb, PI_used, Pwf_test))

st.markdown(f"""
<div style="background: linear-gradient(180deg,#1E3A8A,#2563EB); padding:22px; border-radius:12px; color:white;">
  <h1 style="margin:0;">Z Assistant - V2.0</h1>
  <p style="margin:8px 0 0 0;">Ask about your well - Answers from Z1 / Z2 / ZPro / ESP / WellMind | Well: {active} | Field: {field}</p>
</div>
""", unsafe_allow_html=True)
st.markdown("---")

# --- Summary Card - From Core ---
c1,c2,c3,c4 = st.columns(4)
c1.metric("PI (Z1)", f"{PI_used:.2f} bpd/psi")
c2.metric("AOF (Vogel)", f"{AOF:,.0f} bpd")
c3.metric("Q Nodal (ZPro)", f"{Q_nodal:,.0f} bpd")
c4.metric("Skin Tuned", f"{S_tuned:.1f}")
st.caption(f"Q_test (Library) = {Q_test:.0f} @ {Pwf_test:.0f} psi | Q Vogel @ Pwf_test = {Q_at_test:.0f} bpd | Gap = {Q_at_test - Q_test:+.0f} bpd | Pr={Pr:.0f} Pb={Pb:.0f} GOR={GOR:.0f} WC={WC:.0f}% Depth={Depth:.0f} ft")
st.markdown("---")

st.subheader("Ask Assistant")
q = st.text_input("Ask - e.g. Why is my well underperforming? What is AOF? Should I do workover? What is PI?", key="asst_q")
if st.button("Ask", type="primary", use_container_width=True, key="asst_ask") and q.strip():
    ql = q.lower()
    st.markdown("---")
    st.markdown("### Answer - From Your Well Data")
    if any(w in ql for w in ["aof", "max", "absolute", "open flow"]):
        st.markdown(f"- **AOF = {AOF:,.0f} bpd**")
        st.markdown(f"- Calculated by Vogel from Core: `Qmax = Qb + PI*Pb/1.8`")
        st.markdown(f"- PI = {PI_used:.2f} bpd/psi (from Z1, Tuned by Skin {S_tuned:.1f})")
        st.markdown(f"- Pr = {Pr:.0f} psi, Pb = {Pb:.0f} psi")
        if AOF < 500: st.markdown("- **Low AOF** - Reservoir or Skin issue. Check Z1.")
        elif AOF > 3000: st.markdown("- **High AOF** - Good reservoir. Check VLP / Tubing in Z2.")
        else: st.markdown("- **Medium AOF** - Normal.")
    elif any(w in ql for w in ["underperform", "gap", "low", "decline", "drop", "why", "problem", "issue"]):
        gap = Q_at_test - Q_test
        gap_pct = gap / Q_at_test * 100 if Q_at_test>0 else 0
        st.markdown(f"- **Q_test = {Q_test:.0f} bpd @ {Pwf_test:.0f} psi**")
        st.markdown(f"- **Q Vogel @ same Pwf = {Q_at_test:.0f} bpd**")
        st.markdown(f"- **Gap = {gap:+.0f} bpd ({gap_pct:+.0f}%)**")
        st.markdown(f"- **Q Nodal (ZPro) = {Q_nodal:.0f} bpd @ {Pwf_nodal:.0f} psi**")
        if S_tuned > 10: st.markdown(f"- **Top Cause: High Skin {S_tuned:.1f}** - Damage. Consider Acid / Stimulation. See WellMind.")
        elif WC > 60: st.markdown(f"- **Top Cause: High Water Cut {WC:.0f}%** - Water handling. See WellMind / FieldSense.")
        elif GOR > 2000: st.markdown(f"- **Top Cause: High GOR {GOR:.0f}** - Gas coning / Gas lock. Reduce drawdown.")
        else: st.markdown("- **No clear fault from Z1 data.** Run WellMind with CSV for full diagnosis.")
        st.markdown("- **Next Step:** Open WellMind, upload CSV, press Run Analysis.")
    elif any(w in ql for w in ["pi", "productivity", "index"]):
        st.markdown(f"- **PI = {PI_used:.2f} bpd/psi**")
        st.markdown(f"- From Z1, Tuned by Skin {S_tuned:.1f}, Darcy: `kh / [141.2*Bo*mu*(ln(re/rw)-0.75+S)]`")
        st.markdown(f"- Q_test = {Q_test:.0f} bpd @ {Pwf_test:.0f} psi")
        if PI_used < 0.5: st.markdown("- **Low PI** - Tight reservoir or high Skin. Check kh and Skin in Z1.")
        elif PI_used > 3: st.markdown("- **High PI** - Good reservoir.")
        else: st.markdown("- **Medium PI** - Normal.")
    elif any(w in ql for w in ["esp", "pump", "electric"]):
        st.markdown("- **ESP:** Open ZESP page. It uses PI from Z1 and Q Nodal from ZPro.")
        st.markdown(f"- Q Design = {Q_nodal:.0f} bpd (from ZPro)")
        st.markdown(f"- PI = {PI_used:.2f}")
        st.markdown("- ZESP will calculate PIP from IPR, TDH, Stages, Amps (Motor Eff once).")
        st.markdown("- **Do NOT use old ESP Factor 0.1-10. It is removed.**")
    elif any(w in ql for w in ["workover", "acid", "stimulation", "should i"]):
        st.markdown(f"- **Skin Tuned = {S_tuned:.1f}**")
        if S_tuned > 10: st.markdown("- **Yes, consider Workover / Acid.** Skin > 10 is high damage.")
        elif S_tuned > 5: st.markdown("- **Maybe.** Skin > 5 is moderate. Check WellMind for payout.")
        else: st.markdown("- **No.** Skin is low. Workover will not help much. Check VLP / Tubing / Choke.")
        st.markdown("- **Check WellMind** for Cost / Payout before deciding.")
    elif any(w in ql for w in ["nodal", "operating", "q nodal", "vlp"]):
        st.markdown(f"- **Q Nodal = {Q_nodal:.0f} bpd @ Pwf {Pwf_nodal:.0f} psi**")
        st.markdown("- From ZPro: Intersection of Vogel IPR and VLP (50 seg, Core PVT).")
        st.markdown(f"- AOF = {AOF:,.0f} bpd")
        st.markdown(f"- Q Nodal is {Q_nodal/AOF*100:.0f}% of AOF." if AOF>0 else "")
    elif any(w in ql for w in ["water", "wc", "water cut"]):
        st.markdown(f"- **WC = {WC:.0f}%**")
        if WC > 80: st.markdown("- **Very High WC** - Check FieldSense / WellMind for Channeling vs Coning.")
        elif WC > 50: st.markdown("- **High WC** - Monitor. Check WOR slope in WellMind.")
        else: st.markdown("- **Normal WC.**")
    elif any(w in ql for w in ["gas", "gor"]):
        st.markdown(f"- **GOR = {GOR:.0f} scf/STB**")
        if GOR > 2000: st.markdown("- **High GOR** - Gas coning / Gas lock risk.")
        else: st.markdown("- **Normal GOR.**")
    else:
        st.markdown(f"- **Well {active} Summary:**")
        st.markdown(f"- PI = {PI_used:.2f} | AOF = {AOF:,.0f} bpd | Q Nodal = {Q_nodal:.0f} bpd | Skin = {S_tuned:.1f}")
        st.markdown(f"- Pr = {Pr:.0f} | Pb = {Pb:.0f} | GOR = {GOR:.0f} | WC = {WC:.0f}% | Depth = {Depth:.0f} ft")
        st.markdown("- **Ask about:** AOF, PI, Underperforming, Nodal, ESP, Workover, Water, Gas.")
        st.markdown("- **Or open:** Z1 for IPR, Z2 for Nodal, ZPro for Sensitivity, ZESP for Pump, WellMind for DCA, FieldSense for Monitoring.")

st.markdown("---")
st.subheader("Quick Questions")
cols = st.columns(3)
if cols[0].button("What is AOF?", use_container_width=True, key="asst_aof"):
    st.session_state["asst_q"] = "What is AOF?"
    st.rerun()
if cols[1].button("Why underperforming?", use_container_width=True, key="asst_under"):
    st.session_state["asst_q"] = "Why is my well underperforming?"
    st.rerun()
if cols[2].button("Should I do workover?", use_container_width=True, key="asst_wo"):
    st.session_state["asst_q"] = "Should I do workover?"
    st.rerun()
st.caption("Method: Assistant reads PI / Q_nodal / Skin from Z1 / ZPro Chain, Vogel from Core. No own physics. Core: core_physics.py")
st.caption("© 2026 Eng. Arzaq Al-Tairy | ZAssistant V2.0 | Z-PETROL v6")
