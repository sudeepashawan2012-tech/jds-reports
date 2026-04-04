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
    # --- NAVIGATION SIDEBAR ---
    with st.sidebar:
        st.title("💎 JDS Master Menu")
        # Switching between the two different processes
        page = st.radio("Go To:", ["1. Metal Weight Tracker", "2. Setter Stone Ledger"])
        st.divider()
        if st.button("🔄 Sync Latest Data"):
            st.cache_data.clear()
            st.rerun()

    # --- APP 1: METAL WEIGHT TRACKER (Your Original App) ---
    if page == "1. Metal Weight Tracker":
        ISSUE_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRiGN3PUOJqkRMHhwpABQtWHltXc_XwPQ9JJMSvTJYk6zvQqSNdXADcMV7LLR4IcXBEKrvJMmh8tQsY/pub?gid=0&single=true&output=csv"
        RETURN_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRiGN3PUOJqkRMHhwpABQtWHltXc_XwPQ9JJMSvTJYk6zvQqSNdXADcMV7LLR4IcXBEKrvJMmh8tQsY/pub?gid=188156349&single=true&output=csv"

        @st.cache_data(ttl=60) 
        def load_ghat_data(url):
            return pd.read_csv(url, skiprows=1)

        try:
            with st.spinner('Loading Metal Records...'):
                df_i = load_ghat_data(ISSUE_URL)
                df_r = load_ghat_data(RETURN_URL)

            df_i['ISSUE DATE'] = pd.to_datetime(df_i['ISSUE DATE'], dayfirst=True, errors='coerce')
            df_r['RECEIVE DATE'] = pd.to_datetime(df_r['RECEIVE DATE'], dayfirst=True, errors='coerce')

            with st.sidebar:
                worker_list = sorted(df_i['EMPLOYEE NAME'].dropna().unique())
                selected_worker = st.selectbox("👤 Select Worker", worker_list)
                date_range = st.date_input("📅 Date Range", [], format="DD/MM/YYYY", key="ghat_date")

            st.header(f"📦 Metal Report: {selected_worker}")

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

                # Metrics
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Total Issued", f"{total_issue:.3f}g")
                c2.metric("Total Returned", f"{total_return:.3f}g")
                c3.metric("Allowed Loss", f"{total_loss:.3f}g")
                c4.metric("Final Balance", f"{final_bal:.3f}g")

                st.divider()
                wi['ISSUE DATE'] = wi['ISSUE DATE'].dt.strftime('%d/%m/%Y')
                wr['RECEIVE DATE'] = wr['RECEIVE DATE'].dt.strftime('%d/%m/%Y')

                t1, t2 = st.columns(2)
                with t1:
                    st.write("📤 **Issue History**")
                    st.dataframe(wi[['ISSUE DATE', 'BAG NO', 'METAL TYPE', 'ISSUE WT']], use_container_width=True, hide_index=True)
                with t2:
                    st.write("📥 **Return History**")
                    st.dataframe(wr[['RECEIVE DATE', 'BAG NO', 'WORK TYPE', 'RETURN WT']], use_container_width=True, hide_index=True)
            else:
                st.info("Please select a date range in the sidebar.")
        except Exception as e:
            st.error(f"Error: {e}")

    # --- APP 2: SETTER STONE LEDGER (The New Process) ---
    elif page == "2. Setter Stone Ledger":
        SETTING_DB_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRiGN3PUOJqkRMHhwpABQtWHltXc_XwPQ9JJMSvTJYk6zvQqSNdXADcMV7LLR4IcXBEKrvJMmh8tQsY/pub?gid=241588065&single=true&output=csv" 
        UOM_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vR57v8Oxt0pc5UQ7Zggjwa-kb6iG7a-uiWRbiOhPUG-glfJk6uiNyfKEasrphRe7QBsZeGQtdl85fxe/pub?gid=644202337&single=true&output=csv"
        HELPER_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRiGN3PUOJqkRMHhwpABQtWHltXc_XwPQ9JJMSvTJYk6zvQqSNdXADcMV7LLR4IcXBEKrvJMmh8tQsY/pub?gid=131676921&single=true&output=csv"

        @st.cache_data(ttl=60)
        def load_setter_data():
            db = pd.read_csv(SETTING_DB_URL, skiprows=1)
            uom = pd.read_csv(UOM_URL)
            helper = pd.read_csv(HELPER_URL, skiprows=1)
            return db, uom, helper

        try:
            db, uom, helper = load_setter_data()
            
            setter_map = helper.iloc[:, [5, 6]].dropna()
            setter_map.columns = ['ID', 'NAME']
            name_to_id = dict(zip(setter_map['NAME'], setter_map['ID']))

            with st.sidebar:
                selected_setter = st.selectbox("👤 Select Setter", sorted(db['EMPLOYEE NAME'].unique()))
                purity = st.selectbox("✨ Gold Purity", ["All", "14KT", "18KT"])
                date_range_s = st.date_input("📅 Date Range", [], format="DD/MM/YYYY", key="set_date")

            st.header(f"🔨 Setter Ledger: {selected_setter}")

            if len(date_range_s) == 2:
                # Same logic for filtering and labor calc...
                sid = name_to_id.get(selected_setter)
                worker_df = db[db['EMPLOYEE NAME'] == selected_setter].copy()
                
                if purity != "All":
                    worker_df = worker_df[worker_df['GOLD PURITY'] == purity]
                
                start_s, end_s = pd.to_datetime(date_range_s[0]), pd.to_datetime(date_range_s[1])
                worker_df['ISSUE DATE'] = pd.to_datetime(worker_df['ISSUE DATE'], dayfirst=True)
                worker_df = worker_df[worker_df['ISSUE DATE'].between(start_s, end_s)]

                def calc_labor(row, sid, uom_df):
                    uom_rates = uom_df.set_index('SETTER')
                    mapping = {'RD PCS': 'RD PCS NORMAL SET', 'C/S PCS': 'C/S PCS', 'BT PCS': 'BT PCS', 
                               'PAN/MQ/PRN PCS': 'PAN/MQ/PRN PCS', 'AD PCS': 'AD PCS', 'RUBY PCS': 'RUBY PCS'}
                    total = 0
                    for col_db, row_uom in mapping.items():
                        qty = pd.to_numeric(row[col_db], errors='coerce')
                        if pd.notnull(qty) and sid in uom_rates.columns:
                            rate = pd.to_numeric(uom_rates.loc[row_uom, sid], errors='coerce')
                            total += qty * (rate if pd.notnull(rate) else 0)
                    return total

                worker_df['LABOR EARNED'] = worker_df.apply(lambda r: calc_labor(r, sid, uom), axis=1)

                # Summary Metrics
                m1, m2, m3 = st.columns(3)
                total_labor = worker_df['LABOR EARNED'].sum()
                cash_paid = pd.to_numeric(worker_df['CASH PAID'], errors='coerce').sum()
                m1.metric("Total Labor Earned", f"₹{total_labor:,.2f}")
                m2.metric("Cash Paid", f"₹{cash_paid:,.2f}")
                m3.metric("Balance Payable", f"₹{total_labor - cash_paid:,.2f}")

                st.divider()
                st.write("### 📂 Detailed Job Log")
                st.dataframe(worker_df[['ISSUE DATE', 'BAG NO', 'GOLD PURITY', 'RD PCS', 'LABOR EARNED', 'CASH PAID']], use_container_width=True, hide_index=True)
            else:
                st.info("Please select a date range in the sidebar.")
        except Exception as e:
            st.error(f"Error: {e}")
