import streamlit as st
import pandas as pd

st.set_page_config(page_title="JDS Workshop Master", layout="wide")

# --- LOGIN LOGIC ---
def check_password():
    if "password_correct" not in st.session_state:
        st.session_state["password_correct"] = False
    if st.session_state["password_correct"]: return True
    st.title("🔒 JDS Private Access")
    pwd = st.text_input("Enter Workshop Password", type="password")
    if st.button("Login"):
        if pwd == st.secrets["APP_PASSWORD"]:
            st.session_state["password_correct"] = True
            st.rerun()
        else: st.error("😕 Incorrect Password")
    return False

if check_password():
    with st.sidebar:
        st.title("💎 JDS Master Menu")
        page = st.radio("Go To:", ["1. Metal Weight Tracker", "2. Setter Stone Ledger"])
        st.divider()
        if st.button("🔄 Sync Latest Data"):
            st.cache_data.clear()
            st.rerun()

    # --- APP 1: METAL WEIGHT TRACKER (GHAT) ---
    if page == "1. Metal Weight Tracker":
        ISSUE_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRiGN3PUOJqkRMHhwpABQtWHltXc_XwPQ9JJMSvTJYk6zvQqSNdXADcMV7LLR4IcXBEKrvJMmh8tQsY/pub?gid=0&single=true&output=csv"
        RETURN_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRiGN3PUOJqkRMHhwpABQtWHltXc_XwPQ9JJMSvTJYk6zvQqSNdXADcMV7LLR4IcXBEKrvJMmh8tQsY/pub?gid=188156349&single=true&output=csv"

        @st.cache_data(ttl=60) 
        def load_ghat_data(url):
            return pd.read_csv(url, skiprows=1)

        try:
            df_i = load_ghat_data(ISSUE_URL)
            df_r = load_ghat_data(RETURN_URL)
            df_i['ISSUE DATE'] = pd.to_datetime(df_i['ISSUE DATE'], dayfirst=True, errors='coerce')
            df_r['RECEIVE DATE'] = pd.to_datetime(df_r['RECEIVE DATE'], dayfirst=True, errors='coerce')

            with st.sidebar:
                worker_list = sorted(df_i['EMPLOYEE NAME'].dropna().unique())
                selected_worker = st.selectbox("👤 Select Worker", worker_list)
                date_range = st.date_input("📅 Date Range", [], format="DD/MM/YYYY")

            st.header(f"📦 Metal Report: {selected_worker}")

            if len(date_range) == 2:
                start, end = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
                wi = df_i[(df_i['EMPLOYEE NAME'] == selected_worker) & (df_i['ISSUE DATE'].between(start, end))].copy()
                wr = df_r[(df_r['EMPLOYEE NAME'] == selected_worker) & (df_r['RECEIVE DATE'].between(start, end))].copy()

                # --- METAL BALANCE LOGIC ---
                total_issue = pd.to_numeric(wi['ISSUE WT'], errors='coerce').sum()
                
                # Separate Returns by Work Type
                sajawat_ret = pd.to_numeric(wr[wr['WORK TYPE'] == 'SAJAWAT']['RETURN WT'], errors='coerce').sum()
                ikattha_ret = pd.to_numeric(wr[wr['WORK TYPE'] == 'IKATTHA']['RETURN WT'], errors='coerce').sum()
                loose_metal = pd.to_numeric(wr[wr['METAL TYPE'] == 'LOOSE METAL']['RETURN WT'], errors='coerce').sum()
                
                # Calculate Allowed Loss
                loss_sajawat = sajawat_ret * 0.012  # 1.2%
                loss_ikattha = ikattha_ret * 0.008  # 0.8%
                total_allowed_loss = loss_sajawat + loss_ikattha
                
                total_return_wt = sajawat_ret + ikattha_ret + loose_metal
                final_balance = total_issue - total_return_wt - total_allowed_loss

                # --- DISPLAY METRICS ---
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Total Issued", f"{total_issue:.3f}g")
                m2.metric("Total Returned", f"{total_return_wt:.3f}g")
                m3.metric("Allowed Loss", f"{total_allowed_loss:.3f}g")
                m4.metric("Metal Balance", f"{final_balance:.3f}g", delta_color="inverse")

                st.divider()
                # Breakdown of work
                c1, c2 = st.columns(2)
                with c1:
                    st.write("📈 **Work Breakdown**")
                    st.write(f"- Sajawat Return: `{sajawat_ret:.3f}g` (Loss: {loss_sajawat:.3f}g)")
                    st.write(f"- Ikattha Return: `{ikattha_ret:.3f}g` (Loss: {loss_ikattha:.3f}g)")
                    st.write(f"- Loose Metal: `{loose_metal:.3f}g`")
                
                with c2:
                    st.write("📂 **Issue History**")
                    st.dataframe(wi[['ISSUE DATE', 'BAG NO', 'METAL TYPE', 'ISSUE WT']], hide_index=True)

            else:
                st.info("Please select a date range to view the balance.")
        except Exception as e:
            st.error(f"Waiting for data... {e}")

    # --- APP 2: SETTER STONE LEDGER ---
    elif page == "2. Setter Stone Ledger":
        # ... (Same logic as before for Setter section)
        st.info("The Setter Stone Ledger is ready in the menu.")
