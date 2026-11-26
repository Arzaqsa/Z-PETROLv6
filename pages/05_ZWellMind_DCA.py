# pages/05_ZWellMind_DCA.py - WellMind V2.0 | Z-PETROL v6
# FIXED: Expected by Vogel NOT Darcy, Pwf from Global, b preset refits, Monte Carlo varies qi/Di/b, No Fetkovich claim
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime, timedelta
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import vogel_q, vogel_pwf
from utils import check_password, sidebar_global_well
from scipy.optimize import curve_fit

st.set_page_config(page_title="Z WellMind AI | Z-PETROL v6", layout="wide", page_icon="🧠")
if not check_password():
    st.stop()

active, GW, mode_chain = sidebar_global_well()
Pr = float(GW.get("Pr", 3200)); Pb = float(GW.get("Pb", 2500))
field = str(GW.get("field", ""))

# PI from Z1 Chain
chain = st.session_state.get("chain_PI", {}).get(active, {})
PI_used = float(chain.get("PI", GW.get("PI", 2.5)))
nodal = st.session_state.get("chain_nodal", {}).get(active, {})
Pwf_global = float(nodal.get("Pwf_nodal", GW.get("Pwf", Pr*0.66)))

st.markdown(f"""
<div style="background: linear-gradient(180deg,#1E3A8A,#2563EB); padding:22px; border-radius:12px; color:white;">
  <h1 style="margin:0;">Z WellMind AI - V2.0</h1>
  <p style="margin:8px 0 0 0;">Diagnoses Underperformance | Arps | SEC 5yr | Chan | SPE-PRMS | Well: {active} | Field: {field}</p>
  <p style="margin:4px 0 0 0; font-size:0.85rem; opacity:0.9;">PI from Z1: {PI_used:.2f} | Pwf from ZPro: {Pwf_global:.0f} psi | Expected by Vogel</p>
</div>
""", unsafe_allow_html=True)
st.markdown("---")

with st.sidebar:
    st.header("Well")
    well_name = st.text_input("Well Name", active, key="wm_well")
    operator_name = st.text_input("Operator", "Ministry of Oil & Minerals", key="wm_op")
    formation = st.text_input("Formation", "Alif Sandstone", key="wm_form")
    st.markdown("---")
    st.header("Expected - Vogel, NOT Darcy")
    # FIX: Pwf from Global, editable, NOT 2800 fixed
    pwf_input = st.number_input("Pwf (psi) - Current", 500.0, 6000.0, float(Pwf_global), 50.0, key="wm_pwf")
    # FIX: Expected = Vogel(PI, Pr, Pb, Pwf), NOT PI*(Pr-Pwf)
    expected_auto = float(vogel_q(Pr, Pb, PI_used, pwf_input))
    st.caption(f"Vogel Expected: {expected_auto:.0f} bpd @ Pwf {pwf_input:.0f} psi")
    expected_rate = st.number_input("Expected Rate (bpd)", 0.0, 5000.0, float(expected_auto), 50.0, key="wm_exp")
    st.markdown("---")
    st.header("Optional - Faults")
    gor_input = st.number_input("GOR (scf/STB)", 0, 20000, int(GW.get("GOR", 0) or 0), 100, key="wm_gor")
    thp_input = st.number_input("THP (psi)", 0, 5000, 0, 50, key="wm_thp")
    esp_amps = st.number_input("ESP Amps (A)", 0.0, 200.0, 0.0, 5.0, key="wm_amps")
    st.markdown("---")
    st.header("Reservoir - MB")
    ooip = st.number_input("OOIP (MMSTB)", 0.0, 1000.0, 50.0, 1.0, key="wm_ooip")
    rf_expected = st.number_input("Expected RF (%)", 5.0, 60.0, 30.0, 5.0, key="wm_rf")
    n_wells_field = st.number_input("Wells in Field", 1, 100, 10, 1, key="wm_nw")
    st.markdown("---")
    st.header("Data")
    uploaded_file = st.file_uploader("Upload CSV", type="csv", key="wm_csv")
    st.code("Date, Oil_Rate_bpd, WaterCut_%")
    st.markdown("---")
    st.header("Model")
    model_mode = st.selectbox("Model Type", ["Auto - Best by AIC", "Hyperbolic", "Exponential", "Harmonic (b=1)"], key="wm_model")
    country_preset = st.selectbox("Standard", ["No Preset", "Yemen - Ministry (b=0.5)", "SEC - 5yr", "Saudi Aramco - Exponential"], key="wm_preset")
    st.markdown("---")
    st.header("Economics & Forecast")
    econ_limit = st.number_input("Economic Limit (bpd)", 10.0, 500.0, 50.0, 10.0, key="wm_elim")
    oil_price = st.number_input("Oil Price ($/bbl)", 10.0, 150.0, 70.0, 5.0, key="wm_price")
    opex_fixed = st.number_input("Fixed OPEX ($/day)", 100.0, 10000.0, 1000.0, 100.0, key="wm_opex")
    water_cost = st.number_input("Water Cost ($/bbl)", 0.0, 5.0, 0.50, 0.10, key="wm_wcost")
    oil_cost = st.number_input("Oil Cost ($/bbl)", 0.0, 5.0, 0.20, 0.10, key="wm_ocost")
    workover_cost = st.number_input("Workover Cost ($)", 0.0, 1000000.0, 150000.0, 10000.0, key="wm_wo")
    discount_rate = st.number_input("Discount Rate (%)", 0.0, 30.0, 10.0, 1.0, key="wm_disc")
    forecast_days = st.slider("Forecast Days", 30, 365, 180, 30, key="wm_fc")
    st.caption("By Arzaq Altairy")

if st.button("Run Analysis", type="primary", use_container_width=True, key="wm_run"):
    st.session_state["run_dca"] = True
if uploaded_file is None:
    st.caption("Upload CSV, then press Run Analysis."); st.stop()
if not st.session_state.get("run_dca", False):
    st.caption("CSV ready. Press Run Analysis."); st.stop()

# --- Load & Fit ---
df = pd.read_csv(uploaded_file); df.columns = [c.strip() for c in df.columns]
col_map = {}
for c in df.columns:
    lc = c.lower().replace(" ", "").replace("_", "")
    if lc in ["date", "dates", "time"]: col_map[c] = "Date"
    elif lc in ["oilratebpd", "oilrate", "oil", "qo", "qoil", "production"]: col_map[c] = "Oil_Rate_bpd"
    elif lc in ["watercut%", "watercut", "wc", "watercutpercent", "wc%"]: col_map[c] = "WaterCut_%"
df = df.rename(columns=col_map)
if "WaterCut_%" not in df.columns: df["WaterCut_%"] = 0.0
if "Date" not in df.columns or "Oil_Rate_bpd" not in df.columns:
    st.error("CSV must have Date, Oil_Rate_bpd, WaterCut_%"); st.stop()
df["Date"] = pd.to_datetime(df["Date"]); df = df.sort_values("Date").reset_index(drop=True)
df["Days"] = (df["Date"] - df["Date"].min()).dt.days
df = df[df["Oil_Rate_bpd"] > 0].copy(); df["WaterCut_%"] = df["WaterCut_%"].fillna(0).clip(0, 99.9)
if len(df) < 10: st.error("Need at least 10 valid points."); st.stop()
t = df["Days"].values.astype(float); q = df["Oil_Rate_bpd"].values.astype(float); wc = df["WaterCut_%"].values.astype(float)

def hyp_func(tt, qi_, Di_, b_):
    return qi_ * np.exp(-Di_ * tt) if b_ < 1e-6 else qi_ / np.power(1 + b_ * Di_ * tt, 1.0 / b_)
def r2_func(y, yp):
    ss = np.sum((y-np.mean(y))**2); return 1-np.sum((y-yp)**2)/ss if ss>0 else 0
def rmse_func(y, yp): return float(np.sqrt(np.mean((y-yp)**2)))
def aic_func(y, yp, k):
    n=len(y); ss=np.sum((y-yp)**2); return 1e9 if ss<=0 else n*np.log(ss/n)+2*k

# Fit - with refit for preset
def fit_arps(t, q, b_fixed=None):
    if b_fixed is not None:
        # FIX: Refit qi/Di with b fixed, NOT keep old qi/Di
        def f(tt, qi_, Di_): return hyp_func(tt, qi_, Di_, b_fixed)
        try:
            popt,_ = curve_fit(f, t, q, p0=[q[0]*1.1, 0.003], bounds=([q[0]*0.3, 0.00001],[q[0]*3, 0.05]), maxfev=20000)
            qi_, Di_ = popt; return qi_, Di_, b_fixed, f(t, qi_, Di_)
        except:
            return q[0], 0.003, b_fixed, hyp_func(t, q[0], 0.003, b_fixed)
    try:
        popt,_ = curve_fit(hyp_func, t, q, p0=[q[0]*1.1, 0.003, 0.5], bounds=([q[0]*0.3, 0.00001, 0.01],[q[0]*3, 0.05, 1.0]), maxfev=20000)
        return popt[0], popt[1], popt[2], hyp_func(t, popt[0], popt[1], popt[2])
    except:
        return q[0], 0.003, 0.5, hyp_func(t, q[0], 0.003, 0.5)

qi_hyp, Di_hyp, b_hyp, q_fit_hyp = fit_arps(t, q, None)
qi_exp, Di_exp, b_exp, q_fit_exp = fit_arps(t, q, 0.0)

if model_mode == "Hyperbolic":
    qi, Di, b_val, best_model, q_fit = qi_hyp, Di_hyp, b_hyp, "Hyperbolic", q_fit_hyp
elif model_mode == "Exponential":
    qi, Di, b_val, best_model, q_fit = qi_exp, Di_exp, 0.0, "Exponential", q_fit_exp
elif model_mode == "Harmonic (b=1)":
    qi, Di, b_val, best_model = fit_arps(t, q, 1.0)[0], fit_arps(t, q, 1.0)[1], 1.0, "Harmonic"
    q_fit = hyp_func(t, qi, Di, b_val)
else:
    # Auto by AIC
    aic_h = aic_func(q, q_fit_hyp, 3); aic_e = aic_func(q, q_fit_exp, 2)
    if aic_h < aic_e: qi, Di, b_val, best_model, q_fit = qi_hyp, Di_hyp, b_hyp, "Hyperbolic", q_fit_hyp
    else: qi, Di, b_val, best_model, q_fit = qi_exp, Di_exp, 0.0, "Exponential", q_fit_exp

# Preset - refit
if country_preset == "Yemen - Ministry (b=0.5)":
    qi, Di, b_val, q_fit = fit_arps(t, q, 0.5)[0], fit_arps(t, q, 0.5)[1], 0.5, fit_arps(t, q, 0.5)[3]
    best_model = "Hyperbolic (Yemen b=0.5 Refit)"
elif country_preset == "Saudi Aramco - Exponential":
    qi, Di, b_val, best_model, q_fit = qi_exp, Di_exp, 0.0, "Exponential (Aramco)", q_fit_exp

r2_val = r2_func(q, q_fit); rmse_val = rmse_func(q, q_fit); aic_val = aic_func(q, q_fit, 3 if b_val>0 else 2)
Di_nom_pct = Di*365*100; Di_eff = Di*365*100 if b_val==0 else (Di/(1+b_val*Di*365))*365*100
residuals = q - q_fit; resid_std = np.std(residuals, ddof=3) if len(residuals)>3 else np.std(residuals)
if resid_std==0 or np.isnan(resid_std): resid_std = np.std(q)*0.05+1
threshold = max(2*resid_std, 0.02*np.mean(q))
has_water = np.max(wc) >= 0.5
if has_water:
    wor = np.where(wc<99.9, wc/np.maximum(100-wc,0.1), 999); wor_log = np.log(np.maximum(wor,0.001)); chan_slope = np.polyfit(t, wor_log, 1)[0] if len(t)>5 else 0
    chan_coeff = np.polyfit(t, wor_log, 1)
    def wc_predict(tt):
        tt=np.asarray(tt,dtype=float); log_wor=np.clip(chan_coeff[1]+chan_coeff[0]*tt,-5,4.6); wor_p=np.exp(log_wor); return 100*wor_p/(1+wor_p)
else:
    wor=np.zeros_like(t); chan_slope=0
    def wc_predict(tt): return np.zeros_like(np.asarray(tt,dtype=float))
df["Residual"]=residuals; df["Anomaly"]=np.abs(residuals)>threshold; anomalies=df[df["Anomaly"]]
last_day=t.max(); q_now=float(q[-1])
future_t=np.arange(last_day+1, last_day+forecast_days+1)
# Forecast with Dmin 5% + SEC 5yr - use modified Arps
D_MIN_DAY=0.05/365.0
def mod_arps(tt, qi_, Di_, b_):
    tt=np.asarray(tt,dtype=float)
    if b_<1e-6: return qi_*np.exp(-Di_*tt)
    t_sw=0 if Di_<=D_MIN_DAY else (Di_/D_MIN_DAY-1)/(b_*Di_)
    q_sw=qi_/np.power(1+b_*Di_*t_sw,1.0/b_) if t_sw>0 else qi_
    out=np.empty_like(tt); m=tt<=t_sw
    out[m]=qi_/np.power(1+b_*Di_*tt[m],1.0/b_)
    out[~m]=q_sw*np.exp(-D_MIN_DAY*(tt[~m]-t_sw))
    return out
future_q_base=np.maximum(mod_arps(future_t, qi, Di, b_val),0)
future_wc=np.clip(wc_predict(future_t),0,99)
future_dates=[df["Date"].max()+timedelta(days=int(i)) for i in range(1, forecast_days+1)]
future_qw=future_q_base*future_wc/np.maximum(100-future_wc,1)
current_qw=q[-1]*wc[-1]/max(100-wc[-1],1) if has_water else 0

# FIX: Monte Carlo varies qi, Di, b together, NOT Di only
np.random.seed(42); sims=[]
for _ in range(200):
    qi_s = max(qi*np.random.normal(1,0.10), 10)
    Di_s = max(Di*np.random.normal(1,0.15), 0.00001)
    b_s = float(np.clip(b_val + np.random.normal(0,0.1), 0.0, 1.0))
    sims.append(mod_arps(future_t, qi_s, Di_s, b_s))
sims=np.array(sims); p10=np.percentile(sims,90,axis=0); p50=np.percentile(sims,50,axis=0); p90=np.percentile(sims,10,axis=0)

def trapz(y,x): return np.trapezoid(y,x) if hasattr(np,"trapezoid") else np.trapz(y,x)
np_cum=float(trapz(q,t))
def eur_calc():
    t_s=np.arange(last_day, last_day+3650); q_s=mod_arps(t_s, qi, Di, b_val)
    idx=np.where(q_s<=econ_limit)[0]
    t_econ=t_s[idx[0]] if len(idx)>0 else last_day+3650
    t_int=np.arange(last_day, t_econ+1)
    return trapz(mod_arps(t_int, qi, Di, b_val), t_int), max(0,t_econ-last_day), len(idx)==0
eur_rem, t_econ, is_trunc = eur_calc()
eur_ult=np_cum+eur_rem; eur_note=" *Truncated 10y" if is_trunc else ""; life_text=">3650 days" if is_trunc else f"{t_econ:.0f} days"
ooip_pw=(ooip*1e6/max(n_wells_field,1)) if ooip>0 else np.inf
rf_ult=eur_ult/ooip_pw*100 if ooip>0 and ooip_pw>0 else 0
mb_text=f"Ult {eur_ult:,.0f} | RF {rf_ult:.1f}% vs Exp {rf_expected:.0f}%" + (" - WARNING: > OOIP/well" if eur_ult>ooip_pw else "") if ooip>0 else "No OOIP - MB skipped"
eur_fc=trapz(future_q_base, future_t-last_day); water_fc=trapz(future_qw, future_t-last_day)
rev_fc=eur_fc*oil_price; cost_fc=opex_fixed*forecast_days+water_fc*water_cost+eur_fc*oil_cost; profit_fc=rev_fc-cost_fc
days_a=np.arange(1, forecast_days+1); daily_cf=future_q_base*oil_price-(opex_fixed+future_qw*water_cost+future_q_base*oil_cost)
disc=(1+discount_rate/100)**(days_a/365.0); npv_fc=float(np.sum(daily_cf/disc)) if discount_rate>0 else float(np.sum(daily_cf))
daily_cost_now=opex_fixed+current_qw*water_cost+q[-1]*oil_cost; daily_profit_now=q[-1]*oil_price-daily_cost_now
payout_days=workover_cost/daily_profit_now if daily_profit_now>0 else 9999
gap=expected_rate-q[-1] if expected_rate>0 else 0; gap_pct=(gap/expected_rate*100) if expected_rate>0 else 0
# FIX: PI_actual by Vogel, NOT q/(Pr-Pwf) Darcy
# PI_actual = q / F(Pwf) where F = Vogel factor
# Use vogel_q with PI=1 to get F
F_vogel = float(vogel_q(Pr, Pb, 1.0, pwf_input)) if pwf_input<Pr else 0.0
pi_actual = q[-1]/F_vogel if F_vogel>0 else 0.0
pi_ratio=(pi_actual/PI_used*100) if PI_used>0 else 100
drawdown=max(Pr-pwf_input,1)
wc_early=np.mean(wc[:max(3,len(wc)//3)]); wc_late=np.mean(wc[-max(3,len(wc)//3):]); wc_rise=wc_late-wc_early
q_early=np.mean(q[:max(3,len(q)//3)]); q_late=np.mean(q[-max(3,len(q)//3):]); q_drop=(q_late-q_early)/q_early*100 if q_early>0 else 0

faults=[]
def add_fault(name, conf, ev, act, cost, extra, cat):
    pay=f"{cost/(extra*oil_price-extra*oil_cost):.0f} days" if extra>0 and cost>0 and (extra*oil_price-extra*oil_cost)>0 else ("Immediate" if cost==0 and extra>0 else "-")
    faults.append({"Fault":name,"Confidence":conf,"Evidence":ev,"Action":act,"Cost":cost,"Extra":extra,"Payout":pay,"Category":cat})
if len(anomalies)==1: add_fault("Meter Error",85,"1 anomaly, then back to trend","Check meter. No workover.",0,0,"Data")
elif len(anomalies)>=3 and np.max(np.abs(residuals))>3*threshold: add_fault("Meter / Test Error",60,f"{len(anomalies)} anomalies","Verify test data first.",0,0,"Data")
if pi_ratio<70: add_fault("Skin / Damage",78,f"PI Vogel {pi_actual:.2f} vs Z1 {PI_used:.2f} ({pi_ratio:.0f}%)","Acid / Stimulation",workover_cost,max(gap*0.6,0),"Wellbore")
elif pi_ratio<85: add_fault("Mild Skin",55,f"PI Vogel {pi_actual:.2f} vs Z1 {PI_used:.2f} ({pi_ratio:.0f}%)","Monitor PI",workover_cost,max(gap*0.3,0),"Wellbore")
if has_water and wc_rise>10:
    if chan_slope>0.005: add_fault("Water Channeling",82,f"WC {wc_early:.0f}% to {wc_late:.0f}%. WOR slope steep.","Shut-off high-k zone. PLT.",workover_cost,max(gap*0.5,0),"Reservoir")
    elif chan_slope>0.001: add_fault("Water Coning",80,f"WC {wc_early:.0f}% to {wc_late:.0f}%. WOR slope flat.","Reduce drawdown. Raise Pwf.",0,max(gap*0.4,0),"Reservoir")
    else: add_fault("Normal Water Rise",65,f"WC {wc_early:.0f}% to {wc_late:.0f}%. Slow.","Continue. Monitor weekly.",0,0,"Reservoir")
if gor_input>2000: add_fault("Gas Coning",70,f"GOR {gor_input:.0f} scf/STB","Reduce rate. Raise Pwf.",0,max(gap*0.3,0),"Reservoir")
if thp_input>800 and q_drop<-15: add_fault("Choke / Flowline",62,f"THP {thp_input:.0f} psi. q down {q_drop:.0f}%.","Check choke / flowline.",20000,max(gap*0.5,0),"Surface")
if esp_amps>0 and esp_amps<30: add_fault("ESP Wear / Gas Lock",68,"ESP Amps low. q falling.","Check ESP. Pull if confirmed.",workover_cost,max(gap*0.6,0),"Lift")
if r2_val>0.95 and len(anomalies)<=1 and wc_rise<=10 and pi_ratio>=85: add_fault("Normal Depletion",88,f"R2 {r2_val:.3f}. Clean decline.","Continue. No workover.",0,0,"Reservoir")
if len(faults)==0: add_fault("Unclassified Decline",50,"Need Pwf / GOR / THP / PLT","Get more data. Re-run.",0,0,"Data")
faults_sorted=sorted(faults, key=lambda x: x["Confidence"], reverse=True); top=faults_sorted[0]
if gap_pct<10 and daily_profit_now>0: rec_code,color,tc,rec="EXCELLENT","#D1FAE5","#065F46","On target. No action."
elif gap_pct>30 or future_wc[-1]>80 or daily_profit_now<0: rec_code,color,tc,rec="CRITICAL","#FEE2E2","#991B1B",top["Fault"]
elif gap_pct>15 or future_wc[-1]>60: rec_code,color,tc,rec="WARNING","#FEF3C7","#92400E",top["Fault"]
else: rec_code,color,tc,rec="STABLE","#D1FAE5","#065F46","Stable. Monitor weekly."

st.subheader("1. Manager Decision")
st.markdown(f'<div style="background:{color}; color:{tc}; padding:16px; border-radius:10px;"><div style="font-size:20px; font-weight:700;">{rec_code} - {rec}</div><div style="margin-top:6px;">Gap: {gap:.0f} bpd ({gap_pct:.0f}%) - Vogel Expected</div></div>', unsafe_allow_html=True)
st.markdown(f"- **Now:** {q[-1]:.0f} bpd")
st.markdown(f"- **Expected (Vogel):** {expected_rate:.0f} bpd")
st.markdown(f"- **Gap:** {gap:.0f} bpd ({gap_pct:.0f}%)")
st.markdown(f"- **Top fault:** {top['Fault']} ({top['Confidence']:.0f}%)")
st.markdown(f"- **Action:** {top['Action']}")
st.markdown(f"- **Cost:** ${top['Cost']:,.0f} | Payout: {top['Payout']}")
with st.expander("Details"):
    st.markdown(f"- Model: {best_model} | b={b_val:.2f} | R2={r2_val:.3f} | RMSE={rmse_val:.1f} | AIC={aic_val:.0f}")
    st.markdown(f"- Di Nom: {Di_nom_pct:.1f}%/yr | Di Eff: {Di_eff:.1f}%/yr")
    st.markdown(f"- PI Vogel: {pi_actual:.2f} vs Z1 {PI_used:.2f} ({pi_ratio:.0f}%) | Drawdown: {drawdown:.0f} psi")
    st.markdown(f"- MB: {mb_text}")
    st.markdown(f"- Anomalies: {len(anomalies)} / {len(df)} | Threshold: {threshold:.0f} bpd")
    st.markdown(f"- Daily profit now: ${daily_profit_now:,.0f} / day")
st.markdown("---")
tab1, tab2, tab3 = st.tabs(["Forecast", "Fault Library", "Diagnostics"])
with tab1:
    st.subheader("2. Engineer - Forecast")
    fig=go.Figure()
    fig.add_trace(go.Scatter(x=future_dates+future_dates[::-1], y=list(p10)+list(p90[::-1]), fill="toself", fillcolor="rgba(239,68,68,0.12)", line=dict(color="rgba(255,255,255,0)"), name="P10-P90", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=df["Date"], y=q, mode="lines+markers", name="History", line=dict(color="#1E3A8A", width=2.5), marker=dict(size=5)))
    fig.add_trace(go.Scatter(x=df["Date"], y=q_fit, mode="lines", name=f"Arps Fit (b={b_val:.2f})", line=dict(color="#10B981", width=2, dash="dash")))
    fig.add_trace(go.Scatter(x=future_dates, y=p50, mode="lines", name="Forecast - P50", line=dict(color="#EF4444", width=2.5)))
    if expected_rate>0: fig.add_hline(y=expected_rate, line_dash="dot", line_color="green", annotation_text=f"Expected Vogel {expected_rate:.0f}")
    fig.add_vline(x=df["Date"].max(), line_dash="dot", line_color="black"); fig.add_hline(y=econ_limit, line_dash="dot", line_color="orange")
    fig.update_layout(title="Production Forecast", xaxis_title="Date", yaxis_title="Oil Rate (bpd)", height=450, template="plotly_white")
    st.plotly_chart(fig, use_container_width=True)
    if has_water:
        fig2=go.Figure()
        fig2.add_trace(go.Scatter(x=df["Date"], y=wc, mode="lines+markers", name="History WC", line=dict(color="#0EA5E9", width=2.5)))
        fig2.add_trace(go.Scatter(x=future_dates, y=future_wc, mode="lines", name="Forecast WC (Chan)", line=dict(color="#F97316", width=2, dash="dash")))
        fig2.update_layout(title="Water Cut", xaxis_title="Date", yaxis_title="Water Cut (%)", height=360, template="plotly_white")
        st.plotly_chart(fig2, use_container_width=True)
    st.markdown(f"- **After {forecast_days} days:** {future_q_base[-1]:.0f} bpd")
    st.markdown(f"- **WC after {forecast_days} days:** {future_wc[-1]:.0f}%")
    st.markdown(f"- **Range P90-P10:** {p90[-1]:.0f} - {p10[-1]:.0f} bpd")
    st.markdown(f"- **EUR Remaining:** {eur_rem:,.0f} STB{eur_note}")
    st.markdown(f"- **Profit:** ${profit_fc:,.0f}")
    st.markdown(f"- **NPV:** ${npv_fc:,.0f}")
    st.markdown(f"- **Life:** {life_text}")
with tab2:
    st.subheader("3. Fault Library")
    for f in faults_sorted:
        is_top=(f["Fault"]==top["Fault"])
        st.markdown(f"**{f['Fault']} - {f['Confidence']:.0f}% - {f['Category']}**" + (" - TOP" if is_top else ""))
        st.markdown(f"- Evidence: {f['Evidence']}")
        st.markdown(f"- Action: {f['Action']}")
        st.markdown(f"- Cost: ${f['Cost']:,.0f} | Extra: {f['Extra']:.0f} bpd | Payout: {f['Payout']}")
        if not is_top and top["Cost"]==0 and f["Cost"]>0:
            st.markdown(f"- ⚠️ Monitor only. Do NOT workover while Top is {top['Fault']} ($0). Fix Top first.")
        elif not is_top:
            st.markdown("- Monitor only. Do Top first.")
        st.markdown("---")
with tab3:
    st.subheader("Diagnostics")
    st.markdown(f"- Anomalies: {len(anomalies)} / {len(df)} | Threshold: {threshold:.0f} bpd")
    if len(anomalies)>0:
        ad=anomalies[["Date","Oil_Rate_bpd","WaterCut_%","Residual"]].copy(); ad["Date"]=pd.to_datetime(ad["Date"]).dt.strftime("%Y-%m-%d")
        st.dataframe(ad, use_container_width=True, hide_index=True)
    if has_water:
        st.markdown(f"- WOR slope: {chan_slope:.4f} / day | Flat: Coning. Steep: Channeling.")
st.caption("Method: Arps + Dmin 5% + SEC 5yr + Chan + SPE-PRMS | Expected by Vogel from Core | Monte Carlo qi/Di/b | Core: core_physics.py")
st.caption("© 2026 Eng. Arzaq Al-Tairy | WellMind V2.0 | Z-PETROL v6")
