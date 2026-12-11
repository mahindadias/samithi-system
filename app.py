import streamlit as st
import sqlite3
import pandas as pd
from datetime import date
import io

# Page Configuration
st.set_page_config(page_title="සමිති ගිණුම් පද්ධතිය", page_icon="📒", layout="wide")

# Database Setup
conn = sqlite3.connect('samithi_accounts.db', check_same_thread=False)
c = conn.cursor()

c.execute('''
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        t_date TEXT,
        t_type TEXT,
        category TEXT,
        member_id TEXT,
        description TEXT,
        payment_mode TEXT,
        amount REAL
    )
''')
conn.commit()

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
                c.execute('''
                    INSERT INTO transactions (t_date, t_type, category, member_id, description, payment_mode, amount)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (str(t_date), t_type, category, member_id, description, payment_mode, amount))
                conn.commit()
                st.success(f"සාර්ථකව ඇතුළත් විය! (රු. {amount:,.2f})")

# --- MAIN APP LOGIC ---
if is_form_only:
    # Shared Link View (Only Form)
    st.title("📒 සමිති දත්ත ඇතුළත් කිරීමේ පෝරමය")
    st.info("ඔබ පිවිස සිටින්නේ දත්ත ඇතුළත් කිරීමේ අංශයට පමණි.")
    show_entry_form()

else:
    # Full Admin View
    st.title("🏛️ සමිති ගිණුම් කළමනාකරණ පද්ධතිය")
    
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 සාරාංශය (Dashboard)", 
        "📝 දත්ත ඇතුළත් කිරීම", 
        "📑 සියලු ගනුදෙනු & Excel", 
        "🔗 WhatsApp Share ලින්ක්"
    ])

    # Load Data
    df = pd.read_sql_query("SELECT * FROM transactions ORDER BY t_date DESC, id DESC", conn)

    # TAB 1: DASHBOARD
    with tab1:
        if df.empty:
            st.warning("තවමත් දත්ත ඇතුළත් කර නොමැත. 'දත්ත ඇතුළත් කිරීම' ටැබ් එකට ගොස් පළමු ගනුදෙනුව ඇතුළත් කරන්න.")
        else:
            income_df = df[df['t_type'] == "ආදායමක් (Income)"]
            expense_df = df[df['t_type'] == "වියදමක් (Expense)"]
            
            total_income = income_df['amount'].sum()
            total_expense = expense_df['amount'].sum()
            net_balance = total_income - total_expense

            # Cash vs Bank Breakdown
            cash_in = income_df[income_df['payment_mode'] == "අතේ මුදල් (Cash)"]['amount'].sum()
            cash_out = expense_df[expense_df['payment_mode'] == "අතේ මුදල් (Cash)"]['amount'].sum()
            cash_balance = cash_in - cash_out

            bank_in = income_df[income_df['payment_mode'] == "බැංකු ගිණුම (Bank)"]['amount'].sum()
            bank_out = expense_df[expense_df['payment_mode'] == "බැංකු ගිණුම (Bank)"]['amount'].sum()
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
            cat_summary = df.groupby(['t_type', 'category'])['amount'].sum().reset_index()
            st.dataframe(cat_summary, use_container_width=True, hide_index=True)

    # TAB 2: DATA ENTRY
    with tab2:
        show_entry_form()

    # TAB 3: LEDGER & EXPORT
    with tab3:
        st.subheader("📑 ගනුදෙනු ලේඛනය (Ledger)")
        if not df.empty:
            st.dataframe(df, use_container_width=True, hide_index=True)
            
            # Excel Download
            buffer = io.BytesIO()
            with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name='Accounts')
            
            st.download_button(
                label="📥 සම්පූර්ණ වාර්තාව Excel ලෙස Download කරන්න",
                data=buffer.getvalue(),
                file_name=f"Samithi_Accounts_{date.today()}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
            
            # Delete wrong entry option
            with st.expander("🗑️ වැරදි දත්තයක් මකා දැමීමට (Delete Entry)"):
                del_id = st.number_input("මකා දැමිය යුතු පේළියේ ID අංකය", min_value=1, step=1)
                if st.button("Delete Record"):
                    c.execute("DELETE FROM transactions WHERE id=?", (del_id,))
                    conn.commit()
                    st.warning(f"ID {del_id} මකා දමන ලදී. කරුණාකර පිටුව Refresh කරන්න.")
        else:
            st.info("දත්ත නොමැත.")

    # TAB 4: SHARE LINK INSTRUCTIONS
    with tab4:
        st.subheader("🔗 WhatsApp හරහා Form එක Share කරන ආකාරය")
        st.markdown("""
        1. **එකම Wi-Fi / Hotspot එකක සිටී නම්:**
           පහළ Terminal එකේ පෙන්වන `Network URL` එක අගට **`/?mode=form`** යන්න එකතු කර WhatsApp කරන්න.
           *උදාහරණයක් ලෙස:* `http://192.168.1.5:8501/?mode=form`
           
        2. **දුර සිටින අයට WhatsApp කිරීමට (Internet හරහා):**
           ඔබේ පරිගණකයේ Command Prompt (CMD) එක ඕපන් කර පහත විධානය (Command) ටයිප් කර Enter කරන්න:
           ```bash
           ssh -R 80:localhost:8501 nokey@localhost.run
           ```
           එවිට ලැබෙන `https://xxxx.lhr.life` වැනි ලින්ක් එක අගට **`/?mode=form`** එකතු කර WhatsApp හරහා යවන්න.
           *(උදා: `https://xxxx.lhr.life/?mode=form`)*
        """)
