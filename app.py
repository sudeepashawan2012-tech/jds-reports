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
        # ... (Keep your existing Ghat Logic here, it's working well)
        st.header("📦 Metal Weight & Loss Tracker")
        # Ensure your WI and WR tables are both displayed here

    # --- APP 2: SETTER STONE LEDGER (REVISED TABLE) ---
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

                # Calculation for Labor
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

                # --- METRICS SECTION ---
                m1, m2, m3 = st.columns(3)
                t_labor = worker_df['LABOR EARNED'].sum()
                t_cash = pd.to_numeric(worker_df['CASH PAID'], errors='coerce').sum()
                m1.metric("Total Labor", f"₹{t_labor:,.2f}")
                m2.metric("Cash Paid", f"₹{t_cash:,.2f}")
                m3.metric("Balance Payable", f"₹{t_labor - t_cash:,.2f}")

                # --- NEW DETAILED TABLE (Showing Issue & Return) ---
                st.divider()
                st.write("### 📂 Complete Job History (Issue & Return)")
                
                # We select both Issue and Return columns now
                display_cols = [
                    'ISSUE DATE', 'BAG NO', 'GOLD PURITY', 
                    'ISSUE WT', 'RD PCS', 'C/S PCS', # Issue Side
                    'RETURN DATE', 'RETURN WT', 'LOSS', 'RETURN METAL', # Return Side
                    'LABOR EARNED'
                ]
                
                # Make sure the dates look nice
                worker_df['RETURN DATE'] = pd.to_datetime(worker_df['RETURN DATE'], errors='coerce').dt.strftime('%d/%m/%Y')
                worker_df['ISSUE DATE'] = worker_df['ISSUE DATE'].dt.strftime('%d/%m/%Y')

                st.dataframe(worker_df[display_cols], use_container_width=True, hide_index=True)
                
            else:
                st.info("Please select a date range.")
        except Exception as e:
            st.error(f"Error: {e}")
