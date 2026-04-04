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
        page = st.radio("Go To:", ["1. Metal Weight Tracker", "2. Setter Stone Ledger"])
        st.divider()
        if st.button("🔄 Clear Cache / Refresh"):
            st.cache_data.clear()
            st.rerun()

    # --- APP 1: METAL WEIGHT TRACKER (Previous App Logic) ---
    if page == "1. Metal Weight Tracker":
        st.header("📦 Metal Weight & Loss Tracker")
        # (Insert your previous app links and logic here - Simplified for this demo)
        st.info("This section tracks Gold Weight Issue/Return/Loss.")

    # --- APP 2: SETTER STONE LEDGER (New Logic) ---
    elif page == "2. Setter Stone Ledger":
        st.header("🔨 Setter Stone & Labor Ledger")
        
        # --- LINKS FOR SETTER SYSTEM ---
        # Replace these strings with your actual Published CSV Links from Google Sheets
        SETTING_DB_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRiGN3PUOJqkRMHhwpABQtWHltXc_XwPQ9JJMSvTJYk6zvQqSNdXADcMV7LLR4IcXBEKrvJMmh8tQsY/pub?gid=241588065&single=true&output=csv" 
        UOM_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vR57v8Oxt0pc5UQ7Zggjwa-kb6iG7a-uiWRbiOhPUG-glfJk6uiNyfKEasrphRe7QBsZeGQtdl85fxe/pub?gid=644202337&single=true&output=csv"
        HELPER_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRiGN3PUOJqkRMHhwpABQtWHltXc_XwPQ9JJMSvTJYk6zvQqSNdXADcMV7LLR4IcXBEKrvJMmh8tQsY/pub?gid=131676921&single=true&output=csv"

        @st.cache_data(ttl=60)
        def load_setter_data():
            # Loading and cleaning
            db = pd.read_csv(SETTING_DB_URL, skiprows=1)
            uom = pd.read_csv(UOM_URL)
            helper = pd.read_csv(HELPER_URL, skiprows=1)
            return db, uom, helper

        try:
            db, uom, helper = load_setter_data()
            
            # 1. Map Names to IDs (S1, S2...)
            setter_map = helper.iloc[:, [5, 6]].dropna()
            setter_map.columns = ['ID', 'NAME']
            name_to_id = dict(zip(setter_map['NAME'], setter_map['ID']))

            # 2. Sidebar Filters
            with st.sidebar:
                selected_setter = st.selectbox("👤 Select Setter", sorted(db['EMPLOYEE NAME'].unique()))
                purity = st.selectbox("✨ Gold Purity", ["All", "14KT", "18KT"])
                date_range = st.date_input("📅 Date Range", [], format="DD/MM/YYYY")

            # 3. Filtering Data
            sid = name_to_id.get(selected_setter)
            worker_df = db[db['EMPLOYEE NAME'] == selected_setter].copy()
            
            if purity != "All":
                worker_df = worker_df[worker_df['GOLD PURITY'] == purity]
            
            if len(date_range) == 2:
                start, end = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
                worker_df['ISSUE DATE'] = pd.to_datetime(worker_df['ISSUE DATE'], dayfirst=True)
                worker_df = worker_df[worker_df['ISSUE DATE'].between(start, end)]

            # 4. Labor Calculation Function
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

            # 5. Summary Metrics
            st.subheader(f"Summary for {selected_setter} ({sid})")
            m1, m2, m3 = st.columns(3)
            
            # Financials
            total_labor = worker_df['LABOR EARNED'].sum()
            cash_paid = pd.to_numeric(worker_df['CASH PAID'], errors='coerce').sum()
            m1.metric("Total Labor Earned", f"₹{total_labor:,.2f}")
            m2.metric("Cash Paid", f"₹{cash_paid:,.2f}")
            m3.metric("Balance Payable", f"₹{total_labor - cash_paid:,.2f}", delta_color="inverse")

            # Metal
            st.divider()
            mt1, mt2, mt3 = st.columns(3)
            issued_wt = pd.to_numeric(worker_df['ISSUE WT'], errors='coerce').sum() + pd.to_numeric(worker_df['LAZER WIRE'], errors='coerce').sum()
            return_wt = pd.to_numeric(worker_df['RETURN WT'], errors='coerce').sum() + pd.to_numeric(worker_df['RETURN METAL'], errors='coerce').sum() + pd.to_numeric(worker_df['LOSS'], errors='coerce').sum()
            mt1.metric("Total Metal Issued", f"{issued_wt:.3f}g")
            mt2.metric("Total Metal Returned", f"{return_wt:.3f}g")
            mt3.metric("Metal in Hand", f"{issued_wt - return_wt:.3f}g")

            # 6. Detailed Table
            st.write("### 📂 Detailed Job Log")
            display_cols = ['ISSUE DATE', 'BAG NO', 'GOLD PURITY', 'RD PCS', 'C/S PCS', 'LABOR EARNED', 'CASH PAID']
            st.dataframe(worker_df[display_cols], use_container_width=True, hide_index=True)

        except Exception as e:
            st.error(f"Waiting for valid links... Error: {e}")
