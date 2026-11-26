# utils.py - Z-PETROL v6 | Sidebar + Password + Library + Manual Input
import streamlit as st
import pandas as pd

def check_password():
    # Password - Change here
    if "auth" not in st.session_state:
        st.session_state["auth"] = False
    if st.session_state["auth"]:
        return True
    st.title("Z-PETROL v6 - Login")
    pw = st.text_input("Password", type="password", key="login_pw")
    if st.button("Login", type="primary"):
        if pw == "zpetrol2026":
            st.session_state["auth"] = True
            st.rerun()
        else:
            st.error("Wrong password. Try: zpetrol2026")
    st.caption("© Eng. Arzaq Al-Tairy | Ministry of Oil & Minerals")
    return False

def sidebar_global_well():
    with st.sidebar:
        st.header("Z-PETROL v6")
        st.markdown("**Global Well Library**")

        # --- 1. Upload Excel - Optional ---
        uploaded = st.file_uploader("1. Upload Library Excel (Optional)", type=["xlsx", "csv"], key="lib_upload")
        df_lib = None
        if uploaded is not None:
            try:
                if uploaded.name.endswith(".csv"):
                    df_lib = pd.read_csv(uploaded)
                else:
                    df_lib = pd.read_excel(uploaded)
                df_lib.columns = [str(c).strip() for c in df_lib.columns]
                st.success(f"Loaded {len(df_lib)} wells")
            except Exception as e:
                st.error(f"Excel Error: {e}")

        # --- 2. Manual Input - ALWAYS AVAILABLE ---
        st.markdown("---")
        st.markdown("### 2. Manual Input - No Excel Needed")
        st.caption("If no Excel, fill here. This is your well.")

        # Default well - Alif Yemen Example
        well_manual = st.text_input("Well Name", value="W-01", key="man_well")
        field_manual = st.text_input("Field", value="Alif", key="man_field")
        c1, c2 = st.columns(2)
        Pr_m = c1.number_input("Pr (psi)", 500.0, 8000.0, 3200.0, 50.0, key="man_Pr")
        Pb_m = c2.number_input("Pb (psi)", 500.0, 5000.0, 2500.0, 50.0, key="man_Pb")
        c1, c2 = st.columns(2)
        Qtest_m = c1.number_input("Q_test (bpd)", 0.0, 10000.0, 1200.0, 50.0, key="man_Q")
        Pwf_m = c2.number_input("Pwf Test (psi)", 100.0, 6000.0, 2100.0, 50.0, key="man_Pwf")
        c1, c2 = st.columns(2)
        GOR_m = c1.number_input("GOR", 0.0, 20000.0, 800.0, 50.0, key="man_GOR")
        API_m = c2.number_input("API", 10.0, 60.0, 35.0, 1.0, key="man_API")
        c1, c2 = st.columns(2)
        WC_m = c1.number_input("WC (%)", 0.0, 99.0, 20.0, 5.0, key="man_WC")
        Depth_m = c2.number_input("Depth (ft)", 1000.0, 15000.0, 8000.0, 100.0, key="man_Depth")
        c1, c2 = st.columns(2)
        kh_m = c1.number_input("kh (md-ft)", 100.0, 10000.0, 1500.0, 100.0, key="man_kh")
        S_m = c2.number_input("Skin S", -5.0, 30.0, 5.0, 0.5, key="man_S")
        PI_m = st.number_input("PI (bpd/psi) - From Z1 if blank", 0.1, 20.0, 2.5, 0.1, key="man_PI")

        # --- Choose Source ---
        use_manual = st.checkbox("Use Manual Input (Tick this)", value=True, key="use_manual")
        st.markdown("---")

        if df_lib is not None and len(df_lib) > 0 and not use_manual:
            # Use Excel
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
                            return float(row[col])
                        except:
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
                "PI": get(["PI", "pi"], PI_m),
                "S": get(["S", "Skin", "skin"], S_m),
            }
            mode_chain = "Excel"
        else:
            # Use Manual - DEFAULT
            active = well_manual
            GW = {
                "field": field_manual,
                "Pr": float(Pr_m), "Pb": float(Pb_m),
                "Q_test": float(Qtest_m), "Pwf": float(Pwf_m),
                "GOR": float(GOR_m), "API": float(API_m),
                "WC": float(WC_m), "Depth": float(Depth_m),
                "kh": float(kh_m), "PI": float(PI_m), "S": float(S_m),
            }
            mode_chain = "Manual"

        st.success(f"Active: {active} | {mode_chain}")
        st.caption(f"Pr {GW['Pr']:.0f} | Q_test {GW['Q_test']:.0f} | PI {GW['PI']:.2f}")

    return active, GW, mode_chain
