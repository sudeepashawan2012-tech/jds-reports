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

    # --- APP 1: METAL WEIGHT TRACKER ---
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
                date_range = st.date_input("📅 Date Range", [], format="DD/MM/YYYY", key="ghat_date")

            st.header(f"📦 Metal Report: {selected_worker}")
            if len(date_range) == 2:
                start, end = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
                wi = df_i[(df_i['EMPLOYEE NAME'] == selected_worker) & (df_i['ISSUE DATE'].between(start, end))].copy()
                wr = df_r[(df_r['EMPLOYEE NAME'] == selected_worker) & (df_r['RECEIVE DATE'].between(start, end))].copy()

                c1, c2, c3, c4 = st.columns(4)
                t_iss = wi['ISSUE WT'].sum()
                t_ret = wr['RETURN WT'].sum()
                c1.metric("Total Issued", f"{t_iss:.3f}g")
                c2.metric("Total Returned", f"{t_ret:.3f}g")
                st.dataframe(wi[['ISSUE DATE', 'BAG NO', 'ISSUE WT']], use_container_width=True)
        except Exception as e:
            st.error(f"Error: {e}")

    # --- APP 2: SETTER STONE LEDGER ---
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
                selected_setter = st.selectbox("👤 Select Setter", sorted(db['EMPLOYEE NAME'].dropna().unique()))
                purity = st.selectbox("✨ Gold Purity", ["All", "14KT", "18KT"])
                date_range_s = st.date_input("📅 Date Range", [], format="DD/MM/YYYY", key="set_date")

            st.header(f"🔨 Setter Ledger: {selected_setter}")

            if len(date_range_s) == 2:
                sid = name_to_id.get(selected_setter)
                worker_df = db[db['EMPLOYEE NAME'] == selected_setter].copy()
                if purity != "All": worker_df = worker_df[worker_df['GOLD PURITY'] == purity]
                
                start_s, end_s = pd.to_datetime(date_range_s[0]), pd.to_datetime(date_range_s[1])
                worker_df['ISSUE DATE'] = pd.to_datetime(worker_df['ISSUE DATE'], dayfirst=True)
                worker_df = worker_df[worker_df['ISSUE DATE'].between(start_s, end_s)]

                # --- 1. Labor Calculation ---
                def calc_labor(row, sid, uom_df):
                    uom_rates = uom_df.set_index('SETTER')
                    mapping = {'RD PCS': 'RD PCS NORMAL SET', 'C/S PCS': 'C/S PCS', 'BT PCS': 'BT PCS'}
                    total = 0
                    for col_db, row_uom in mapping.items():
                        qty = pd.to_numeric(row[col_db], errors='coerce')
                        if pd.notnull(qty) and sid in uom_rates.columns:
                            total += qty * pd.to_numeric(uom_rates.loc[row_uom, sid], errors='coerce')
                    return total
                worker_df['LABOR EARNED'] = worker_df.apply(lambda r: calc_labor(r, sid, uom), axis=1)

                # --- 2. Financial Summary ---
                st.subheader("💰 Labor & Cash")
                m1, m2, m3 = st.columns(3)
                total_labor = worker_df['LABOR EARNED'].sum()
                cash_paid = pd.to_numeric(worker_df['CASH PAID'], errors='coerce').sum()
                m1.metric("Total Earned", f"₹{total_labor:,.2f}")
                m2.metric("Cash Paid", f"₹{cash_paid:,.2f}")
                m3.metric("Payable Balance", f"₹{total_labor - cash_paid:,.2f}")

                # --- 3. STONE WEIGHT BALANCE (NEW) ---
                st.divider()
                st.subheader("💎 Stone Weight Balance")
                s1, s2, s3 = st.columns(3)
                
                # Logic: Issue Wt - (Broken Wt + actually set wt isn't useful, we usually track Issue Wt vs Return Wt)
                rd_issue = pd.to_numeric(worker_df['RD WT'], errors='coerce').sum()
                cs_issue = pd.to_numeric(worker_df['C/S WT'], errors='coerce').sum()
                broken_wt = pd.to_numeric(worker_df['BROKEN WT'], errors='coerce').sum()
                
                s1.metric("Round (RD) Issued", f"{rd_issue:.3f} ct")
                s2.metric("C/S Issued", f"{cs_issue:.3f} ct")
                s3.metric("Total Broken", f"{broken_wt:.3f} ct", delta_color="inverse")

                # --- 4. Detailed Table ---
                st.divider()
                st.write("### 📂 Detailed Job Log")
                st.dataframe(worker_df[['ISSUE DATE', 'BAG NO', 'RD PCS', 'RD WT', 'C/S PCS', 'C/S WT', 'BROKEN WT', 'LABOR EARNED']], use_container_width=True, hide_index=True)
            else:
                st.info("Select a date range to see the Stone & Labor report.")
        except Exception as e:
            st.error(f"Error: {e}")
