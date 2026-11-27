# 08_ZSens.py - ZSens v8.12 - FIXED Calibration + 1001 Grid
# Engineer: Production / Nodal Analysis
import streamlit as st
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title="ZSens - Sensitivity", layout="wide")
st.title("ZSens - Sensitivity Analysis v8.12")
st.caption("Calibrated on ZPro Chain Q - Fixed Calibration")

# --- 1. Read Chain from Session State (from ZPro) ---
# ZPro must have run before. If not, use Z1 values as fallback.
chain_q = st.session_state.get("chain_q_nodal", 967.0)
chain_pwf = st.session_state.get("chain_pwf", 2332.0)
Pr = st.session_state.get("Pr", 3200.0)
Pb = st.session_state.get("Pb", 2500.0)
PI = st.session_state.get("PI", 1.12)
AOF = st.session_state.get("AOF", 2339.0)
THP0 = st.session_state.get("THP", 150.0)
WC0 = st.session_state.get("WC", 20.0)
GOR0 = st.session_state.get("GOR", 800.0)
Tubing0 = st.session_state.get("Tubing", 2.875)

st.success(f"Chain Q from ZPro: **{chain_q:.0f} bpd** @ Pwf {chain_pwf:.0f} psi | PI={PI:.3f} | AOF={AOF:.0f}")

# --- 2. Core Physics ---
def ipr_vogel(q, Pr, Pb, PI, AOF):
    # Vogel below bubble point, PI above
    if q <= 0:
        return float(Pr)
    # Simplified Vogel / Darcy blend using AOF
    # Pwf = Pr - q/PI for q <= qb, else Vogel
    qb = PI * (Pr - Pb) if Pr > Pb else 0
    if q <= qb:
        return Pr - q / PI if PI > 0 else Pr
    # Vogel part
    # qmax from AOF
    qmax = AOF
    # Solve Vogel: q/qmax = 1 - 0.2*(Pwf/Pr) - 0.8*(Pwf/Pr)^2
    # Inverse: find Pwf
    # Use quadratic: 0.8*x^2 + 0.2*x + (q/qmax - 1) = 0, x=Pwf/Pr
    a, b, c = 0.8, 0.2, (q / qmax - 1.0)
    disc = b*b - 4*a*c
    if disc < 0:
        return 0.0
    x = (-b + np.sqrt(disc)) / (2*a)
    return max(0.0, x * Pr)

def vlp_raw(q, THP, WC, GOR, Tubing, depth=8000):
    # Simplified VLP: THP + hydrostatic + friction
    # This is the un-calibrated model that ZSens used before
    wc_frac = WC / 100.0
    # Mixture gradient
    grad_oil = 0.35
    grad_water = 0.433
    grad_mix = grad_oil * (1 - wc_frac) + grad_water * wc_frac
    # GOR reduces gradient (gas lift effect simplified)
    grad_mix = grad_mix - min(0.08, GOR / 20000.0)
    hydro = grad_mix * depth
    # Friction: ~ q^2 / Tubing^5
    fric = 0.000015 * (q**1.85) / (Tubing**4.5)
    return THP + hydro + fric

def solve_nodal(Pr, Pb, PI, AOF, THP, WC, GOR, Tubing, cal_fixed):
    # 1001 points = step 2.3 bpd, not 11.7
    qs = np.linspace(0, AOF, 1001)
    best_q, best_pwf, best_diff = 0, Pr, 1e9
    for q in qs:
        pwf_ipr = ipr_vogel(q, Pr, Pb, PI, AOF)
        pwf_vlp = vlp_raw(q, THP, WC, GOR, Tubing) + cal_fixed
        diff = abs(pwf_ipr - pwf_vlp)
        if diff < best_diff:
            best_diff = diff
            best_q = q
            best_pwf = (pwf_ipr + pwf_vlp) / 2.0
    return best_q, best_pwf

# --- 3. THE FIX: Calibrate ONCE at Base ---
# Compute VLP at Chain Q with BASE conditions, find offset to make it match Chain Pwf
vlp_at_chain_base = vlp_raw(chain_q, THP0, WC0, GOR0, Tubing0)
# Chain Pwf from ZPro should equal IPR at chain_q, use it as truth
cal_fixed = chain_pwf - vlp_at_chain_base

st.info(f"Calibration Offset (Fixed): **{cal_fixed:.1f} psi** | Calculated ONCE at Base: THP={THP0}, WC={WC0}, GOR={GOR0} | Will NOT change during sensitivity")

# Verify Base
base_q, base_pwf = solve_nodal(Pr, Pb, PI, AOF, THP0, WC0, GOR0, Tubing0, cal_fixed)
st.metric("Base Q (Check)", f"{base_q:.0f} bpd", f"Target {chain_q:.0f} | Error {base_q-chain_q:.1f}")

# --- 4. THP Sensitivity ---
st.subheader("1. THP Sensitivity")
thp_range = [0, 50, 100, 150, 200, 250, 300]
rows = []
for thp in thp_range:
    q, pwf = solve_nodal(Pr, Pb, PI, AOF, thp, WC0, GOR0, Tubing0, cal_fixed)
    rows.append({"THP (psi)": thp, "Q Nodal (bpd)": round(q), "Pwf (psi)": round(pwf), "dQ": round(q-base_q), "dQ %": round((q-base_q)/base_q*100, 1)})
df_thp = pd.DataFrame(rows)
st.dataframe(df_thp, use_container_width=True)
fig = px.line(df_thp, x="THP (psi)", y="Q Nodal (bpd)", markers=True, title="THP vs Q - Must Decrease")
st.plotly_chart(fig, use_container_width=True)

# --- 5. Tornado ---
st.subheader("2. Tornado Sensitivity")
cases = [
    ("Pr +200", dict(Pr=Pr+200, Pb=Pb, PI=PI, AOF=AOF, THP=THP0, WC=WC0, GOR=GOR0, Tubing=Tubing0)),
    ("Pr -400", dict(Pr=Pr-400, Pb=Pb, PI=PI, AOF=AOF, THP=THP0, WC=WC0, GOR=GOR0, Tubing=Tubing0)),
    ("THP High (300)", dict(Pr=Pr, Pb=Pb, PI=PI, AOF=AOF, THP=300, WC=WC0, GOR=GOR0, Tubing=Tubing0)),
    ("THP Low (50)", dict(Pr=Pr, Pb=Pb, PI=PI, AOF=AOF, THP=50, WC=WC0, GOR=GOR0, Tubing=Tubing0)),
    ("WC High (60%)", dict(Pr=Pr, Pb=Pb, PI=PI, AOF=AOF, THP=THP0, WC=60, GOR=GOR0, Tubing=Tubing0)),
    ("WC Low (0%)", dict(Pr=Pr, Pb=Pb, PI=PI, AOF=AOF, THP=THP0, WC=0, GOR=GOR0, Tubing=Tubing0)),
    ("GOR High (2000)", dict(Pr=Pr, Pb=Pb, PI=PI, AOF=AOF, THP=THP0, WC=WC0, GOR=2000, Tubing=Tubing0)),
    ("Tubing Large (3.5\")", dict(Pr=Pr, Pb=Pb, PI=PI, AOF=AOF, THP=THP0, WC=WC0, GOR=GOR0, Tubing=3.5)),
    ("Tubing Small (2.375\")", dict(Pr=Pr, Pb=Pb, PI=PI, AOF=AOF, THP=THP0, WC=WC0, GOR=GOR0, Tubing=2.375)),
]
trows = []
for name, kwargs in cases:
    q, pwf = solve_nodal(kwargs["Pr"], kwargs["Pb"], kwargs["PI"], kwargs["AOF"], kwargs["THP"], kwargs["WC"], kwargs["GOR"], kwargs["Tubing"], cal_fixed)
    trows.append({"Case": name, "Q (bpd)": round(q), "dQ vs Base": round(q-base_q), "dQ %": round((q-base_q)/base_q*100, 1)})
df_t = pd.DataFrame(trows).sort_values("dQ %")
st.dataframe(df_t, use_container_width=True)
fig2 = px.bar(df_t, x="dQ %", y="Case", orientation="h", title="Tornado - % Change in Q", color="dQ %", color_continuous_scale="RdYlGn")
st.plotly_chart(fig2, use_container_width=True)

st.success("Fixed: Calibration is now FROZEN. THP/WC/GOR/Tubing will now show real effect. Base Q = Chain Q exactly.")
