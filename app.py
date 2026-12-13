import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd
from datetime import date
import io
import os

# Page Configuration
st.set_page_config(
    page_title="සමිති ගිණුම් පද්ධතිය",
    page_icon="logo.png" if os.path.exists("logo.png") else "📒",
    layout="wide"
)

# Sidebar / Top App Logo
if os.path.exists("logo.png"):
    st.logo("logo.png", size="large")

# Connect to Google Sheets
conn = st.connection("gsheets", type=GSheetsConnection)

# Helper function to read data
def load_data():
    df = conn.read(worksheet="Transactions", ttl=0)
    if df is None or df.empty or len(df.columns) == 0:
        return pd.DataFrame(columns=["ID", "Date", "Type", "Category", "Member_ID", "Description", "Payment_Mode", "Amount"])
    df = df.dropna(how="all")
    return df

# Header with Logo helper
def show_header(title_text):
    if os.path.exists("logo.png"):
        col_logo, col_title = st.columns([1, 7], vertical_alignment="center")
        with col_logo:
            st.image("logo.png", width=85)
        with col_title:
            st.title(title_text)
    else:
        st.title(title_text)

# Check URL query parameters for Shared Form Mode
query_params = st.query_params
is_form_only = query_params.get("mode") == "form"

# Member List (M01 to M40)
members = ["අදාළ නොවේ (N/A)"] + [f"M{i:02d}" for i in range(1, 41)]

# --- DATA ENTRY FORM FUNCTION ---
def show_entry_form():
    st.subheader("📝 නව ගනුදෙනුවක් ඇතුළත් කිරීම (Data Entry)")
    with st.form("entry_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            t_date = st.date_input("දිනය (Date)", value=date.today())
            t_type = st.selectbox("ගනුදෙනු වර්ගය", ["ආදායමක් (Income)", "වියදමක් (Expense)"])
            category = st.selectbox("කාණ්ඩය (Category)", [
                "මාසික සාමාජික මුදල් (Member Fee)",
                "පරිත්‍යාග / ආධාර (Donations)",
                "අවමංගල්‍යාධාර ගෙවීම් (Funeral Aid)",
                "ලිපිද්‍රව්‍ය හා මුද්‍රණ (Stationery)",
                "රැස්වීම් වියදම් (Meeting Expenses)",
                "බැංකු තැන්පතු / ආපසු ගැනීම්",
                "වෙනත් (Other)"
            ])
        with col2:
            member_id = st.selectbox("සාමාජික අංකය (අදාළ නම්)", members)
            payment_mode = st.radio("ගෙවීම් ක්‍රමය", ["අතේ මුදල් (Cash)", "බැංකු ගිණුම (Bank)"], horizontal=True)
            amount = st.number_input("මුදල (රු.)", min_value=0.0, step=50.0, format="%.2f")
        
        description = st.text_input("විස්තරය (Description / සාමාජිකයාගේ නම හෝ වවුචර් අංකය)")
        
        submitted = st.form_submit_button("✅ දත්ත ඇතුළත් කරන්න (Save)", use_container_width=True)
        
        if submitted:
            if amount <= 0:
                st.error("කරුණාකර නිවැරදි මුදලක් ඇතුළත් කරන්න!")
            else:
                existing_df = load_data()
                next_id = 1 if existing_df.empty else int(pd.to_numeric(existing_df["ID"], errors="coerce").max() or 0) + 1
                
                new_row = pd.DataFrame([{
                    "ID": next_id,
                    "Date": str(t_date),
                    "Type": t_type,
                    "Category": category,
                    "Member_ID": member_id,
                    "Description": description,
                    "Payment_Mode": payment_mode,
                    "Amount": float(amount)
                }])
                
                updated_df = pd.concat([existing_df, new_row], ignore_index=True)
                conn.update(worksheet="Transactions", data=updated_df)
                st.cache_data.clear()
                st.success(f"සාර්ථකව ඇතුළත් විය! (රු. {amount:,.2f})")

# --- MAIN APP LOGIC ---
if is_form_only:
    show_header("📒 සමිති දත්ත ඇතුළත් කිරීමේ පෝරමය")
    st.info("ඔබ පිවිස සිටින්නේ දත්ත ඇතුළත් කිරීමේ අංශයට පමණි.")
    show_entry_form()

else:
    show_header("🏛️ සමිති ගිණුම් කළමනාකරණ පද්ධතිය")
    
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 සාරාංශය (Dashboard)", 
        "📝 දත්ත ඇතුළත් කිරීම", 
        "📑 සියලු ගනුදෙනු & Excel", 
        "🔗 WhatsApp Share ලින්ක්"
    ])

    df = load_data()
    if not df.empty:
        df["Amount"] = pd.to_numeric(df["Amount"], errors="coerce").fillna(0.0)
        df = df.sort_values(by=["Date", "ID"], ascending=[False, False])

    # TAB 1: DASHBOARD
    with tab1:
        if df.empty:
            st.warning("තවමත් දත්ත ඇතුළත් කර නොමැත. 'දත්ත ඇතුළත් කිරීම' ටැබ් එකට ගොස් පළමු ගනුදෙනුව ඇතුළත් කරන්න.")
        else:
            income_df = df[df['Type'] == "ආදායමක් (Income)"]
            expense_df = df[df['Type'] == "වියදමක් (Expense)"]
            
            total_income = income_df['Amount'].sum()
            total_expense = expense_df['Amount'].sum()
            net_balance = total_income - total_expense

            cash_in = income_df[income_df['Payment_Mode'] == "අතේ මුදල් (Cash)"]['Amount'].sum()
            cash_out = expense_df[expense_df['Payment_Mode'] == "අතේ මුදල් (Cash)"]['Amount'].sum()
            cash_balance = cash_in - cash_out

            bank_in = income_df[income_df['Payment_Mode'] == "බැංකු ගිණුම (Bank)"]['Amount'].sum()
            bank_out = expense_df[expense_df['Payment_Mode'] == "බැංකු ගිණුම (Bank)"]['Amount'].sum()
            bank_balance = bank_in - bank_out

            col1, col2, col3 = st.columns(3)
            col1.metric("මුළු ආදායම (Total Income)", f"රු. {total_income:,.2f}")
            col2.metric("මුළු වියදම (Total Expense)", f"රු. {total_expense:,.2f}")
            col3.metric("ශුද්ධ ශේෂය (Net Balance)", f"රු. {net_balance:,.2f}")

            st.divider()
            c1, c2 = st.columns(2)
            c1.info(f"💵 **අතේ ඇති මුදල (Cash in Hand):** රු. {cash_balance:,.2f}")
            c2.success(f"🏦 **බැංකු ශේෂය (Bank Balance):** රු. {bank_balance:,.2f}")

            st.subheader("කාණ්ඩ අනුව විස්තරය")
            cat_summary = df.groupby(['Type', 'Category'])['Amount'].sum().reset_index()
            st.dataframe(cat_summary, use_container_width=True, hide_index=True)

    # TAB 2: DATA ENTRY
    with tab2:
        show_entry_form()

    # TAB 3: LEDGER & EXPORT
    with tab3:
        st.subheader("📑 ගනුදෙනු ලේඛනය (Ledger)")
        if not df.empty:
            st.dataframe(df, use_container_width=True, hide_index=True)
            
            buffer = io.BytesIO()
            with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name='Accounts')
            
            st.download_button(
                label="📥 සම්පූර්ණ වාර්තාව Excel ලෙස Download කරන්න",
                data=buffer.getvalue(),
                file_name=f"Samithi_Accounts_{date.today()}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
            
            with st.expander("🗑️ වැරදි දත්තයක් මකා දැමීමට (Delete Entry)"):
                del_id = st.number_input("මකා දැමිය යුතු පේළියේ ID අංකය", min_value=1, step=1)
                if st.button("Delete Record"):
                    remaining_df = df[pd.to_numeric(df["ID"], errors="coerce") != del_id]
                    conn.update(worksheet="Transactions", data=remaining_df)
                    st.cache_data.clear()
                    st.warning(f"ID {del_id} මකා දමන ලදී. කරුණාකර පිටුව Refresh කරන්න.")
        else:
            st.info("දත්ත නොමැත.")

    # TAB 4: SHARE LINK INSTRUCTIONS
    with tab4:
        st.subheader("🔗 ස්ථිර WhatsApp Share ලින්ක් එක")
        st.code("https://samithi-system-duyjlqcykegqr2k7keqjsd.streamlit.app/?mode=form")
        st.markdown("""
        ඉහත ලින්ක් එක Copy කර ඕනෑම අයෙකුට WhatsApp කරන්න. ඔබේ පරිගණකය Off කර තිබුණද, ඕනෑම වේලාවක මෙම ලින්ක් එක හරහා දත්ත ඇතුළත් කළ හැකි අතර සියලුම දත්ත ඔබේ **Google Sheet** එකේ සුරක්ෂිතව තැන්පත් වේ.
        """)
