# utils.py - Z-PETROL v8.1 FINAL - LOCKED | Sidebar + Auth + Global Well + Chain
# CLEAN RULES:
# 1. No reports.py. Single report = download_report() here.
# 2. Input table = TRUE inputs only. No Bo / mu / PI in Input.
# 3. download_report() = Display only. It NEVER calculates PI. It reads results_dict.
# 4. PI priority: PI_Tuned > PI_Used > PI. Never first key starting with "pi".
# 5. Chart = PROSPER-Style, Y inverted (0 top, Pr bottom). PVT in 1.5 section. Diagnosis in section 4.
# 6. v8.1 FIX: _fmt -> PI = 3 decimals, Q/AOF/Qb = 0 decimals, Skin = 2 decimals, Efficiency = 1 decimal. Live = Report.
# 7. v8.1 FIX: Sidebar caption PI = 3 decimals (was 2 decimals).
# 8. v8.0 FIX: Tuning_Status mapped. Chart accepts Q-first df_curve [Q, Pwf].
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
        st.markdown('<div style="font-size:12.5px; color:#94A3B8; padding-top:10px; text-align:right;">v8.1.0 • 2026</div>', unsafe_allow_html=True)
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
            GW = {"field": "Alif", "Pr": 3200.0, "Pb": 2500.0, "Q_test": 1200.0, "Pwf": 2100.0, "GOR": 800.0, "API": 35.0, "WC": 20.0, "Depth": 8000.0, "kh": 1500.0, "PI": 2.5, "PI_manual": 2.5, "S": 5.0, "Bo": 1.25, "mu_o": 1.2, "re_rw": 2000.0, "T_F": 180.0, "gas_gravity": 0.75, "Tubing_ID": 2.875, "THP": 150.0}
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
            GW = {"field": str(row.get("Field", row.get("field", "Alif"))), "Pr": get(["Pr", "pr", "Pres"], Pr_m), "Pb": get(["Pb", "pb", "Pbp"], Pb_m), "Q_test": get(["Q_test", "Qtest", "Qo", "Oil_Rate"], Qtest_m), "Pwf": get(["Pwf", "pwf", "Pwf_test"], Pwf_m), "GOR": get(["GOR", "gor"], GOR_m), "API": get(["API", "api"], API_m), "WC": get(["WC", "wc", "WaterCut"], WC_m), "Depth": get(["Depth", "depth"], Depth_m), "kh": get(["kh", "KH"], kh_m), "PI": float(effective_PI), "PI_manual": float(PI_manual_m), "S": get(["S", "Skin", "skin"], S_m), "Bo": get(["Bo", "bo"], Bo_m), "mu_o": get(["mu_o", "mu"], mu_m), "re_rw": get(["re_rw", "re/rw"], re_rw_m), "T_F": get(["T_F", "T", "Temp"], T_m), "gas_gravity": get(["gas_gravity", "GasGravity"], gas_grav_m), "Tubing_ID": get(["Tubing_ID", "Tubing"], 2.875), "THP": get(["THP", "thp"], 150.0)}
            mode_chain = "Global-Excel"
        else:
            active = well_manual
            GW = {"field": field_manual, "Pr": float(Pr_m), "Pb": float(Pb_m), "Q_test": float(Qtest_m), "Pwf": float(Pwf_m), "GOR": float(GOR_m), "API": float(API_m), "WC": float(WC_m), "Depth": float(Depth_m), "kh": float(kh_m), "PI": float(effective_PI), "PI_manual": float(PI_manual_m), "S": float(S_m), "Bo": float(Bo_m), "mu_o": float(mu_m), "re_rw": float(re_rw_m), "T_F": float(T_m), "gas_gravity": float(gas_grav_m), "Tubing_ID": 2.875, "THP": 150.0}
            mode_chain = "Global-Manual"
        st.success(f"Active: {active} | {mode_chain}")
        # v8.1: PI 3 decimals in sidebar caption (was 2 decimals)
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

    _pi_live = _find_by_priority(["pituned", "piused", "pifromz1", "pi"])
    _skin_live = _find_by_priority(["skintuned", "skintunedfromtest", "skin"])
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
            "pi": ("STB/D/psi", "kh / [141.2*Bo*mu*(ln(re/rw)-0.75+S)]"), "pidarcy": ("STB/D/psi", "kh / [141.2*Bo*mu*(ln(re/rw)-0.75+S)]"),
            "piused": ("STB/D/psi", "Tuned PI - Skin Only"), "pituned": ("STB/D/psi", "Tuned PI - Skin Only"),
            "aof": ("STB/D", "Vogel Q at Pwf=0"), "qtest": ("STB/D", "Measured Test Rate"), "qo": ("STB/D", "Oil Rate"), "qmax": ("STB/D", "Vogel AOF"),
            "qb": ("STB/D", "Darcy Q at Pb = PI*(Pr-Pb)"),
            "qoperating": ("STB/D", "IPR ∩ VLP Intersection"), "qnodal": ("STB/D", "IPR ∩ VLP Intersection"),
            "pwfoperating": ("psi", "IPR ∩ VLP"), "pwfnodal": ("psi", "IPR ∩ VLP"), "pwf": ("psi", "Flowing Bottomhole Pressure"),
            "pr": ("psi", "Reservoir Pressure"), "pb": ("psi", "Bubble Point Pressure"), "drawdown": ("psi", "Pr - Pwf"),
            "skintuned": ("-", "Tuned Skin from Test"), "skin": ("-", "Skin Factor S"), "s": ("-", "Skin Factor S"),
            "efficiency": ("%", "Q / AOF * 100"), "wellefficiency": ("%", "Q / AOF * 100"),
            "flowregime": ("-", "Pr vs Pb - Reservoir Regime"), "regime": ("-", "Pr vs Pb - Reservoir Regime"),
            "tuningstatus": ("-", "Tuning: Skin Only - PROSPER"), "tunedbyskin": ("-", "Tuning: Skin Only - PROSPER"),
            "tdh": ("ft", "Total Dynamic Head"), "stages": ("-", "TDH / Head per Stage"), "amps": ("A", "Motor Current"), "hp": ("HP", "Motor Power"),
            "npv": ("USD", "Net Present Value"), "payout": ("months", "Payback Period"),
        }
        if k in exact:
            return exact[k]
        for kk in sorted(exact.keys(), key=len, reverse=True):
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
            # v8.1 FIX: PI = 3 decimals everywhere, Q/AOF/Qb = 0 decimals. Live = Report.
            if "pi" in nk:
                return f"{f:.3f}"
            if nk in ("aof", "qb", "qmax", "qtest", "qo", "qoperating", "qnodal"):
                return f"{f:,.0f}"
            if abs(f) >= 1000:
                return f"{f:,.0f}"
            if abs(f) >= 100:
                return f"{f:,.1f}"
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
            if unit in ("psi", "STB/D/psi", "STB/D", "%"):
                unit = "-"
        result_html += f"<tr><td>{_html.escape(_clean_label(k))}</td><td><b>{disp_v_str}</b></td><td>{unit}</td><td>{formula}</td></tr>"

    chart_html = ""
    try:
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
            if "q" in str(cols[0]).lower():
                x_col, y_cols = cols[0], cols[1:]
            else:
                x_col, y_cols = cols[1], [cols[0]]
            series = []
            for y_col in y_cols:
                series.append((str(y_col), df_curve[x_col].astype(float).tolist(), df_curve[y_col].astype(float).tolist()))
            op = None
            _pn = str(page_name).lower()
            if ("zpro" in _pn) or ("nodal" in _pn):
                try:
                    q_op = results_dict.get("Q_nodal") or results_dict.get("Q_Nodal_bpd") or results_dict.get("Q_operating") or results_dict.get("Operating_Q") or results_dict.get("Q_op") or st.session_state.get("chain_Q_nodal")
                    p_op = results_dict.get("Pwf_nodal") or results_dict.get("Pwf_Nodal_psi") or results_dict.get("Pwf_operating") or results_dict.get("Operating_Pwf") or results_dict.get("Pwf_op") or st.session_state.get("chain_Pwf_nodal")
                    if q_op is not None and p_op is not None:
                        op = (float(q_op), float(p_op))
                except Exception:
                    op = None
            try:
                qt, pt = float(GW.get("Q_test", 0)), float(GW.get("Pwf", 0))
                if not (qt > 0 and pt > 0):
                    qt, pt = None, None
            except Exception:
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
                _ymax_raw = max(float(GW.get("Pr", max(all_y))), max(all_y))
                ymax = _math.ceil(_ymax_raw / 1000.0) * 1000.0
                def X(x): return L + (x / xmax) * (W - L - R) if xmax else L
                def Y(y): return T + (y / ymax) * (H - T - B) if ymax else H - B
                COLORS = ["#1E3A8A", "#DC2626", "#059669", "#D97706"]
                polylines = ""
                legend = ""
                for i, (name, xs, ys) in enumerate(series):
                    col = COLORS[i % len(COLORS)]
                    pts = " ".join([f"{X(x):.1f},{Y(y):.1f}" for x, y in zip(xs, ys)])
                    dash = 'stroke-dasharray="6,4"' if "VLP" in name else ""
                    polylines += f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.5" stroke-linejoin="round" {dash} />'
                    lbl = "IPR Curve - Darcy + Vogel" if (i == 0 and "VLP" not in name) else name
                    legend += f'<span style="margin-right:10px; font-size:9px;"><span style="display:inline-block; width:14px; height:2px; background:{col}; vertical-align:middle;"></span> {_html.escape(lbl)}</span>'
                pb_line = ""
                try:
                    pb = float(GW.get("Pb", 0))
                    if 0 < pb < ymax:
                        pb_line = f'<line x1="{L}" y1="{Y(pb):.1f}" x2="{W-R}" y2="{Y(pb):.1f}" stroke="#16A34A" stroke-width="1.2" stroke-dasharray="5,4" /><text x="{W-R-2}" y="{Y(pb)-4:.1f}" font-size="9" fill="#16A34A" text-anchor="end">Pb = {pb:,.0f} psi</text>'
                except Exception:
                    pass
                test_dot = ""
                if qt is not None:
                    lx = min(X(qt) + 8, W - R - 140)
                    ly = Y(pt) - 8
                    if ly < T + 6:
                        ly = Y(pt) + 16
                    test_dot = f'<circle cx="{X(qt):.1f}" cy="{Y(pt):.1f}" r="4.5" fill="#DC2626" stroke="white" stroke-width="1.5" /><text x="{lx:.1f}" y="{ly:.1f}" font-size="9" fill="#DC2626">Test: Q={qt:,.0f}, Pwf={pt:,.0f}</text>'
                op_dot = ""
                if op:
                    op_dot = f'<circle cx="{X(op[0]):.1f}" cy="{Y(op[1]):.1f}" r="5.5" fill="#DC2626" stroke="white" stroke-width="1.5" /><text x="{X(op[0])+8:.1f}" y="{Y(op[1])-8:.1f}" font-size="9" fill="#DC2626" font-weight="700">Operating Point: Q={op[0]:,.0f}, Pwf={op[1]:,.0f}</text>'
                grid = ""
                for i in range(5):
                    vv = (i / 4.0) * ymax
                    yy = Y(vv)
                    grid += f'<line x1="{L}" y1="{yy:.1f}" x2="{W-R}" y2="{yy:.1f}" stroke="#E2E8F0" stroke-width="0.7" /><text x="{L-6}" y="{yy+3:.1f}" font-size="9" fill="#64748B" text-anchor="end">{vv:,.0f}</text>'
                for i in range(5):
                    vv = (i / 4.0) * xmax
                    xx = X(vv)
                    grid += f'<line x1="{xx:.1f}" y1="{T}" x2="{xx:.1f}" y2="{H-B}" stroke="#E2E8F0" stroke-width="0.7" /><text x="{xx:.1f}" y="{H-B+14}" font-size="9" fill="#64748B" text-anchor="middle">{vv:,.0f}</text>'
                chart_title = "Inflow Performance Relationship - IPR" if "Z" in str(page_name) or "IPR" in str(page_name) else f"Curve - {page_name}"
                chart_html = f"""
                <div class="sec-title">3. CHART</div>
                <div style="text-align:center; font-size:11px; font-weight:700; margin:6px 0 4px 0;">{chart_title}</div>
                <div style="text-align:left; font-size:9px; margin-bottom:4px;">{legend}</div>
                <svg viewBox="0 0 {W} {H}" style="width:100%; height:auto; background:white;">
                  <rect x="{L}" y="{T}" width="{W-L-R}" height="{H-T-B}" fill="none" stroke="#0F172A" stroke-width="1" />
                  {grid}{polylines}{pb_line}{test_dot}{op_dot}
                  <text x="{W/2}" y="{H-4}" text-anchor="middle" font-size="10" fill="#0F172A">Flow Rate Q (STB/Day)</text>
                  <text x="10" y="{H/2}" text-anchor="middle" font-size="10" fill="#0F172A" transform="rotate(-90 10 {H/2})">Pressure (psi)</text>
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
    title_map = {"Z1": "Z1 - Well Performance v8 - Professional Report", "Z2": "Z2 - Advanced IPR v8 - Professional Report", "ZPro": "ZPro - Nodal Analysis v8 - Professional Report", "ZESP": "ZESP - ESP Design v8 - Professional Report", "WellMind": "WellMind - DCA Forecast v8 - Professional Report", "FieldSense": "FieldSense - Workover Economics v8 - Professional Report"}
    report_title = title_map.get(str(page_name).split("_")[0], f"{page_name} - Professional Report")
    _footer_skin = f"{float(_skin_live):.2f} (Tuned)" if _skin_live is not None else f"{GW.get('S','-')} (Initial)"
    html_report = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{report_title} - {well_name}</title>
<style>@page {{ size: A4; margin: 12mm; }} * {{ box-sizing: border-box; }} body {{ font-family: Arial, Helvetica, sans-serif; margin:0; background:#E5E7EB; color:#000; }} .page {{ width: 210mm; min-height: 297mm; margin: 0 auto; background:white; padding: 14mm 12mm 10mm 12mm; }} .top-title {{ text-align:center; font-size:14px; font-weight:800; color:#1E3A8A; margin:0; }} .top-sub {{ text-align:center; font-size:8.5px; color:#475569; margin:3px 0 8px 0; border-bottom:2.5px solid #1E3A8A; padding-bottom:6px; }} .sec-title {{ background:#1E3A8A; color:white; font-size:11px; font-weight:800; padding:5px 8px; margin:10px 0 0 0; }} table {{ width:100%; border-collapse:collapse; font-size:9.5px; }} td, th {{ border:1px solid #94A3B8; padding:4px 5px; text-align:left; }} th {{ background:#DBEAFE; color:#0F172A; font-size:9px; }} td b {{ font-weight:700; }} .foot {{ border-top:1px solid #0F172A; margin-top:10px; padding-top:5px; font-size:8px; color:#475569; text-align:center; }} .foot2 {{ font-size:8px; color:#94A3B8; text-align:center; margin-top:2px; }} @media print {{ body {{ background:white; }} .page {{ width:auto; min-height:auto; padding:0; }} }} @media(max-width:700px) {{ .page {{ width:100%; padding:12px; }} }}</style></head><body><div class="page">
<div class="top-title">{report_title}</div>
<div class="top-sub">Generated: {now_str} &nbsp;|&nbsp; Darcy PI + Vogel IPR &nbsp;|&nbsp; PVT: Vasquez-Beggs &nbsp;|&nbsp; DAK &nbsp;|&nbsp; Well: {well_name} &nbsp;|&nbsp; Field: {GW.get('field','')}</div>
<div class="sec-title">1. INPUT DATA</div>
<table><tr><th>Parameter</th><th>Value</th><th>Parameter</th><th>Value</th></tr>{input_html}</table>
{pvt_html}
<div class="sec-title">2. RESULTS - Darcy PI + Vogel IPR</div>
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
# --- VLP Segmented v8.1 - CANONICAL for Z2 / ZPro / ZESP ---
# Moved from Z2 v7 to Core. Z2/ZPro/ZESP MUST call this, no local VLP.
# Physics: 50 segments, PVT from pvt_at() per segment, Free Gas Homogeneous, Hydrostatic + Friction.
# Q=0 point is NOT excluded here. Pages exclude it from DISPLAY only.
def vlp_pwf_segmented(Q, Pwh, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id):
    if Q is None or Q < 0:
        Q = 0.0
    if tubing_id is None or tubing_id <= 0 or Depth is None or Depth <= 0:
        return float(Pwh)
    N = 50
    dz = float(Depth) / N
    P = float(Pwh)
    T_surf = 80.0
    D_ft = float(tubing_id) / 12.0
    area_ft2 = np.pi * (D_ft / 2.0) ** 2
    fw = max(0.0, min(1.0, float(WC) / 100.0))
    gamma_o = 141.5 / (131.5 + float(API)) if API > -131 else 0.85
    for i in range(N):
        depth_i = (i + 0.5) * dz
        T_i = T_surf + (float(T_res) - T_surf) * (depth_i / float(Depth))
        pvt = pvt_at(max(P, 50), T_i, API, gas_gravity, GOR)
        Bo, Zf, mu_o = pvt["Bo"], pvt["Z"], pvt["mu_o"]
        Rs = pvt["Rs"]
        Qo = Q * (1 - fw)
        Qw = Q * fw
        V_o = Qo * Bo
        V_w = Qw * 1.0
        GOR_free = max(float(GOR) - Rs, 0.0)
        T_R = T_i + 460.0
        Bg = 0.00504 * max(Zf, 0.1) * T_R / max(P, 50.0)
        V_g = Qo * GOR_free * Bg / 5.615 if Qo > 0 else 0.0
        V_total = V_o + V_w + V_g
        rho_o = gamma_o * 62.4 / max(Bo, 1.0)
        rho_w = 62.4
        rho_g = 2.684 * float(gas_gravity) * max(P, 50.0) / (max(Zf, 0.1) * T_R)
        if V_total > 1e-9:
            rho_mix = (V_o * rho_o + V_w * rho_w + V_g * rho_g) / V_total
        else:
            rho_mix = (1 - fw) * rho_o + fw * rho_w
        q_total_ft3s = V_total * 5.615 / 86400.0
        v_mix = q_total_ft3s / max(area_ft2, 1e-6)
        mu_mix_cps = max(mu_o * (1 - fw) + 1.0 * fw, 0.2)
        mu_lbfts = mu_mix_cps * 0.000672
        Re = rho_mix * max(v_mix, 0.01) * D_ft / max(mu_lbfts, 1e-6)
        if Re < 2000:
            f = max(64.0 / max(Re, 1.0), 0.02)
        else:
            f = 0.316 * Re ** (-0.25)
            f = max(min(f, 0.05), 0.012)
        dP_fric = f * (dz / D_ft) * rho_mix * v_mix ** 2 / (2 * 32.2) / 144.0
        dP_hydro = rho_mix * dz / 144.0
        P = P + dP_hydro + dP_fric
        if P > 15000:
            break
    return float(P)

def get_vlp_segmented_curve(Q_grid, Pwh, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id):
    return np.array([vlp_pwf_segmented(q, Pwh, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id) for q in Q_grid])
