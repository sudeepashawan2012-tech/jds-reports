import streamlit as st
import pandas as pd
from datetime import datetime

st.set_page_config(page_title="JDS Jewelry Live", layout="wide")

# --- YOUR LIVE LINKS ---
ISSUE_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRiGN3PUOJqkRMHhwpABQtWHltXc_XwPQ9JJMSvTJYk6zvQqSNdXADcMV7LLR4IcXBEKrvJMmh8tQsY/pub?gid=0&single=true&output=csv"
RETURN_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRiGN3PUOJqkRMHhwpABQtWHltXc_XwPQ9JJMSvTJYk6zvQqSNdXADcMV7LLR4IcXBEKrvJMmh8tQsY/pub?gid=188156349&single=true&output=csv"

st.title("💎 JDS Jewelry Workshop - LIVE")

@st.cache_data(ttl=60) 
def load_data(url):
    return pd.read_csv(url, skiprows=1)

try:
    df_i = load_data(ISSUE_URL)
    df_r = load_data(RETURN_URL)

    # 1. Convert to datetime objects first for calculation logic
    df_i['ISSUE DATE'] = pd.to_datetime(df_i['ISSUE DATE'], dayfirst=True, errors='coerce')
    df_r['RECEIVE DATE'] = pd.to_datetime(df_r['RECEIVE DATE'], dayfirst=True, errors='coerce')

    # Sidebar for Selecting Employee
    worker_list = sorted(df_i['EMPLOYEE NAME'].dropna().unique())
    selected_worker = st.selectbox("Select Employee", worker_list)
    
    # 2. Date Range Selector (Streamlit displays this based on locale, but we force format later)
    date_range = st.date_input("Select Date Range (DD/MM/YYYY)", [], format="DD/MM/YYYY")

    if len(date_range) == 2:
        start, end = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])

        # Filter data using the datetime objects
        wi = df_i[(df_i['EMPLOYEE NAME'] == selected_worker) & (df_i['ISSUE DATE'].between(start, end))].copy()
        wr = df_r[(df_r['EMPLOYEE NAME'] == selected_worker) & (df_r['RECEIVE DATE'].between(start, end))].copy()

        # --- CALCULATIONS ---
        total_issue = wi['ISSUE WT'].sum()
        metal_return = wr[wr['METAL TYPE'] == 'LOOSE METAL']['RETURN WT'].sum()
        sajawat_wt = wr[wr['WORK TYPE'] == 'SAJAWAT']['RETURN WT'].sum()
        ikattha_wt = wr[wr['WORK TYPE'] == 'IKATTHA']['RETURN WT'].sum()
        
        loss_sajawat = sajawat_wt * 0.012
        loss_ikattha = ikattha_wt * 0.008
        total_loss = loss_sajawat + loss_ikattha
        
        total_return = metal_return + sajawat_wt + ikattha_wt
        final_bal = (total_issue - total_return) - total_loss

        # --- DISPLAY ---
        st.subheader(f"Report for: {selected_worker}")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Issued", f"{total_issue:.3f}g")
        c2.metric("Total Returned", f"{total_return:.3f}g")
        c3.metric("Allowed Loss", f"{total_loss:.3f}g")
        c4.metric("Final Balance", f"{final_bal:.3f}g")

        st.divider()

        # 3. FORMAT DATES FOR DISPLAY ONLY
        # We do this after calculations so we don't break the math
        wi['ISSUE DATE'] = wi['ISSUE DATE'].dt.strftime('%d/%m/%Y')
        wr['RECEIVE DATE'] = wr['RECEIVE DATE'].dt.strftime('%d/%m/%Y')

        t1, t2 = st.columns(2)
        with t1:
            st.write("📂 **Issue Records**")
            st.dataframe(wi[['ISSUE DATE', 'BAG NO', 'METAL TYPE', 'ISSUE WT']], use_container_width=True)
        with t2:
            st.write("📂 **Return Records**")
            st.dataframe(wr[['RECEIVE DATE', 'BAG NO', 'WORK TYPE', 'RETURN WT']], use_container_width=True)

except Exception as e:
    st.error(f"Error: {e}")
