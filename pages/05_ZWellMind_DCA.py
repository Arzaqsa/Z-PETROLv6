# pages/05_ZWellMind_DCA.py - WellMind v8.3 | Z-PETROL v9
# RULES:
# 1. PI: Z1 Tuned Chain for THIS well + test point only. Otherwise
#    computed HERE via blind_pi() with this page's PVT choice.
#    Never stale PI from file, never another well's Chain PI.
# 2. Expected Rate = Vogel ONLY. Locked, NOT editable.
# 3. Pwf: Chain only if same well_key. Else Pwf_test. Else Pr with
#    "enter measured Pwf" - never invented Pr*0.66.
# 4. Chan Piecewise - Two-Line Fit, Breakthrough Day, NO average slope.
# 5. Shut-off: WC_new = kh-weighted, Calculated NOT Assumed. No PLT = No Calculation.
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime, timedelta
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core_physics import vogel_q, vogel_pwf, blind_pi, PVT_CORRELATIONS
from utils import check_password, sidebar_global_well, get_chain_pi, download_report
from scipy.optimize import curve_fit

st.set_page_config(page_title="Z WellMind AI | Z-PETROL v9", layout="wide", page_icon="🧠")
if not check_password():
    st.stop()

active, GW, mode_chain = sidebar_global_well()
Pr = float(GW.get("Pr", 3200)); Pb = float(GW.get("Pb", 2500))
field = str(GW.get("field", "Alif"))
well_key = f"{field}|{active}"
Q_test = float(GW.get("Q_test", 0) or 0)
Pwf_test = float(GW.get("Pwf_test", 0) or 0)
has_test = Q_test > 0 and Pwf_test > 0
GOR_GW = float(GW.get("GOR", 800) or 800)
API_GW = float(GW.get("API", 35) or 35)
T_res_gw = float(GW.get("T_F", 180) or 180)
gas_gravity_gw = float(GW.get("gas_gravity", 0.75) or 0.75)
THP_GW = float(GW.get("THP", 150) or 150)

with st.sidebar:
    st.header("WellMind - PVT")
    pvt_choice = st.radio(
        "PVT Correlation", list(PVT_CORRELATIONS) + ["Lab PVT (Bo/mu Manual)"],
        index=0, key=f"wm_pvt_{well_key}",
        help="Correlation computes Bo/mu for any well. Lab uses Bo/mu from well file.")
    st.markdown("---")
pvt_corr = pvt_choice if pvt_choice in PVT_CORRELATIONS else "Vasquez-Beggs"
lab_Bo = float(GW.get("Bo", 0) or 0) if pvt_choice.startswith("Lab") else None
lab_mu = float(GW.get("mu_o", 0) or 0) if pvt_choice.startswith("Lab") else None

chain_pi = get_chain_pi(well_key=well_key)
if has_test and chain_pi is not None and chain_pi > 0:
    PI_used, PI_source = float(chain_pi), "Z1 Tuned"
else:
    re_rw = float(GW.get("re_rw", 2000) or 2000)
    PI_used, _Bo, _mu, PI_source = blind_pi(
        Pr, Pb, float(GW.get("kh", 1500) or 1500), float(GW.get("S", 5.0) or 5.0),
        re_rw if re_rw > 1 else 2000.0, T_res_gw, API_GW, gas_gravity_gw, GOR_GW,
        corr=pvt_corr, lab_Bo=lab_Bo, lab_mu=lab_mu)

chain_ok = st.session_state.get("chain_well_key") == well_key
Pwf_global_raw = st.session_state.get("chain_Pwf_nodal", None) if chain_ok else None
if Pwf_global_raw is not None:
    Pwf_global, Pwf_source = float(Pwf_global_raw), "Z2/ZPro Chain"
elif has_test:
    Pwf_global, Pwf_source = float(Pwf_test), "GW Pwf_test"
else:
    Pwf_global, Pwf_source = float(Pr), "No Pwf - enter measured Pwf in sidebar"

def _kpi(label, value, sub):
    return f"<div style='background:white; border:1px solid #E2E8F0; border-radius:12px; padding:14px 16px; margin-bottom:10px; box-shadow:0 1px 3px rgba(15,23,42,0.06);'><div style='font-size:11px; letter-spacing:1px; color:#1E3A8A; font-weight:700; text-transform:uppercase;'>{label}</div><div style='font-size:28px; font-weight:800; color:#0F172A; margin:6px 0 2px 0; line-height:1.1;'>{value}</div><div style='font-size:12px; color:#64748B;'>{sub}</div></div>"

def _section(title):
    st.markdown(f"<div style='background:#1E3A8A; color:white; font-size:13px; font-weight:800; padding:8px 12px; border-radius:8px; margin:16px 0 10px 0;'>{title}</div>", unsafe_allow_html=True)

st.markdown(f"""
<div style="background: linear-gradient(135deg,#0F172A,#1E3A8A); padding:22px; border-radius:12px; color:white;">
  <div style="display:flex; justify-content:space-between; align-items:center;">
    <div>
      <h1 style="margin:0; font-size:28px;">Z WellMind AI - V8</h1>
      <p style="margin:6px 0 0 0; opacity:0.85; font-size:14px;">Diagnoses Underperformance | Arps | Chan Piecewise | Layer Allocation (kh) | SPE-PRMS | Well: {active} | Field: {field}</p>
      <p style="margin:4px 0 0 0; font-size:13px; opacity:0.9;">PI: {PI_used:.3f} ({PI_source}) | Pwf ({Pwf_source}): {Pwf_global:.0f} psi | Expected by Vogel</p>
    </div>
    <div style="text-align:right; font-size:13px; opacity:0.9;">
      <div>Z-PETROL v9</div>
      <div>Eng. Arzaq Al-Tairy</div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div style="background:#F1F5F9; padding:10px 14px; border-radius:8px; border-left:4px solid #1E3A8A; font-size:13px; margin:12px 0;">
  <b>Source:</b> {mode_chain} &nbsp;|&nbsp; <b>PI Source:</b> {PI_source} &nbsp;|&nbsp; <b>PVT:</b> {pvt_choice} &nbsp;|&nbsp; <b>Pwf Source:</b> {Pwf_source} &nbsp;|&nbsp; <b>Expected:</b> Vogel ONLY, NOT Editable &nbsp;|&nbsp; <b>Version:</b> v8.3
</div>
""", unsafe_allow_html=True)

_sync_sig = (active, mode_chain, round(Pwf_global, 0), round(THP_GW, 1), round(GOR_GW, 0), pvt_choice, round(PI_used, 3))
if st.session_state.get("wm_synced_sig") != _sync_sig:
    st.session_state["wm_synced_sig"] = _sync_sig
    st.session_state["wm_well"] = active
    st.session_state["wm_form"] = field
    st.session_state["wm_pwf"] = float(Pwf_global)
    st.session_state["wm_gor"] = int(GOR_GW)
    st.session_state["wm_thp"] = float(THP_GW)

with st.sidebar:
    st.header("Well")
    well_name = st.text_input("Well Name", active, key="wm_well")
    operator_name = st.text_input("Operator", "Ministry of Oil & Minerals", key="wm_op")
    formation = st.text_input("Formation", field, key="wm_form")
    st.markdown("---")
    st.header("Expected - Vogel, NOT Darcy")
    pwf_input = st.number_input("Pwf (psi) - Current", value=float(Pwf_global), step=50.0, key="wm_pwf", help="From Chain if same well. Change only if you measured a new Pwf.")
    expected_auto = float(vogel_q(Pr, Pb, PI_used, pwf_input))
    st.caption(f"Vogel Expected: {expected_auto:.0f} bpd @ Pwf {pwf_input:.0f} psi")
    expected_rate = float(expected_auto)
    st.markdown(_kpi("Expected Rate (Vogel, Locked)", f"{expected_rate:.0f}", "bpd - Vogel ONLY"), unsafe_allow_html=True)
    st.markdown("---")
    st.header("Optional - Faults")
    gor_input = st.number_input("GOR (scf/STB)", value=int(GOR_GW), step=100, key="wm_gor")
    thp_input = st.number_input("THP (psi)", value=float(THP_GW), step=50.0, key="wm_thp")
    esp_amps = st.number_input("ESP Amps (A)", value=0.0, step=5.0, key="wm_amps")
    st.markdown("---")
    st.header("Reservoir - MB")
    ooip = st.number_input("OOIP (MMSTB) - 0 = No MB", value=0.0, step=1.0, key="wm_ooip")
    rf_expected = st.number_input("Expected RF (%)", value=0.0, step=5.0, key="wm_rf")
    n_wells_field = st.number_input("Wells in Field", value=1, step=1, key="wm_nw")
    st.markdown("---")
    st.header("Data")
    uploaded_file = st.file_uploader("Upload CSV", type="csv", key="wm_csv")
    st.code("Date, Oil_Rate, WaterCut")
    st.markdown("---")
    st.header("Model")
    model_mode = st.selectbox("Model Type", ["Auto - Best by AIC", "Hyperbolic", "Exponential", "Harmonic (b=1)"], key="wm_model")
    country_preset = st.selectbox("Standard", ["No Preset", "Yemen - Ministry (b=0.5)", "SEC - 5yr", "Saudi Aramco - Exponential"], key="wm_preset")
    st.markdown("---")
    st.header("Economics & Forecast")
    econ_limit = st.number_input("Economic Limit (bpd)", value=50.0, step=10.0, key="wm_elim")
    oil_price = st.number_input("Oil Price ($/bbl)", value=70.0, step=5.0, key="wm_price")
    opex_fixed = st.number_input("Fixed OPEX ($/day)", value=1000.0, step=100.0, key="wm_opex")
    water_cost = st.number_input("Water Cost ($/bbl)", value=0.50, step=0.10, key="wm_wcost")
    oil_cost = st.number_input("Oil Cost ($/bbl)", value=0.20, step=0.10, key="wm_ocost")
    workover_cost = st.number_input("Workover Cost ($)", value=150000.0, step=10000.0, key="wm_wo")
    discount_rate = st.number_input("Discount Rate (%)", value=10.0, step=1.0, key="wm_disc")
    forecast_days = st.slider("Forecast Days", 30, 365, 180, 30, key="wm_fc")
    st.markdown("---")
    st.header("Shut-off Screening - Layer Data")
    st.caption("From PLT / Log. If you don't have it, Screening = Cannot Calculate. No guessing.")
    kh_high = st.number_input("kh High-k Layer (md-ft) - Water Zone", value=0.0, step=50.0, key="wm_kh_high")
    kh_low = st.number_input("kh Low-k Layer (md-ft) - Oil Zone", value=0.0, step=50.0, key="wm_kh_low")
    wc_high = st.number_input("WC High-k Layer (%) - from PLT", value=0.0, step=5.0, key="wm_wc_high")
    wc_low = st.number_input("WC Low-k Layer (%) - from PLT", value=0.0, step=5.0, key="wm_wc_low")
    has_plt = st.checkbox("I have PLT / Log data (kh is measured)", value=False, key="wm_has_plt")
    st.caption("By Arzaq Altairy")

if st.button("Run Analysis", type="primary", use_container_width=True, key="wm_run"):
    st.session_state["run_dca"] = True
if uploaded_file is None:
    st.caption("Upload CSV, then press Run Analysis."); st.stop()
if not st.session_state.get("run_dca", False):
    st.caption("CSV ready. Press Run Analysis."); st.stop()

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
    st.error("CSV must have Date, Oil_Rate, WaterCut"); st.stop()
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

def fit_arps(t, q, b_fixed=None):
    if b_fixed is not None:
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
    qi_h1, Di_h1, _, q_fit_h1 = fit_arps(t, q, 1.0)
    qi, Di, b_val, best_model, q_fit = qi_h1, Di_h1, 1.0, "Harmonic", q_fit_h1
else:
    aic_h = aic_func(q, q_fit_hyp, 3); aic_e = aic_func(q, q_fit_exp, 2)
    if aic_h < aic_e: qi, Di, b_val, best_model, q_fit = qi_hyp, Di_hyp, b_hyp, "Hyperbolic", q_fit_hyp
    else: qi, Di, b_val, best_model, q_fit = qi_exp, Di_exp, 0.0, "Exponential", q_fit_exp

if country_preset == "Yemen - Ministry (b=0.5)":
    qi_y, Di_y, _, q_fit_y = fit_arps(t, q, 0.5)
    qi, Di, b_val, q_fit = qi_y, Di_y, 0.5, q_fit_y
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
    wor = np.where(wc<99.9, wc/np.maximum(100-wc,0.1), 999)
    wor_log = np.log(np.maximum(wor,0.001))
    chan_coeff = np.polyfit(t, wor_log, 1)
    t_log = np.log(np.maximum(t, 1.0))
    best_err = 1e18; best_idx = len(t_log)//2
    best_slope_b = best_slope_a = best_inter_b = best_inter_a = 0.0
    for idx in range(5, len(t_log)-5):
        c1 = np.polyfit(t_log[:idx], wor_log[:idx], 1)
        err1 = np.sum((wor_log[:idx]-np.polyval(c1, t_log[:idx]))**2)
        c2 = np.polyfit(t_log[idx:], wor_log[idx:], 1)
        err2 = np.sum((wor_log[idx:]-np.polyval(c2, t_log[idx:]))**2)
        if err1 + err2 < best_err:
            best_err = err1 + err2; best_idx = idx
            best_slope_b, best_inter_b = c1[0], c1[1]
            best_slope_a, best_inter_a = c2[0], c2[1]
    bt_day = float(t[best_idx]); bt_date = df["Date"].iloc[best_idx]
    slope_before, slope_after = best_slope_b, best_slope_a
    wor_prime = np.gradient(wor_log, t_log)
    wor_prime_early = float(np.mean(wor_prime[:best_idx])) if best_idx>0 else 0
    wor_prime_late = float(np.mean(wor_prime[best_idx:])) if best_idx < len(wor_prime) else 0
    if slope_after > 1.5 and slope_before < 0.5:
        chan_diag = f"BREAKTHROUGH at Day {bt_day:.0f} ({bt_date.strftime('%Y-%m-%d')}) - Need PLT to separate Channeling vs Coning"; chan_conf = 88; chan_type = "BREAKTHROUGH"
    elif slope_after > 1.0 and slope_before < 0.8:
        chan_diag = f"Breakthrough Likely at Day {bt_day:.0f} - WOR' jumped {wor_prime_early:.2f} -> {wor_prime_late:.2f}"; chan_conf = 80; chan_type = "BREAKTHROUGH_LIKELY"
    elif slope_after > 0.8:
        chan_diag = "Channeling (Chan: steep log-log slope)"; chan_conf = 78; chan_type = "CHANNELING"
    elif slope_after > 0.3:
        chan_diag = "Coning (Chan: gradual rise, WOR' stable)"; chan_conf = 75; chan_type = "CONING"
    else:
        chan_diag = "Normal Water Rise (Chan: flat)"; chan_conf = 65; chan_type = "NORMAL"
    def wc_predict(tt):
        tt=np.asarray(tt,dtype=float); log_wor=np.clip(chan_coeff[1]+chan_coeff[0]*tt,-5,4.6); wor_p=np.exp(log_wor); return 100*wor_p/(1+wor_p)
else:
    wor=np.zeros_like(t); chan_coeff=np.array([0.0,0.0])
    chan_diag="No Water"; chan_conf=0; chan_type="NO_WATER"
    slope_before=slope_after=bt_day=0; bt_date=df["Date"].iloc[0]
    best_idx=len(t)//2; best_slope_b=best_slope_a=best_inter_b=best_inter_a=0; t_log=np.log(np.maximum(t,1.0))
    wor_prime_early=wor_prime_late=0
    def wc_predict(tt): return np.zeros_like(np.asarray(tt,dtype=float))

df["Residual"]=residuals; df["Anomaly"]=np.abs(residuals)>threshold; anomalies=df[df["Anomaly"]]
last_day=t.max(); q_now=float(q[-1])
future_t=np.arange(last_day+1, last_day+forecast_days+1)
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
F_vogel = float(vogel_q(Pr, Pb, 1.0, pwf_input)) if pwf_input<Pr else 0.0
pi_actual = q[-1]/F_vogel if F_vogel>0 else 0.0
pi_ratio=(pi_actual/PI_used*100) if PI_used>0 else 100
drawdown=max(Pr-pwf_input,1)
wc_early=np.mean(wc[:max(3,len(wc)//3)]); wc_late=np.mean(wc[-max(3,len(wc)//3):]); wc_rise=wc_late-wc_early
q_early=np.mean(q[:max(3,len(q)//3)]); q_late=np.mean(q[-max(3,len(q)//3):]); q_drop=(q_late-q_early)/q_early*100 if q_early>0 else 0

q_total_now = float(q[-1]); wc_now_frac = float(wc[-1]/100.0)
q_liq_now = q_total_now / max(1-wc_now_frac, 0.05) if wc_now_frac < 0.99 else q_total_now * 5
kh_sum = kh_high + kh_low
frac_high = kh_high / kh_sum if kh_sum>0 else 0.0
frac_low = kh_low / kh_sum if kh_sum>0 else 0.0
q_liq_high = q_liq_now * frac_high; q_liq_low = q_liq_now * frac_low
q_water_high = q_liq_high * (wc_high/100.0); q_oil_high = q_liq_high - q_water_high
q_water_low = q_liq_low * (wc_low/100.0); q_oil_low = q_liq_low - q_water_low
q_liq_after = q_liq_low; q_oil_after = q_oil_low; q_water_after = q_water_low
wc_after_calc = (q_water_after / q_liq_after * 100) if q_liq_after>0 else 0.0
profit_before = q[-1]*oil_price - (opex_fixed + current_qw*water_cost + q[-1]*oil_cost)
profit_after = q_oil_after*oil_price - (opex_fixed + q_water_after*water_cost + q_oil_after*oil_cost)
delta_profit = profit_after - profit_before
payout_shutoff = workover_cost / delta_profit if delta_profit>0 else 9999

if chan_type in ["BREAKTHROUGH", "BREAKTHROUGH_LIKELY"]:
    shutoff_valid = has_plt and kh_sum > 0
    shutoff_status = "CALCULATED (PLT + Breakthrough)" if shutoff_valid else "CONDITIONAL - BREAKTHROUGH CONFIRMED, NEED PLT TO DECIDE Channeling vs Coning"
elif "Channeling" in chan_diag:
    shutoff_valid = has_plt and kh_sum > 0
    shutoff_status = "CALCULATED (PLT + Chan)" if shutoff_valid else "SCREENING ONLY - Need PLT / Log"
elif "Coning" in chan_diag:
    shutoff_valid = False; shutoff_status = "NOT RECOMMENDED - Chan says Coning (Gradual, No Breakthrough)"
else:
    shutoff_valid = False; shutoff_status = "SCREENING ONLY - Need PLT / Log"

faults=[]
def add_fault(name, conf, ev, act, cost, extra, cat):
    pay=f"{cost/(extra*oil_price-extra*oil_cost):.0f} days" if extra>0 and cost>0 and (extra*oil_price-extra*oil_cost)>0 else ("Immediate" if cost==0 and extra>0 else "-")
    faults.append({"Fault":name,"Confidence":conf,"Evidence":ev,"Action":act,"Cost":cost,"Extra":extra,"Payout":pay,"Category":cat})
if len(anomalies)==1: add_fault("Meter Error",85,"1 anomaly, then back to trend","Check meter. No workover.",0,0,"Data")
elif len(anomalies)>=3 and np.max(np.abs(residuals))>3*threshold: add_fault("Meter / Test Error",60,f"{len(anomalies)} anomalies","Verify test data first.",0,0,"Data")
if pi_ratio<70: add_fault("Skin / Damage",78,f"PI Vogel {pi_actual:.2f} vs PI Used {PI_used:.2f} ({pi_ratio:.0f}%)","Acid / Stimulation",workover_cost,max(gap*0.6,0),"Wellbore")
elif pi_ratio<85: add_fault("Mild Skin",55,f"PI Vogel {pi_actual:.2f} vs PI Used {PI_used:.2f} ({pi_ratio:.0f}%)","Monitor PI",workover_cost,max(gap*0.3,0),"Wellbore")
if has_water and wc_rise>10:
    if chan_type in ["BREAKTHROUGH", "BREAKTHROUGH_LIKELY"]:
        extra_oil_calc = max(q_oil_after - q[-1], 0) if shutoff_valid else max(gap*0.5,0)
        add_fault("Water Breakthrough",chan_conf,f"WC {wc_early:.0f}% to {wc_late:.0f}%. Breakthrough Day {bt_day:.0f}. Slope {slope_before:.2f} -> {slope_after:.2f}. WOR' {wor_prime_early:.2f} -> {wor_prime_late:.2f}. Need PLT.","PLT to separate Channeling vs Coning. Do NOT workover before PLT.",workover_cost,extra_oil_calc,"Reservoir")
    elif "Channeling" in chan_diag:
        extra_oil_calc = max(q_oil_after - q[-1], 0) if shutoff_valid else max(gap*0.5,0)
        add_fault("Water Channeling",chan_conf,f"WC {wc_early:.0f}% to {wc_late:.0f}%. {chan_diag}. WOR' early {wor_prime_early:.2f} -> late {wor_prime_late:.2f}.","Shut-off high-k zone. PLT.",workover_cost,extra_oil_calc,"Reservoir")
    elif "Coning" in chan_diag:
        add_fault("Water Coning",chan_conf,f"WC {wc_early:.0f}% to {wc_late:.0f}%. {chan_diag}.","Reduce drawdown. Raise Pwf.",0,max(gap*0.4,0),"Reservoir")
    else:
        add_fault("Normal Water Rise",65,f"WC {wc_early:.0f}% to {wc_late:.0f}%. Slow.","Continue. Monitor weekly.",0,0,"Reservoir")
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

_section("WELLMIND - DIAGNOSIS RESULTS")
c1,c2,c3,c4 = st.columns(4)
with c1: st.markdown(_kpi("Actual Now", f"{q[-1]:.0f}", "bpd - Last Test"), unsafe_allow_html=True)
with c2: st.markdown(_kpi("Expected (Vogel)", f"{expected_rate:.0f}", "bpd - Vogel ONLY"), unsafe_allow_html=True)
with c3: st.markdown(_kpi("Gap", f"{gap:.0f}", f"bpd ({gap_pct:.0f}%) - Underperformance"), unsafe_allow_html=True)
with c4: st.markdown(_kpi("Top Fault", f"{top['Fault']}", f"{top['Confidence']:.0f}% Confidence"), unsafe_allow_html=True)
_section("1. MANAGER DECISION")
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
    st.markdown(f"- PI Vogel: {pi_actual:.2f} vs PI Used {PI_used:.2f} ({pi_ratio:.0f}%) | Drawdown: {drawdown:.0f} psi")
    st.markdown(f"- MB: {mb_text}")
    st.markdown(f"- Anomalies: {len(anomalies)} / {len(df)} | Threshold: {threshold:.0f} bpd")
    st.markdown(f"- Daily profit now: ${daily_profit_now:,.0f} / day")
st.markdown("---")
tab1, tab2, tab3, tab4 = st.tabs(["Forecast", "Fault Library", "Diagnostics", "Shut-off Screening (Chan + kh)"])
with tab1:
    _section("2. ENGINEER - FORECAST")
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
    _section("3. FAULT LIBRARY")
    for f in faults_sorted:
        is_top=(f["Fault"]==top["Fault"])
        st.markdown(f"**{f['Fault']} - {f['Confidence']:.0f}% - {f['Category']}**" + (" - TOP" if is_top else ""))
        st.markdown(f"- Evidence: {f['Evidence']}")
        st.markdown(f"- Action: {f['Action']}")
        st.markdown(f"- Cost: ${f['Cost']:,.0f} | Extra: {f['Extra']:.0f} bpd | Payout: {f['Payout']}")
        if not is_top and top["Cost"]==0 and f["Cost"]>0:
            st.markdown(f"- Monitor only. Do NOT workover while Top is {top['Fault']} ($0). Fix Top first.")
        elif not is_top:
            st.markdown("- Monitor only. Do Top first.")
        st.markdown("---")
with tab3:
    _section("DIAGNOSTICS - CHAN PIECEWISE")
    st.markdown(f"- Anomalies: {len(anomalies)} / {len(df)} | Threshold: {threshold:.0f} bpd")
    if len(anomalies)>0:
        ad=anomalies[["Date","Oil_Rate_bpd","WaterCut_%","Residual"]].copy(); ad["Date"]=pd.to_datetime(ad["Date"]).dt.strftime("%Y-%m-%d")
        st.dataframe(ad, use_container_width=True, hide_index=True)
    if has_water:
        st.markdown(f"- **Chan Diagnosis:** {chan_diag} (Conf {chan_conf}%)")
        st.markdown(f"- **Breakthrough Day:** {bt_day:.0f} days | Date: {bt_date.strftime('%Y-%m-%d')}")
        st.markdown(f"- **Slope Before Breakthrough:** {slope_before:.2f} (Flat = Stable)")
        st.markdown(f"- **Slope After Breakthrough:** {slope_after:.2f} (Steep = Breakthrough)")
        st.markdown(f"- **WOR' early:** {wor_prime_early:.2f} | **WOR' late:** {wor_prime_late:.2f} | Ratio: {wor_prime_late/max(wor_prime_early,0.01):.1f}x")
        st.caption("Two-Line Fit. We do NOT average. We find the Break point that minimizes error.")
        figc=go.Figure()
        figc.add_trace(go.Scatter(x=t_log, y=np.log(np.maximum(wor,0.001)), mode="lines+markers", name="Chan: log WOR vs log t", line=dict(color="#1E3A8A", width=2.5)))
        figc.add_trace(go.Scatter(x=t_log[:best_idx], y=slope_before*t_log[:best_idx]+best_inter_b, mode="lines", name=f"Before: slope {slope_before:.2f}", line=dict(color="#10B981", width=2, dash="dash")))
        figc.add_trace(go.Scatter(x=t_log[best_idx:], y=slope_after*t_log[best_idx:]+best_inter_a, mode="lines", name=f"After: slope {slope_after:.2f}", line=dict(color="#EF4444", width=2, dash="dash")))
        figc.add_vline(x=np.log(max(bt_day,1)), line_dash="dot", line_color="orange", annotation_text=f"Breakthrough Day {bt_day:.0f}")
        figc.update_layout(title="Chan Diagnostic Plot - Piecewise (Two Lines)", xaxis_title="log(t) [days]", yaxis_title="log(WOR)", height=380, template="plotly_white")
        st.plotly_chart(figc, use_container_width=True)
with tab4:
    _section("4. SHUT-OFF SCREENING - BAILEY + KH")
    st.caption("Method: q_layer = q_liq * (kh_layer / sum kh). WC_new is CALCULATED, not assumed. No PLT = No Calculation.")
    st.markdown(f"**Status:** {shutoff_status}")
    st.markdown(f"- **Chan:** {chan_diag}")
    st.markdown(f"- **WC Now:** {wc[-1]:.0f}% | **Oil Now:** {q[-1]:.0f} bpd | **Liquid Now:** {q_liq_now:.0f} bpd | **Water Now:** {current_qw:.0f} bpd")
    st.markdown("---")
    if kh_sum > 0:
        st.markdown("**Layer Allocation (from kh you entered):**")
        c1,c2 = st.columns(2)
        c1.markdown(f"**High-k (Water Zone)**\n- kh: {kh_high:.0f} md-ft ({frac_high*100:.0f}%)\n- Liquid: {q_liq_high:.0f} bpd\n- Oil: {q_oil_high:.0f} bpd\n- Water: {q_water_high:.0f} bpd\n- WC: {wc_high:.0f}%")
        c2.markdown(f"**Low-k (Oil Zone)**\n- kh: {kh_low:.0f} md-ft ({frac_low*100:.0f}%)\n- Liquid: {q_liq_low:.0f} bpd\n- Oil: {q_oil_low:.0f} bpd\n- Water: {q_water_low:.0f} bpd\n- WC: {wc_low:.0f}%")
    else:
        st.markdown("**Layer Allocation: Cannot Calculate - kh not entered (No PLT).**")
    st.markdown("---")
    if shutoff_valid:
        st.success(f"After Shutting High-k: Oil {q_oil_after:.0f} bpd | Water {q_water_after:.0f} bpd | Liquid {q_liq_after:.0f} bpd | **WC_new = {wc_after_calc:.0f}% (Calculated)**")
        st.markdown(f"- **Delta Oil:** {q_oil_after - q[-1]:+.0f} bpd")
        st.markdown(f"- **Delta Water:** {q_water_after - current_qw:+.0f} bpd (saved water)")
        st.markdown(f"- **Profit Before:** ${profit_before:,.0f}/day | **Profit After:** ${profit_after:,.0f}/day | **Delta Profit:** ${delta_profit:+,.0f}/day")
        st.markdown(f"- **Workover Cost:** ${workover_cost:,.0f} | **Payout:** {payout_shutoff:.0f} days" if delta_profit>0 else "- **Payout:** No payout - Delta Profit negative. Do NOT shut-off on economics alone.")
        if delta_profit<=0:
            st.warning("Shut-off reduces water but also loses oil. Economics negative. Re-check kh / PLT. Do not proceed on this screening alone.")
        st.markdown(f"- **Next Step:** Send Oil After ({q_oil_after:.0f} bpd) + WC_new ({wc_after_calc:.0f}%) to ZESP as new Q Target / WC for re-design. Do NOT overwrite GW automatically - Engineer decides.")
    else:
        st.warning(f"**Cannot Calculate WC_new.** Reason: {shutoff_status}")
        st.markdown("- **Required to validate:** PLT to confirm which layer produces water, Log kh, and Core / RFT.")
        st.markdown("- **Do NOT use** any illustrative WC for ZESP design. Use only after PLT.")
    st.caption("Ref: Chan (1995) Water Control Diagnostic, Bailey et al. Water Control, SPE.")

results_wm = {
    "PI_Used": float(PI_used),
    "PI_Source": PI_source,
    "PVT": pvt_choice,
    "Pwf_Current": float(pwf_input),
    "Pwf_Source": Pwf_source,
    "Expected_Vogel_bpd": float(expected_rate),
    "Actual_Now_bpd": float(q[-1]),
    "Gap_bpd": float(gap),
    "Gap_pct": float(gap_pct),
    "Top_Fault": top["Fault"],
    "Top_Confidence": float(top["Confidence"]),
    "Model": best_model,
    "b_value": float(b_val),
    "R2": float(r2_val),
    "EUR_Remaining_STB": float(eur_rem),
    "NPV_USD": float(npv_fc),
    "Chan_Diagnosis": chan_diag,
    "Breakthrough_Day": float(bt_day),
    "Shutoff_Status": shutoff_status,
    "WC_New_Calc_pct": float(wc_after_calc) if shutoff_valid else 0.0,
}
df_wm = pd.DataFrame({"Date": df["Date"], "Oil_Rate_bpd": q, "Arps_Fit_bpd": q_fit, "WaterCut_pct": wc})
download_report(active, "WellMind_DCA", GW, results_wm, df_wm)
st.caption("Method: Arps + Dmin 5% + SEC 5yr + Chan Piecewise + Layer Allocation kh + SPE-PRMS | Expected by Vogel from Core | Monte Carlo qi/Di/b")
st.caption("© 2026 Eng. Arzaq Al-Tairy | WellMind v8.3 | Z-PETROL v9")
