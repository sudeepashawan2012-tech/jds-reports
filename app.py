import streamlit as st
import pandas as pd

st.set_page_config(page_title="JDS Jewelry Live", layout="wide")

def check_password():
    if "password_correct" not in st.session_state:
        st.session_state["password_correct"] = False
    if st.session_state["password_correct"]:
        return True

    st.title("🔒 JDS Private Access")
    pwd = st.text_input("Enter Workshop Password", type="password")
    if st.button("Login"):
        if pwd == st.secrets["APP_PASSWORD"]:
            st.session_state["password_correct"] = True
            st.rerun()
        else:
            st.error("😕 Incorrect Password")
    return False

if check_password():
    # --- DATA LINKS ---
    ISSUE_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRiGN3PUOJqkRMHhwpABQtWHltXc_XwPQ9JJMSvTJYk6zvQqSNdXADcMV7LLR4IcXBEKrvJMmh8tQsY/pub?gid=0&single=true&output=csv"
    RETURN_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRiGN3PUOJqkRMHhwpABQtWHltXc_XwPQ9JJMSvTJYk6zvQqSNdXADcMV7LLR4IcXBEKrvJMmh8tQsY/pub?gid=188156349&single=true&output=csv"

    @st.cache_data(ttl=60) 
    def load_data(url):
        return pd.read_csv(url, skiprows=1)

    try:
        with st.spinner('Updating Workshop Data...'):
            df_i = load_data(ISSUE_URL)
            df_r = load_data(RETURN_URL)

        # Convert Dates
        df_i['ISSUE DATE'] = pd.to_datetime(df_i['ISSUE DATE'], dayfirst=True, errors='coerce')
        df_r['RECEIVE DATE'] = pd.to_datetime(df_r['RECEIVE DATE'], dayfirst=True, errors='coerce')

        # --- NEW SIDEBAR CUSTOMIZATION ---
        with st.sidebar:
            st.image("https://cdn-icons-png.flaticon.com/512/3176/3176298.png", width=100) # Optional Icon
            st.title("Workshop Menu")
            st.divider()
            
            # Select Worker in Sidebar
            worker_list = sorted(df_i['EMPLOYEE NAME'].dropna().unique())
            selected_worker = st.selectbox("👤 Select Worker", worker_list)
            
            # Date Range in Sidebar
            st.write("📅 Filter by Date")
            date_range = st.date_input("Select Range", [], format="DD/MM/YYYY")
            
            st.divider()
            if st.button("🔄 Refresh All Data"):
                st.cache_data.clear()
                st.rerun()

        # --- MAIN DISPLAY AREA ---
        st.title(f"💎 Live Report: {selected_worker}")

        if len(date_range) == 2:
            start, end = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])

            wi = df_i[(df_i['EMPLOYEE NAME'] == selected_worker) & (df_i['ISSUE DATE'].between(start, end))].copy()
            wr = df_r[(df_r['EMPLOYEE NAME'] == selected_worker) & (df_r['RECEIVE DATE'].between(start, end))].copy()

            # Calculations
            total_issue = wi['ISSUE WT'].sum()
            metal_return = wr[wr['METAL TYPE'] == 'LOOSE METAL']['RETURN WT'].sum()
            sajawat_wt = wr[wr['WORK TYPE'] == 'SAJAWAT']['RETURN WT'].sum()
            ikattha_wt = wr[wr['WORK TYPE'] == 'IKATTHA']['RETURN WT'].sum()
            
            total_loss = (sajawat_wt * 0.012) + (ikattha_wt * 0.008)
            total_return = metal_return + sajawat_wt + ikattha_wt
            final_bal = (total_issue - total_return) - total_loss

            # Display Metrics
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Total Issued", f"{total_issue:.3f}g")
            c2.metric("Total Returned", f"{total_return:.3f}g")
            c3.metric("Allowed Loss", f"{total_loss:.3f}g", delta_color="inverse")
            
            # Color coding the balance
            if final_bal > 0:
                c4.metric("Pending Balance", f"{final_bal:.3f}g", delta="Worker owes metal", delta_color="inverse")
            else:
                c4.metric("Final Balance", f"{final_bal:.3f}g", delta="Clear", delta_color="normal")

            st.divider()

            # Clean Date Strings for Tables
            wi['ISSUE DATE'] = wi['ISSUE DATE'].dt.strftime('%d/%m/%Y')
            wr['RECEIVE DATE'] = wr['RECEIVE DATE'].dt.strftime('%d/%m/%Y')

            col_a, col_b = st.columns(2)
            with col_a:
                st.subheader("📤 Issue History")
                st.dataframe(wi[['ISSUE DATE', 'BAG NO', 'METAL TYPE', 'ISSUE WT']], use_container_width=True, hide_index=True)
            with col_b:
                st.subheader("📥 Return History")
                st.dataframe(wr[['RECEIVE DATE', 'BAG NO', 'WORK TYPE', 'RETURN WT']], use_container_width=True, hide_index=True)

        else:
            st.info("Please select a **Start** and **End** date in the sidebar to view the report.")

    except Exception as e:
        st.error(f"Error: {e}")
