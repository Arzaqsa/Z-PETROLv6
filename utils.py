# utils.py - Z-PETROL v7 | Sidebar + Auth + Global Well + Chain
# Rules:
# 1. English Only - No Arabic in code
# 2. Common Inputs (from Global Well) + App-Specific Inputs (in each page)
# 3. Chain: Z1 tuned PI -> Z2 -> ZPro -> ZESP, stored in session_state
# 4. Password never shown in UI
import streamlit as st
import pandas as pd

# --- Default Password - Change in Streamlit Secrets for production ---
DEFAULT_PASSWORD = "zpetrol2026"

def _get_password():
    try:
        return st.secrets.get("APP_PASSWORD", DEFAULT_PASSWORD)
    except Exception:
        return DEFAULT_PASSWORD

def check_password():
    if "auth" not in st.session_state:
        st.session_state["auth"] = False
    if st.session_state["auth"]:
        return True
    st.markdown("""
    <div style="background: linear-gradient(135deg,#0F172A,#1E3A8A); padding:28px; border-radius:14px; color:white; text-align:center; max-width:520px; margin: 40px auto;">
      <h1 style="margin:0;">🛢️ Z-PETROL v7</h1>
      <p style="opacity:0.9; margin-top:8px;">Integrated Well Performance System</p>
      <p style="opacity:0.7; font-size:13px;">Eng. Arzaq Al-Tairy | Ministry of Oil & Minerals - Yemen</p>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("### Login")
    pw = st.text_input("Password", type="password", key="login_pw")
    c1, c2 = st.columns([1, 2])
    with c1:
        login = st.button("Login", type="primary", use_container_width=True)
    with c2:
        st.caption("Contact admin if you do not have access.")
    if login:
        if pw == _get_password():
            st.session_state["auth"] = True
            st.rerun()
        else:
            st.error("Incorrect password. Please try again.")
            return False
    st.caption("© 2026 Eng. Arzaq Al-Tairy | Z-PETROL v7")
    return False

# --- Chain helpers - Single Source for PI ---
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

# --- Template for Excel Upload ---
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
    with st.sidebar:
        st.markdown("### 🛢️ Z-PETROL v7")
        st.caption("Global Well Library")

        # --- Mode: Global vs Single ---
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
            st.session_state["well_mode"] = "Single"
            # Return minimal GW so pages do not crash
            GW = {"field": "Alif", "Pr": 3200.0, "Pb": 2500.0, "Q_test": 1200.0, "Pwf": 2100.0,
                  "GOR": 800.0, "API": 35.0, "WC": 20.0, "Depth": 8000.0, "kh": 1500.0,
                  "PI": 2.5, "S": 5.0, "Bo": 1.25, "mu_o": 1.2, "re_rw": 2000.0, "T_F": 180.0,
                  "gas_gravity": 0.75, "Tubing_ID": 2.875, "THP": 150.0}
            return "W-01 (Single)", GW, "Single"

        st.session_state["well_mode"] = "Global"

        # --- 1. Upload Excel ---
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

        # Template download
        tmpl = get_template_df()
        st.download_button("Download Excel Template", data=tmpl.to_csv(index=False).encode("utf-8"),
                           file_name="ZPETROL_Well_Template.csv", mime="text/csv", use_container_width=True)

        # --- 2. Manual Input - Common Inputs Only ---
        st.markdown("---")
        st.markdown("**2. Manual Input - Common Well Data**")
        st.caption("Common inputs only. App-specific inputs stay in each page.")

        well_manual = st.text_input("Well Name", value="W-01", key="man_well")
        field_manual = st.text_input("Field", value="Alif", key="man_field")

        c1, c2 = st.columns(2)
        Pr_m = c1.number_input("Pr (psi)", 500.0, 8000.0, 3200.0, 50.0, key="man_Pr")
        Pb_m = c2.number_input("Pb (psi)", 500.0, 5000.0, 2500.0, 50.0, key="man_Pb")
        c1, c2 = st.columns(2)
        Qtest_m = c1.number_input("Q_test (bpd)", 0.0, 10000.0, 1200.0, 50.0, key="man_Q")
        Pwf_m = c2.number_input("Pwf Test (psi)", 100.0, 6000.0, 2100.0, 50.0, key="man_Pwf")
        c1, c2 = st.columns(2)
        GOR_m = c1.number_input("GOR (scf/stb)", 0.0, 20000.0, 800.0, 50.0, key="man_GOR")
        API_m = c2.number_input("API", 10.0, 60.0, 35.0, 1.0, key="man_API")
        c1, c2 = st.columns(2)
        WC_m = c1.number_input("WC (%)", 0.0, 99.0, 20.0, 5.0, key="man_WC")
        Depth_m = c2.number_input("Depth (ft)", 1000.0, 15000.0, 8000.0, 100.0, key="man_Depth")

        with st.expander("PVT & Reservoir - Advanced"):
            c1, c2 = st.columns(2)
            kh_m = c1.number_input("kh (md-ft)", 100.0, 10000.0, 1500.0, 100.0, key="man_kh")
            S_m = c2.number_input("Skin S (Initial)", -5.0, 30.0, 5.0, 0.5, key="man_S")
            c1, c2 = st.columns(2)
            Bo_m = c1.number_input("Bo", 1.0, 2.5, 1.25, 0.01, key="man_Bo")
            mu_m = c2.number_input("mu_o (cp)", 0.2, 10.0, 1.2, 0.1, key="man_mu")
            c1, c2 = st.columns(2)
            re_rw_m = c1.number_input("re/rw", 10.0, 10000.0, 2000.0, 100.0, key="man_re_rw")
            T_m = c2.number_input("T (F)", 60.0, 400.0, 180.0, 5.0, key="man_T")
            gas_grav_m = st.number_input("Gas Gravity", 0.5, 1.2, 0.75, 0.01, key="man_gas_grav")
            PI_manual_m = st.number_input("PI Initial (bpd/psi) - Overridden by Z1 Tuning", 0.1, 20.0, 2.5, 0.1, key="man_PI")

        use_manual = st.checkbox("Use Manual Input", value=True, key="use_manual")
        st.markdown("---")

        # --- Pb Warning - Core Rule ---
        if Pr_m > Pb_m:
            st.info(f"Pr ({Pr_m:.0f}) > Pb ({Pb_m:.0f}): Above Bubble Point - Use Darcy (Linear)")
        else:
            st.warning(f"Pr ({Pr_m:.0f}) < Pb ({Pb_m:.0f}): Below Bubble Point - Use Vogel (Curved)")

        # --- Chain PI Display ---
        chain_pi = get_chain_pi()
        if chain_pi is not None:
            st.success(f"Chain PI (from {st.session_state.get('chain_PI_source','Z1')}): {chain_pi:.3f} bpd/psi")
            st.caption("Z1 Tuning overrides Manual PI for Z2 / ZPro / ZESP.")
            effective_PI = chain_pi
        else:
            effective_PI = float(PI_manual_m)
            st.caption(f"PI (Manual, no tuning yet): {effective_PI:.3f}")

        # --- Choose Source ---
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

        # Validation
        if GW["Pr"] <= 0 or GW["Pb"] <= 0 or GW["Q_test"] < 0:
            st.error("Invalid well data: Pr, Pb must be > 0, Q_test >= 0.")

        st.success(f"Active: {active} | {mode_chain}")
        st.caption(f"Pr {GW['Pr']:.0f} | Q_test {GW['Q_test']:.0f} | PI {GW['PI']:.2f} | Pb {GW['Pb']:.0f}")

    return active, GW, mode_chain
