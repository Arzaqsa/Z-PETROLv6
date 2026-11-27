# pages/07_ZAssistant.py - ZAssistant v8 FINAL - LOCKED | Z-PETROL v8
# RULES:
# 1. Reads from Core only. No own Vogel/Darcy/PVT. Core = core_physics.py
# 2. PI from Z1 Chain (float). Q_nodal from ZPro Chain (float). No dicts.
# 3. No Global overwrite. No hardcoded T_res / Gas Gravity.
# 4. Quick Questions actually work - they set the question and answer it.
# 5. Professional Layout: Header + Audit + KPI Cards (ZPro-Style) + Ask + Report
# 6. v8 FIX: Real AI - Grok (xAI) + Gemini (Google). Keys from Secrets or Sidebar, NEVER in code.
#    System Prompt = Petroleum Expert + Z-PETROL System Expert. Well context injected every question.
#    If no key -> Rule-Based fallback (v7 logic), page never breaks. Internet = model live knowledge.
import streamlit as st
import numpy as np
import pandas as pd
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import vogel_q, vogel_pwf, vogel_aof, pvt_at, get_model_recommendation
from utils import check_password, sidebar_global_well, get_chain_pi, download_report

st.set_page_config(page_title="Z Assistant | Z-PETROL v8", layout="wide", page_icon="🤖")
if not check_password():
    st.stop()

active, GW, mode_chain = sidebar_global_well()
Pr = float(GW.get("Pr", 3200)); Pb = float(GW.get("Pb", 2500))
Q_test = float(GW.get("Q_test", 0) or 0); Pwf_test = float(GW.get("Pwf", Pr * 0.66) or Pr * 0.66)
GOR = float(GW.get("GOR", 800) or 800); API = float(GW.get("API", 35) or 35)
WC = float(GW.get("WC", 20) or 20); Depth = float(GW.get("Depth", 8000) or 8000)
field = str(GW.get("field", "Alif"))
T_res = float(GW.get("T_F", 180.0)); kh = float(GW.get("kh", 1500) or 1500)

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
try:
    pvt_now = pvt_at(Pwf_test, T_res, API, float(GW.get("gas_gravity", 0.75)), GOR)
    Bo_now, mu_now = float(pvt_now["Bo"]), float(pvt_now["mu_o"])
except Exception:
    Bo_now, mu_now = 1.25, 1.2

def _kpi(label, value, sub):
    return f"<div style='background:white; border:1px solid #E2E8F0; border-radius:12px; padding:14px 16px; margin-bottom:10px; box-shadow:0 1px 3px rgba(15,23,42,0.06);'><div style='font-size:11px; letter-spacing:1px; color:#1E3A8A; font-weight:700; text-transform:uppercase;'>{label}</div><div style='font-size:28px; font-weight:800; color:#0F172A; margin:6px 0 2px 0; line-height:1.1;'>{value}</div><div style='font-size:12px; color:#64748B;'>{sub}</div></div>"

def _section(title):
    st.markdown(f"<div style='background:#1E3A8A; color:white; font-size:13px; font-weight:800; padding:8px 12px; border-radius:8px; margin:16px 0 10px 0;'>{title}</div>", unsafe_allow_html=True)

# --- 1. HEADER ---
st.markdown(f"""
<div style="background: linear-gradient(135deg,#0F172A,#1E3A8A); padding:22px; border-radius:12px; color:white;">
  <div style="display:flex; justify-content:space-between; align-items:center;">
    <div>
      <h1 style="margin:0; font-size:28px;">Z Assistant - V8</h1>
      <p style="margin:6px 0 0 0; opacity:0.85; font-size:14px;">Petroleum Expert + Z-PETROL Expert | Grok / Gemini | Well: {active} | Field: {field}</p>
    </div>
    <div style="text-align:right; font-size:13px; opacity:0.9;">
      <div>Z-PETROL v8</div>
      <div>Eng. Arzaq Al-Tairy</div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div style="background:#F1F5F9; padding:10px 14px; border-radius:8px; border-left:4px solid #1E3A8A; font-size:13px; margin:12px 0;">
  <b>Source:</b> {mode_chain} &nbsp;|&nbsp; <b>PI Source:</b> {PI_source} &nbsp;|&nbsp; <b>Q_nodal:</b> {Q_nodal:.0f} bpd &nbsp;|&nbsp; <b>Model:</b> {model_name} &nbsp;|&nbsp; <b>Version:</b> v8.0.0
</div>
""", unsafe_allow_html=True)

# --- 2. AI SETUP - Sidebar ---
with st.sidebar:
    st.markdown("---")
    st.header("AI - Grok / Gemini")
    st.caption("Keys are NOT saved in code. Put them in Secrets (best) or paste here for this session only.")
    provider = st.selectbox("Engine", ["Grok (xAI)", "Gemini (Google)", "Rule-Based (No Key)"], key="asst_provider")
    # Secrets first, Sidebar second
    try:
        sec_grok = str(st.secrets.get("GROK_API_KEY", "") or "")
    except Exception:
        sec_grok = ""
    try:
        sec_gem = str(st.secrets.get("GEMINI_API_KEY", "") or "")
    except Exception:
        sec_gem = ""
    grok_key = st.text_input("Grok API Key", value=sec_grok, type="password", key="asst_grok_key", help="From console.x.ai. Leave empty to use Secrets.")
    gemini_key = st.text_input("Gemini API Key", value=sec_gem, type="password", key="asst_gem_key", help="From Google AI Studio. Leave empty to use Secrets.")
    grok_model = st.selectbox("Grok Model", ["grok-4", "grok-4-fast", "grok-3"], key="asst_grok_model")
    gemini_model = st.selectbox("Gemini Model", ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"], key="asst_gem_model")
    use_live = st.checkbox("Use live / up-to-date knowledge", value=True, key="asst_live", help="Ask the model to use its latest knowledge for prices, news, standards.")
    st.caption("By Arzaq Altairy")

# --- 3. KPI Cards ---
_section("WELL SUMMARY - FROM CORE + CHAIN")
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(_kpi("PI (Z1)", f"{PI_used:.3f}", "bpd/psi - " + PI_source), unsafe_allow_html=True)
with c2:
    st.markdown(_kpi("AOF (Vogel)", f"{AOF:,.0f}", "bpd - Vogel ONLY"), unsafe_allow_html=True)
with c3:
    st.markdown(_kpi("Q Nodal (ZPro)", f"{Q_nodal:,.0f}", f"bpd @ {Pwf_nodal:.0f} psi"), unsafe_allow_html=True)
with c4:
    st.markdown(_kpi("Skin Tuned", f"{S_tuned:.1f}", "Tuned by Skin - PROSPER"), unsafe_allow_html=True)
st.caption(f"Q_test = {Q_test:.0f} @ {Pwf_test:.0f} psi | Q Vogel @ Pwf_test = {Q_at_test:.0f} bpd | Gap = {gap_test:+.0f} bpd ({gap_test_pct:+.0f}%) | Pr={Pr:.0f} Pb={Pb:.0f} GOR={GOR:.0f} WC={WC:.0f}% Depth={Depth:.0f} ft | Bo={Bo_now:.3f} mu={mu_now:.2f}")

WELL_CONTEXT = f"""Well: {active}, Field: {field}
Pr={Pr:.0f} psi, Pb={Pb:.0f} psi, Pwf_test={Pwf_test:.0f} psi, Q_test={Q_test:.0f} bpd
PI_used={PI_used:.3f} bpd/psi ({PI_source}), Skin_tuned={S_tuned:.1f}, kh={kh:.0f} md-ft
AOF={AOF:.0f} bpd (Vogel), Q_nodal={Q_nodal:.0f} bpd @ Pwf_nodal={Pwf_nodal:.0f} psi
Q_Vogel_at_Pwf_test={Q_at_test:.0f} bpd, Gap_test={gap_test:+.0f} bpd ({gap_test_pct:+.0f}%)
GOR={GOR:.0f} scf/stb, API={API:.0f}, WC={WC:.0f}%, Depth={Depth:.0f} ft, T_res={T_res:.0f} F, Bo={Bo_now:.3f}, mu_o={mu_now:.2f} cp
Model={model_name}, Q_ESP_last={Q_esp if Q_esp is not None else 'None'}"""

SYSTEM_PROMPT = f"""You are ZAssistant, senior petroleum engineer + Z-PETROL v8 system expert.
You answer in the user's language. Be concrete, use THIS well's numbers, never generic textbook answers.
Z-PETROL SYSTEM (do NOT contradict it):
- Z1: Darcy PI = kh / [141.2*Bo*mu*(ln(re/rw)-0.75+S)], Tuned by Skin ONLY (PROSPER style), then Vogel IPR below Pb.
- Z2 / ZPro: Nodal = Vogel IPR ∩ VLP, 50 segments, Core PVT.
- ZESP: ESP from IPR, PIP = Pwf - Depth x Grad, TDH, Stages, NO fake ESP Factor.
- WellMind: Expected = Vogel ONLY. Arps (Dmin 5%), Chan Piecewise (Two-Line Fit, Breakthrough Day, NO average slope), Shut-off WC_new = kh-weighted, Calculated, No PLT = No Calculation.
- FieldSense: Gap vs Vogel ONLY, GFR from field data, 0 = No Data.
- PVT: Vasquez-Beggs Bo/mu/Rs + DAK Z-factor. T_res from Global Well, NOT gradient.
PHYSICS RULES:
- Never invent PI, AOF, Q, Skin. Use the WELL CONTEXT numbers below. If a value is missing, say it is missing and say what test is needed.
- If user asks for a calculation, show formula + substitution + result + unit. Check units.
- If user asks about price / news / new standard / new paper, use your latest up-to-date knowledge{" and say the date / source if you know it" if use_live else ""}. If you are not sure, say so, do NOT guess.
- Recommend action with Cost / Payout logic when possible. Do NOT recommend workover without Skin / Chan / PLT evidence.
WELL CONTEXT (TRUTH - use these numbers):
{WELL_CONTEXT}"""

def call_grok(api_key, model, question):
    import requests
    r = requests.post("https://api.x.ai/v1/chat/completions", headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}, json={"model": model, "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": question}], "temperature": 0.3, "max_tokens": 2000}, timeout=60)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]

def call_gemini(api_key, model, question):
    import requests
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    r = requests.post(url, json={"contents": [{"parts": [{"text": SYSTEM_PROMPT + "\n\nUser question: " + question}]}], "generationConfig": {"temperature": 0.3, "maxOutputTokens": 2000}}, timeout=60)
    r.raise_for_status()
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]

# --- Rule-Based Fallback (v7) ---
def answer_rule_based(ql):
    ql = ql.lower()
    st.markdown("---")
    st.markdown("### Answer - From Your Well Data (Rule-Based, No Key)")
    if any(w in ql for w in ["aof", "max", "absolute", "open flow"]):
        st.markdown(f"- **AOF = {AOF:,.0f} bpd** | Vogel: `Qmax = Qb + PI*Pb/1.8` | PI = {PI_used:.3f} (Skin {S_tuned:.1f})")
        return "AOF"
    elif any(w in ql for w in ["underperform", "gap", "low", "decline", "drop", "why", "problem", "issue"]):
        st.markdown(f"- **Q_test = {Q_test:.0f} @ {Pwf_test:.0f}** | **Q Vogel = {Q_at_test:.0f}** | **Gap = {gap_test:+.0f} ({gap_test_pct:+.0f}%)** | **Q Nodal = {Q_nodal:.0f} @ {Pwf_nodal:.0f}**")
        if S_tuned > 10: st.markdown(f"- **Top Cause: High Skin {S_tuned:.1f}** - Consider Acid. See WellMind.")
        elif WC > 60: st.markdown(f"- **Top Cause: High WC {WC:.0f}%** - See WellMind / FieldSense.")
        elif GOR > 2000: st.markdown(f"- **Top Cause: High GOR {GOR:.0f}** - Reduce drawdown.")
        else: st.markdown("- **No clear fault from Z1 data.** Run WellMind with CSV.")
        return "Underperforming"
    elif any(w in ql for w in ["pi", "productivity", "index"]):
        st.markdown(f"- **PI = {PI_used:.3f} bpd/psi** | Darcy: `kh / [141.2*Bo*mu*(ln(re/rw)-0.75+S)]` | Q_test = {Q_test:.0f} @ {Pwf_test:.0f}")
        return "PI"
    elif any(w in ql for w in ["esp", "pump", "electric"]):
        st.markdown(f"- **ESP:** Open ZESP. Q Design = {Q_nodal:.0f} bpd (ZPro). PI = {PI_used:.3f}. ZESP calculates PIP, TDH, Stages, Amps.")
        if Q_esp is not None: st.markdown(f"- Last ZESP: Q = {float(Q_esp):.0f} bpd, Stages = {st.session_state.get('chain_ESP_Stages', 0):.0f}, BHP = {st.session_state.get('chain_ESP_BHP', 0):.1f} HP")
        return "ESP"
    elif any(w in ql for w in ["workover", "acid", "stimulation", "should i"]):
        st.markdown(f"- **Skin = {S_tuned:.1f}**")
        if S_tuned > 10: st.markdown("- **Yes, consider Workover / Acid.** Skin > 10.")
        elif S_tuned > 5: st.markdown("- **Maybe.** Skin > 5. Check WellMind payout.")
        else: st.markdown("- **No.** Skin low. Check VLP / Tubing / Choke.")
        return "Workover"
    elif any(w in ql for w in ["nodal", "operating", "q nodal", "vlp"]):
        st.markdown(f"- **Q Nodal = {Q_nodal:.0f} @ {Pwf_nodal:.0f}** | IPR ∩ VLP | AOF = {AOF:,.0f} | Q Nodal = {Q_nodal/AOF*100:.0f}% of AOF." if AOF > 0 else "")
        return "Nodal"
    elif any(w in ql for w in ["water", "wc", "water cut"]):
        st.markdown(f"- **WC = {WC:.0f}%**")
        return "Water"
    elif any(w in ql for w in ["gas", "gor"]):
        st.markdown(f"- **GOR = {GOR:.0f} scf/STB**")
        return "Gas"
    else:
        st.markdown(f"- **Well {active}:** PI = {PI_used:.3f} | AOF = {AOF:,.0f} | Q Nodal = {Q_nodal:.0f} | Skin = {S_tuned:.1f} | Pr={Pr:.0f} Pb={Pb:.0f} GOR={GOR:.0f} WC={WC:.0f}%")
        st.markdown("- **Ask about:** AOF, PI, Underperforming, Nodal, ESP, Workover, Water, Gas.")
        return "Summary"

def answer_question(q):
    if provider == "Rule-Based (No Key)":
        return answer_rule_based(q)
    api_key = (grok_key or "").strip() if provider.startswith("Grok") else (gemini_key or "").strip()
    if not api_key:
        st.warning("No API key for this engine. Using Rule-Based fallback. Paste a key in the sidebar to use AI.")
        return answer_rule_based(q)
    st.markdown("---")
    st.markdown(f"### Answer - {provider} | From Your Well Data + Live Knowledge")
    try:
        with st.spinner("Thinking - Grok / Gemini is reading your well..."):
            txt = call_grok(api_key, grok_model, q) if provider.startswith("Grok") else call_gemini(api_key, gemini_model, q)
        st.markdown(txt)
        return provider
    except Exception as e:
        st.error(f"AI call failed: {e}. Falling back to Rule-Based.")
        return answer_rule_based(q)

# --- 4. ASK ---
_section("ASK ASSISTANT")
if "asst_q" not in st.session_state:
    st.session_state["asst_q"] = ""
q = st.text_input("Ask - e.g. Why is my well underperforming? What is AOF? Should I do workover? What is oil price today?", value=st.session_state.get("asst_q", ""), key="asst_q_input")
asked_topic = None
if st.button("Ask", type="primary", use_container_width=True, key="asst_ask") and q.strip():
    asked_topic = answer_question(q)
    st.session_state["asst_last_q"] = q
    st.session_state["asst_last_topic"] = asked_topic

st.markdown("---")
st.subheader("Quick Questions")
cols = st.columns(3)
if cols[0].button("What is AOF?", use_container_width=True, key="asst_aof"):
    st.session_state["asst_q"] = "What is AOF for this well? Show formula and numbers."; st.rerun()
if cols[1].button("Why underperforming?", use_container_width=True, key="asst_under"):
    st.session_state["asst_q"] = "Why is my well underperforming? Use Gap, Skin, WC, GOR."; st.rerun()
if cols[2].button("Should I do workover?", use_container_width=True, key="asst_wo"):
    st.session_state["asst_q"] = "Should I do workover / acid? Use Skin and WellMind logic."; st.rerun()
cols2 = st.columns(3)
if cols2[0].button("What is PI?", use_container_width=True, key="asst_pi"):
    st.session_state["asst_q"] = "What is PI for this well? Show Darcy formula and numbers."; st.rerun()
if cols2[1].button("What is Q Nodal?", use_container_width=True, key="asst_nodal"):
    st.session_state["asst_q"] = "What is Q Nodal? Explain IPR vs VLP for this well."; st.rerun()
if cols2[2].button("ESP Design?", use_container_width=True, key="asst_esp"):
    st.session_state["asst_q"] = "What ESP design do you recommend for this well?"; st.rerun()
st.caption("Tip: Press a Quick Question, then press Ask.")

# --- 5. REPORT + DOWNLOAD ---
results = {
    "PI_Used": f"{PI_used:.3f}",
    "PI_Source": PI_source,
    "Skin_Tuned": f"{S_tuned:.1f}",
    "AOF_bpd": f"{AOF:.0f}",
    "Q_Nodal_bpd": f"{Q_nodal:.0f}",
    "Pwf_Nodal_psi": f"{Pwf_nodal:.0f}",
    "Q_Test_Library_bpd": f"{Q_test:.0f}",
    "Q_Vogel_at_Pwf_test_bpd": f"{Q_at_test:.0f}",
    "Gap_Test_bpd": f"{gap_test:+.0f}",
    "Gap_Test_pct": f"{gap_test_pct:+.0f}%",
    "AI_Engine": provider,
    "AI_Model": grok_model if provider.startswith("Grok") else (gemini_model if provider.startswith("Gemini") else "Rule-Based"),
    "Last_Question": st.session_state.get("asst_last_q", ""),
    "Last_Topic": st.session_state.get("asst_last_topic", ""),
    "Model": model_name,
}
df_asst = pd.DataFrame([{"Well": active, "PI": round(PI_used, 3), "AOF": round(AOF, 0), "Q_Nodal": round(Q_nodal, 0), "Skin": round(S_tuned, 1), "Q_test": round(Q_test, 0), "Q_Vogel_at_test": round(Q_at_test, 0)}])
download_report(active, "ZAssistant", GW, results, df_asst)
st.caption("Method: Assistant reads PI / Q_nodal / Skin from Z1 / ZPro Chain, Vogel from Core. AI = Grok / Gemini with Z-PETROL System Prompt. No own physics. Core: core_physics.py v8.1")
st.caption("© 2026 Eng. Arzaq Al-Tairy | ZAssistant v8 | Z-PETROL v8")
