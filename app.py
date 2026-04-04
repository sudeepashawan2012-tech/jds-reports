import streamlit as st
import pandas as pd

st.set_page_config(page_title="JDS Workshop Master", layout="wide")

# --- LOGIN LOGIC ---
def check_password():
    if "password_correct" not in st.session_state:
        st.session_state["password_correct"] = False
    if st.session_state["password_correct"]: return True
    st.title("🔒 JDS Private Access")
    pwd = st.text_input("Enter Workshop Password", type="password", key="login_box")
    if st.button("Login"):
        if pwd == st.secrets["APP_PASSWORD"]:
            st.session_state["password_correct"] = True
            st.rerun()
        else: st.error("😕 Incorrect Password")
    return False

if check_password():
    # --- NAVIGATION ---
    with st.sidebar:
        st.title("💎 JDS Master Menu")
        page = st.radio("Go To:", ["1. Metal Weight Tracker", "2. Setter Stone Ledger"])
        st.divider()
        if st.button("🔄 Sync Latest Data"):
            st.cache_data.clear()
            st.rerun()

    # --- SECTION 1: METAL WEIGHT TRACKER (GHAT) ---
    if page == "1. Metal Weight Tracker":
        st.header("📦 Metal Weight & Loss Tracker (Ghat)")
        
        ISSUE_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRiGN3PUOJqkRMHhwpABQtWHltXc_XwPQ9JJMSvTJYk6zvQqSNdXADcMV7LLR4IcXBEKrvJMmh8tQsY/pub?gid=0&single=true&output=csv"
        RETURN_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRiGN3PUOJqkRMHhwpABQtWHltXc_XwPQ9JJMSvTJYk6zvQqSNdXADcMV7LLR4IcXBEKrvJMmh8tQsY/pub?gid=188156349&single=true&output=csv"

        @st.cache_data(ttl=60)
        def load_ghat_data():
            # Loading Ghat specific Issue and Return sheets
            return pd.read_csv(ISSUE_URL, skiprows=1), pd.read_csv(RETURN_URL, skiprows=1)

        try:
            df_i, df_r = load_ghat_data()
            df_i['ISSUE DATE'] = pd.to_datetime(df_i['ISSUE DATE'], dayfirst=True, errors='coerce')
            df_r['RECEIVE DATE'] = pd.to_datetime(df_r['RECEIVE DATE'], dayfirst=True, errors='coerce')

            with st.sidebar:
                st.subheader("Ghat Filters")
                sel_worker = st.selectbox("👤 Select Worker", sorted(df_i['EMPLOYEE NAME'].dropna().unique()), key="gw")
                ghat_date = st.date_input("📅 Date Range", [], format="DD/MM/YYYY", key="gd")

            if len(ghat_date) == 2:
                start, end = pd.to_datetime(ghat_date[0]), pd.to_datetime(ghat_date[1])
                wi = df_i[(df_i['EMPLOYEE NAME'] == sel_worker) & (df_i['ISSUE DATE'].between(start, end))].copy()
                wr = df_r[(df_r['EMPLOYEE NAME'] == sel_worker) & (df_r['RECEIVE DATE'].between(start, end))].copy()

                # --- SAJAWAT & IKATTHA LOSS LOGIC (GHAT ONLY) ---
                total_issue = pd.to_numeric(wi['ISSUE WT'], errors='coerce').sum()
                saj_ret = pd.to_numeric(wr[wr['WORK TYPE'] == 'SAJAWAT']['RETURN WT'], errors='coerce').sum()
                ika_ret = pd.to_numeric(wr[wr['WORK TYPE'] == 'IKATTHA']['RETURN WT'], errors='coerce').sum()
                loose = pd.to_numeric(wr[wr['METAL TYPE'] == 'LOOSE METAL']['RETURN WT'], errors='coerce').sum()
                
                loss_saj = saj_ret * 0.012  # 1.2%
                loss_ika = ika_ret * 0.008  # 0.8%
                total_loss = loss_saj + loss_ika
                total_ret = saj_ret + ika_ret + loose
                balance = total_issue - total_ret - total_loss

                # Metrics
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Total Issued", f"{total_issue:.3f}g")
                m2.metric("Total Returned", f"{total_ret:.3f}g")
                m3.metric("Allowed Loss", f"{total_loss:.3f}g")
                m4.metric("Metal Balance", f"{balance:.3f}g", delta_color="inverse")

                st.divider()
                st.subheader("📤 Metal Issue History")
                st.dataframe(wi[['ISSUE DATE', 'BAG NO', 'METAL TYPE', 'ISSUE WT']], hide_index=True, use_container_width=True)

                st.subheader("📥 Metal Return History (Sajawat & Ikattha)")
                st.dataframe(wr[['RECEIVE DATE', 'BAG NO', 'WORK TYPE', 'RETURN WT']], hide_index=True, use_container_width=True)
            else:
                st.warning("⚠️ Please select a START and END date in the sidebar.")
        except Exception as e:
            st.error(f"Ghat Section Error: {e}")

    # --- SECTION 2: SETTER STONE LEDGER ---
    elif page == "2. Setter Stone Ledger":
        st.header("🔨 Setter Stone & Labor Ledger")
        
        SETTING_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRiGN3PUOJqkRMHhwpABQtWHltXc_XwPQ9JJMSvTJYk6zvQqSNdXADcMV7LLR4IcXBEKrvJMmh8tQsY/pub?gid=241588065&single=true&output=csv" 
        UOM_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vR57v8Oxt0pc5UQ7Zggjwa-kb6iG7a-uiWRbiOhPUG-glfJk6uiNyfKEasrphRe7QBsZeGQtdl85fxe/pub?gid=644202337&single=true&output=csv"
        HELPER_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRiGN3PUOJqkRMHhwpABQtWHltXc_XwPQ9JJMSvTJYk6zvQqSNdXADcMV7LLR4IcXBEKrvJMmh8tQsY/pub?gid=131676921&single=true&output=csv"

        @st.cache_data(ttl=60)
        def load_setter_data():
            return pd.read_csv(SETTING_URL, skiprows=1), pd.read_csv(UOM_URL), pd.read_csv(HELPER_URL, skiprows=1)

        try:
            db, uom, helper = load_setter_data()
            setter_map = helper.iloc[:, [5, 6]].dropna()
            setter_map.columns = ['ID', 'NAME']
            name_to_id = dict(zip(setter_map['NAME'], setter_map['ID']))

            with st.sidebar:
                st.subheader("Setter Filters")
                sel_setter = st.selectbox("👤 Select Setter", sorted(db['EMPLOYEE NAME'].dropna().unique()), key="sw")
                set_date = st.date_input("📅 Date Range", [], format="DD/MM/YYYY", key="sd")

            if len(set_date) == 2:
                sid = name_to_id.get(sel_setter)
                sdf = db[db['EMPLOYEE NAME'] == sel_setter].copy()
                start_s, end_s = pd.to_datetime(set_date[0]), pd.to_datetime(set_date[1])
                sdf['ISSUE DATE'] = pd.to_datetime(sdf['ISSUE DATE'], dayfirst=True, errors='coerce')
                sdf = sdf[sdf['ISSUE DATE'].between(start_s, end_s)]

                # Labor Logic
                def calc_labor(row, sid, uom_df):
                    uom_rates = uom_df.set_index('SETTER')
                    mapping = {'RD PCS': 'RD PCS NORMAL SET', 'C/S PCS': 'C/S PCS', 'BT PCS': 'BT PCS'}
                    total = 0
                    for col_db, row_uom in mapping.items():
                        qty = pd.to_numeric(row[col_db], errors='coerce')
                        if pd.notnull(qty) and sid in uom_rates.columns:
                            total += qty * pd.to_numeric(uom_rates.loc[row_uom, sid], errors='coerce')
                    return total
                sdf['LABOR EARNED'] = sdf.apply(lambda r: calc_labor(r, sid, uom), axis=1)

                # Summary Metrics
                s1, s2, s3 = st.columns(3)
                t_lab = sdf['LABOR EARNED'].sum()
                t_cash = pd.to_numeric(sdf['CASH PAID'], errors='coerce').sum()
                s1.metric("Total Labor", f"₹{t_lab:,.2f}")
                s2.metric("Cash Paid", f"₹{t_cash:,.2f}")
                s3.metric("Payable Balance", f"₹{t_lab - t_cash:,.2f}")

                # --- SETTER TABLES (Stacked) ---
                st.divider()
                st.subheader("💎 Stone Detail Table")
                # Showing Diamond/Stone weights and broken counts
                st.dataframe(sdf[['ISSUE DATE', 'BAG NO', 'RD PCS', 'RD WT', 'C/S PCS', 'C/S WT', 'BROKEN WT']], hide_index=True, use_container_width=True)

                st.subheader("📂 Full Job History (Metal & Labor)")
                # Showing Issue/Return weight and labor earned
                st.dataframe(sdf[['ISSUE DATE', 'BAG NO', 'ISSUE WT', 'RETURN DATE', 'RETURN WT', 'LOSS', 'LABOR EARNED']], hide_index=True, use_container_width=True)
            else:
                st.warning("⚠️ Please select a START and END date in the sidebar.")
        except Exception as e:
            st.error(f"Setter Section Error: {e}")
