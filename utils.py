import re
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
        .main .block-container { padding-top: 12px !important; max-width: 520px !important; }
        .stTextInput input { border-radius: 10px !important; border: 1.5px solid #CBD5E1 !important; padding: 12px 14px !important; font-size: 16px !important; }
        .stButton button { border-radius: 10px !important; font-weight: 700 !important; font-size: 16px !important; padding: 12px !important; }
    </style>
    <div style="background: linear-gradient(135deg,#0F172A 0%,#1E3A8A 55%,#2563EB 100%); padding:28px 24px 22px 24px; border-radius:16px 16px 0 0; color:white; text-align:center; margin-top: 18px;">
      <div style="font-size:12px; letter-spacing:2.5px; opacity:0.75; font-weight:700;">MINISTRY OF OIL & MINERALS • YEMEN</div>
      <div style="font-size:52px; margin: 10px 0 0 0;">🛢️</div>
      <h1 style="margin:4px 0 0 0; font-size:34px;">Z-PETROL <span style="color:#FBBF24;">v9</span></h1>
      <p style="margin:8px 0 0 0; opacity:0.88;">Nodal • IPR • ESP • DCA • Monitoring</p>
      <div style="margin-top:14px; display:inline-block; background:rgba(255,255,255,0.14); padding:5px 12px; border-radius:20px; font-size:12.5px;">● Secure Access • Eng. Arzaq Al-Tairy</div>
    </div>
    <div style="background:white; border:1.5px solid #E2E8F0; border-top:none; border-radius:0 0 16px 16px; padding:20px;">
      <div style="font-size:16px; font-weight:700; color:#0F172A;">Welcome back</div>
      <div style="font-size:13.5px; color:#64748B;">Enter your password to continue to your wells.</div>
    </div>
    """, unsafe_allow_html=True)
    pw = st.text_input("Password", type="password", key="login_pw", placeholder="Enter password", label_visibility="collapsed")
    c1, c2 = st.columns([1, 1])
    login = c1.button("Login →", type="primary", use_container_width=True, key="login_btn")
    c2.markdown('<div style="font-size:12.5px; color:#94A3B8; padding-top:10px; text-align:right;">v9.5.0 • 2026</div>', unsafe_allow_html=True)
    st.markdown('<div style="text-align:center; margin-top:16px; font-size:12.5px; color:#94A3B8;">© 2026 Eng. Arzaq Al-Tairy | Ministry of Oil & Minerals<br/>Z1 → Z2 → ZPro → ZESP → WellMind → FieldSense</div>', unsafe_allow_html=True)
    if login:
        if pw == _get_password():
            st.session_state["auth"] = True
            st.session_state["password_correct"] = True
            st.rerun()
        st.error("Incorrect password. Please try again.")
    return False
def check_password_styled():
    return check_password()
def _norm_well_key(well_key):
    if not well_key:
        return well_key
    k = str(well_key).strip().lower()
    if "|" in k:
        field, well = k.split("|", 1)
        return field.strip() + "|" + _norm_well_key(well)
    k = re.sub(r"[\s_]+", "-", k).strip("-")
    return k
def chain_enabled():
    return bool(st.session_state.get("chain_enabled", True))
def get_chain_pi(well_key=None):
    if not chain_enabled():
        return None
    pi = st.session_state.get("chain_PI", None)
    if pi is None:
        return None
    if well_key is not None and _norm_well_key(st.session_state.get("chain_well_key")) != _norm_well_key(well_key):
        return None
    return pi
def set_chain_pi(pi_value, source="Z1", well_key=None):
    if not chain_enabled():
        return
    if pi_value is not None and pi_value > 0:
        st.session_state["chain_PI"] = float(pi_value)
        st.session_state["chain_PI_source"] = source
        if well_key is not None:
            st.session_state["chain_well_key"] = well_key
def get_chain_value(key, default=None):
    if not chain_enabled():
        return default
    return st.session_state.get(key, default)
def set_chain_value(key, value):
    if not chain_enabled():
        return
    st.session_state[key] = value
def clear_chain():
    for k in [k for k in list(st.session_state.keys()) if k.startswith("chain_")]:
        del st.session_state[k]
_CHAIN_FP_KEYS = ["Pr", "Pb", "Q_test", "Pwf_test", "GOR", "API", "WC",
                  "Depth", "MD", "kh", "S", "re_rw", "THP", "Tubing_ID",
                  "T_F", "gas_gravity"]
def chain_fingerprint(GW, pvt_choice, pi_used, has_test):
    parts = []
    for k in _CHAIN_FP_KEYS:
        try:
            parts.append(f"{k}={float(GW.get(k, 0) or 0):.6g}")
        except Exception:
            parts.append(f"{k}={GW.get(k)}")
    parts.append(f"PVT={pvt_choice}")
    parts.append(f"PI={float(pi_used):.6f}")
    parts.append(f"TEST={bool(has_test)}")
    return "|".join(parts)
def set_chain_nodal(well_key, GW, pvt_choice, pi_used, has_test,
                    q_nodal, pwf_nodal, source):
    if not chain_enabled():
        return None
    rec = {
        "well_key": well_key,
        "fingerprint": chain_fingerprint(GW, pvt_choice, pi_used, has_test),
        "Q_nodal": float(q_nodal),
        "Pwf_nodal": float(pwf_nodal),
        "PI": float(pi_used),
        "PVT": str(pvt_choice),
        "has_test": bool(has_test),
        "source": str(source),
    }
    st.session_state["chain_nodal_record"] = rec
    st.session_state["chain_Q_nodal"] = rec["Q_nodal"]
    st.session_state["chain_Pwf_nodal"] = rec["Pwf_nodal"]
    st.session_state["chain_well_key"] = well_key
    st.session_state["chain_nodal_has_test"] = rec["has_test"]
    return rec
def get_chain_nodal(well_key, GW, pvt_choice, pi_used, has_test):
    if not chain_enabled():
        return None
    rec = st.session_state.get("chain_nodal_record")
    if not isinstance(rec, dict):
        return None
    if _norm_well_key(rec.get("well_key")) != _norm_well_key(well_key):
        return None
    if rec.get("fingerprint") != chain_fingerprint(GW, pvt_choice, pi_used, has_test):
        return None
    return rec
def get_template_df():
    return pd.DataFrame([{"Well": "W-01", "Field": "Alif", "Pr": 3200, "Pb": 2500, "Q_test": 1200,
                          "Pwf_test": 2100, "GOR": 800, "API": 35, "WC": 20, "Depth": 8000, "MD": 8000,
                          "kh": 1500, "Skin": 5.0, "PI": 2.5, "Bo": 1.25, "mu_o": 1.2, "re_rw": 2000,
                          "T_F": 180, "gas_gravity": 0.75, "Tubing_ID": 2.875, "THP": 150}])
def _persist():
    return st.session_state.setdefault("_global_well_persist", {})
_ZERO_OK = {"man_Q", "man_Pwf"}
def _seed(key, default):
    p = _persist()
    if key in _ZERO_OK:
        if key not in st.session_state:
            st.session_state[key] = p.get(key, default)
        return
    saved = p.get(key, default)
    if saved in (None, "", 0, 0.0) and default not in (None, "", 0, 0.0):
        saved = default
    if key not in st.session_state or st.session_state[key] in (None, "", 0, 0.0):
        if default not in (None, "", 0, 0.0):
            st.session_state[key] = saved
        elif key not in st.session_state:
            st.session_state[key] = saved
def _save(keys):
    p = _persist()
    for k in keys:
        if k in st.session_state:
            p[k] = st.session_state[k]
_BC_FIELDS = [("THP", "THP / Pwh (psi)", 10.0, 150.0),
              ("Tubing_ID", "Tubing ID (in)", 0.01, 2.875),
              ("MD", "MD (ft)", 100.0, None),
              ("T_F", "T_res (F)", 5.0, 180.0),
              ("gas_gravity", "Gas Gravity", 0.01, 0.75)]
def _bc_store():
    return _persist().setdefault("bc_overrides", {})
def _apply_boundary_conditions(active, GW):
    norm = _norm_well_key(f"{GW['field']}|{active}")
    saved = _bc_store().get(norm, {})
    st.markdown("**3. Boundary Conditions - This Well**")
    st.caption("Single source for Z1 / Z2 / ZPro / ZESP. Saved per well.")
    out = dict(GW)
    edited = {}
    for gw_key, label, step, fallback in _BC_FIELDS:
        try:
            base = float(saved.get(gw_key, GW.get(gw_key)))
        except Exception:
            base = 0.0
        if base <= 0:
            try:
                base = float(GW.get(gw_key))
            except Exception:
                base = 0.0
        if base <= 0:
            base = float(GW.get("Depth", 8000.0)) if fallback is None else fallback
        wkey = f"bc_{gw_key}_{norm}"
        if wkey not in st.session_state or float(st.session_state[wkey]) <= 0:
            st.session_state[wkey] = base
        val = float(st.number_input(label, step=step, key=wkey))
        if val <= 0:
            val = base
        edited[gw_key] = val
        out[gw_key] = val
    _bc_store()[norm] = edited
    if st.button("Reset Boundary to Source Values", key=f"bc_reset_{norm}"):
        _bc_store().pop(norm, None)
        for gw_key, _, _, _ in _BC_FIELDS:
            st.session_state.pop(f"bc_{gw_key}_{norm}", None)
        st.rerun()
    if out["THP"] <= 0:
        st.warning("THP = 0 is not physical. Enter measured THP.")
    return out
_MANUAL_KEYS = ["man_well", "man_field", "man_Pr", "man_Pb", "man_Q", "man_Pwf",
                "man_GOR", "man_API", "man_WC", "man_Depth", "man_kh", "man_S",
                "man_Bo", "man_mu", "man_re_rw", "man_PI"]
def sidebar_global_well():
    with st.sidebar:
        st.markdown("### Z-PETROL v9")
        st.caption("Global Well Library")
        _seed("well_mode_v9", "Chain Mode - Linked Pages")
        if st.session_state.get("well_mode_v9") not in ("Chain Mode - Linked Pages", "Standalone Mode - Independent Pages"):
            st.session_state["well_mode_v9"] = "Chain Mode - Linked Pages"
        selected_mode = st.radio("Well Mode", ["Chain Mode - Linked Pages", "Standalone Mode - Independent Pages"], key="well_mode_v9")
        _save(["well_mode_v9"])
        st.session_state["chain_enabled"] = selected_mode.startswith("Chain")
        if st.session_state["chain_enabled"]:
            st.caption("Pages exchange results in sequence: Z1 to Z2 to ZPro to ZESP to WellMind to FieldSense.")
        else:
            st.caption("Same well data, each page calculates alone. No results pass between pages.")
        st.markdown("---")
        st.markdown("**1. Upload Well Library (Optional)**")
        uploaded = st.file_uploader("Upload Excel / CSV", type=["xlsx", "csv"], key="lib_upload_v9")
        df_lib = st.session_state.get("lib_df")
        if uploaded is not None:
            sig = (uploaded.name, uploaded.size)
            if st.session_state.get("lib_sig") != sig:
                try:
                    df_new = pd.read_csv(uploaded) if uploaded.name.endswith(".csv") else pd.read_excel(uploaded)
                    df_new.columns = [str(c).strip() for c in df_new.columns]
                    st.session_state["lib_df"] = df_new
                    st.session_state["lib_name"] = uploaded.name
                    st.session_state["lib_sig"] = sig
                    df_lib = df_new
                except Exception as e:
                    st.error(f"Excel Error: {e}")
        if df_lib is not None:
            st.success(f"Loaded {len(df_lib)} well(s) - {st.session_state.get('lib_name', '')}")
            if st.button("Clear Library", key="clear_lib_v9"):
                for k in ["lib_df", "lib_name", "lib_sig", "sel_well_excel_v9"]:
                    st.session_state.pop(k, None)
                _persist().pop("sel_well_excel_v9", None)
                st.rerun()
        st.download_button("Download Excel Template", data=get_template_df().to_csv(index=False).encode("utf-8"),
                           file_name="ZPETROL_Well_Template.csv", mime="text/csv", use_container_width=True)
        st.markdown("---")
        st.markdown("**2. Manual Input - Reservoir & Test**")
        st.caption("Boundary conditions are in section 3 below, per well.")
        for k, d in zip(_MANUAL_KEYS,
                        ["W-01", "Alif", 3200.0, 2500.0, 1200.0, 2100.0, 800.0, 35.0, 20.0,
                         8000.0, 1500.0, 5.0, 1.25, 1.2, 2000.0, 2.5]):
            _seed(k, d)
        well_manual = st.text_input("Well Name", key="man_well")
        field_manual = st.text_input("Field", key="man_field")
        c1, c2 = st.columns(2)
        Pr_m = c1.number_input("Pr (psi)", step=50.0, key="man_Pr")
        Pb_m = c2.number_input("Pb (psi)", step=50.0, key="man_Pb")
        c1, c2 = st.columns(2)
        Qtest_m = c1.number_input("Q_test (bpd)", step=50.0, key="man_Q")
        Pwf_m = c2.number_input("Pwf Test (psi)", step=50.0, key="man_Pwf")
        c1, c2 = st.columns(2)
        GOR_m = c1.number_input("GOR (scf/stb)", step=50.0, key="man_GOR")
        API_m = c2.number_input("API", step=1.0, key="man_API")
        c1, c2 = st.columns(2)
        WC_m = c1.number_input("WC (%)", step=5.0, key="man_WC")
        Depth_m = c2.number_input("Depth TVD (ft)", step=100.0, key="man_Depth")
        with st.expander("PVT & Reservoir - Advanced"):
            c1, c2 = st.columns(2)
            kh_m = c1.number_input("kh (md-ft)", step=100.0, key="man_kh")
            S_m = c2.number_input("Skin S (Initial)", step=0.5, key="man_S")
            c1, c2 = st.columns(2)
            Bo_m = c1.number_input("Bo", step=0.01, key="man_Bo")
            mu_m = c2.number_input("mu_o (cp)", step=0.1, key="man_mu")
            re_rw_m = st.number_input("re/rw", step=100.0, key="man_re_rw")
            PI_manual_m = st.number_input("PI Initial (bpd/psi) - Overridden by Z1 Tuning", step=0.1, key="man_PI")
        _save(_MANUAL_KEYS)
        if st.button("Reset to Default Well", key="reset_default_v9"):
            for k in _MANUAL_KEYS + ["use_manual_v9"]:
                st.session_state.pop(k, None)
                _persist().pop(k, None)
            st.rerun()
        _seed("use_manual_v9", False)
        use_manual = st.checkbox("Use Manual Input", key="use_manual_v9")
        _save(["use_manual_v9"])
        st.markdown("---")
        if df_lib is not None and len(df_lib) > 0 and not use_manual:
            well_col = next((c for c in df_lib.columns if c.lower() in ["well", "well_name", "wellname"]), df_lib.columns[0])
            field_col = next((c for c in df_lib.columns if c.lower() == "field"), None)
            labels = [f"{str(r[field_col]) if field_col and pd.notna(r[field_col]) else '?'} | {r[well_col]} | row {i + 1}"
                      for i, (_, r) in enumerate(df_lib.iterrows())]
            if st.session_state.get("sel_well_excel_v9") not in labels:
                saved = _persist().get("sel_well_excel_v9")
                if saved in labels:
                    st.session_state["sel_well_excel_v9"] = saved
                else:
                    st.session_state.pop("sel_well_excel_v9", None)
            sel = st.selectbox("Select Well", labels, key="sel_well_excel_v9")
            _save(["sel_well_excel_v9"])
            row = df_lib.iloc[labels.index(sel)]
            active = str(row[well_col])
            field_val = str(row[field_col]) if field_col and pd.notna(row[field_col]) else "Alif"
            def get(col_list, default, positive=False):
                for col in col_list:
                    if col in df_lib.columns:
                        try:
                            v = float(row[col])
                            if pd.notna(v) and not (positive and v <= 0):
                                return v
                        except Exception:
                            pass
                return default
            depth_v = get(["Depth", "depth", "TVD"], 8000.0, positive=True)
            GW = {"field": field_val, "Pr": get(["Pr", "pr", "Pres"], 3200.0, True),
                  "Pb": get(["Pb", "pb", "Pbp"], 2500.0, True),
                  "Q_test": get(["Q_test", "Qtest", "Qo", "Oil_Rate"], 0.0, True),
                  "Pwf": get(["Pwf", "pwf", "Pwf_test"], 0.0, True),
                  "Pwf_test": get(["Pwf_test", "Pwf", "pwf"], 0.0, True),
                  "GOR": get(["GOR", "gor"], 800.0, True), "API": get(["API", "api"], 35.0, True),
                  "WC": get(["WC", "wc", "WaterCut"], 0.0), "Depth": depth_v,
                  "MD": get(["MD", "md"], depth_v, True), "kh": get(["kh", "KH"], 1500.0, True),
                  "PI": get(["PI", "pi"], float(PI_manual_m), True),
                  "PI_manual": get(["PI", "pi"], float(PI_manual_m), True),
                  "S": get(["S", "Skin", "skin"], 5.0), "Bo": get(["Bo", "bo"], 1.25, True),
                  "mu_o": get(["mu_o", "mu"], 1.2, True), "re_rw": get(["re_rw", "re/rw"], 2000.0, True),
                  "T_F": get(["T_F", "T", "Temp"], 180.0, True),
                  "gas_gravity": get(["gas_gravity", "GasGravity"], 0.75, True),
                  "Tubing_ID": get(["Tubing_ID", "Tubing"], 2.875, True),
                  "THP": get(["THP", "thp", "Pwh"], 150.0, True)}
            source_mode = "Global-Excel"
        else:
            active = well_manual
            GW = {"field": field_manual, "Pr": float(Pr_m), "Pb": float(Pb_m), "Q_test": float(Qtest_m),
                  "Pwf": float(Pwf_m), "Pwf_test": float(Pwf_m), "GOR": float(GOR_m), "API": float(API_m),
                  "WC": float(WC_m), "Depth": float(Depth_m), "MD": float(Depth_m), "kh": float(kh_m),
                  "PI": float(PI_manual_m), "PI_manual": float(PI_manual_m), "S": float(S_m), "Bo": float(Bo_m),
                  "mu_o": float(mu_m), "re_rw": float(re_rw_m), "T_F": 180.0,
                  "gas_gravity": 0.75, "Tubing_ID": 2.875, "THP": 150.0}
            source_mode = "Global-Manual"
        st.markdown("---")
        GW = _apply_boundary_conditions(active, GW)
        st.markdown("---")
        if st.session_state["chain_enabled"]:
            chain_pi = get_chain_pi(well_key=f"{GW['field']}|{active}")
            if chain_pi is not None:
                st.success(f"Chain PI (from {st.session_state.get('chain_PI_source', 'Z1')}): {chain_pi:.3f} bpd/psi")
                st.caption("Z1 Tuning for THIS well overrides Manual PI in all pages.")
                if st.button("Clear Chain PI - Use Manual", key="clear_chain_btn"):
                    clear_chain()
                    st.rerun()
            else:
                st.caption(f"PI (Manual, no tuning for this well): {GW['PI_manual']:.3f}")
        else:
            st.caption("Standalone: Chain PI is not read or written.")
        mode_chain = f"{'Chain' if st.session_state['chain_enabled'] else 'Standalone'} | {source_mode}"
        st.success(f"Active: {active} | {mode_chain}")
        st.caption(f"Pr {GW['Pr']:.0f} | Q_test {GW['Q_test']:.0f} | Pb {GW['Pb']:.0f} | THP {GW['THP']:.0f}")
        st.session_state["active_well_key"] = f"{GW['field']}|{active}"
        st.session_state["active_GW"] = GW
    return active, GW, mode_chain
def download_report(well_name, page_name, GW, results_dict, df_curve, diagnosis=None):
    # v9.7: fixed tables, full IPR axis, separated point labels.
    from datetime import datetime
    import html as _html
    import math as _math
    results_dict = results_dict or {}
    def _norm(k):
        return str(k).lower().replace(" ", "").replace("_", "").replace("-", "").replace("/", "").replace("%", "pct")
    def _find(priority):
        m = {_norm(k): k for k in results_dict}
        for want in priority:
            if want in m:
                try:
                    return float(results_dict[m[want]])
                except Exception:
                    return results_dict[m[want]]
        return None
    def _get(want):
        for k, v in results_dict.items():
            if _norm(k) == want:
                return v
        return None
    _skin_live = _find(["skintuned", "skintunedz1", "skinlive", "skin"])
    PVT_KEYS = {"bo", "boatpwf", "boatpwftest", "boatpip", "muo", "muoatpwf", "muoatpwftest", "mu", "muatpwf", "muatpip", "rs", "rsatpwf", "rsatpwftest", "rsatpip", "z", "zatpwf", "zatpwftest", "zatpip", "zfactor", "bg", "boatpwflive", "muoatpwflive"}
    DIAG_KEYS = {"status", "severity", "diagnosis", "action", "recommendation", "gashandling", "anomaly"}
    DROP_KEYS = {"alerts", "rerw", "regime", "welltype", "cgas", "ngas", "qatpwftest", "qtestbpd", "qtest", "qtestlibrarybpd", "qnodalfromzpro", "qnodalfromzprobpd", "tres", "tresf", "model"}
    DROP_IF_ZERO = {"gfrscfstb", "gasflaredmscfd", "wcnewcalcpct"}
    pvt_items, result_items, diag_items = [], [], {}
    _seen = set()
    for k, v in results_dict.items():
        nk = _norm(k)
        if nk in _seen or nk in DROP_KEYS:
            continue
        if nk in DROP_IF_ZERO:
            try:
                if float(str(v).replace("%", "")) == 0:
                    continue
            except Exception:
                pass
        _seen.add(nk)
        if nk in DIAG_KEYS:
            diag_items[nk] = v
        elif nk in PVT_KEYS:
            pvt_items.append((k, v))
        else:
            result_items.append((k, v))
    if isinstance(diagnosis, dict):
        for k, v in diagnosis.items():
            diag_items[_norm(k)] = v
    UNITS = {"bo": "RB/STB", "boatpwf": "RB/STB", "boatpwftest": "RB/STB", "boatpwflive": "RB/STB", "boatpip": "RB/STB", "muo": "cp", "muoatpwf": "cp", "muoatpwftest": "cp", "muoatpwflive": "cp", "mu": "cp", "muatpwf": "cp", "muatpip": "cp", "rs": "scf/stb", "rsatpwf": "scf/stb", "rsatpwftest": "scf/stb", "rsatpip": "scf/stb", "pi": "bpd/psi", "pidarcy": "bpd/psi", "piused": "bpd/psi", "pituned": "bpd/psi", "pifromz1": "bpd/psi", "pifromz1bpdpsi": "bpd/psi", "pimanual": "bpd/psi", "pilivebpdpsi": "bpd/psi", "aof": "STB/D", "aofbpd": "STB/D", "qb": "STB/D", "qmax": "STB/D", "qnodal": "STB/D", "qnodalbpd": "STB/D", "qoperating": "STB/D", "qdesign": "STB/D", "qdesignbpd": "STB/D", "qoildesignbpd": "STB/D", "qlivebpd": "STB/D", "qexpectedvogelbpd": "STB/D", "gapbpd": "STB/D", "gaptotest": "STB/D", "actualnowbpd": "STB/D", "expectedvogelbpd": "STB/D", "qvogelatpwftestbpd": "STB/D", "gaptestbpd": "STB/D", "pwfnodal": "psi", "pwfnodalpsi": "psi", "pwfoperating": "psi", "pwf": "psi", "pr": "psi", "pb": "psi", "drawdown": "psi", "pip": "psi", "pippsi": "psi", "pwfdesign": "psi", "pwfdesignpsi": "psi", "pwhthp": "psi", "pwflivepsi": "psi", "psengineerpsi": "psi", "pwfcurrent": "psi", "vlpatqtestpsi": "psi", "vlperrorpsi": "psi", "tdh": "ft", "tdhft": "ft", "tdhactualft": "ft", "pumpdepthft": "ft", "pumpdepth": "ft", "frictionft": "ft", "tubingid": "in", "efficiency": "%", "wellefficiency": "%", "gappct": "%", "gaptestpct": "%", "topconfidence": "%", "wcnewcalcpct": "%", "pumpatbeppct": "%", "breakthroughday": "days", "npv": "USD", "npvusd": "USD", "payout": "months", "amps": "A", "ampsa": "A", "hp": "HP", "hhp": "HP", "bhp": "HP", "kw": "kW", "eurremainingstb": "STB", "gasflaredmscfd": "Mscf/d", "gfrscfstb": "scf/stb", "stages": "-", "bepbpd": "STB/D", "bep": "STB/D", "headperstageft": "ft/stage", "totalheadft": "ft", "deltappsi": "psi", "frictionpsi": "psi", "friction": "psi", "hydrostaticpsi": "psi", "gradmix": "psi/ft", "gradmixpsift": "psi/ft", "sgmix": "-"}
    def _fmt(v, key=None):
        try:
            f = float(str(v).replace("%", ""))
        except Exception:
            return str(v)
        nk = _norm(key or "")
        if "efficiency" in nk or nk in ("gappct", "gaptestpct", "pumpatbeppct"):
            return f"{f:.1f}"
        if "skin" in nk or nk in ("headperstageft", "sgmix"):
            return f"{f:.2f}"
        if nk == "gradmixpsift":
            return f"{f:.3f}"
        if nk.startswith("pi") and "pip" not in nk:
            return f"{f:.3f}"
        if abs(f) >= 100:
            return f"{f:,.0f}"
        return f"{f:,.4f}".rstrip("0").rstrip(".")
    def _label(k):
        s = str(k).strip()
        if s.upper() == "TUNED_BY_SKIN":
            return "Tuned by Skin"
        if "Darcy + Vogel (Composite)" in s and len(s) > 80:
            return "Darcy + Vogel (Composite)"
        s = s.replace("_", " ")
        for suf in (" bpd/psi", " bpd", " psi", " ft", " pct", " A"):
            if s.endswith(suf) and len(s) > len(suf) + 2:
                s = s[: -len(suf)]
        return s
    def _value(v):
        if isinstance(v, str):
            t = v.strip()
            if t.upper() == "TUNED_BY_SKIN":
                return "Tuned by Skin"
            if "WARN_S_TUNED" in t:
                return "Tuned by Skin - Check kh/Test"
            if t.startswith("INFO:"):
                return t.replace("INFO:", "").strip().title()
            if "Darcy + Vogel (Composite)" in t and len(t) > 80:
                return "Darcy + Vogel (Composite)"
            if t.lower().startswith("two-phase"):
                return "Two-Phase Flow"
            if "Manual" in t and "Z1" in t:
                return "Manual (Z1 not run)"
            if t.startswith("Z1 Tuned"):
                return "Z1 Tuned"
            if "ZPro" in t and len(t) > 14:
                return "ZPro Nodal"
            if t.lower().startswith("chan"):
                return "Chan: Water Breakthrough" if "water" in t.lower() else "Chan: See WellMind"
            if "shutoff" in t.lower() and len(t) > 30:
                return "Shutoff: See WellMind"
        return v
    COL4 = '<colgroup><col style="width:30%"><col style="width:20%"><col style="width:30%"><col style="width:20%"></colgroup>'
    COL6 = '<colgroup><col style="width:27%"><col style="width:13%"><col style="width:10%"><col style="width:27%"><col style="width:13%"><col style="width:10%"></colgroup>'
    input_pairs = [("Reservoir Pressure Pr", f"{_fmt(GW.get('Pr', '-'))} psi", "Bubble Point Pb", f"{_fmt(GW.get('Pb', '-'))} psi"), ("Bottom Hole Pressure Pwf", f"{_fmt(GW.get('Pwf', '-'))} psi", "Flow Rate Q", f"{_fmt(GW.get('Q_test', '-'))} STB/D"), ("Permeability-Thickness kh", f"{_fmt(GW.get('kh', '-'))} mD-ft", "Skin Factor S (Initial)", f"{_fmt(GW.get('S', '-'))}"), ("THP / Pwh", f"{_fmt(GW.get('THP', GW.get('Pwh', '-')))} psi", "Tubing ID", f"{_fmt(GW.get('Tubing_ID', '-'))} in"), ("API Gravity", f"{_fmt(GW.get('API', '-'))}", "Water Cut", f"{_fmt(GW.get('WC', '-'))} %"), ("GOR", f"{_fmt(GW.get('GOR', '-'))} scf/stb", "Depth TVD / MD", f"{_fmt(GW.get('Depth', '-'))} / {_fmt(GW.get('MD', '-'))} ft")]
    input_html = "".join(f"<tr><td>{a}</td><td><b>{v}</b></td><td>{b}</td><td><b>{w}</b></td></tr>" for a, v, b, w in input_pairs)
    pvt_html = ""
    if pvt_items:
        rows = ""
        for i in range(0, len(pvt_items), 2):
            left = pvt_items[i]
            right = pvt_items[i + 1] if i + 1 < len(pvt_items) else (None, None)
            cells = f"<td>{_html.escape(_label(left[0]))}</td><td><b>{_fmt(left[1], left[0])} {UNITS.get(_norm(left[0]), '-')}</b></td>"
            cells += f"<td>{_html.escape(_label(right[0]))}</td><td><b>{_fmt(right[1], right[0])} {UNITS.get(_norm(right[0]), '-')}</b></td>" if right[0] else "<td></td><td></td>"
            rows += f"<tr>{cells}</tr>"
        pvt_html = f'<div class="sec-title">1.5 PVT AT Pwf - Vasquez-Beggs + DAK</div><table>{COL4}<tr><th>Property</th><th>Value</th><th>Property</th><th>Value</th></tr>{rows}</table>'
    def _cell(item):
        if item is None:
            return "<td></td><td></td><td></td>"
        k, v = item
        v = _value(v)
        try:
            disp, unit = _fmt(v, k), UNITS.get(_norm(k), "-")
        except Exception:
            disp, unit = _html.escape(str(v)), "-"
        return f"<td>{_html.escape(_label(k))}</td><td><b>{disp}</b></td><td>{unit}</td>"
    _half = (len(result_items) + 1) // 2
    _left, _right = result_items[:_half], result_items[_half:]
    result_html = ""
    for i in range(_half):
        result_html += f"<tr>{_cell(_left[i])}{_cell(_right[i] if i < len(_right) else None)}</tr>"
    chart_html = ""
    try:
        pn = str(page_name).lower()
        is_zesp = "zesp" in pn
        if "wellmind" not in pn and "zassistant" not in pn:
            df = pd.DataFrame(df_curve).copy()
            cols = list(df.columns)
            if len(cols) >= 2:
                q_col = next((c for c in cols if "q" in str(c).lower() and "test" not in str(c).lower() and "pwf" not in str(c).lower()), cols[0])
                df = df[df[q_col].astype(float) > 0].reset_index(drop=True)
                if is_zesp and len(df) >= 3:
                    ys = df.iloc[:, 1].astype(float).tolist()
                    cut = next((i for i, y in enumerate(ys) if y <= min(ys) + 1.0), len(ys) - 1)
                    if cut >= 5:
                        df = df.iloc[:cut + 1].reset_index(drop=True)
                x_col, y_cols = (cols[0], cols[1:]) if "q" in str(cols[0]).lower() else (cols[1], [cols[0]])
                series = [(str(c), df[x_col].astype(float).tolist(), df[c].astype(float).tolist()) for c in y_cols]
                op = None
                if is_zesp:
                    qo = _get("qdesignbpd") or _get("qdesign")
                    po = _get("tdhft") or _get("tdh")
                    if qo is not None and po is not None:
                        op = (float(str(qo).replace(",", "")), float(str(po).replace(",", "")))
                elif any(s in pn for s in ("z2", "zpro", "nodal")):
                    qo = _get("qnodal") or _get("qoperating") or st.session_state.get("chain_Q_nodal")
                    po = _get("pwfnodal") or _get("pwfoperating") or st.session_state.get("chain_Pwf_nodal")
                    if qo is not None and po is not None:
                        op = (float(qo), float(po))
                qt = pt = None
                if not is_zesp:
                    try:
                        qt, pt = float(GW.get("Q_test", 0)), float(GW.get("Pwf", 0))
                        if not (qt > 0 and pt > 0):
                            qt = pt = None
                    except Exception:
                        qt = pt = None
                all_x = [x for _, xs, _ in series for x in xs] + ([op[0]] if op else []) + ([qt] if qt else [])
                all_y = [y for _, _, ys in series for y in ys] + ([op[1]] if op else []) + ([pt] if pt else [])
                if all_x and all_y and max(all_x) > 0 and max(all_y) > 0:
                    W, H, L, R, T, B = 620, (175 if diag_items else 215), 50, 10, 18, 28
                    raw_xmax = max(all_x)
                    step = 10 ** _math.floor(_math.log10(raw_xmax)) / 2.0 if raw_xmax > 0 else 500.0
                    xmax = _math.ceil(raw_xmax / step) * step
                    ymax = _math.ceil((max(all_y) if is_zesp else max(float(GW.get("Pr", max(all_y))), max(all_y))) / 1000.0) * 1000.0
                    def X(x):
                        return L + (x / xmax) * (W - L - R)
                    def Y(y):
                        return (H - B) - (y / ymax) * (H - T - B)
                    COLORS = ["#1E3A8A", "#DC2626", "#059669", "#D97706"]
                    polylines, legend = "", ""
                    for i, (name, xs, ys) in enumerate(series):
                        col = COLORS[i % len(COLORS)]
                        pts = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in zip(xs, ys) if x <= xmax)
                        dash = 'stroke-dasharray="6,4"' if "VLP" in name else ""
                        polylines += f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.5" {dash} />'
                        lbl = "VLP" if "VLP" in name else "Pump Curve (Approx)" if is_zesp and i == 0 else "Expected Vogel" if "fieldsense" in pn and i == 0 else "IPR (Vogel)" if ("z2" in pn or "zpro" in pn) and i == 0 else "IPR Curve - Darcy + Vogel" if i == 0 else name
                        legend += f'<span style="margin-right:10px; font-size:9px;"><span style="display:inline-block; width:14px; height:2px; background:{col}; vertical-align:middle;"></span> {_html.escape(lbl)}</span>'
                    pb_line = ""
                    if not is_zesp:
                        try:
                            pb = float(GW.get("Pb", 0))
                            if 0 < pb < ymax:
                                ly = min(max(Y(pb) - 4, T + 8), H - B - 4)
                                pb_line = f'<line x1="{L}" y1="{Y(pb):.1f}" x2="{W-R}" y2="{Y(pb):.1f}" stroke="#16A34A" stroke-dasharray="5,4" /><text x="{W-R-4}" y="{ly:.1f}" font-size="9" fill="#16A34A" text-anchor="end">Pb = {pb:,.0f} psi</text>'
                        except Exception:
                            pass
                    tdh_line = f'<line x1="{L}" y1="{Y(op[1]):.1f}" x2="{W-R}" y2="{Y(op[1]):.1f}" stroke="#D97706" stroke-dasharray="5,4" /><text x="{W-R-2}" y="{min(max(Y(op[1])-4, T+8), H-B-4):.1f}" font-size="9" fill="#D97706" text-anchor="end">TDH = {op[1]:,.0f} ft</text>' if is_zesp and op else ""
                    test_dot = ""
                    if qt:
                        ly = min(max(Y(pt) - 10, T + 8), H - B - 4)
                        test_dot = f'<circle cx="{X(qt):.1f}" cy="{Y(pt):.1f}" r="4.5" fill="#DC2626" stroke="white" /><text x="{X(qt)-8:.1f}" y="{ly:.1f}" font-size="9" fill="#DC2626" text-anchor="end">Test: Q={qt:,.0f}, Pwf={pt:,.0f}</text>'
                    op_dot = ""
                    if op:
                        ly = min(max(Y(op[1]) + 16, T + 8), H - B - 4)
                        lbl = f"Design: Q={op[0]:,.0f}, TDH={op[1]:,.0f} ft" if is_zesp else f"Operating Point: Q={op[0]:,.0f}, Pwf={op[1]:,.0f}"
                        op_dot = f'<circle cx="{X(op[0]):.1f}" cy="{Y(op[1]):.1f}" r="5.5" fill="#10B981" stroke="white" /><text x="{X(op[0])-8:.1f}" y="{ly:.1f}" font-size="9" fill="#059669" font-weight="700" text-anchor="end">{lbl}</text>'
                    grid = ""
                    for i in range(5):
                        vv, yy = (i / 4.0) * ymax, Y((i / 4.0) * ymax)
                        grid += f'<line x1="{L}" y1="{yy:.1f}" x2="{W-R}" y2="{yy:.1f}" stroke="#E2E8F0" /><text x="{L-6}" y="{yy+3:.1f}" font-size="9" fill="#64748B" text-anchor="end">{vv:,.0f}</text>'
                        vv, xx = (i / 4.0) * xmax, X((i / 4.0) * xmax)
                        _anchor = "end" if i == 4 else "middle"
                        grid += f'<line x1="{xx:.1f}" y1="{T}" x2="{xx:.1f}" y2="{H-B}" stroke="#E2E8F0" /><text x="{xx:.1f}" y="{H-B+14}" font-size="9" fill="#64748B" text-anchor="{_anchor}">{vv:,.0f}</text>'
                    title = "ESP - Pump Curve - Head vs Rate" if is_zesp else "FieldSense - Live vs Vogel" if "fieldsense" in pn else "Nodal - IPR vs VLP" if ("z2" in pn or "zpro" in pn) else "Inflow Performance Relationship - IPR"
                    chart_html = f'<div class="sec-title">3. CHART</div><div style="text-align:center; font-size:11px; font-weight:700; margin:4px 0 2px 0;">{title}</div><div style="font-size:9px; margin-bottom:2px;">{legend}</div><svg viewBox="0 0 {W} {H}" style="width:100%; height:auto; background:white;"><rect x="{L}" y="{T}" width="{W-L-R}" height="{H-T-B}" fill="none" stroke="#0F172A" />{grid}{polylines}{pb_line}{tdh_line}{test_dot}{op_dot}<text x="{W/2}" y="{H-4}" text-anchor="middle" font-size="10">Flow Rate Q (STB/Day)</text><text x="10" y="{H/2}" text-anchor="middle" font-size="10" transform="rotate(-90 10 {H/2})">{"Head (ft)" if is_zesp else "Pressure (psi)"}</text></svg>'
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
                act = "Continue monitoring - On target." if "NORMAL" in str(stt).upper() else "Continue monitoring. Check WellMind for fault diagnosis."
            if str(sev) == "-":
                sev = "NORMAL" if "NORMAL" in str(stt).upper() else "CRITICAL" if "CRITICAL" in str(stt).upper() else "WARNING"
        gas = diag_items.get("gashandling", "")
        diag_html = f'<div class="sec-title">4. ANOMALY &amp; GAS HANDLING</div><table><colgroup><col style="width:18%"><col style="width:32%"><col style="width:18%"><col style="width:32%"></colgroup><tr><th>Status</th><td><b>{_html.escape(str(stt))}</b></td><th>Severity</th><td><b>{_html.escape(str(sev))}</b></td></tr><tr><th>Diagnosis</th><td colspan="3">{_html.escape(str(diag))}</td></tr><tr><th>Action</th><td colspan="3">{_html.escape(str(act))}</td></tr>{f"<tr><th>Gas Handling</th><td colspan=3>{_html.escape(str(gas))}</td></tr>" if gas else ""}</table>'
    skin_note = ""
    try:
        if _skin_live is not None and abs(float(_skin_live) - float(GW.get("S", 0))) >= 3:
            skin_note = f'<div style="font-size:8.5px; color:#DC2626; text-align:center; margin-top:4px; font-weight:700;">Note: Skin changed from Initial {float(GW.get("S", 0)):.2f} to Tuned {float(_skin_live):.2f} to match test - Verify kh / test validity.</div>'
    except Exception:
        pass
    pn = str(page_name).lower()
    titles = {"z1": "Z1 - Well Performance v9 - Professional Report", "z2": "Z2 - Advanced IPR v9 - Professional Report", "zpro": "ZPro - Nodal Analysis v9 - Professional Report", "zesp": "ZESP - ESP Design v9 - Professional Report", "wellmind": "WellMind - DCA Forecast v9 - Professional Report", "fieldsense": "FieldSense - Field Monitoring v9 - Professional Report", "zassistant": "ZAssistant - AI Assistant v9 - Professional Report"}
    report_title = next((v for k, v in titles.items() if pn.startswith(k)), f"{page_name} - Professional Report")
    results_title = ("2. RESULTS - Nodal - IPR vs VLP" if pn.startswith("z2") else "2. RESULTS - Nodal Analysis" if pn.startswith("zpro") else "2. RESULTS - ESP Design" if pn.startswith("zesp") else "2. RESULTS - WellMind DCA" if pn.startswith("wellmind") else "2. RESULTS - FieldSense Monitoring" if pn.startswith("fieldsense") else "2. RESULTS - ZAssistant Summary" if pn.startswith("zassistant") else "2. RESULTS - Darcy PI + Vogel IPR")
    footer_skin = f"{float(_skin_live):.2f} (Tuned)" if _skin_live is not None else f"{GW.get('S', '-')} (Initial)"
    html_report = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{report_title} - {well_name}</title><style>@page {{ size: A4; margin: 10mm; }} * {{ box-sizing: border-box; }} body {{ font-family: Arial, sans-serif; margin:0; background:#E5E7EB; }} .page {{ width: 210mm; max-width:100%; margin: 0 auto; background:white; padding: 10mm 10mm 6mm 10mm; overflow:hidden; }} .top-title {{ text-align:center; font-size:14px; font-weight:800; color:#1E3A8A; }} .top-sub {{ text-align:center; font-size:8.5px; color:#475569; margin:2px 0 6px 0; border-bottom:2.5px solid #1E3A8A; padding-bottom:5px; }} .sec-title {{ background:#1E3A8A; color:white; font-size:11px; font-weight:800; padding:4px 8px; margin:7px 0 0 0; }} table {{ width:100%; max-width:100%; border-collapse:collapse; table-layout:fixed; font-size:9.5px; }} td, th {{ border:1px solid #94A3B8; padding:3px 5px; text-align:left; word-wrap:break-word; overflow-wrap:anywhere; }} th {{ background:#DBEAFE; font-size:9px; }} svg {{ max-width:100%; }} .foot {{ border-top:1px solid #0F172A; margin-top:7px; padding-top:4px; font-size:8px; color:#475569; text-align:center; }} .foot2 {{ font-size:8px; color:#94A3B8; text-align:center; margin-top:2px; }} @media print {{ body {{ background:white; }} .page {{ width:auto; padding:0; }} }} @media(max-width:700px) {{ .page {{ width:100%; padding:12px; }} table {{ font-size:8.5px; }} }}</style></head><body><div class="page"><div class="top-title">{report_title}</div><div class="top-sub">Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} &nbsp;|&nbsp; Darcy PI + Vogel IPR &nbsp;|&nbsp; PVT: Vasquez-Beggs &nbsp;|&nbsp; DAK &nbsp;|&nbsp; Well: {well_name} &nbsp;|&nbsp; Field: {GW.get('field', '')}</div><div class="sec-title">1. INPUT DATA</div><table>{COL4}<tr><th>Parameter</th><th>Value</th><th>Parameter</th><th>Value</th></tr>{input_html}</table>{pvt_html}<div class="sec-title">{results_title}</div><table>{COL6}<tr><th>Calculated Parameter</th><th>Value</th><th>Unit</th><th>Calculated Parameter</th><th>Value</th><th>Unit</th></tr>{result_html}</table>{chart_html}{diag_html}{skin_note}<div class="foot">Darcy PI &nbsp;|&nbsp; Vogel below Pb &nbsp;|&nbsp; PVT: Vasquez-Beggs &nbsp;|&nbsp; DAK &nbsp;|&nbsp; Skin: {footer_skin} &nbsp;|&nbsp; Tuning: Prosper Style</div><div class="foot2">© 2026 Eng. Arzaq Al-Tairy &nbsp;|&nbsp; Z-PETROL Ecosystem &nbsp;|&nbsp; Ministry of Oil &amp; Minerals - Yemen &nbsp;|&nbsp; Page 1 of 1</div></div></body></html>"""
    c1, c2 = st.columns(2)
    c1.download_button(f"Download {page_name} Report", data=html_report.encode("utf-8"), file_name=f"{well_name}_{page_name}_Report.html", mime="text/html", use_container_width=True, key=f"dl_report_{page_name}")
    c2.download_button(f"Download {page_name} Curve (.csv)", data=pd.DataFrame(df_curve).to_csv(index=False).encode("utf-8"), file_name=f"{well_name}_{page_name}_Curve.csv", mime="text/csv", use_container_width=True, key=f"dl_curve_{page_name}")
