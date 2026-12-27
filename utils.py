# utils.py - Z-PETROL v8.14 FINAL - LOCKED | Sidebar + Auth + Global Well + Chain
# v8.14 FIX: Upload reader accepts Tab-separated CSV / single-cell TSV rows.
#   pd.read_csv(sep=None) sniffs comma/tab. Single-column Excel with tabs split into columns.
#   No calculation changed. Z1/Z2/ZPro/ZESP/WellMind/FieldSense/ZAssistant unchanged.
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
# 20. v8.13 FIX: _lookup defined unconditionally (was inside if flowregime/regime).
#     if k in exact dedented back inside _lookup. Chart labels ONLY otherwise.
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
        st.markdown('<div style="font-size:12.5px; color:#94A3B8; padding-top:10px; text-align:right;">v8.14.0 • 2026</div>', unsafe_allow_html=True)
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
                    df_lib = pd.read_csv(uploaded, sep=None, engine="python")
                else:
                    df_lib = pd.read_excel(uploaded)
                if len(df_lib.columns) == 1 and "\t" in str(df_lib.columns[0]):
                    _cols = [c.strip() for c in str(df_lib.columns[0]).split("\t")]
                    _rows = [str(r).split("\t") for r in df_lib.iloc[:, 0]]
                    df_lib = pd.DataFrame(_rows, columns=_cols)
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

    def _lookup(key):
        k = _norm(key)
        exact = {
            "boatpwftest": ("RB/STB", "Vasquez-Beggs Bo at Pwf"), "boatpwf": ("RB/STB", "Vasquez-Beggs Bo at Pwf"),
            "bo": ("RB/STB", "Vasquez-Beggs"), "muoatpwftest": ("cp", "Vasquez-Beggs mu_o at Pwf"),
            "muoatpwf": ("cp", "Vasquez-Beggs mu_o at Pwf"), "muo": ("cp", "Vasquez-Beggs"), "mu": ("cp", "Vasquez-Beggs"),
            "rsatpwftest": ("scf/stb", "Vasquez-Beggs Rs at Pwf"), "rsatpwf": ("scf/stb", "Vasquez-Beggs Rs at Pwf"), "rs": ("scf/stb", "Vasquez-Beggs"),
            "zatpwftest": ("-", "DAK Z-factor at Pwf"), "zatpwf": ("-", "DAK Z-factor at Pwf"), "z": ("-", "DAK Z-factor"), "zfactor": ("-", "DAK Z-factor"),
            "tresf": ("F", "Reservoir Temperature"), "tres": ("F", "Reservoir Temperature"), "t": ("F", "Reservoir Temperature"),
            "pi": ("bpd/psi", "kh / [141.2*Bo*mu*(ln(re/rw)-0.75+S)]"), "pidarcy": ("bpd/psi", "kh / [141.2*Bo*mu*(ln(re/rw)-0.75+S)]"),
            "piused": ("bpd/psi", "PI Used - Z1 Tuned or GW Manual (see PI Source)"), "pituned": ("bpd/psi", "Tuned PI - Skin Only"),
            "pifromz1": ("bpd/psi", "PI from Z1 - Tuned - Skin Only"),
            "pimanual": ("bpd/psi", "PI Manual - GW, Z1 NOT run"),
            "pisource": ("-", "PI Source - Z1 Tuned / Manual"),
            "tubingid": ("in", "Tubing Inner Diameter"),
            "pwhthp": ("psi", "Wellhead / THP Pressure"),
            "nodalstatus": ("-", "Nodal - IPR ∩ VLP"),
            "gaptotest": ("STB/D", "Q Nodal - Q Test"),
            "aof": ("STB/D", "Vogel Q at Pwf=0"), "qtest": ("STB/D", "Measured Test Rate"), "qo": ("STB/D", "Oil Rate"), "qmax": ("STB/D", "Vogel AOF"),
            "qb": ("STB/D", "Darcy Q at Pb = PI*(Pr-Pb)"),
            "qoperating": ("STB/D", "IPR ∩ VLP Intersection"), "qnodal": ("STB/D", "IPR ∩ VLP Intersection"),
            "pwfoperating": ("psi", "IPR ∩ VLP"), "pwfnodal": ("psi", "IPR ∩ VLP"), "pwf": ("psi", "Flowing Bottomhole Pressure"),
            "pr": ("psi", "Reservoir Pressure"), "pb": ("psi", "Bubble Point Pressure"), "drawdown": ("psi", "Pr - Pwf"),
            "skintuned": ("-", "Tuned Skin from Test"), "skintunedz1": ("-", "Tuned Skin from Z1"), "skinlive": ("-", "Skin Live by Tuning"), "skin": ("-", "Skin Factor S"), "s": ("-", "Skin Factor S"),
            "efficiency": ("%", "Q / AOF * 100"), "wellefficiency": ("%", "Q / AOF * 100"),
            "flowregime": ("-", "Pr vs Pb - Reservoir Regime"), "regime": ("-", "Pr vs Pb - Reservoir Regime"),
            "tuningstatus": ("-", "Tuning: Skin Only - PROSPER"), "tunedbyskin": ("-", "Tuning: Skin Only - PROSPER"),
            "tdh": ("ft", "Total Dynamic Head"), "tdhft": ("ft", "Total Dynamic Head"), "tdhactualft": ("ft", "TDH Actual - Stages x Head per Stage"),
            "stages": ("-", "TDH / Head per Stage"), "amps": ("A", "Motor Current"), "hp": ("HP", "Motor Power"),
            "npv": ("USD", "Net Present Value"), "payout": ("months", "Payback Period"),
            "pip": ("psi", "Pump Intake Pressure - Pwf - Depth x Grad"), "pippsi": ("psi", "Pump Intake Pressure - Pwf - Depth x Grad"),
            "pwfdesign": ("psi", "Vogel IPR at Q Design"), "pwfdesignpsi": ("psi", "Vogel IPR at Q Design"),
            "actualnowbpd": ("STB/D", "Last Test Rate"),
            "expectedvogelbpd": ("STB/D", "Vogel Expected at Current Pwf"),
            "gapbpd": ("STB/D", "Expected - Actual"),
            "gappct": ("%", "Gap / Expected x 100"),
            "topconfidence": ("%", "Fault Confidence"),
            "bvalue": ("-", "Arps Decline Exponent b"),
            "eurremainingstb": ("STB", "EUR Remaining - Arps"),
            "npvusd": ("USD", "Net Present Value"),
            "breakthroughday": ("days", "Chan Breakthrough Day"),
            "wcnewcalcpct": ("%", "WC After Shut-off - Calculated"),
            "pwfcurrent": ("psi", "Current Flowing Pressure"),
            "qlivebpd": ("STB/D", "Measured Live Rate"),
            "qexpectedvogelbpd": ("STB/D", "Vogel Expected at Pwf Live"),
            "qtestlibrarybpd": ("STB/D", "Measured Test Rate - Library"),
            "pilivebpdpsi": ("bpd/psi", "PI Live by Skin Tuning"),
            "pwflivepsi": ("psi", "Flowing Pressure Live"),
            "psengineerpsi": ("psi", "Shut-in Pressure - Engineer"),
            "aofbpd": ("STB/D", "Vogel Q at Pwf=0"),
            "boatpwflive": ("RB/STB", "Vasquez-Beggs Bo at Pwf Live"),
            "muoatpwflive": ("cp", "Vasquez-Beggs mu_o at Pwf Live"),
            "gfrscfstb": ("scf/stb", "Gas Flared / Oil Total"),
            "gasflaredmscfd": ("Mscf/d", "Gas Flared Total"),
            "qdesignbpd": ("STB/D", "Q Design - Target Rate"),
            "qdesign": ("STB/D", "Q Design - Target Rate"),
            "qnodalbpd": ("STB/D", "IPR ∩ VLP Intersection"),
            "pwfnodalpsi": ("psi", "IPR ∩ VLP"),
            "qvogelatpwftestbpd": ("STB/D", "Vogel Q at Pwf Test"),
            "gaptestbpd": ("STB/D", "Q Vogel - Q Test"),
            "gaptestpct": ("%", "Gap Test / Q Vogel x 100"),
            "aiengine": ("-", "Grok / Gemini / Rule-Based"),
            "aimodel": ("-", "AI Model Used"),
            "lastquestion": ("-", "Last Question Asked"),
            "lasttopic": ("-", "Last Topic Answered"),
        }
        if k in exact:
            return exact[k]
        for kk in sorted(exact.keys(), key=len, reverse=True):
            if kk == "pi" and k.startswith("pip"):
                continue
            if kk in k and len(kk) >= 3:
                return exact[kk]
        return ("-", "-")

    def _clean_label(k):
        s = str(k).strip()
        if s in ("TUNED_BY_SKIN", "Tuned_By_Skin"):
            return "Tuned by Skin"
        if s.upper().startswith("TUNED_BY"):
            return "Tuned by " + s.split("_", 2)[-1].replace("_", " ").title()
        if "Darcy + Vogel (Composite)" in s and len(s) > 80:
            return "Darcy + Vogel (Composite)"
        return s.replace("_", " ")

    def _clean_value(k, v):
        if isinstance(v, str):
            if v.strip().upper() == "TUNED_BY_SKIN":
                return "Tuned by Skin"
            if "Darcy + Vogel (Composite)" in v and len(v) > 80:
                return "Darcy + Vogel (Composite)"
        return v

    def _fmt(v, key=None):
        try:
            f = float(v)
            nk = str(key or "").lower().replace(" ", "").replace("_", "")
            if "efficiency" in nk:
                return f"{f:.1f}"
            if nk in ("tres", "tresf", "t"):
                return f"{f:.0f}"
            if "skin" in nk:
                return f"{f:.2f}"
            if nk in ("pip", "pippsi", "pwf", "pwfdesign", "pwfdesignpsi", "pr", "pb", "pwh", "pwhthp", "pwflivepsi", "psengineerpsi", "pwfnodalpsi"):
                return f"{f:,.0f}"
            if nk in ("pi", "pituned", "piused", "pifromz1", "pidarcy", "pimanual", "pilivebpdpsi"):
                return f"{f:.3f}"
            if nk in ("aof", "qb", "qmax", "qtest", "qo", "qoperating", "qnodal", "gaptotest", "actualnowbpd", "expectedvogelbpd", "gapbpd", "breakthroughday", "qlivebpd", "qexpectedvogelbpd", "qtestlibrarybpd", "aofbpd", "qnodalbpd", "qvogelatpwftestbpd", "gaptestbpd"):
                return f"{f:,.0f}"
            if abs(f) >= 1000:
                return f"{f:,.0f}"
            if abs(f) >= 100:
                return f"{f:,.0f}"
            return f"{f:,.4f}".rstrip("0").rstrip(".") if "." in f"{f:,.4f}" else f"{f:,.2f}"
        except Exception:
            return str(v)

    input_pairs = [
        ("Reservoir Pressure Pr", f"{_fmt(GW.get('Pr','-'))} psi", "Bubble Point Pb", f"{_fmt(GW.get('Pb','-'))} psi"),
        ("Bottom Hole Pressure Pwf", f"{_fmt(GW.get('Pwf','-'))} psi", "Flow Rate Q", f"{_fmt(GW.get('Q_test','-'))} STB/D"),
        ("Permeability-Thickness kh", f"{_fmt(GW.get('kh','-'))} mD-ft", "Skin Factor S (Initial)", f"{_fmt(GW.get('S','-'))}"),
        ("Drainage Ratio re/rw", f"{_fmt(GW.get('re_rw','-'))}", "Wellbore Radius rw", "0.30 ft"),
        ("API Gravity", f"{_fmt(GW.get('API','-'))}", "Water Cut", f"{_fmt(GW.get('WC','-'))} %"),
        ("GOR", f"{_fmt(GW.get('GOR','-'))} scf/stb", "Depth", f"{_fmt(GW.get('Depth','-'))} ft"),
    ]
    input_html = "".join([f"<tr><td>{a1}</td><td><b>{v1}</b></td><td>{a2}</td><td><b>{v2}</b></td></tr>" for a1, v1, a2, v2 in input_pairs])

    pvt_html = ""
    if pvt_items:
        rows = ""
        for i in range(0, len(pvt_items), 2):
            left = pvt_items[i]
            right = pvt_items[i+1] if i+1 < len(pvt_items) else (None, None)
            lu, lf = _lookup(left[0])
            if right[0] is not None:
                ru, rf = _lookup(right[0])
                rows += f"<tr><td>{_html.escape(_clean_label(left[0]))}</td><td><b>{_fmt(_clean_value(left[0], left[1]), key=left[0])} {lu}</b></td><td>{_html.escape(_clean_label(right[0]))}</td><td><b>{_fmt(_clean_value(right[0], right[1]), key=right[0])} {ru}</b></td></tr>"
            else:
                rows += f"<tr><td>{_html.escape(_clean_label(left[0]))}</td><td><b>{_fmt(_clean_value(left[0], left[1]), key=left[0])} {lu}</b></td><td></td><td></td></tr>"
        pvt_html = f'<div class="sec-title">1.5 PVT AT Pwf - Vasquez-Beggs + DAK</div><table><tr><th>Property</th><th>Value</th><th>Property</th><th>Value</th></tr>{rows}</table>'

    result_html = ""
    for k, v in result_items:
        unit, formula = _lookup(k)
        disp_v = _clean_value(k, v)
        try:
            float(disp_v)
            disp_v_str = _fmt(disp_v, key=k)
        except Exception:
            disp_v_str = _html.escape(str(disp_v))
            if unit in ("psi", "STB/D/psi", "STB/D"):
                unit = "-"
        result_html += f"<tr><td>{_html.escape(_clean_label(k))}</td><td><b>{disp_v_str}</b></td><td>{unit}</td><td>{formula}</td></tr>"

    chart_html = ""
    try:
        if "wellmind" in str(page_name).lower() or "zassistant" in str(page_name).lower():
            df_curve = pd.DataFrame({"_skip": []})
        else:
            df_curve = pd.DataFrame(df_curve).copy()
        cols = list(df_curve.columns)
        if len(cols) >= 2:
            q_col = None
            for c in cols:
                cl = str(c).lower()
                if ("q" in cl) and ("test" not in cl) and ("pwf" not in cl):
                    q_col = c
                    break
            if q_col is None:
                q_col = cols[0]
            df_curve = df_curve[df_curve[q_col].astype(float) > 0].reset_index(drop=True)
            if "zesp" in str(page_name).lower() and len(df_curve) >= 3:
                try:
                    _y_vals = df_curve.iloc[:, 1].astype(float).tolist()
                    _y_min = min(_y_vals)
                    _cut_idx = next(i for i, _v in enumerate(_y_vals) if _v <= _y_min + 1.0)
                    if _cut_idx >= 5:
                        df_curve = df_curve.iloc[:_cut_idx + 1].reset_index(drop=True)
                except Exception:
                    pass
            if "q" in str(cols[0]).lower():
                x_col, y_cols = cols[0], cols[1:]
            else:
                x_col, y_cols = cols[1], [cols[0]]
            series = []
            for y_col in y_cols:
                series.append((str(y_col), df_curve[x_col].astype(float).tolist(), df_curve[y_col].astype(float).tolist()))
            op = None
            _pn = str(page_name).lower()
            _is_zesp = "zesp" in _pn
            if ("zpro" in _pn) or ("nodal" in _pn) or ("z2" in _pn):
                try:
                    q_op = _get_by_norm("qnodal")
                    if q_op is None:
                        q_op = _get_by_norm("qoperating")
                    if q_op is None:
                        q_op = st.session_state.get("chain_Q_nodal")
                    p_op = _get_by_norm("pwfnodal")
                    if p_op is None:
                        p_op = _get_by_norm("pwfoperating")
                    if p_op is None:
                        p_op = st.session_state.get("chain_Pwf_nodal")
                    if q_op is not None and p_op is not None:
                        op = (float(q_op), float(p_op))
                except Exception:
                    op = None
            if _is_zesp:
                try:
                    q_op = _get_by_norm("qdesignbpd")
                    if q_op is None:
                        q_op = _get_by_norm("qdesign")
                    p_op = _get_by_norm("tdhft")
                    if p_op is None:
                        p_op = _get_by_norm("tdh")
                    if q_op is not None and p_op is not None:
                        op = (float(str(q_op).replace(",", "").replace("%", "")), float(str(p_op).replace(",", "").replace("%", "")))
                except Exception:
                    op = None
            try:
                qt, pt = float(GW.get("Q_test", 0)), float(GW.get("Pwf", 0))
                if not (qt > 0 and pt > 0):
                    qt, pt = None, None
            except Exception:
                qt, pt = None, None
            if _is_zesp:
                qt, pt = None, None
            all_x = [x for _, xs, _ in series for x in xs]
            all_y = [y for _, _, ys in series for y in ys]
            if op:
                all_x.append(op[0]); all_y.append(op[1])
            if qt is not None:
                all_x.append(qt); all_y.append(pt)
            if all_x and all_y and max(all_x) > 0 and max(all_y) > 0:
                W, H, L, R, T, B = 620, 280, 50, 10, 22, 32
                xmax = _math.ceil(max(all_x) / 500.0) * 500.0
                _ymax_raw = max(all_y) if _is_zesp else max(float(GW.get("Pr", max(all_y))), max(all_y))
                ymax = _math.ceil(_ymax_raw / 1000.0) * 1000.0
                def X(x): return L + (x / xmax) * (W - L - R) if xmax else L
                def Y(y):
                    if _is_zesp:
                        return (H - B) - (y / ymax) * (H - T - B) if ymax else H - B
                    return T + (y / ymax) * (H - T - B) if ymax else H - B
                COLORS = ["#1E3A8A", "#DC2626", "#059669", "#D97706"]
                polylines = ""
                legend = ""
                for i, (name, xs, ys) in enumerate(series):
                    col = COLORS[i % len(COLORS)]
                    pts = " ".join([f"{X(x):.1f},{Y(y):.1f}" for x, y in zip(xs, ys)])
                    dash = 'stroke-dasharray="6,4"' if "VLP" in name else ""
                    polylines += f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.5" stroke-linejoin="round" {dash} />'
                    if _is_zesp and i == 0:
                        lbl = "Pump Curve (Approx)"
                    elif "fieldsense" in _pn and i == 0:
                        lbl = "Expected Vogel"
                    elif ("z2" in _pn or "zpro" in _pn) and i == 0 and "VLP" not in name:
                        lbl = "IPR (Vogel)"
                    elif i == 0 and "VLP" not in name:
                        lbl = "IPR Curve - Darcy + Vogel"
                    else:
                        lbl = name
                    legend += f'<span style="margin-right:10px; font-size:9px;"><span style="display:inline-block; width:14px; height:2px; background:{col}; vertical-align:middle;"></span> {_html.escape(lbl)}</span>'
                pb_line = ""
                if not _is_zesp:
                    try:
                        pb = float(GW.get("Pb", 0))
                        if 0 < pb < ymax:
                            _pb_y = Y(pb)
                            _pb_label_y = _pb_y - 4
                            if op is not None and abs(_pb_y - Y(op[1])) < 16:
                                _pb_label_y = _pb_y + 14
                            if qt is not None and abs(_pb_y - Y(pt)) < 16:
                                _pb_label_y = _pb_y + 14
                            _pb_label_y = min(max(_pb_label_y, T + 8), H - B - 4)
                            pb_line = f'<line x1="{L}" y1="{Y(pb):.1f}" x2="{W-R}" y2="{Y(pb):.1f}" stroke="#16A34A" stroke-width="1.2" stroke-dasharray="5,4" /><text x="{W-R-2}" y="{_pb_label_y:.1f}" font-size="9" fill="#16A34A" text-anchor="end">Pb = {pb:,.0f} psi</text>'
                    except Exception:
                        pass
                tdh_line = ""
                if _is_zesp and op is not None:
                    try:
                        tdh_line = f'<line x1="{L}" y1="{Y(op[1]):.1f}" x2="{W-R}" y2="{Y(op[1]):.1f}" stroke="#D97706" stroke-width="1.2" stroke-dasharray="5,4" /><text x="{W-R-2}" y="{min(max(Y(op[1])-4, T+8), H-B-4):.1f}" font-size="9" fill="#D97706" text-anchor="end">TDH = {op[1]:,.0f} ft</text>'
                    except Exception:
                        tdh_line = ""
                test_dot = ""
                if qt is not None:
                    lx = X(qt) - 8
                    ly = Y(pt) + 14
                    ly = min(max(ly, T + 8), H - B - 4)
                    test_dot = f'<circle cx="{X(qt):.1f}" cy="{Y(pt):.1f}" r="4.5" fill="#DC2626" stroke="white" stroke-width="1.5" /><text x="{lx:.1f}" y="{ly:.1f}" font-size="9" fill="#DC2626" text-anchor="end">Test: Q={qt:,.0f}, Pwf={pt:,.0f}</text>'
                op_dot = ""
                if op:
                    _op_label_y = Y(op[1]) - 10
                    _op_label_y = min(max(_op_label_y, T + 8), H - B - 4)
                    if _is_zesp:
                        _op_label = f"Design: Q={op[0]:,.0f}, TDH={op[1]:,.0f} ft"
                    else:
                        _op_label = f"Operating Point: Q={op[0]:,.0f}, Pwf={op[1]:,.0f}"
                    op_dot = f'<circle cx="{X(op[0]):.1f}" cy="{Y(op[1]):.1f}" r="5.5" fill="#10B981" stroke="white" stroke-width="1.5" /><text x="{X(op[0])+8:.1f}" y="{_op_label_y:.1f}" font-size="9" fill="#059669" font-weight="700">{_op_label}</text>'
                grid = ""
                for i in range(5):
                    vv = (i / 4.0) * ymax
                    yy = Y(vv)
                    grid += f'<line x1="{L}" y1="{yy:.1f}" x2="{W-R}" y2="{yy:.1f}" stroke="#E2E8F0" stroke-width="0.7" /><text x="{L-6}" y="{yy+3:.1f}" font-size="9" fill="#64748B" text-anchor="end">{vv:,.0f}</text>'
                for i in range(5):
                    vv = (i / 4.0) * xmax
                    xx = X(vv)
                    grid += f'<line x1="{xx:.1f}" y1="{T}" x2="{xx:.1f}" y2="{H-B}" stroke="#E2E8F0" stroke-width="0.7" /><text x="{xx:.1f}" y="{H-B+14}" font-size="9" fill="#64748B" text-anchor="middle">{vv:,.0f}</text>'
                if _is_zesp:
                    chart_title = "ESP - Pump Curve - Head vs Rate"
                elif "fieldsense" in _pn:
                    chart_title = "FieldSense - Live vs Vogel"
                elif "z2" in _pn or "zpro" in _pn:
                    chart_title = "Nodal - IPR vs VLP"
                elif "Z" in str(page_name) or "IPR" in str(page_name):
                    chart_title = "Inflow Performance Relationship - IPR"
                else:
                    chart_title = f"Curve - {page_name}"
                _ylabel = "Head (ft)" if _is_zesp else "Pressure (psi)"
                chart_html = f"""
                <div class="sec-title">3. CHART</div>
                <div style="text-align:center; font-size:11px; font-weight:700; margin:6px 0 4px 0;">{chart_title}</div>
                <div style="text-align:left; font-size:9px; margin-bottom:4px;">{legend}</div>
                <svg viewBox="0 0 {W} {H}" style="width:100%; height:auto; background:white;">
                  <rect x="{L}" y="{T}" width="{W-L-R}" height="{H-T-B}" fill="none" stroke="#0F172A" stroke-width="1" />
                  {grid}{polylines}{pb_line}{tdh_line}{test_dot}{op_dot}
                  <text x="{W/2}" y="{H-4}" text-anchor="middle" font-size="10" fill="#0F172A">Flow Rate Q (STB/Day)</text>
                  <text x="10" y="{H/2}" text-anchor="middle" font-size="10" fill="#0F172A" transform="rotate(-90 10 {H/2})">{_ylabel}</text>
                </svg>
                """
    except Exception:
        chart_html = ""

    diag_html = ""
    if diag_items:
        stt = diag_items.get("status", diag_items.get("diagnosis", "OK"))
        sev = diag_items.get("severity", "-")
        diag = diag_items.get("diagnosis", "-")
        act = diag_items.get("action", diag_items.get("recommendation", "-"))
        if "fieldsense" in str(page_name).lower():
            if str(diag) in ("-", "OK"):
                diag = f"Q Live vs Vogel Expected - {stt}"
            if str(act) in ("-", "OK"):
                act = "Continue monitoring. Check WellMind for fault diagnosis." if "NORMAL" not in str(stt).upper() else "Continue monitoring - On target."
            if str(sev) == "-":
                sev = "NORMAL" if "NORMAL" in str(stt).upper() else ("CRITICAL" if "CRITICAL" in str(stt).upper() else "WARNING")
        gas = diag_items.get("gashandling", "")
        diag_html = f"""
        <div class="sec-title">4. ANOMALY &amp; GAS HANDLING</div>
        <table><tr><th>Status</th><td><b>{_html.escape(str(stt))}</b></td><th>Severity</th><td><b>{_html.escape(str(sev))}</b></td></tr>
        <tr><th>Diagnosis</th><td colspan="3">{_html.escape(str(diag))}</td></tr>
        <tr><th>Action</th><td colspan="3">{_html.escape(str(act))}</td></tr>
        {f'<tr><th>Gas Handling</th><td colspan="3">{_html.escape(str(gas))}</td></tr>' if gas else ''}
        </table>"""

    skin_note = ""
    try:
        s_orig = float(GW.get('S', 0))
        if _skin_live is not None:
            s_tuned = float(_skin_live)
            if abs(s_tuned - s_orig) >= 3:
                skin_note = f'<div style="font-size:8.5px; color:#DC2626; text-align:center; margin-top:6px; font-weight:700;">Note: Skin changed from Initial {s_orig:.2f} to Tuned {s_tuned:.2f} (Δ {s_tuned-s_orig:.2f}) to match test - Verify kh / test validity.</div>'
    except Exception:
        skin_note = ""
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M')
    title_map = {"Z1": "Z1 - Well Performance v8 - Professional Report", "Z2": "Z2 - Advanced IPR v8 - Professional Report", "ZPro": "ZPro - Nodal Analysis v8 - Professional Report", "ZESP": "ZESP - ESP Design v8 - Professional Report", "WellMind": "WellMind - DCA Forecast v8 - Professional Report", "FieldSense": "FieldSense - Field Monitoring v8 - Professional Report", "ZAssistant": "ZAssistant - AI Assistant v8 - Professional Report"}
    report_title = title_map.get(str(page_name).split("_")[0], f"{page_name} - Professional Report")
    _footer_skin = f"{float(_skin_live):.2f} (Tuned)" if _skin_live is not None else f"{GW.get('S','-')} (Initial)"
    if str(page_name).lower().startswith("z2"):
        results_title = "2. RESULTS - Nodal - IPR vs VLP"
    elif str(page_name).lower().startswith("zpro"):
        results_title = "2. RESULTS - Nodal Analysis"
    elif str(page_name).lower().startswith("zesp"):
        results_title = "2. RESULTS - ESP Design"
    elif str(page_name).lower().startswith("wellmind"):
        results_title = "2. RESULTS - WellMind DCA"
    elif str(page_name).lower().startswith("fieldsense"):
        results_title = "2. RESULTS - FieldSense Monitoring"
    elif str(page_name).lower().startswith("zassistant"):
        results_title = "2. RESULTS - ZAssistant Summary"
    else:
        results_title = "2. RESULTS - Darcy PI + Vogel IPR"
    html_report = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{report_title} - {well_name}</title>
<style>@page {{ size: A4; margin: 12mm; }} * {{ box-sizing: border-box; }} body {{ font-family: Arial, Helvetica, sans-serif; margin:0; background:#E5E7EB; color:#000; }} .page {{ width: 210mm; min-height: 297mm; margin: 0 auto; background:white; padding: 14mm 12mm 10mm 12mm; }} .top-title {{ text-align:center; font-size:14px; font-weight:800; color:#1E3A8A; margin:0; }} .top-sub {{ text-align:center; font-size:8.5px; color:#475569; margin:3px 0 8px 0; border-bottom:2.5px solid #1E3A8A; padding-bottom:6px; }} .sec-title {{ background:#1E3A8A; color:white; font-size:11px; font-weight:800; padding:5px 8px; margin:10px 0 0 0; }} table {{ width:100%; border-collapse:collapse; font-size:9.5px; }} td, th {{ border:1px solid #94A3B8; padding:4px 5px; text-align:left; }} th {{ background:#DBEAFE; color:#0F172A; font-size:9px; }} td b {{ font-weight:700; }} .foot {{ border-top:1px solid #0F172A; margin-top:10px; padding-top:5px; font-size:8px; color:#475569; text-align:center; }} .foot2 {{ font-size:8px; color:#94A3B8; text-align:center; margin-top:2px; }} @media print {{ body {{ background:white; }} .page {{ width:auto; min-height:auto; padding:0; }} }} @media(max-width:700px) {{ .page {{ width:100%; padding:12px; }} }}</style></head><body><div class="page">
<div class="top-title">{report_title}</div>
<div class="top-sub">Generated: {now_str} &nbsp;|&nbsp; Darcy PI + Vogel IPR &nbsp;|&nbsp; PVT: Vasquez-Beggs &nbsp;|&nbsp; DAK &nbsp;|&nbsp; Well: {well_name} &nbsp;|&nbsp; Field: {GW.get('field','')}</div>
<div class="sec-title">1. INPUT DATA</div>
<table><tr><th>Parameter</th><th>Value</th><th>Parameter</th><th>Value</th></tr>{input_html}</table>
{pvt_html}
<div class="sec-title">{results_title}</div>
<table><tr><th>Calculated Parameter</th><th>Value</th><th>Unit</th><th>Formula / Reference</th></tr>{result_html}</table>
{chart_html}
{diag_html}
{skin_note}
<div class="foot">Darcy PI (pressure) &nbsp;|&nbsp; Vogel correction below Pb &nbsp;|&nbsp; PVT: Vasquez-Beggs &nbsp;|&nbsp; DAK &nbsp;|&nbsp; Skin: {_footer_skin} &nbsp;|&nbsp; Tuning: Prosper Style</div>
<div class="foot2">© 2026 Eng. Arzaq Al-Tairy &nbsp;|&nbsp; Z-PETROL Ecosystem &nbsp;|&nbsp; Ministry of Oil & Minerals - Yemen &nbsp;|&nbsp; Page 1 of 1</div>
</div></body></html>"""
    c1, c2 = st.columns(2)
    with c1:
        st.download_button(f"Download {page_name} Report", data=html_report.encode("utf-8"), file_name=f"{well_name}_{page_name}_Report.html", mime="text/html", use_container_width=True, key=f"dl_report_{page_name}")
    with c2:
        st.download_button(f"Download {page_name} Curve (.csv)", data=df_curve.to_csv(index=False).encode("utf-8"), file_name=f"{well_name}_{page_name}_Curve.csv", mime="text/csv", use_container_width=True, key=f"dl_curve_{page_name}")
