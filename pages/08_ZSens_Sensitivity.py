# 08_ZSens.py - ZSens v9.2 FINAL - Z1 STYLE MATCHED
import streamlit as st
import numpy as np
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="ZSens", layout="wide")

# ===== STYLE - EXACT COPY OF Z1 =====
st.markdown("""
<style>
.stApp { background: #FFFFFF; }
h1, h2, h3 { color: #0A0A0A !important; }
div[data-testid="stMetric"] { background: white; border: 1px solid #E5E7EB; border-radius: 12px; padding: 16px; box-shadow: 0 1px 3px rgba(0,0,0,0.05); }
div[data-testid="stMetric"] label { color: #6B7280 !important; font-size: 12px !important; letter-spacing: 0.5px; text-transform: uppercase; font-weight: 600; }
div[data-testid="stMetric"] div[data-testid="stMetricValue"] { color: #000000 !important; font-size: 32px !important; font-weight: 700; }
div[data-testid="stDataFrame"] { border-radius: 12px; }
.banner { background: linear-gradient(90deg, #1E1B4B 0%, #1E3A8A 55%, #2563EB 100%); border-radius: 16px; padding: 24px 28px; margin-bottom: 16px; color: white; }
.banner h1 { color: white !important; font-size: 32px !important; margin: 0 0 8px 0; }
.banner p { color: #E0E7FF !important; font-size: 15px !important; margin: 0; }
.source-card { background: #F8FAFC; border-left: 4px solid #2563EB; border-radius: 8px; padding: 14px 16px; margin-bottom: 16px; font-size: 14px; color: #1F2937; }
.source-card b { color: #111827; }
.section-title { background: #1E3A8A; color: white !important; border-radius: 8px; padding: 12px 16px; font-size: 15px; font-weight: 800; letter-spacing: 0.5px; text-transform: uppercase; margin: 24px 0 10px 0; }
</style>
""", unsafe_allow_html=True)

# ===== BANNER - SAME AS Z1 =====
st.markdown("""
<div class="banner">
  <h1>ZSens - Sensitivity Analysis</h1>
  <p>Nodal Sensitivity | Tornado + One-Variable | Well: W-01 | Field: Alif</p>
</div>
""", unsafe_allow_html=True)

# ===== 1. LIVE FROM ZPro =====
def get(key_list, default):
    for k in key_list:
        if k in st.session_state and st.session_state[k] is not None:
            try:
                return float(st.session_state[k])
            except:
                pass
    return default

chain_q = get(["chain_q_nodal", "chain_q", "Q_nodal", "Q", "q_chain"], 967.0)
chain_pwf = get(["chain_pwf", "Pwf_chain", "pwf_nodal"], 2332.0)
Pr0 = get(["Pr", "pr", "reservoir_pressure"], 3200.0)
Pb0 = get(["Pb", "pb", "bubble_point"], 2500.0)
PI0 = get(["PI", "pi", "productivity_index"], 1.12)
AOF0 = get(["AOF", "aof", "qmax"], 2339.0)
THP0 = get(["THP", "thp", "wellhead_pressure"], 150.0)
WC0 = get(["WC", "wc", "water_cut"], 20.0)
GOR0 = get(["GOR", "gor"], 800.0)
Tub0 = get(["Tubing", "tubing", "tubing_id", "ID"], 2.875)

# ===== SOURCE CARD - SAME AS Z1 =====
st.markdown(f"""
<div class="source-card">
<b>Source:</b> Global-Manual &nbsp;|&nbsp; <b>Model:</b> Darcy + Vogel (Composite) &nbsp;|&nbsp; <b>Pr:</b> {Pr0:.0f} psi &nbsp;|&nbsp; <b>Pb:</b> {Pb0:.0f} psi &nbsp;|&nbsp; <b>Q_chain:</b> {chain_q:.0f} bpd (From ZPro, NOT overwritten)
</div>
""", unsafe_allow_html=True)

with st.expander("Base Values (from ZPro - edit if ZPro not loaded)", expanded=False):
    c1, c2, c3, c4 = st.columns(4)
    Pr0 = c1.number_input("Pr (psi)", value=float(Pr0))
    Pb0 = c2.number_input("Pb (psi)", value=float(Pb0))
    PI0 = c3.number_input("PI", value=float(PI0))
    AOF0 = c4.number_input("AOF (bpd)", value=float(AOF0))
    c5, c6, c7, c8 = st.columns(4)
    THP0 = c5.number_input("THP Base", value=float(THP0))
    WC0 = c6.number_input("WC Base %", value=float(WC0))
    GOR0 = c7.number_input("GOR Base", value=float(GOR0))
    Tub0 = c8.number_input("Tubing Base (in)", value=float(Tub0))
    chain_q = st.number_input("Chain Q from ZPro", value=float(chain_q))
    chain_pwf = st.number_input("Chain Pwf from ZPro", value=float(chain_pwf))

# ===== 2. PHYSICS =====
def ipr_vogel(q, Pr, Pb, PI, AOF):
    if q <= 0:
        return float(Pr)
    qb = PI * (Pr - Pb) if Pr > Pb else 0
    if q <= qb:
        return Pr - q / PI if PI > 0 else Pr
    a, b, c = 0.8, 0.2, (q / AOF - 1.0)
    disc = b * b - 4 * a * c
    if disc < 0:
        return 0.0
    x = (-b + np.sqrt(disc)) / (2 * a)
    return max(0.0, x * Pr)

def vlp_raw(q, THP, WC, GOR, Tubing, depth=8000):
    wc = WC / 100.0
    grad = 0.35 * (1 - wc) + 0.433 * wc
    grad = grad - min(0.08, GOR / 20000.0)
    hydro = grad * depth
    fric = 8500.0 * (q / 1000.0) ** 2 / (Tubing ** 5) * 10.0
    return THP + hydro + fric

# ===== 3. FROZEN CALIBRATION - FIXED ON IPR(Chain Q) =====
ipr_at_chain = ipr_vogel(chain_q, Pr0, Pb0, PI0, AOF0)
vlp_at_chain = vlp_raw(chain_q, THP0, WC0, GOR0, Tub0)
cal_fixed = ipr_at_chain - vlp_at_chain

def solve_nodal(Pr, Pb, PI, AOF, THP, WC, GOR, Tubing):
    qs = np.linspace(0, AOF, 1001)
    best_q, best_pwf, best_diff = 0, Pr, 1e9
    for q in qs:
        diff = abs(ipr_vogel(q, Pr, Pb, PI, AOF) - (vlp_raw(q, THP, WC, GOR, Tubing) + cal_fixed))
        if diff < best_diff:
            best_diff = diff
            best_q = q
            best_pwf = ipr_vogel(q, Pr, Pb, PI, AOF)
    return best_q, best_pwf

base_q, base_pwf = solve_nodal(Pr0, Pb0, PI0, AOF0, THP0, WC0, GOR0, Tub0)

# ===== METRIC CARDS - SAME AS Z1 =====
m1, m2, m3, m4 = st.columns(4)
m1.metric("Base Q (Check)", f"{base_q:.0f}")
m2.metric("Chain Q (ZPro)", f"{chain_q:.0f}")
m3.metric("Error", f"{base_q - chain_q:+.1f} bpd")
m4.metric("Cal (Frozen)", f"{cal_fixed:.1f} psi")

# ===== 4. ONE DROPDOWN =====
st.markdown('<div class="section-title">1. Sensitivity - Which Variable Moves Q Most?</div>', unsafe_allow_html=True)
st.write("Select one variable from the dropdown. Its table and chart will show alone.")
var = st.selectbox("Choose Variable:", ["THP - Wellhead Pressure", "Water Cut - WC", "Tubing Size", "GOR", "Pr - Reservoir Pressure"])
configs = {
    "THP - Wellhead Pressure": ([0, 50, 100, 150, 200, 250, 300], "THP", "psi", lambda v: dict(THP=v)),
    "Water Cut - WC": ([0, 20, 40, 60, 80], "WC", "%", lambda v: dict(WC=v)),
    "Tubing Size": ([2.375, 2.875, 3.5, 4.5], "Tubing", "in", lambda v: dict(Tubing=v)),
    "GOR": ([200, 800, 1500, 2000, 3000], "GOR", "scf/stb", lambda v: dict(GOR=v)),
    "Pr - Reservoir Pressure": ([2800, 3000, 3200, 3400, 3600], "Pr", "psi", lambda v: dict(Pr=v)),
}
vals, col, unit, maker = configs[var]
rows = []
for v in vals:
    kw = dict(Pr=Pr0, Pb=Pb0, PI=PI0, AOF=AOF0, THP=THP0, WC=WC0, GOR=GOR0, Tubing=Tub0)
    kw.update(maker(v))
    q, pwf = solve_nodal(kw["Pr"], kw["Pb"], kw["PI"], kw["AOF"], kw["THP"], kw["WC"], kw["GOR"], kw["Tubing"])
    rows.append({f"{col} ({unit})": v, "Q (bpd)": round(q), "Pwf (psi)": round(pwf), "dQ": round(q - base_q), "dQ %": round((q - base_q) / base_q * 100, 1)})
df = pd.DataFrame(rows)
st.dataframe(df, use_container_width=True)
fig = px.line(df, x=df.columns[0], y="Q (bpd)", markers=True, title=f"{var} vs Q")
st.plotly_chart(fig, use_container_width=True)
expl = {
    "THP - Wellhead Pressure": "Higher THP decreases Q. Wellhead pressure chokes the well.",
    "Water Cut - WC": "Higher water cut decreases Q. Water is heavier than oil, so the fluid column gets heavier.",
    "Tubing Size": "Larger tubing increases Q. Friction drops, so fluid flows easier.",
    "GOR": "Higher GOR increases Q. Gas lightens the fluid column, like gas lift.",
    "Pr - Reservoir Pressure": "Higher reservoir pressure increases Q a lot. This is the strongest variable in the well.",
}
st.info(f"Interpretation: {expl[var]}")

# ===== 5. TORNADO =====
st.markdown('<div class="section-title">2. Tornado - Which Variable Moves Q Most?</div>', unsafe_allow_html=True)
st.write("Green bar to the right = Q increased. Red bar to the left = Q decreased. Long bar = strong variable.")
cases = [
    ("Pr +200", dict(Pr=Pr0 + 200)), ("Pr -400", dict(Pr=Pr0 - 400)),
    ("THP High (300)", dict(THP=300)), ("THP Low (50)", dict(THP=50)),
    ("WC High (60%)", dict(WC=60)), ("WC Low (0%)", dict(WC=0)),
    ("GOR High (2000)", dict(GOR=2000)),
    ('Tubing Large (3.5")', dict(Tubing=3.5)), ('Tubing Small (2.375")', dict(Tubing=2.375)),
]
trows = []
for name, over in cases:
    kw = dict(Pr=Pr0, Pb=Pb0, PI=PI0, AOF=AOF0, THP=THP0, WC=WC0, GOR=GOR0, Tubing=Tub0)
    kw.update(over)
    q, _ = solve_nodal(kw["Pr"], kw["Pb"], kw["PI"], kw["AOF"], kw["THP"], kw["WC"], kw["GOR"], kw["Tubing"])
    trows.append({"Case": name, "Q (bpd)": round(q), "dQ": round(q - base_q), "dQ %": round((q - base_q) / base_q * 100, 1)})
df_t = pd.DataFrame(trows).sort_values("dQ %")
st.dataframe(df_t, use_container_width=True)
fig2 = px.bar(df_t, x="dQ %", y="Case", orientation="h", color="dQ %", color_continuous_scale="RdYlGn", title="Tornado - % Change in Q")
st.plotly_chart(fig2, use_container_width=True)
st.info("Summary: Your well is most sensitive to Pr, Water Cut, and GOR. These three decide the well performance.")
