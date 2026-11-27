# pages/08_ZSens_Sensitivity.py - Z-PETROL v8.11 - NEW PAGE - READ ONLY
# RULES:
# 1. READ ONLY: Reads chain_PI / chain_Q_nodal from session_state. NEVER set_chain_pi / clear_chain.
# 2. NO change to Z1 / Z2 / ZPro / ZESP / WellMind / FieldSense / ZAssistant / utils / core_physics.
# 3. If this file is deleted, system returns to v8.11 exactly. No dependency.
# 4. Sensitivity = copy of base case in memory only. Base Q_nodal is never overwritten.
# 5. Model = Darcy + Vogel IPR + Simplified VLP (THP + Hydrostatic + Friction). Screening only, like ZPro.

import streamlit as st
import pandas as pd
import math

from utils import sidebar_global_well

st.set_page_config(page_title="ZSens - Sensitivity", layout="wide")
st.title("📊 ZSens - Sensitivity Analysis")
st.caption("Read-Only | Reads Chain PI from Z1 | Does NOT change Z1 / Z2 / ZPro / ZESP")

# --- 1. Global Well + Chain (READ ONLY) ---
active, GW, mode_chain = sidebar_global_well()

# NEVER write to chain. Only .get()
chain_pi = st.session_state.get("chain_PI", None)
chain_q = st.session_state.get("chain_Q_nodal", None)
chain_pwf = st.session_state.get("chain_Pwf_nodal", None)

if chain_pi is not None and chain_pi > 0:
    PI = float(chain_pi)
    pi_source = f"Z1 Tuned (Chain): {PI:.3f} bpd/psi"
else:
    PI = float(GW.get("PI", 2.5))
    pi_source = f"GW Manual (Z1 NOT run): {PI:.3f} bpd/psi"
    st.warning("⚠️ Z1 NOT run yet. Sensitivity uses GW Manual PI. Run Z1 first for Tuned PI.")

st.info(f"Well: **{active}** | {pi_source} | Base Q_nodal (Chain): {chain_q if chain_q else '—'} STB/D")

# --- 2. Base inputs (copy, not GW) ---
Pr0 = float(GW.get("Pr", 3200))
Pb0 = float(GW.get("Pb", 2500))
API0 = float(GW.get("API", 35))
WC0 = float(GW.get("WC", 20))
GOR0 = float(GW.get("GOR", 800))
Depth0 = float(GW.get("Depth", 8000))
THP0 = float(GW.get("THP", 150))
Tubing0 = float(GW.get("Tubing_ID", 2.875))

# --- 3. Physics (local copy, does NOT touch core_physics) ---
def sg_oil(api):
    try:
        return 141.5 / (api + 131.5)
    except Exception:
        return 0.85

def vogel_q(pwf, Pr, Pb, pi):
    if pwf >= Pr:
        return 0.0
    if pwf >= Pb:
        return pi * (Pr - pwf)
    qb = pi * (Pr - Pb)
    return qb + (pi * Pb / 1.8) * (1 - 0.2 * (pwf / Pb) - 0.8 * (pwf / Pb) ** 2)

def aof_calc(Pr, Pb, pi):
    return vogel_q(0.0, Pr, Pb, pi)

def vlp_pwf(q, THP, WC, GOR, API, Depth, Tubing):
    sg_o = sg_oil(API)
    sg_mix = (1 - WC / 100.0) * sg_o + (WC / 100.0) * 1.07
    # Gas lightens column - simple screening correction, capped
    gas_corr = max(0.75, 1.0 - (GOR / 8000.0))
    grad = 0.433 * sg_mix * gas_corr
    hydro = grad * Depth
    # Friction - screening only: ~ Q^2 / ID^5
    fric = 18.0 * ((q / 1000.0) ** 2) * ((2.875 / max(Tubing, 0.5)) ** 5)
    return THP + hydro + fric

def solve_nodal(Pr, Pb, pi, THP, WC, GOR, API, Depth, Tubing):
    aof = aof_calc(Pr, Pb, pi)
    if aof <= 0:
        return 0.0, Pr, aof
    # Scan Q, find IPR == VLP
    best_q, best_p, best_err = 0.0, Pr, 1e9
    for i in range(0, 201):
        q = aof * i / 200.0
        # Invert Vogel approx: find Pwf for this Q by bisection on Pwf
        lo, hi = 0.0, Pr
        for _ in range(30):
            mid = (lo + hi) / 2
            if vogel_q(mid, Pr, Pb, pi) > q:
                lo = mid
            else:
                hi = mid
        pwf_ipr = (lo + hi) / 2
        pwf_vlp = vlp_pwf(q, THP, WC, GOR, API, Depth, Tubing)
        err = abs(pwf_ipr - pwf_vlp)
        if err < best_err:
            best_err, best_q, best_p = err, q, pwf_ipr
    return best_q, best_p, aof

base_q, base_pwf, base_aof = solve_nodal(Pr0, Pb0, PI, THP0, WC0, GOR0, API0, Depth0, Tubing0)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Base Q Nodal (ZSens)", f"{base_q:,.0f} STB/D")
c2.metric("Base Pwf Nodal", f"{base_pwf:,.0f} psi")
c3.metric("AOF (Vogel)", f"{base_aof:,.0f} STB/D")
c4.metric("PI Used", f"{PI:.3f} bpd/psi")
st.caption(f"Chain Q_nodal (for comparison): {chain_q} | ZSens Base is a copy - Chain is NOT overwritten.")

st.markdown("---")

# --- 4. One-variable Sensitivity ---
st.subheader("1️⃣ One-Variable Sensitivity - What-If")
var = st.selectbox("Choose variable to vary:", ["THP (psi)", "WC (%)", "GOR (scf/stb)", "Tubing ID (in)", "Pr - Depletion (psi)"])

if var == "THP (psi)":
    vals = [0, 50, 100, 150, 200, 250, 300]
    label = "THP"
elif var == "WC (%)":
    vals = [0, 10, 20, 30, 40, 50, 60, 70]
    label = "WC"
elif var == "GOR (scf/stb)":
    vals = [200, 400, 600, 800, 1000, 1500, 2000]
    label = "GOR"
elif var == "Tubing ID (in)":
    vals = [1.995, 2.375, 2.875, 3.5, 4.0]
    label = "Tubing"
else:
    vals = [int(Pr0 - 600), int(Pr0 - 400), int(Pr0 - 200), int(Pr0), int(Pr0 + 200)]
    label = "Pr"

rows = []
for v in vals:
    THP, WC, GOR, API, Depth, Tubing, Pr, Pb = THP0, WC0, GOR0, API0, Depth0, Tubing0, Pr0, Pb0
    if label == "THP":
        THP = float(v)
    elif label == "WC":
        WC = float(v)
    elif label == "GOR":
        GOR = float(v)
    elif label == "Tubing":
        Tubing = float(v)
    elif label == "Pr":
        Pr = float(v)
    q, pwf, aof = solve_nodal(Pr, Pb, PI, THP, WC, GOR, API, Depth, Tubing)
    dq = q - base_q
    dq_pct = (dq / base_q * 100) if base_q > 0 else 0
    rows.append({var: v, "Q Nodal (STB/D)": round(q), "Pwf Nodal (psi)": round(pwf), "ΔQ (STB/D)": round(dq), "ΔQ (%)": round(dq_pct, 1)})

df_sens = pd.DataFrame(rows)
st.dataframe(df_sens, use_container_width=True)
st.line_chart(df_sens.set_index(var)["Q Nodal (STB/D)"])
st.download_button("Download Sensitivity (.csv)", data=df_sens.to_csv(index=False).encode("utf-8"), file_name=f"{active}_ZSens_{label}.csv", mime="text/csv")

st.markdown("---")

# --- 5. Tornado - Which variable matters most? ---
st.subheader("2️⃣ Tornado - Which Variable Moves Q Most?")
st.caption("Low / High vs Base. Screening only.")

def _run_case(THP=THP0, WC=WC0, GOR=GOR0, Tubing=Tubing0, Pr=Pr0):
    q, _, _ = solve_nodal(Pr, Pb0, PI, THP, WC, GOR, API0, Depth0, Tubing)
    return q

cases = [
    ("THP Low (50 psi)", _run_case(THP=50)),
    ("THP High (300 psi)", _run_case(THP=300)),
    ("WC Low (0%)", _run_case(WC=0)),
    ("WC High (60%)", _run_case(WC=60)),
    ("GOR Low (200)", _run_case(GOR=200)),
    ("GOR High (2000)", _run_case(GOR=2000)),
    ("Tubing Small (1.995\")", _run_case(Tubing=1.995)),
    ("Tubing Large (3.5\")", _run_case(Tubing=3.5)),
    ("Pr -400 psi (Depletion)", _run_case(Pr=Pr0 - 400)),
    ("Pr +200 psi", _run_case(Pr=Pr0 + 200)),
]

t_rows = []
for name, q in cases:
    t_rows.append({"Case": name, "Q (STB/D)": round(q), "ΔQ vs Base (STB/D)": round(q - base_q), "ΔQ (%)": round((q - base_q) / base_q * 100, 1) if base_q > 0 else 0})
df_t = pd.DataFrame(t_rows).sort_values("ΔQ (%)")
st.dataframe(df_t, use_container_width=True)
st.bar_chart(df_t.set_index("Case")["ΔQ (%)"])

st.markdown("---")
st.success("✅ ZSens is Read-Only. It did NOT change Chain PI, Q_nodal, Z1, ZPro or ZESP.")
st.caption("If you delete this file, Z-PETROL returns to v8.11 exactly. | Model: Darcy + Vogel + Simplified VLP - Screening only.")
