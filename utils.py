# utils.py - Z-PETROL v7 | Sidebar + Auth + Global Well + Chain - FIXED v7.2
# FIX: Removed st.session_state["well_mode"] = ... - it caused StreamlitWidgetAlreadyInstantiated
# FIX v7.3: download_report is now Professional HTML, Auto Multi-Curve, NO page changes needed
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
      <h1 style="margin:4px 0 0 0; font-size:34px; line-height:1.1;">Z-PETROL <span style="color:#FBBF24;">v7</span></h1>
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
        st.markdown('<div style="font-size:12.5px; color:#94A3B8; padding-top:10px; text-align:right;">v7.0.0 • 2026</div>', unsafe_allow_html=True)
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
        st.markdown("### Z-PETROL v7")
        st.caption("Global Well Library")
        mode_chain = st.radio(
            "Well Mode",
            ["Global Well (Excel / Manual)", "Single Mode (Per-App Input)"],
            index=0,
            key="well_mode",
            help="Global: One well feeds all apps. Single: Each app has its own inputs."
        )
        st.markdown("---")
        if mode_chain.startswith("Single"):
            st.info("Single Mode: Each page uses its own inputs. Global Well is ignored.")
            GW = {"field": "Alif", "Pr": 3200.0, "Pb": 2500.0, "Q_test": 1200.0, "Pwf": 2100.0,
                  "GOR": 800.0, "API": 35.0, "WC": 20.0, "Depth": 8000.0, "kh": 1500.0,
                  "PI": 2.5, "PI_manual": 2.5, "S": 5.0, "Bo": 1.25, "mu_o": 1.2, "re_rw": 2000.0, "T_F": 180.0,
                  "gas_gravity": 0.75, "Tubing_ID": 2.875, "THP": 150.0}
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
        st.download_button("Download Excel Template", data=tmpl.to_csv(index=False).encode("utf-8"),
                           file_name="ZPETROL_Well_Template.csv", mime="text/csv", use_container_width=True)
        st.markdown("---")
        st.markdown("**2. Manual Input - Common Well Data**")
        st.caption("Common inputs only. App-specific inputs stay in each page. No hard limits - warnings only.")
        well_manual = st.text_input("Well Name", value="W-01", key="man_well")
        field_manual = st.text_input("Field", value="Alif", key="man_field")
        c1, c2 = st.columns(2)
        Pr_m = c1.number_input("Pr (psi)", value=3200.0, step=50.0, key="man_Pr", help="Reservoir pressure. Typical 500-15000 psi. No hard limit.")
        Pb_m = c2.number_input("Pb (psi)", value=2500.0, step=50.0, key="man_Pb", help="Bubble point pressure. Typical 100-6000 psi.")
        c1, c2 = st.columns(2)
        Qtest_m = c1.number_input("Q_test (bpd)", value=1200.0, step=50.0, key="man_Q", help="Measured test rate. 0 = no test.")
        Pwf_m = c2.number_input("Pwf Test (psi)", value=2100.0, step=50.0, key="man_Pwf", help="Must be < Pr.")
        c1, c2 = st.columns(2)
        GOR_m = c1.number_input("GOR (scf/stb)", value=800.0, step=50.0, key="man_GOR", help="Typical 0-100000. >10000 = gas well.")
        API_m = c2.number_input("API", value=35.0, step=1.0, key="man_API", help="Typical 8-60. <20 = heavy oil.")
        c1, c2 = st.columns(2)
        WC_m = c1.number_input("WC (%)", value=20.0, step=5.0, key="man_WC", help="0 to 100 %. Old limit 99 was wrong.")
        Depth_m = c2.number_input("Depth (ft)", value=8000.0, step=100.0, key="man_Depth", help="Typical 1000-25000 ft.")
        with st.expander("PVT & Reservoir - Advanced"):
            c1, c2 = st.columns(2)
            kh_m = c1.number_input("kh (md-ft)", value=1500.0, step=100.0, key="man_kh", help="Typical 10-50000 md-ft.")
            S_m = c2.number_input("Skin S (Initial)", value=5.0, step=0.5, key="man_S", help="Typical -7 to 50. Negative = stimulated.")
            c1, c2 = st.columns(2)
            Bo_m = c1.number_input("Bo", value=1.25, step=0.01, key="man_Bo", help="Typical 1.0-2.5. From PVT.")
            mu_m = c2.number_input("mu_o (cp)", value=1.2, step=0.1, key="man_mu", help="Typical 0.1-100 cp. Old limit 10 was wrong for heavy oil.")
            c1, c2 = st.columns(2)
            re_rw_m = c1.number_input("re/rw", value=2000.0, step=100.0, key="man_re_rw", help="Must be > 1. Typical 100-10000.")
            T_m = c2.number_input("T (F)", value=180.0, step=5.0, key="man_T", help="Reservoir temperature. Typical 60-400 F.")
            gas_grav_m = st.number_input("Gas Gravity", value=0.75, step=0.01, key="man_gas_grav", help="Typical 0.5-1.2.")
            PI_manual_m = st.number_input("PI Initial (bpd/psi) - Overridden by Z1 Tuning", value=2.5, step=0.1, key="man_PI", help="Initial guess only. Z1 Tuning overrides it.")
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
            GW = {
                "field": str(row.get("Field", row.get("field", "Alif"))),
                "Pr": get(["Pr", "pr", "Pres"], Pr_m),
                "Pb": get(["Pb", "pb", "Pbp"], Pb_m),
                "Q_test": get(["Q_test", "Qtest", "Qo", "Oil_Rate"], Qtest_m),
                "Pwf": get(["Pwf", "pwf", "Pwf_test"], Pwf_m),
                "GOR": get(["GOR", "gor"], GOR_m),
                "API": get(["API", "api"], API_m),
                "WC": get(["WC", "wc", "WaterCut"], WC_m),
                "Depth": get(["Depth", "depth"], Depth_m),
                "kh": get(["kh", "KH"], kh_m),
                "PI": float(effective_PI),
                "PI_manual": float(PI_manual_m),
                "S": get(["S", "Skin", "skin"], S_m),
                "Bo": get(["Bo", "bo"], Bo_m),
                "mu_o": get(["mu_o", "mu"], mu_m),
                "re_rw": get(["re_rw", "re/rw"], re_rw_m),
                "T_F": get(["T_F", "T", "Temp"], T_m),
                "gas_gravity": get(["gas_gravity", "GasGravity"], gas_grav_m),
                "Tubing_ID": get(["Tubing_ID", "Tubing"], 2.875),
                "THP": get(["THP", "thp"], 150.0),
            }
            mode_chain = "Global-Excel"
        else:
            active = well_manual
            GW = {
                "field": field_manual,
                "Pr": float(Pr_m), "Pb": float(Pb_m),
                "Q_test": float(Qtest_m), "Pwf": float(Pwf_m),
                "GOR": float(GOR_m), "API": float(API_m),
                "WC": float(WC_m), "Depth": float(Depth_m),
                "kh": float(kh_m), "PI": float(effective_PI),
                "PI_manual": float(PI_manual_m), "S": float(S_m),
                "Bo": float(Bo_m), "mu_o": float(mu_m),
                "re_rw": float(re_rw_m), "T_F": float(T_m),
                "gas_gravity": float(gas_grav_m),
                "Tubing_ID": 2.875, "THP": 150.0,
            }
            mode_chain = "Global-Manual"
        st.success(f"Active: {active} | {mode_chain}")
        st.caption(f"Pr {GW['Pr']:.0f} | Q_test {GW['Q_test']:.0f} | PI {GW['PI']:.2f} | Pb {GW['Pb']:.0f}")
    return active, GW, mode_chain

def download_report(well_name, page_name, GW, results_dict, df_curve):
    """Professional HTML Report - Auto Multi-Curve, NO page changes needed"""
    from datetime import datetime
    import html as _html
    COLORS = ["#1E3A8A", "#DC2626", "#059669", "#D97706", "#7C3AED", "#0891B2"]
    svg_chart, legend_html = "", ""
    try:
        cols = list(df_curve.columns)
        if len(cols) >= 2:
            if "pwf" in str(cols[0]).lower() and "q" in str(cols[1]).lower():
                x_col, y_cols = cols[1], [cols[0]]
            else:
                x_col, y_cols = cols[0], cols[1:]
            all_series = []
            for y_col in y_cols:
                all_series.append((str(y_col), df_curve[x_col].astype(float).tolist(), df_curve[y_col].astype(float).tolist()))
            try:
                if float(GW.get("Q_test", 0)) > 0 and float(GW.get("Pwf", 0)) > 0:
                    all_series.append(("Test Point", [float(GW["Q_test"])], [float(GW["Pwf"])]))
            except Exception:
                pass
            op = None
            try:
                q_op = st.session_state.get("chain_Q_nodal") or results_dict.get("Q_nodal") or results_dict.get("Q_operating") or results_dict.get("Operating_Q")
                p_op = st.session_state.get("chain_Pwf_nodal") or results_dict.get("Pwf_nodal") or results_dict.get("Pwf_operating") or results_dict.get("Operating_Pwf")
                if q_op is not None and p_op is not None:
                    op = (float(q_op), float(p_op))
            except Exception:
                op = None
            all_x = [x for _, xs, _ in all_series for x in xs]
            all_y = [y for _, _, ys in all_series for y in ys]
            if op:
                all_x.append(op[0]); all_y.append(op[1])
            if all_x and all_y and max(all_x) > 0 and max(all_y) > 0:
                W, H, PAD_L, PAD_B, PAD_T, PAD_R = 560, 340, 48, 36, 12, 12
                xmax, ymax = max(all_x), max(all_y)
                polylines = ""
                for i, (name, xs, ys) in enumerate(all_series):
                    col = COLORS[i % len(COLORS)]
                    if name == "Test Point":
                        px = PAD_L + (xs[0] / xmax) * (W - PAD_L - PAD_R)
                        py = H - PAD_B - (ys[0] / ymax) * (H - PAD_B - PAD_T)
                        polylines += f'<circle cx="{px:.1f}" cy="{py:.1f}" r="6" fill="#DC2626" stroke="white" stroke-width="2" />'
                        legend_html += f'<span style="margin-right:10px; font-size:12px;">🔴 {name}</span>'
                        continue
                    pts = " ".join([f"{PAD_L + (x/xmax)*(W-PAD_L-PAD_R):.1f},{H-PAD_B-(y/ymax)*(H-PAD_B-PAD_T):.1f}" for x, y in zip(xs, ys)])
                    dash = 'stroke-dasharray="6,4"' if "VLP" in name or "Vogel" in name else ""
                    polylines += f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="3" stroke-linejoin="round" {dash} />'
                    legend_html += f'<span style="margin-right:10px; font-size:12px;"><span style="display:inline-block; width:18px; height:3px; background:{col}; vertical-align:middle;"></span> {_html.escape(name)}</span>'
                op_dot = ""
                if op:
                    opx = PAD_L + (op[0]/xmax)*(W-PAD_L-PAD_R)
                    opy = H - PAD_B - (op[1]/ymax)*(H-PAD_B-PAD_T)
                    op_dot = f'<circle cx="{opx:.1f}" cy="{opy:.1f}" r="7" fill="#DC2626" stroke="white" stroke-width="2" /><text x="{opx+10:.1f}" y="{opy-8:.1f}" font-size="11" fill="#DC2626" font-weight="700">Operating Point ({op[0]:,.0f}, {op[1]:,.0f})</text>'
                svg_chart = f"""
                <div class="box"><div class="box-title">📈 Chart - {page_name}</div>
                <div style="margin-bottom:8px;">{legend_html}</div>
                <svg viewBox="0 0 {W} {H}" style="width:100%; height:auto; background:#F8FAFC; border-radius:8px;">
                  <line x1="{PAD_L}" y1="{H-PAD_B}" x2="{W-PAD_R}" y2="{H-PAD_B}" stroke="#CBD5E1" />
                  <line x1="{PAD_L}" y1="{PAD_T}" x2="{PAD_L}" y2="{H-PAD_B}" stroke="#CBD5E1" />
                  {polylines}{op_dot}
                  <text x="{W/2}" y="{H-6}" text-anchor="middle" font-size="11" fill="#64748B">{_html.escape(str(x_col))}</text>
                  <text x="8" y="16" font-size="11" fill="#64748B">Pressure (psi)</text>
                </svg>
                <div style="font-size:12px; color:#64748B; margin-top:6px;">Max X: {xmax:,.0f} | Max Y: {ymax:,.0f} | Curves: {len(all_series)}</div>
                </div>"""
    except Exception:
        svg_chart = ""
    def _fmt(v):
        try:
            f = float(v); return f"{f:,.2f}" if abs(f) < 100 and f != int(f) else f"{f:,.0f}"
        except Exception:
            return str(v)
    input_rows = "".join([f"<tr><td>{l}</td><td><b>{_html.escape(str(_fmt(well_name if k is None else GW.get(k,'-'))))}</b></td></tr>" for l, k in [("Well",None),("Field","field"),("Pr (psi)","Pr"),("Pb (psi)","Pb"),("Q_test (bpd)","Q_test"),("Pwf Test (psi)","Pwf"),("GOR (scf/stb)","GOR"),("API","API"),("WC (%)","WC"),("Depth (ft)","Depth"),("kh (md-ft)","kh"),("Skin S","S"),("PI (bpd/psi)","PI"),("Bo","Bo"),("mu_o (cp)","mu_o"),("re/rw","re_rw"),("T (F)","T_F"),("Gas Gravity","gas_gravity"),("Tubing ID (in)","Tubing_ID"),("THP (psi)","THP")]])
    result_rows = "".join([f'<tr><td>{_html.escape(str(k).replace("_"," "))}</td><td><b>{_html.escape(str(v))}</b></td></tr>' for k, v in results_dict.items()])
    curve_html = ""
    try:
        ch = "".join([f"<th>{_html.escape(str(c))}</th>" for c in df_curve.columns])
        cb = "".join(["<tr>" + "".join([f"<td>{_html.escape(str(_fmt(x)))}</td>" for x in r.tolist()]) + "</tr>" for _, r in df_curve.head(20).iterrows()])
        curve_html = f'<div class="box"><div class="box-title">📋 Curve Data - First 20 Points (Full data in CSV)</div><table class="tbl"><tr>{ch}</tr>{cb}</table></div>'
    except Exception:
        pass
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M')
    html_report = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Z-PETROL v7 - {page_name} - {well_name}</title>
<style>* {{ box-sizing: border-box; }} body {{ font-family: -apple-system, Arial, sans-serif; margin:0; background:#F1F5F9; color:#0F172A; }} .page {{ max-width: 760px; margin: 0 auto; background:white; }} .header {{ background: linear-gradient(135deg,#0F172A,#1E3A8A 55%,#2563EB); color:white; padding:26px 22px 20px 22px; }} .header .top {{ font-size:11px; letter-spacing:2px; opacity:0.75; font-weight:700; }} .header h1 {{ margin:8px 0 0 0; font-size:28px; }} .header h1 span {{ color:#FBBF24; }} .header p {{ margin:6px 0 0 0; opacity:0.88; font-size:13.5px; }} .badge {{ display:inline-block; background:rgba(255,255,255,0.18); padding:4px 10px; border-radius:20px; font-size:12px; margin-top:10px; margin-right:6px; }} .content {{ padding:18px; }} .audit {{ background:#F1F5F9; border-left:4px solid #1E3A8A; padding:10px 12px; border-radius:8px; font-size:13px; margin-bottom:14px; }} .box {{ border:1.5px solid #E2E8F0; border-radius:12px; padding:14px; margin-bottom:14px; }} .box-title {{ font-size:15px; font-weight:800; margin-bottom:10px; }} table.tbl {{ width:100%; border-collapse:collapse; font-size:13.5px; }} table.tbl td, table.tbl th {{ border-bottom:1px solid #E2E8F0; padding:8px 6px; text-align:left; }} table.tbl th {{ background:#F8FAFC; color:#475569; font-size:12px; }} .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }} @media(max-width:560px) {{ .grid {{ grid-template-columns:1fr; }} }} .footer {{ background:#0F172A; color:white; padding:18px 22px; font-size:12.5px; line-height:1.7; }} .footer b {{ color:#FBBF24; }} .footer .small {{ opacity:0.7; }} .method {{ background:#FFFBEB; border:1px solid #FDE68A; padding:12px; border-radius:10px; font-size:12.5px; line-height:1.6; margin-bottom:14px; }}</style></head><body><div class="page">
<div class="header"><div class="top">MINISTRY OF OIL & MINERALS • YEMEN</div><h1>🛢️ Z-PETROL <span>v7</span> - {page_name}</h1><p>Well Performance Report &nbsp;|&nbsp; Darcy + Vogel &nbsp;|&nbsp; Skin Tuning</p><div><span class="badge">● Well: {well_name}</span><span class="badge">Field: {GW.get('field','')}</span><span class="badge">{now_str}</span></div></div>
<div class="content"><div class="audit"><b>Generated:</b> {now_str} &nbsp;|&nbsp; <b>Engineer:</b> Eng. Arzaq Al-Tairy &nbsp;|&nbsp; <b>Version:</b> v7.0.0 &nbsp;|&nbsp; <b>Source:</b> core_physics.py</div>
<div class="grid"><div class="box"><div class="box-title">📥 Inputs - Global Well</div><table class="tbl">{input_rows}</table></div><div class="box"><div class="box-title">📤 Outputs - Results</div><table class="tbl">{result_rows}</table></div></div>
{svg_chart}{curve_html}
<div class="method"><b>Method:</b> Darcy + Vogel (Composite if Pr &gt; Pb, Pure Vogel if Pr &le; Pb) &nbsp;|&nbsp; <b>Tuning:</b> Skin Only. Q_test NOT overwritten. &nbsp;|&nbsp; <b>Chain:</b> Z1 → Z2 → ZPro → ZESP → WellMind → FieldSense</div>
<div style="font-size:12px; color:#94A3B8; text-align:center; padding-bottom:10px;">This report is generated from live well data. Verify inputs before using for operational decisions.</div></div>
<div class="footer"><div><b>Z-PETROL v7</b> &nbsp;|&nbsp; By <b>Eng. Arzaq Al-Tairy</b><br/>Ministry of Oil & Minerals - Yemen</div><div class="small">Contact: arzaq.altairy@gmail.com<br/>© 2026 Eng. Arzaq Al-Tairy - All Rights Reserved &nbsp;|&nbsp; Page 1 of 1</div></div>
</div></body></html>"""
    c1, c2 = st.columns(2)
    with c1:
        st.download_button(f"Download {page_name} Report (.html)", data=html_report.encode("utf-8"), file_name=f"{well_name}_{page_name}_Report.html", mime="text/html", use_container_width=True, key=f"dl_report_{page_name}")
    with c2:
        st.download_button(f"Download {page_name} Curve (.csv)", data=df_curve.to_csv(index=False).encode("utf-8"), file_name=f"{well_name}_{page_name}_Curve.csv", mime="text/csv", use_container_width=True, key=f"dl_curve_{page_name}")
