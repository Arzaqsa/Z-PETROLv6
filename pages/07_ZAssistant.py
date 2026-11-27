# pages/07_ZAssistant.py - ZAssistant v7 | Z-PETROL v7
# RULES:
# 1. Reads from Core only. No own Vogel/Darcy/PVT.
# 2. PI from Z1 Chain (float). Q_nodal from ZPro Chain (float). No dicts.
# 3. No Global overwrite. No hardcoded T_res / Gas Gravity.
# 4. Quick Questions actually work - they set the question and answer it.
# 5. Professional Layout: Header + Audit + KPI + Ask + Report
import streamlit as st
import numpy as np
import pandas as pd
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import vogel_q, vogel_pwf, vogel_aof, pvt_at, get_model_recommendation
from utils import check_password, sidebar_global_well, get_chain_pi, download_report

st.set_page_config(page_title="Z Assistant | Z-PETROL v7", layout="wide", page_icon="🤖")
if not check_password():
    st.stop()

active, GW, mode_chain = sidebar_global_well()
Pr = float(GW.get("Pr", 3200)); Pb = float(GW.get("Pb", 2500))
Q_test = float(GW.get("Q_test", 0) or 0); Pwf_test = float(GW.get("Pwf", Pr * 0.66) or Pr * 0.66)
GOR = float(GW.get("GOR", 800) or 800); API = float(GW.get("API", 35) or 35)
WC = float(GW.get("WC", 20) or 20); Depth = float(GW.get("Depth", 8000) or 8000)
field = str(GW.get("field", "Alif"))

# --- Read from Chain - NEVER calculate own physics - FIXED ---
# Old: chain = session_state["chain_PI"].get(active) -> dict, broke in v7
# New: get_chain_pi() float, chain_Q_nodal float
chain_pi = get_chain_pi()
if chain_pi is not None and chain_pi > 0:
    PI_used = float(chain_pi)
    PI_source = "Z1 Tuned"
else:
    PI_used = float(GW.get("PI", 0.8))
    PI_source = "GW Manual (Z1 NOT run)"
S_tuned = float(st.session_state.get("chain_S_tuned", GW.get("S", 5.0)))
Q_nodal_raw = st.session_state.get("chain_Q_nodal", None)
Q_nodal = float(Q_nodal_raw) if Q_nodal_raw is not None else float(Q_test)
Pwf_nodal_raw = st.session_state.get("chain_Pwf_nodal", None)
Pwf_nodal = float(Pwf_nodal_raw) if Pwf_nodal_raw is not None else float(Pwf_test)
Q_esp = st.session_state.get("chain_ESP_Q", None)
model_name = get_model_recommendation(Pr, Pb) if get_model_recommendation else ""

AOF = vogel_aof(Pr, Pb, PI_used)
Q_at_test = float(vogel_q(Pr, Pb, PI_used, Pwf_test))
gap_test = Q_at_test - Q_test
gap_test_pct = gap_test / Q_at_test * 100 if Q_at_test > 0 else 0

# --- 1. HEADER ---
st.markdown(f"""
<div style="background: linear-gradient(135deg,#0F172A,#1E3A8A); padding:22px; border-radius:12px; color:white;">
  <div style="display:flex; justify-content:space-between; align-items:center;">
    <div>
      <h1 style="margin:0; font-size:28px;">Z Assistant - V7</h1>
      <p style="margin:6px 0 0 0; opacity:0.85; font-size:14px;">Ask about your well - Answers from Z1 / Z2 / ZPro / ESP / WellMind | Well: {active} | Field: {field}</p>
    </div>
    <div style="text-align:right; font-size:13px; opacity:0.9;">
      <div>Z-PETROL v7</div>
      <div>Eng. Arzaq Al-Tairy</div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

# --- 2. AUDIT BAR ---
st.markdown(f"""
<div style="background:#F1F5F9; padding:10px 14px; border-radius:8px; border-left:4px solid #1E3A8A; font-size:13px; margin:12px 0;">
  <b>Source:</b> {mode_chain} &nbsp;|&nbsp; <b>PI Source:</b> {PI_source} &nbsp;|&nbsp; <b>Q_nodal:</b> {Q_nodal:.0f} bpd &nbsp;|&nbsp; <b>Model:</b> {model_name} &nbsp;|&nbsp; <b>Version:</b> v7.0.0
</div>
""", unsafe_allow_html=True)

# --- 3. SUMMARY CARD - From Core ---
c1, c2, c3, c4 = st.columns(4)
c1.metric("PI (Z1)", f"{PI_used:.3f} bpd/psi")
c2.metric("AOF (Vogel)", f"{AOF:,.0f} bpd")
c3.metric("Q Nodal (ZPro)", f"{Q_nodal:,.0f} bpd")
c4.metric("Skin Tuned", f"{S_tuned:.1f}")
st.caption(f"Q_test (Library) = {Q_test:.0f} @ {Pwf_test:.0f} psi | Q Vogel @ Pwf_test = {Q_at_test:.0f} bpd | Gap = {gap_test:+.0f} bpd ({gap_test_pct:+.0f}%) | Pr={Pr:.0f} Pb={Pb:.0f} GOR={GOR:.0f} WC={WC:.0f}% Depth={Depth:.0f} ft")
st.markdown("---")

# --- Helper: Answer function - so Quick Questions work ---
def answer_question(ql):
    ql = ql.lower()
    st.markdown("---")
    st.markdown("### Answer - From Your Well Data")
    if any(w in ql for w in ["aof", "max", "absolute", "open flow"]):
        st.markdown(f"- **AOF = {AOF:,.0f} bpd**")
        st.markdown(f"- Calculated by Vogel from Core: `Qmax = Qb + PI*Pb/1.8`")
        st.markdown(f"- PI = {PI_used:.3f} bpd/psi (from Z1, Tuned by Skin {S_tuned:.1f})")
        st.markdown(f"- Pr = {Pr:.0f} psi, Pb = {Pb:.0f} psi")
        if AOF < 500: st.markdown("- **Low AOF** - Reservoir or Skin issue. Check Z1.")
        elif AOF > 3000: st.markdown("- **High AOF** - Good reservoir. Check VLP / Tubing in Z2.")
        else: st.markdown("- **Medium AOF** - Normal.")
        return "AOF"
    elif any(w in ql for w in ["underperform", "gap", "low", "decline", "drop", "why", "problem", "issue"]):
        st.markdown(f"- **Q_test = {Q_test:.0f} bpd @ {Pwf_test:.0f} psi**")
        st.markdown(f"- **Q Vogel @ same Pwf = {Q_at_test:.0f} bpd**")
        st.markdown(f"- **Gap = {gap_test:+.0f} bpd ({gap_test_pct:+.0f}%)**")
        st.markdown(f"- **Q Nodal (ZPro) = {Q_nodal:.0f} bpd @ {Pwf_nodal:.0f} psi**")
        if S_tuned > 10: st.markdown(f"- **Top Cause: High Skin {S_tuned:.1f}** - Damage. Consider Acid / Stimulation. See WellMind.")
        elif WC > 60: st.markdown(f"- **Top Cause: High Water Cut {WC:.0f}%** - Water handling. See WellMind / FieldSense.")
        elif GOR > 2000: st.markdown(f"- **Top Cause: High GOR {GOR:.0f}** - Gas coning / Gas lock. Reduce drawdown.")
        else: st.markdown("- **No clear fault from Z1 data.** Run WellMind with CSV for full diagnosis.")
        st.markdown("- **Next Step:** Open WellMind, upload CSV, press Run Analysis.")
        return "Underperforming"
    elif any(w in ql for w in ["pi", "productivity", "index"]):
        st.markdown(f"- **PI = {PI_used:.3f} bpd/psi**")
        st.markdown(f"- From Z1, Tuned by Skin {S_tuned:.1f}, Darcy: `kh / [141.2*Bo*mu*(ln(re/rw)-0.75+S)]`")
        st.markdown(f"- Q_test = {Q_test:.0f} bpd @ {Pwf_test:.0f} psi")
        if PI_used < 0.5: st.markdown("- **Low PI** - Tight reservoir or high Skin. Check kh and Skin in Z1.")
        elif PI_used > 3: st.markdown("- **High PI** - Good reservoir.")
        else: st.markdown("- **Medium PI** - Normal.")
        return "PI"
    elif any(w in ql for w in ["esp", "pump", "electric"]):
        st.markdown("- **ESP:** Open ZESP page. It uses PI from Z1 and Q Nodal from ZPro.")
        st.markdown(f"- Q Design = {Q_nodal:.0f} bpd (from ZPro)")
        if Q_esp is not None:
            st.markdown(f"- Last ZESP Design: Q = {float(Q_esp):.0f} bpd, Stages = {st.session_state.get('chain_ESP_Stages', 0):.0f}, BHP = {st.session_state.get('chain_ESP_BHP', 0):.1f} HP")
        st.markdown(f"- PI = {PI_used:.3f}")
        st.markdown("- ZESP will calculate PIP from IPR, TDH, Stages, Amps (Motor Eff once).")
        st.markdown("- **Do NOT use old ESP Factor 0.1-10. It is removed.**")
        return "ESP"
    elif any(w in ql for w in ["workover", "acid", "stimulation", "should i"]):
        st.markdown(f"- **Skin Tuned = {S_tuned:.1f}**")
        if S_tuned > 10: st.markdown("- **Yes, consider Workover / Acid.** Skin > 10 is high damage.")
        elif S_tuned > 5: st.markdown("- **Maybe.** Skin > 5 is moderate. Check WellMind for payout.")
        else: st.markdown("- **No.** Skin is low. Workover will not help much. Check VLP / Tubing / Choke.")
        st.markdown("- **Check WellMind** for Cost / Payout before deciding.")
        return "Workover"
    elif any(w in ql for w in ["nodal", "operating", "q nodal", "vlp"]):
        st.markdown(f"- **Q Nodal = {Q_nodal:.0f} bpd @ Pwf {Pwf_nodal:.0f} psi**")
        st.markdown("- From ZPro: Intersection of Vogel IPR and VLP (50 seg, Core PVT).")
        st.markdown(f"- AOF = {AOF:,.0f} bpd")
        st.markdown(f"- Q Nodal is {Q_nodal/AOF*100:.0f}% of AOF." if AOF > 0 else "")
        return "Nodal"
    elif any(w in ql for w in ["water", "wc", "water cut"]):
        st.markdown(f"- **WC = {WC:.0f}%**")
        if WC > 80: st.markdown("- **Very High WC** - Check FieldSense / WellMind for Channeling vs Coning.")
        elif WC > 50: st.markdown("- **High WC** - Monitor. Check WOR slope in WellMind.")
        else: st.markdown("- **Normal WC.**")
        return "Water"
    elif any(w in ql for w in ["gas", "gor"]):
        st.markdown(f"- **GOR = {GOR:.0f} scf/STB**")
        if GOR > 2000: st.markdown("- **High GOR** - Gas coning / Gas lock risk.")
        else: st.markdown("- **Normal GOR.**")
        return "Gas"
    else:
        st.markdown(f"- **Well {active} Summary:**")
        st.markdown(f"- PI = {PI_used:.3f} | AOF = {AOF:,.0f} bpd | Q Nodal = {Q_nodal:.0f} bpd | Skin = {S_tuned:.1f}")
        st.markdown(f"- Pr = {Pr:.0f} | Pb = {Pb:.0f} | GOR = {GOR:.0f} | WC = {WC:.0f}% | Depth = {Depth:.0f} ft")
        st.markdown("- **Ask about:** AOF, PI, Underperforming, Nodal, ESP, Workover, Water, Gas.")
        st.markdown("- **Or open:** Z1 for IPR, Z2 for Nodal, ZPro for Sensitivity, ZESP for Pump, WellMind for DCA, FieldSense for Monitoring.")
        return "Summary"

# --- 4. ASK ---
st.subheader("Ask Assistant")
# FIXED: Quick Questions set session_state, then text_input reads it
if "asst_q" not in st.session_state:
    st.session_state["asst_q"] = ""
q = st.text_input("Ask - e.g. Why is my well underperforming? What is AOF? Should I do workover? What is PI?", value=st.session_state.get("asst_q", ""), key="asst_q_input")
asked_topic = None
if st.button("Ask", type="primary", use_container_width=True, key="asst_ask") and q.strip():
    asked_topic = answer_question(q)
    st.session_state["asst_last_q"] = q
    st.session_state["asst_last_topic"] = asked_topic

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
cols2 = st.columns(3)
if cols2[0].button("What is PI?", use_container_width=True, key="asst_pi"):
    st.session_state["asst_q"] = "What is PI?"
    st.rerun()
if cols2[1].button("What is Q Nodal?", use_container_width=True, key="asst_nodal"):
    st.session_state["asst_q"] = "What is Q Nodal?"
    st.rerun()
if cols2[2].button("ESP Design?", use_container_width=True, key="asst_esp"):
    st.session_state["asst_q"] = "ESP Design?"
    st.rerun()
st.caption("Tip: Press a Quick Question, then press Ask. The question will appear in the box above.")

# --- 5. REPORT + DOWNLOAD ---
results = {
    "PI_from_Z1_bpd_psi": f"{PI_used:.3f}",
    "PI_Source": PI_source,
    "Skin_Tuned": f"{S_tuned:.1f}",
    "AOF_bpd": f"{AOF:.0f}",
    "Q_Nodal_bpd": f"{Q_nodal:.0f}",
    "Pwf_Nodal_psi": f"{Pwf_nodal:.0f}",
    "Q_Test_Library_bpd": f"{Q_test:.0f}",
    "Q_Vogel_at_Pwf_test_bpd": f"{Q_at_test:.0f}",
    "Gap_Test_bpd": f"{gap_test:+.0f}",
    "Gap_Test_pct": f"{gap_test_pct:+.0f}%",
    "Last_Question": st.session_state.get("asst_last_q", ""),
    "Last_Topic": st.session_state.get("asst_last_topic", ""),
    "Model": model_name,
}
df_asst = pd.DataFrame([{"Well": active, "PI": round(PI_used, 3), "AOF": round(AOF, 0), "Q_Nodal": round(Q_nodal, 0), "Skin": round(S_tuned, 1), "Q_test": round(Q_test, 0), "Q_Vogel_at_test": round(Q_at_test, 0)}])
download_report(active, "ZAssistant", GW, results, df_asst)
st.caption("Method: Assistant reads PI / Q_nodal / Skin from Z1 / ZPro Chain, Vogel from Core. No own physics. Core: core_physics.py v7")
st.caption("© 2026 Eng. Arzaq Al-Tairy | ZAssistant v7 | Z-PETROL v7")
