# utils.py - Z-PETROL v2.0 - Data Only, No Physics
import streamlit as st
import pandas as pd

def check_password():
    # نفس كلمة السر حقك، ما غيرتها
    def _check():
        if st.session_state.get("password") == st.secrets.get("password", "zpetrol2026"):
            st.session_state["password_correct"] = True
        else:
            st.session_state["password_correct"] = False
    if st.session_state.get("password_correct", False):
        return True
    st.text_input("Password", type="password", key="password", on_change=_check)
    return False

def load_wells():
    # يقرأ Excel مرة واحدة، وما يعدل Q_test أبداً
    if "wells" not in st.session_state:
        # هنا تحطين مسار Excel حقك، نفس القديم
        # مثال: df = pd.read_excel("wells.xlsx")
        # st.session_state["wells"] = {row...}
        st.session_state["wells"] = {}
    return st.session_state["wells"]

def sidebar_global_well():
    wells = load_wells()
    if not wells:
        st.sidebar.error("No wells in Library. Upload Excel first.")
        st.stop()
    active = st.sidebar.selectbox("Active Well", list(wells.keys()))
    chain = st.sidebar.toggle("Chain - Single Source", value=True)
    GW = wells[active]
    # GW هو قراءة فقط. ما نكتب فيه PI ولا Q_test هنا.
    return active, GW, chain

def sidebar_global_field():
    wells = load_wells()
    selected = []
    for w in list(wells.keys()):
        if st.sidebar.checkbox(f"{w}", value=True, key=f"fs_{w}"):
            selected.append(w)
    if not selected:
        st.sidebar.error("Select at least 1 well"); st.stop()
    chain = st.sidebar.toggle("Chain", value=True, key="field_chain")
    return selected, wells, chain
