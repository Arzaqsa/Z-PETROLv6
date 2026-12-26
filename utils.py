# utils.py - Z-PETROL v8.12 FINAL - LOCKED | Sidebar + Auth + Global Well + Chain
# CLEAN RULES:
# 1. No reports.py. Single report = download_report() here.
# 2. Input table = TRUE inputs only. No Bo / mu / PI in Input.
# 3. download_report() = Display only. It NEVER calculates PI. It reads results_dict.
# 4. PI priority: PI_Tuned > PI_Used > PI. Never first key starting with "pi".
# 5. Chart = PROSPER-Style, Y inverted (0 top, Pr bottom). PVT in 1.5 section. Diagnosis in section 4.
# 6. v8.1 FIX: _fmt -> PI = 3 decimals, Q/AOF/Qb = 0 decimals, Skin = 2 decimals, Efficiency = 1 decimal. Live = Report.
# 7. v8.1 FIX: Sidebar caption PI = 3 decimals (was 2 decimals).
# 8. v8.0 FIX: Tuning_Status mapped. Chart accepts Q-first df_curve [Q, Pwf].
# 9. v8.2 FIX: _lookup for Z2 keys: pifromz1, tubingid, pwhthp, pisource, nodalstatus. Z2 chart title = Nodal - IPR vs VLP.
#    Z2 Operating Point now shown in report chart (was Test only). Z2 IPR label = IPR (Vogel). Z1 unchanged.
# 10. v8.3 FIX: Same Z2 report fixes applied to ZPro: chart title = Nodal - IPR vs VLP, IPR label = IPR (Vogel).
#     Gap_to_Test mapped: unit STB/D, 0 decimals. Z1 / Z2 unchanged.
# 11. v8.4 FIX: ZESP report: chart title = ESP - Pump Curve - Head vs Rate, label = Pump Curve (Approx),
#     Y-axis = Head (ft), Pb line + Test point suppressed (they are pressure, not Head).
#     Results title = 2. RESULTS - ESP Design. Z1 / Z2 / ZPro unchanged.
# 12. v8.5 FIX: PIP was formatted as PI (3 decimals) because "pi" in "pip" -> 2027.000. Now PIP = 0 decimals, psi.
#     _lookup: PIP unit = psi, NOT bpd/psi. Same substring bug fixed.
#     ZESP chart Y-axis NO LONGER inverted: 0 at bottom, max at top. Z1/Z2/ZPro IPR charts stay inverted (PROSPER).
#     ZESP + Z1 / Z2 / ZPro unchanged otherwise. ZESP v8 LOCKED.
# 13. v8.6 FIX: WellMind report: Results title = 2. RESULTS - WellMind DCA (was Darcy PI + Vogel IPR).
#     _fmt: >=100 = 0 decimals (was 1 decimal -> 379.0, 800.0, 150.0). Now Actual=379, GOR=800, Breakthrough=150.
#     _lookup: WellMind keys mapped - Actual/Expected/Gap=STB/D, Gap pct=%, Breakthrough=days, PI Used = Z1 Tuned or GW Manual.
#     WellMind chart SKIPPED in report (time-based, NOT IPR). App chart is correct. Z1/Z2/ZPro/ZESP unchanged.
# 14. v8.7 FIX: FieldSense report: Title = FieldSense - Field Monitoring (was Workover Economics).
#     Results title = 2. RESULTS - FieldSense Monitoring (was Darcy PI + Vogel IPR).
#     _lookup: FieldSense keys mapped - Q Live/Q Expected/Gap=STB/D, Gap pct=%, PI Live, Skin Live, Ps, GFR.
#     _skin_live priority += skintunedz1, skinlive -> footer Skin: 2.20 (Tuned), NOT 5.0 (Initial).
#     Chart title = FieldSense - Live vs Vogel, label = Expected Vogel.
#     Diagnosis section filled from Status when FieldSense sends no diagnosis. Z1/Z2/ZPro/ZESP/WellMind unchanged.
# 15. v8.8 FIX: ZAssistant report: Title = ZAssistant - AI Assistant v8 (was generic ZAssistant - Professional Report).
#     Results title = 2. RESULTS - ZAssistant Summary (was Darcy PI + Vogel IPR).
#     _lookup: ZAssistant keys mapped - Q Nodal/Pwf Nodal/Q Vogel/Gap Test=STB/D/psi/%, AI Engine/Model=-.
#     ZAssistant chart SKIPPED in report (summary row, NOT IPR). Z1/Z2/ZPro/ZESP/WellMind/FieldSense unchanged.
# 16. v8.9 FIX: Z2/ZPro report chart labels ONLY - Test label above, Operating label below, Pb label shifted if close.
#     No calculation, no IPR, no VLP, no Z1/Z2/ZPro/ZESP/WellMind/FieldSense/ZAssistant logic changed. Z2 code untouched.
# 17. v8.10 FIX: ZESP report chart ONLY - Operating Point (Q Design, TDH) + TDH horizontal line now drawn from results.
#     Reads Q_Design_bpd + TDH_ft that ZESP already sends. No ZESP calculation changed. Z1/Z2/ZPro/WellMind/FieldSense/ZAssistant unchanged.
# 18. v8.11 FIX: ZESP report chart ONLY - Cut flat tail (display only). Truncate curve at first point reaching min Head.
#     Cause: ZESP _pump_factor = max(0.2, ...) creates non-physical horizontal tail. No ZESP calc, no TDH/Stages changed.
#     Z1/Z2/ZPro/WellMind/FieldSense/ZAssistant unchanged. Label untouched.
# 19. v8.12 FIX: Added "Pwf_test" key alongside "Pwf" in Single/Excel/Manual GW. No key removed, no calc changed.
import streamlit as st
import pandas as pd

DEFAULT_PASSWORD = "zpetrol2026"

def _get_password():
    try:
        return st.secrets.get("APP_PASSWORD", DEFAULT_PASSWORD)
    except Exception:
        return DEFAULT_PASSWORD

def check_password():
    if st.session_state.get("auth", False) or st.session_state.get("password_correct", False):
        st.session_state["auth"] = True
        st.session_state["password_correct"] = True
        return True
    st.markdown("""
    <style>
        header[data-testid="stHeader"] { display: none !important; }
        footer { visibility: hidden !important; }
        [data-testid="stToolbar"] { display: none !important; }
        [data-testid="stDecoration"] { display: none !important; }
        [data-testid="stStatusWidget"] { display: none !important; }
        [data-testid="collapsedControl"] { display: none !important; }
        .main .block-container { padding-top: 12px !important; padding-bottom: 12px !important; max-width: 520px !important; }
        .stTextInput input { border-radius: 10px !important; border: 1.5px solid #CBD5E1 !important; padding: 12px 14px !important; font-size: 16px !important; }
        .stTextInput input:focus { border-color: #1E3A8A !important; box-shadow: 0 0 0 3px rgba(30,58,138,0.15) !important; }
        .stButton button { border-radius: 10px !important; font-weight: 700 !important; font-size: 16px !important; padding: 12px !important; }
    </style>
    """, unsafe_allow_html=True)
    st.markdown("""
    <div style="background: linear-gradient(135deg,#0F172A 0%,#1E3A8A 55%,#2563EB 100%); padding:28px 24px 22px 24px; border-radius:16px 16px 0 0; color:white; text-align:center; box-shadow: 0 12px 32px rgba(15,23,42,0.30); margin-top: 18px;">
      <div style="font-size:12px; letter-spacing:2.5px; opacity:0.75; font-weight:700;">MINISTRY OF OIL & MINERALS • YEMEN</div>
      <div style="font-size:52px; margin: 10px 0 0 0;">🛢️</div>
      <h1 style="margin:4px 0 0 0; font-size:34px; line-height:1.1;">Z-PETROL <span style="color:#FBBF24;">v8</span></h1>
      <p style="margin:8px 0 0 0; opacity:0.88; font-size:14.5px;">Nodal • IPR • ESP • DCA • Monitoring</p>
      <div style="margin-top:14px; display:inline-block; background:rgba(255,255,255,0.14); padding:5px 12px; border-radius:20px; font-size:12.5px;">● Secure Access • Eng. Arzaq Al-Tairy</div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("""
    <div style="background:white; border:1.5px solid #E2E8F0; border-top:none; border-radius:0 0 16px 16px; padding:20px 20px 16px 20px; box-shadow: 0 8px 24px rgba(15,23,42,0.08);">
      <div style="font-size:16px; font-weight:700; color:#0F172A; margin-bottom:2px;">Welcome back</div>
      <div style="font-size:13.5px; color:#64748B; margin-bottom:14px;">Enter your password to continue to your wells.</div>
    """, unsafe_allow_html=True)
    pw = st.text_input("Password", type="password", key="login_pw", placeholder="Enter password", label_visibility="collapsed")
    c1, c2 = st.columns([1, 1])
    with c1:
        login = st.button("Login →", type="primary", use_container_width=True, key="login_btn")
    with c2:
        st.markdown('<div style="font-size:12.5px; color:#94A3B8; padding-top:10px; text-align:right;">v8.12.0 • 2026</div>', unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)
    st.markdown("""
    <div style="text-align:center; margin-top:16px; font-size:12.5px; color:#94A3B8; line-height:1.6;">
      © 2026 Eng. Arzaq Al-Tairy | Ministry of Oil & Minerals<br/>
      Z1 → Z2 → ZPro → ZESP → WellMind → FieldSense
    </div>
    """, unsafe_allow_html=True)
    if login:
        if pw == _get_password():
            st.session_state["auth"] = True
            st.session_state["password_correct"] = True
            st.rerun()
        else:
            st.error("Incorrect password. Please try again.")
            return False
    return False

def check_password_styled():
    return check_password()

def get_chain_pi():
    return st.session_state.get("chain_PI", None)

def set_chain_pi(pi_value, source="Z1"):
    if pi_value is not None and pi_value > 0:
        st.session_state["chain_PI"] = float(pi_value)
        st.session_state["chain_PI_source"] = source

def get_chain_value(key, default=None):
    return st.session_state.get(key, default)

def set_chain_value(key, value):
    st.session_state[key] = value

def clear_chain():
    for k in ["chain_PI", "chain_PI_source", "chain_S", "chain_AOF", "chain_Q_nodal", "chain_Pwf_nodal", "chain_VLP_Pwh"]:
        if k in st.session_state:
            del st.session_state[k]

def get_template_df():
    return pd.DataFrame([{
        "Well": "W-01", "Field": "Alif",
        "Pr": 3200, "Pb": 2500, "Q_test": 1200, "Pwf_test": 2100,
        "GOR": 800, "API": 35, "WC": 20, "Depth": 8000,
        "kh": 1500, "Skin": 5.0, "PI": 2.5,
        "Bo": 1.25, "mu_o": 1.2, "re_rw": 2000, "T_F": 180, "gas_gravity": 0.75,
        "Tubing_ID": 2.875, "THP": 150
    }])

def sidebar_global_well():
    try:
        from core_physics import validate_well_inputs, get_model_recommendation
    except Exception:
        validate_well_inputs = None
        get_model_recommendation = None
    with st.sidebar:
        st.markdown("### Z-PETROL v8")
        st.caption("Global Well Library")
        mode_chain = st.radio("Well Mode", ["Global Well (Excel / Manual)", "Single Mode (Per-App Input)"], index=0, key="well_mode", help="Global: One well feeds all apps. Single: Each app has its own inputs.")
        st.markdown("---")
        if mode_chain.startswith("Single"):
            st.info("Single Mode: Each page uses its own inputs. Global Well is ignored.")
            GW = {"field": "Alif", "Pr": 3200.0, "Pb": 2500.0, "Q_test": 1200.0, "Pwf": 2100.0, "Pwf_test": 2100.0, "GOR": 800.0, "API": 35.0, "WC": 20.0, "Depth": 8000.0, "kh": 1500.0, "PI": 2.5, "PI_manual": 2.5, "S": 5.0, "Bo": 1.25, "mu_o": 1.2, "re_rw": 2000.0, "T_F": 180.0, "gas_gravity": 0.75, "Tubing_ID": 2.875, "THP": 150.0}
            return "W-01 (Single)", GW, "Single"
        st.markdown("**1. Upload Well Library (Optional)**")
        uploaded = st.file_uploader("Upload Excel / CSV", type=["xlsx", "csv"], key="lib_upload")
        df_lib = None
        if uploaded is not None:
            try:
                if uploaded.name.endswith(".csv"):
                    df_lib = pd.read_csv(uploaded)
                else:
                    df_lib = pd.read_excel(uploaded)
                df_lib.columns = [str(c).strip() for c in df_lib.columns]
                st.success(f"Loaded {len(df_lib)} well(s)")
            except Exception as e:
                st.error(f"Excel Error: {e}")
        tmpl = get_template_df()
        st.download_button("Download Excel Template", data=tmpl.to_csv(index=False).encode("utf-8"), file_name="ZPETROL_Well_Template.csv", mime="text/csv", use_container_width=True)
        st.markdown("---")
        st.markdown("**2. Manual Input - Common Well Data**")
        st.caption("Common inputs only. App-specific inputs stay in each page. No hard limits - warnings only.")
        well_manual = st.text_input("Well Name", value="W-01", key="man_well")
        field_manual = st.text_input("Field", value="Alif", key="man_field")
        c1, c2 = st.columns(2)
        Pr_m = c1.number_input("Pr (psi)", value=3200.0, step=50.0, key="man_Pr")
        Pb_m = c2.number_input("Pb (psi)", value=2500.0, step=50.0, key="man_Pb")
        c1, c2 = st.columns(2)
        Qtest_m = c1.number_input("Q_test (bpd)", value=1200.0, step=50.0, key="man_Q")
        Pwf_m = c2.number_input("Pwf Test (psi)", value=2100.0, step=50.0, key="man_Pwf")
        c1, c2 = st.columns(2)
        GOR_m = c1.number_input("GOR (scf/stb)", value=800.0, step=50.0, key="man_GOR")
        API_m = c2.number_input("API", value=35.0, step=1.0, key="man_API")
        c1, c2 = st.columns(2)
        WC_m = c1.number_input("WC (%)", value=20.0, step=5.0, key="man_WC")
        Depth_m = c2.number_input("Depth (ft)", value=8000.0, step=100.0, key="man_Depth")
        with st.expander("PVT & Reservoir - Advanced"):
            c1, c2 = st.columns(2)
            kh_m = c1.number_input("kh (md-ft)", value=1500.0, step=100.0, key="man_kh")
            S_m = c2.number_input("Skin S (Initial)", value=5.0, step=0.5, key="man_S")
            c1, c2 = st.columns(2)
            Bo_m = c1.number_input("Bo", value=1.25, step=0.01, key="man_Bo")
            mu_m = c2.number_input("mu_o (cp)", value=1.2, step=0.1, key="man_mu")
            c1, c2 = st.columns(2)
            re_rw_m = c1.number_input("re/rw", value=2000.0, step=100.0, key="man_re_rw")
            T_m = c2.number_input("T (F)", value=180.0, step=5.0, key="man_T")
            gas_grav_m = st.number_input("Gas Gravity", value=0.75, step=0.01, key="man_gas_grav")
            PI_manual_m = st.number_input("PI Initial (bpd/psi) - Overridden by Z1 Tuning", value=2.5, step=0.1, key="man_PI")
        use_manual = st.checkbox("Use Manual Input", value=True, key="use_manual")
        st.markdown("---")
        if validate_well_inputs is not None:
            for level, msg in validate_well_inputs(Pr_m, Pb_m, Qtest_m, Pwf_m, GOR_m, API_m, WC_m, Depth_m):
                if level == "ERROR":
                    st.error(msg)
                elif level == "WARNING":
                    st.warning(msg)
        if get_model_recommendation is not None:
            st.info(f"Model: {get_model_recommendation(Pr_m, Pb_m)}")
        chain_pi = get_chain_pi()
        if chain_pi is not None:
            st.success(f"Chain PI (from {st.session_state.get('chain_PI_source','Z1')}): {chain_pi:.3f} bpd/psi")
            st.caption("Z1 Tuning overrides Manual PI for Z2 / ZPro / ZESP.")
            effective_PI = chain_pi
            if st.button("Clear Chain PI - Use Manual", key="clear_chain_btn"):
                clear_chain()
                st.rerun()
        else:
            effective_PI = float(PI_manual_m)
            st.caption(f"PI (Manual, no tuning yet): {effective_PI:.3f}")
        if df_lib is not None and len(df_lib) > 0 and not use_manual:
            well_col = None
            for c in df_lib.columns:
                if c.lower() in ["well", "well_name", "wellname"]:
                    well_col = c
                    break
            if well_col is None:
                well_col = df_lib.columns[0]
            wells = df_lib[well_col].astype(str).tolist()
            active = st.selectbox("Select Well", wells, key="sel_well_excel")
            row = df_lib[df_lib[well_col].astype(str) == active].iloc[0]
            def get(col_list, default):
                for col in col_list:
                    if col in df_lib.columns:
                        try:
                            v = float(row[col])
                            if pd.notna(v):
                                return v
                        except Exception:
                            pass
                return default
            GW = {"field": str(row.get("Field", row.get("field", "Alif"))), "Pr": get(["Pr", "pr", "Pres"], Pr_m), "Pb": get(["Pb", "pb", "Pbp"], Pb_m), "Q_test": get(["Q_test", "Qtest", "Qo", "Oil_Rate"], Qtest_m), "Pwf": get(["Pwf", "pwf", "Pwf_test"], Pwf_m), "Pwf_test": get(["Pwf_test", "Pwf", "pwf"], Pwf_m), "GOR": get(["GOR", "gor"], GOR_m), "API": get(["API", "api"], API_m), "WC": get(["WC", "wc", "WaterCut"], WC_m), "Depth": get(["Depth", "depth"], Depth_m), "kh": get(["kh", "KH"], kh_m), "PI": float(effective_PI), "PI_manual": float(PI_manual_m), "S": get(["S", "Skin", "skin"], S_m), "Bo": get(["Bo", "bo"], Bo_m), "mu_o": get(["mu_o", "mu"], mu_m), "re_rw": get(["re_rw", "re/rw"], re_rw_m), "T_F": get(["T_F", "T", "Temp"], T_m), "gas_gravity": get(["gas_gravity", "GasGravity"], gas_grav_m), "Tubing_ID": get(["Tubing_ID", "Tubing"], 2.875), "THP": get(["THP", "thp"], 150.0)}
            mode_chain = "Global-Excel"
        else:
            active = well_manual
            GW = {"field": field_manual, "Pr": float(Pr_m), "Pb": float(Pb_m), "Q_test": float(Qtest_m), "Pwf": float(Pwf_m), "Pwf_test": float(Pwf_m), "GOR": float(GOR_m), "API": float(API_m), "WC": float(WC_m), "Depth": float(Depth_m), "kh": float(kh_m), "PI": float(effective_PI), "PI_manual": float(PI_manual_m), "S": float(S_m), "Bo": float(Bo_m), "mu_o": float(mu_m), "re_rw": float(re_rw_m), "T_F": float(T_m), "gas_gravity": float(gas_grav_m), "Tubing_ID": 2.875, "THP": 150.0}
            mode_chain = "Global-Manual"
        st.success(f"Active: {active} | {mode_chain}")
        st.caption(f"Pr {GW['Pr']:.0f} | Q_test {GW['Q_test']:.0f} | PI {GW['PI']:.3f} | Pb {GW['Pb']:.0f}")
    return active, GW, mode_chain

def download_report(well_name, page_name, GW, results_dict, df_curve, diagnosis=None):
    from datetime import datetime
    import html as _html
    import math as _math
    results_dict = results_dict or {}

    def _norm(k):
        return str(k).lower().replace(" ", "").replace("_", "").replace("-", "")

    def _find_by_priority(priority_list):
        norm_map = {_norm(k): k for k in results_dict.keys()}
        for want in priority_list:
            if want in norm_map:
                try:
                    return float(results_dict[norm_map[want]])
                except Exception:
                    return results_dict[norm_map[want]]
        return None

    def _get_by_norm(want):
        for k, v in results_dict.items():
            if _norm(k) == want:
                return v
        return None

    _pi_live = _find_by_priority(["pituned", "piused", "pifromz1", "pi"])
    _skin_live = _find_by_priority(["skintuned", "skintunedz1", "skinlive", "skintunedfromtest", "skin"])
    _t_live = _find_by_priority(["tresf", "tres", "t"])

    PVT_KEYS = {"bo", "boatpwf", "boatpwftest", "muo", "muoatpwf", "muoatpwftest", "mu", "muatpwftest", "rs", "rsatpwf", "rsatpwftest", "z", "zatpwf", "zatpwftest", "zfactor", "bg", "bgatpwf"}
    DIAG_KEYS = {"status", "severity", "diagnosis", "action", "recommendation", "gashandling", "anomaly"}
    pvt_items = []
    result_items = []
    diag_items = {}
    for k, v in results_dict.items():
        nk = _norm(k)
        if nk in DIAG_KEYS:
            diag_items[nk] = v
        elif nk in PVT_KEYS:
            pvt_items.append((k, v))
        elif nk in ("rerw", "rerw2000", "re/rw"):
            continue
        else:
            result_items.append((k, v))
    if isinstance(diagnosis, dict):
        for k, v in diagnosis.items():
            diag_items[_norm(k)] = v

    _norm_keys = [_norm(k) for k, _ in result_items]
    if "flowregime" in _norm_keys and "regime" in _norm_keys:
        result_items = [(k, v) for k, v in result_items if _norm(k) != "regime"]
        # utils.py - Z-PETROL v8.12 FINAL - LOCKED | Sidebar + Auth + Global Well + Chain
# CLEAN RULES:
# 1. No reports.py. Single report = download_report() here.
# 2. Input table = TRUE inputs only. No Bo / mu / PI in Input.
# 3. download_report() = Display only. It NEVER calculates PI. It reads results_dict.
# 4. PI priority: PI_Tuned > PI_Used > PI. Never first key starting with "pi".
# 5. Chart = PROSPER-Style, Y inverted (0 top, Pr bottom). PVT in 1.5 section. Diagnosis in section 4.
# 6. v8.1 FIX: _fmt -> PI = 3 decimals, Q/AOF/Qb = 0 decimals, Skin = 2 decimals, Efficiency = 1 decimal. Live = Report.
# 7. v8.1 FIX: Sidebar caption PI = 3 decimals (was 2 decimals).
# 8. v8.0 FIX: Tuning_Status mapped. Chart accepts Q-first df_curve [Q, Pwf].
# 9. v8.2 FIX: _lookup for Z2 keys: pifromz1, tubingid, pwhthp, pisource, nodalstatus. Z2 chart title = Nodal - IPR vs VLP.
#    Z2 Operating Point now shown in report chart (was Test only). Z2 IPR label = IPR (Vogel). Z1 unchanged.
# 10. v8.3 FIX: Same Z2 report fixes applied to ZPro: chart title = Nodal - IPR vs VLP, IPR label = IPR (Vogel).
#     Gap_to_Test mapped: unit STB/D, 0 decimals. Z1 / Z2 unchanged.
# 11. v8.4 FIX: ZESP report: chart title = ESP - Pump Curve - Head vs Rate, label = Pump Curve (Approx),
#     Y-axis = Head (ft), Pb line + Test point suppressed (they are pressure, not Head).
#     Results title = 2. RESULTS - ESP Design. Z1 / Z2 / ZPro unchanged.
# 12. v8.5 FIX: PIP was formatted as PI (3 decimals) because "pi" in "pip" -> 2027.000. Now PIP = 0 decimals, psi.
#     _lookup: PIP unit = psi, NOT bpd/psi. Same substring bug fixed.
#     ZESP chart Y-axis NO LONGER inverted: 0 at bottom, max at top. Z1/Z2/ZPro IPR charts stay inverted (PROSPER).
#     ZESP + Z1 / Z2 / ZPro unchanged otherwise. ZESP v8 LOCKED.
# 13. v8.6 FIX: WellMind report: Results title = 2. RESULTS - WellMind DCA (was Darcy PI + Vogel IPR).
#     _fmt: >=100 = 0 decimals (was 1 decimal -> 379.0, 800.0, 150.0). Now Actual=379, GOR=800, Breakthrough=150.
#     _lookup: WellMind keys mapped - Actual/Expected/Gap=STB/D, Gap pct=%, Breakthrough=days, PI Used = Z1 Tuned or GW Manual.
#     WellMind chart SKIPPED in report (time-based, NOT IPR). App chart is correct. Z1/Z2/ZPro/ZESP unchanged.
# 14. v8.7 FIX: FieldSense report: Title = FieldSense - Field Monitoring (was Workover Economics).
#     Results title = 2. RESULTS - FieldSense Monitoring (was Darcy PI + Vogel IPR).
#     _lookup: FieldSense keys mapped - Q Live/Q Expected/Gap=STB/D, Gap pct=%, PI Live, Skin Live, Ps, GFR.
#     _skin_live priority += skintunedz1, skinlive -> footer Skin: 2.20 (Tuned), NOT 5.0 (Initial).
#     Chart title = FieldSense - Live vs Vogel, label = Expected Vogel.
#     Diagnosis section filled from Status when FieldSense sends no diagnosis. Z1/Z2/ZPro/ZESP/WellMind unchanged.
# 15. v8.8 FIX: ZAssistant report: Title = ZAssistant - AI Assistant v8 (was generic ZAssistant - Professional Report).
#     Results title = 2. RESULTS - ZAssistant Summary (was Darcy PI + Vogel IPR).
#     _lookup: ZAssistant keys mapped - Q Nodal/Pwf Nodal/Q Vogel/Gap Test=STB/D/psi/%, AI Engine/Model=-.
#     ZAssistant chart SKIPPED in report (summary row, NOT IPR). Z1/Z2/ZPro/ZESP/WellMind/FieldSense unchanged.
# 16. v8.9 FIX: Z2/ZPro report chart labels ONLY - Test label above, Operating label below, Pb label shifted if close.
#     No calculation, no IPR, no VLP, no Z1/Z2/ZPro/ZESP/WellMind/FieldSense/ZAssistant logic changed. Z2 code untouched.
# 17. v8.10 FIX: ZESP report chart ONLY - Operating Point (Q Design, TDH) + TDH horizontal line now drawn from results.
#     Reads Q_Design_bpd + TDH_ft that ZESP already sends. No ZESP calculation changed. Z1/Z2/ZPro/WellMind/FieldSense/ZAssistant unchanged.
# 18. v8.11 FIX: ZESP report chart ONLY - Cut flat tail (display only). Truncate curve at first point reaching min Head.
#     Cause: ZESP _pump_factor = max(0.2, ...) creates non-physical horizontal tail. No ZESP calc, no TDH/Stages changed.
#     Z1/Z2/ZPro/WellMind/FieldSense/ZAssistant unchanged. Label untouched.
# 19. v8.12 FIX: Added "Pwf_test" key alongside "Pwf" in Single/Excel/Manual GW. No key removed, no calc changed.
import streamlit as st
import pandas as pd

DEFAULT_PASSWORD = "zpetrol2026"

def _get_password():
    try:
        return st.secrets.get("APP_PASSWORD", DEFAULT_PASSWORD)
    except Exception:
        return DEFAULT_PASSWORD

def check_password():
    if st.session_state.get("auth", False) or st.session_state.get("password_correct", False):
        st.session_state["auth"] = True
        st.session_state["password_correct"] = True
        return True
    st.markdown("""
    <style>
        header[data-testid="stHeader"] { display: none !important; }
        footer { visibility: hidden !important; }
        [data-testid="stToolbar"] { display: none !important; }
        [data-testid="stDecoration"] { display: none !important; }
        [data-testid="stStatusWidget"] { display: none !important; }
        [data-testid="collapsedControl"] { display: none !important; }
        .main .block-container { padding-top: 12px !important; padding-bottom: 12px !important; max-width: 520px !important; }
        .stTextInput input { border-radius: 10px !important; border: 1.5px solid #CBD5E1 !important; padding: 12px 14px !important; font-size: 16px !important; }
        .stTextInput input:focus { border-color: #1E3A8A !important; box-shadow: 0 0 0 3px rgba(30,58,138,0.15) !important; }
        .stButton button { border-radius: 10px !important; font-weight: 700 !important; font-size: 16px !important; padding: 12px !important; }
    </style>
    """, unsafe_allow_html=True)
    st.markdown("""
    <div style="background: linear-gradient(135deg,#0F172A 0%,#1E3A8A 55%,#2563EB 100%); padding:28px 24px 22px 24px; border-radius:16px 16px 0 0; color:white; text-align:center; box-shadow: 0 12px 32px rgba(15,23,42,0.30); margin-top: 18px;">
      <div style="font-size:12px; letter-spacing:2.5px; opacity:0.75; font-weight:700;">MINISTRY OF OIL & MINERALS • YEMEN</div>
      <div style="font-size:52px; margin: 10px 0 0 0;">🛢️</div>
      <h1 style="margin:4px 0 0 0; font-size:34px; line-height:1.1;">Z-PETROL <span style="color:#FBBF24;">v8</span></h1>
      <p style="margin:8px 0 0 0; opacity:0.88; font-size:14.5px;">Nodal • IPR • ESP • DCA • Monitoring</p>
      <div style="margin-top:14px; display:inline-block; background:rgba(255,255,255,0.14); padding:5px 12px; border-radius:20px; font-size:12.5px;">● Secure Access • Eng. Arzaq Al-Tairy</div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("""
    <div style="background:white; border:1.5px solid #E2E8F0; border-top:none; border-radius:0 0 16px 16px; padding:20px 20px 16px 20px; box-shadow: 0 8px 24px rgba(15,23,42,0.08);">
      <div style="font-size:16px; font-weight:700; color:#0F172A; margin-bottom:2px;">Welcome back</div>
      <div style="font-size:13.5px; color:#64748B; margin-bottom:14px;">Enter your password to continue to your wells.</div>
    """, unsafe_allow_html=True)
    pw = st.text_input("Password", type="password", key="login_pw", placeholder="Enter password", label_visibility="collapsed")
    c1, c2 = st.columns([1, 1])
    with c1:
        login = st.button("Login →", type="primary", use_container_width=True, key="login_btn")
    with c2:
        st.markdown('<div style="font-size:12.5px; color:#94A3B8; padding-top:10px; text-align:right;">v8.12.0 • 2026</div>', unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)
    st.markdown("""
    <div style="text-align:center; margin-top:16px; font-size:12.5px; color:#94A3B8; line-height:1.6;">
      © 2026 Eng. Arzaq Al-Tairy | Ministry of Oil & Minerals<br/>
      Z1 → Z2 → ZPro → ZESP → WellMind → FieldSense
    </div>
    """, unsafe_allow_html=True)
    if login:
        if pw == _get_password():
            st.session_state["auth"] = True
            st.session_state["password_correct"] = True
            st.rerun()
        else:
            st.error("Incorrect password. Please try again.")
            return False
    return False

def check_password_styled():
    return check_password()

def get_chain_pi():
    return st.session_state.get("chain_PI", None)

def set_chain_pi(pi_value, source="Z1"):
    if pi_value is not None and pi_value > 0:
        st.session_state["chain_PI"] = float(pi_value)
        st.session_state["chain_PI_source"] = source

def get_chain_value(key, default=None):
    return st.session_state.get(key, default)

def set_chain_value(key, value):
    st.session_state[key] = value

def clear_chain():
    for k in ["chain_PI", "chain_PI_source", "chain_S", "chain_AOF", "chain_Q_nodal", "chain_Pwf_nodal", "chain_VLP_Pwh"]:
        if k in st.session_state:
            del st.session_state[k]

def get_template_df():
    return pd.DataFrame([{
        "Well": "W-01", "Field": "Alif",
        "Pr": 3200, "Pb": 2500, "Q_test": 1200, "Pwf_test": 2100,
        "GOR": 800, "API": 35, "WC": 20, "Depth": 8000,
        "kh": 1500, "Skin": 5.0, "PI": 2.5,
        "Bo": 1.25, "mu_o": 1.2, "re_rw": 2000, "T_F": 180, "gas_gravity": 0.75,
        "Tubing_ID": 2.875, "THP": 150
    }])

def sidebar_global_well():
    try:
        from core_physics import validate_well_inputs, get_model_recommendation
    except Exception:
        validate_well_inputs = None
        get_model_recommendation = None
    with st.sidebar:
        st.markdown("### Z-PETROL v8")
        st.caption("Global Well Library")
        mode_chain = st.radio("Well Mode", ["Global Well (Excel / Manual)", "Single Mode (Per-App Input)"], index=0, key="well_mode", help="Global: One well feeds all apps. Single: Each app has its own inputs.")
        st.markdown("---")
        if mode_chain.startswith("Single"):
            st.info("Single Mode: Each page uses its own inputs. Global Well is ignored.")
            GW = {"field": "Alif", "Pr": 3200.0, "Pb": 2500.0, "Q_test": 1200.0, "Pwf": 2100.0, "Pwf_test": 2100.0, "GOR": 800.0, "API": 35.0, "WC": 20.0, "Depth": 8000.0, "kh": 1500.0, "PI": 2.5, "PI_manual": 2.5, "S": 5.0, "Bo": 1.25, "mu_o": 1.2, "re_rw": 2000.0, "T_F": 180.0, "gas_gravity": 0.75, "Tubing_ID": 2.875, "THP": 150.0}
            return "W-01 (Single)", GW, "Single"
        st.markdown("**1. Upload Well Library (Optional)**")
        uploaded = st.file_uploader("Upload Excel / CSV", type=["xlsx", "csv"], key="lib_upload")
        df_lib = None
        if uploaded is not None:
            try:
                if uploaded.name.endswith(".csv"):
                    df_lib = pd.read_csv(uploaded)
                else:
                    df_lib = pd.read_excel(uploaded)
                df_lib.columns = [str(c).strip() for c in df_lib.columns]
                st.success(f"Loaded {len(df_lib)} well(s)")
            except Exception as e:
                st.error(f"Excel Error: {e}")
        tmpl = get_template_df()
        st.download_button("Download Excel Template", data=tmpl.to_csv(index=False).encode("utf-8"), file_name="ZPETROL_Well_Template.csv", mime="text/csv", use_container_width=True)
        st.markdown("---")
        st.markdown("**2. Manual Input - Common Well Data**")
        st.caption("Common inputs only. App-specific inputs stay in each page. No hard limits - warnings only.")
        well_manual = st.text_input("Well Name", value="W-01", key="man_well")
        field_manual = st.text_input("Field", value="Alif", key="man_field")
        c1, c2 = st.columns(2)
        Pr_m = c1.number_input("Pr (psi)", value=3200.0, step=50.0, key="man_Pr")
        Pb_m = c2.number_input("Pb (psi)", value=2500.0, step=50.0, key="man_Pb")
        c1, c2 = st.columns(2)
        Qtest_m = c1.number_input("Q_test (bpd)", value=1200.0, step=50.0, key="man_Q")
        Pwf_m = c2.number_input("Pwf Test (psi)", value=2100.0, step=50.0, key="man_Pwf")
        c1, c2 = st.columns(2)
        GOR_m = c1.number_input("GOR (scf/stb)", value=800.0, step=50.0, key="man_GOR")
        API_m = c2.number_input("API", value=35.0, step=1.0, key="man_API")
        c1, c2 = st.columns(2)
        WC_m = c1.number_input("WC (%)", value=20.0, step=5.0, key="man_WC")
        Depth_m = c2.number_input("Depth (ft)", value=8000.0, step=100.0, key="man_Depth")
        with st.expander("PVT & Reservoir - Advanced"):
            c1, c2 = st.columns(2)
            kh_m = c1.number_input("kh (md-ft)", value=1500.0, step=100.0, key="man_kh")
            S_m = c2.number_input("Skin S (Initial)", value=5.0, step=0.5, key="man_S")
            c1, c2 = st.columns(2)
            Bo_m = c1.number_input("Bo", value=1.25, step=0.01, key="man_Bo")
            mu_m = c2.number_input("mu_o (cp)", value=1.2, step=0.1, key="man_mu")
            c1, c2 = st.columns(2)
            re_rw_m = c1.number_input("re/rw", value=2000.0, step=100.0, key="man_re_rw")
            T_m = c2.number_input("T (F)", value=180.0, step=5.0, key="man_T")
            gas_grav_m = st.number_input("Gas Gravity", value=0.75, step=0.01, key="man_gas_grav")
            PI_manual_m = st.number_input("PI Initial (bpd/psi) - Overridden by Z1 Tuning", value=2.5, step=0.1, key="man_PI")
        use_manual = st.checkbox("Use Manual Input", value=True, key="use_manual")
        st.markdown("---")
        if validate_well_inputs is not None:
            for level, msg in validate_well_inputs(Pr_m, Pb_m, Qtest_m, Pwf_m, GOR_m, API_m, WC_m, Depth_m):
                if level == "ERROR":
                    st.error(msg)
                elif level == "WARNING":
                    st.warning(msg)
        if get_model_recommendation is not None:
            st.info(f"Model: {get_model_recommendation(Pr_m, Pb_m)}")
        chain_pi = get_chain_pi()
        if chain_pi is not None:
            st.success(f"Chain PI (from {st.session_state.get('chain_PI_source','Z1')}): {chain_pi:.3f} bpd/psi")
            st.caption("Z1 Tuning overrides Manual PI for Z2 / ZPro / ZESP.")
            effective_PI = chain_pi
            if st.button("Clear Chain PI - Use Manual", key="clear_chain_btn"):
                clear_chain()
                st.rerun()
        else:
            effective_PI = float(PI_manual_m)
            st.caption(f"PI (Manual, no tuning yet): {effective_PI:.3f}")
        if df_lib is not None and len(df_lib) > 0 and not use_manual:
            well_col = None
            for c in df_lib.columns:
                if c.lower() in ["well", "well_name", "wellname"]:
                    well_col = c
                    break
            if well_col is None:
                well_col = df_lib.columns[0]
            wells = df_lib[well_col].astype(str).tolist()
            active = st.selectbox("Select Well", wells, key="sel_well_excel")
            row = df_lib[df_lib[well_col].astype(str) == active].iloc[0]
            def get(col_list, default):
                for col in col_list:
                    if col in df_lib.columns:
                        try:
                            v = float(row[col])
                            if pd.notna(v):
                                return v
                        except Exception:
                            pass
                return default
            GW = {"field": str(row.get("Field", row.get("field", "Alif"))), "Pr": get(["Pr", "pr", "Pres"], Pr_m), "Pb": get(["Pb", "pb", "Pbp"], Pb_m), "Q_test": get(["Q_test", "Qtest", "Qo", "Oil_Rate"], Qtest_m), "Pwf": get(["Pwf", "pwf", "Pwf_test"], Pwf_m), "Pwf_test": get(["Pwf_test", "Pwf", "pwf"], Pwf_m), "GOR": get(["GOR", "gor"], GOR_m), "API": get(["API", "api"], API_m), "WC": get(["WC", "wc", "WaterCut"], WC_m), "Depth": get(["Depth", "depth"], Depth_m), "kh": get(["kh", "KH"], kh_m), "PI": float(effective_PI), "PI_manual": float(PI_manual_m), "S": get(["S", "Skin", "skin"], S_m), "Bo": get(["Bo", "bo"], Bo_m), "mu_o": get(["mu_o", "mu"], mu_m), "re_rw": get(["re_rw", "re/rw"], re_rw_m), "T_F": get(["T_F", "T", "Temp"], T_m), "gas_gravity": get(["gas_gravity", "GasGravity"], gas_grav_m), "Tubing_ID": get(["Tubing_ID", "Tubing"], 2.875), "THP": get(["THP", "thp"], 150.0)}
            mode_chain = "Global-Excel"
        else:
            active = well_manual
            GW = {"field": field_manual, "Pr": float(Pr_m), "Pb": float(Pb_m), "Q_test": float(Qtest_m), "Pwf": float(Pwf_m), "Pwf_test": float(Pwf_m), "GOR": float(GOR_m), "API": float(API_m), "WC": float(WC_m), "Depth": float(Depth_m), "kh": float(kh_m), "PI": float(effective_PI), "PI_manual": float(PI_manual_m), "S": float(S_m), "Bo": float(Bo_m), "mu_o": float(mu_m), "re_rw": float(re_rw_m), "T_F": float(T_m), "gas_gravity": float(gas_grav_m), "Tubing_ID": 2.875, "THP": 150.0}
            mode_chain = "Global-Manual"
        st.success(f"Active: {active} | {mode_chain}")
        st.caption(f"Pr {GW['Pr']:.0f} | Q_test {GW['Q_test']:.0f} | PI {GW['PI']:.3f} | Pb {GW['Pb']:.0f}")
    return active, GW, mode_chain

def download_report(well_name, page_name, GW, results_dict, df_curve, diagnosis=None):
    from datetime import datetime
    import html as _html
    import math as _math
    results_dict = results_dict or {}

    def _norm(k):
        return str(k).lower().replace(" ", "").replace("_", "").replace("-", "")

    def _find_by_priority(priority_list):
        norm_map = {_norm(k): k for k in results_dict.keys()}
        for want in priority_list:
            if want in norm_map:
                try:
                    return float(results_dict[norm_map[want]])
                except Exception:
                    return results_dict[norm_map[want]]
        return None

    def _get_by_norm(want):
        for k, v in results_dict.items():
            if _norm(k) == want:
                return v
        return None

    _pi_live = _find_by_priority(["pituned", "piused", "pifromz1", "pi"])
    _skin_live = _find_by_priority(["skintuned", "skintunedz1", "skinlive", "skintunedfromtest", "skin"])
    _t_live = _find_by_priority(["tresf", "tres", "t"])

    PVT_KEYS = {"bo", "boatpwf", "boatpwftest", "muo", "muoatpwf", "muoatpwftest", "mu", "muatpwftest", "rs", "rsatpwf", "rsatpwftest", "z", "zatpwf", "zatpwftest", "zfactor", "bg", "bgatpwf"}
    DIAG_KEYS = {"status", "severity", "diagnosis", "action", "recommendation", "gashandling", "anomaly"}
    pvt_items = []
    result_items = []
    diag_items = {}
    for k, v in results_dict.items():
        nk = _norm(k)
        if nk in DIAG_KEYS:
            diag_items[nk] = v
        elif nk in PVT_KEYS:
            pvt_items.append((k, v))
        elif nk in ("rerw", "rerw2000", "re/rw"):
            continue
        else:
            result_items.append((k, v))
    if isinstance(diagnosis, dict):
        for k, v in diagnosis.items():
            diag_items[_norm(k)] = v

    _norm_keys = [_norm(k) for k, _ in result_items]
    if "flowregime" in _norm_keys and "regime" in _norm_keys:
        result_items = [(k, v) for k, v in result_items if _norm(k) != "regime"]
