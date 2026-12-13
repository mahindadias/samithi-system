import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd
from datetime import date
import io
import os

st.set_page_config(
    page_title="සමිති ගිණුම් පද්ධතිය",
    page_icon="logo.png" if os.path.exists("logo.png") else "📒",
    layout="wide"
)

if os.path.exists("logo.png"):
    st.logo("logo.png", size="large")

conn = st.connection("gsheets", type=GSheetsConnection)

TX_COLS = [
    "ID", "Date", "Month_Key", "Type", "Category",
    "Member_ID", "Custom_Item", "Description", "Payment_Mode", "Amount"
]

INCOME_CATEGORIES = [
    "මාසික සාමාජික මුදල්",
    "මරණාධාර එකතු කිරීම්",
    "දඩ මුදල්",
    "පරිත්‍යාග (ආදායම්)",
    "ණය පොලී ආදායම",
    "සීට්ටු මුදල් (ආදායම්)",
    "වෙනත් (Other)"
]

EXPENSE_CATEGORIES = [
    "මරණාධාර ගෙවීම්",
    "පරිත්‍යාග (වියදම්)",
    "ණය නිලධාරියාට ණය මුදල් දීම",
    "සීට්ටු මුදල් ගෙවීම",
    "ලිපිද්‍රව්‍ය හා මුද්‍රණ",
    "රැස්වීම් වියදම්",
    "වෙනත් (Other)"
]


def show_header(title_text):
    if os.path.exists("logo.png"):
        col_logo, col_title = st.columns([1, 7], vertical_alignment="center")
        with col_logo:
            st.image("logo.png", width=85)
        with col_title:
            st.title(title_text)
    else:
        st.title(title_text)


@st.cache_data(ttl=15)
def load_members():
    default_members = pd.DataFrame([
        {
            "Member_ID": f"M{i:02d}",
            "Name": f"සාමාජික {i:02d}",
            "Join_Date": "2026-01-01",
            "Monthly_Fee": 300.0
        }
        for i in range(1, 41)
    ])
    try:
        mdf = conn.read(worksheet="Members", ttl=0)
        if mdf is None or mdf.empty or "Member_ID" not in mdf.columns:
            return default_members
        mdf = mdf.dropna(subset=["Member_ID"]).copy()
        mdf["Member_ID"] = mdf["Member_ID"].astype(str).str.strip()
        if "Name" not in mdf.columns:
            mdf["Name"] = mdf["Member_ID"]
        if "Join_Date" not in mdf.columns:
            mdf["Join_Date"] = "2026-01-01"
        if "Monthly_Fee" not in mdf.columns:
            mdf["Monthly_Fee"] = 300.0
        mdf["Monthly_Fee"] = pd.to_numeric(mdf["Monthly_Fee"], errors="coerce").fillna(300.0)
        return mdf
    except Exception:
        return default_members


def load_transactions():
    try:
        df = conn.read(worksheet="Transactions", ttl=0)
        if df is None or df.empty or len(df.columns) == 0:
            return pd.DataFrame(columns=TX_COLS)
        df = df.dropna(how="all").copy()
        for col in TX_COLS:
            if col not in df.columns:
                df[col] = ""
        df["ID"] = pd.to_numeric(df["ID"], errors="coerce")
        df["Amount"] = pd.to_numeric(df["Amount"], errors="coerce").fillna(0.0)
        df["Date_Str"] = df["Date"].astype(str).str.strip()
        df["Month_Key"] = df.apply(
            lambda r: str(r["Month_Key"]).strip()
            if str(r["Month_Key"]).strip() not in ("", "nan", "None")
            else r["Date_Str"][:7],
            axis=1
        )
        return df[TX_COLS + ["Date_Str"]]
    except Exception:
        return pd.DataFrame(columns=TX_COLS + ["Date_Str"])


def months_elapsed_inclusive(start_ym: str, end_ym: str) -> int:
    try:
        sy, sm = map(int, start_ym[:7].split("-"))
        ey, em = map(int, end_ym[:7].split("-"))
        diff = (ey - sy) * 12 + (em - sm) + 1
        return max(1, diff)
    except Exception:
        return 1


def month_range_list(start_ym: str, end_ym: str) -> list:
    try:
        sy, sm = map(int, start_ym[:7].split("-"))
        ey, em = map(int, end_ym[:7].split("-"))
        out = []
        y, m = sy, sm
        while (y < ey) or (y == ey and m <= em):
            out.append(f"{y:04d}-{m:02d}")
            m += 1
            if m > 12:
                m = 1
                y += 1
        return out if out else [end_ym[:7]]
    except Exception:
        return [end_ym[:7]]


def member_label_map(members_df: pd.DataFrame):
    options = ["අදාළ නොවේ (N/A)"]
    id_to_label = {"අදාළ නොවේ (N/A)": "අදාළ නොවේ (N/A)"}
    label_to_id = {"අදාළ නොවේ (N/A)": "අදාළ නොවේ (N/A)"}
    for _, row in members_df.iterrows():
        mid = str(row["Member_ID"]).strip()
        mname = str(row["Name"]).strip()
        lbl = f"{mid} - {mname}"
        options.append(lbl)
        id_to_label[mid] = lbl
        label_to_id[lbl] = mid
    return options, id_to_label, label_to_id


def show_entry_form(members_df: pd.DataFrame):
    st.subheader("📝 නව ගනුදෙනුවක් ඇතුළත් කිරීම")

    member_options, _, label_to_id = member_label_map(members_df)

    c_top1, c_top2, c_top3 = st.columns(3)
    with c_top1:
        t_date = st.date_input("ගනුදෙනු දිනය", value=date.today())
    with c_top2:
        default_ym = t_date.strftime("%Y-%m")
        collection_month = st.text_input("අදාළ මාසය (YYYY-MM)", value=default_ym, help="උදා: 2026-12")
    with c_top3:
        t_type = st.selectbox("ගනුදෙනු වර්ගය", ["ආදායම", "වියදම"])

    cat_list = INCOME_CATEGORIES if t_type == "ආදායම" else EXPENSE_CATEGORIES
    category = st.selectbox("කාණ්ඩය", cat_list)

    is_other = (category == "වෙනත් (Other)")
    custom_item = ""
    if is_other:
        custom_item = st.text_input(
            "අදාළ ආදායමේ / වියදමේ නම *",
            placeholder="උදා: සමිති ශාලා කුලී / උත්සව වියදම"
        )

    c_mid1, c_mid2 = st.columns(2)
    with c_mid1:
        selected_member_lbl = st.selectbox("සාමාජික අංකය සහ නම", member_options)
        member_id = label_to_id[selected_member_lbl]
    with c_mid2:
        payment_mode = st.radio("ගෙවීම් ක්‍රමය", ["අතේ මුදල්", "බැංකු ගිණුම"], horizontal=True)

    # Show live member fee status when a member is selected
    if member_id != "අදාළ නොවේ (N/A)":
        tx_curr = load_transactions()
        mrow = members_df[members_df["Member_ID"] == member_id].iloc[0]
        m_fee = float(mrow.get("Monthly_Fee", 300.0))
        join_ym = str(mrow.get("Join_Date", "2026-01-01"))[:7]
        curr_ym = collection_month[:7] if len(collection_month) >= 7 else date.today().strftime("%Y-%m")
        expected_months = months_elapsed_inclusive(join_ym, curr_ym)
        expected_total = expected_months * m_fee

        paid_df = tx_curr[
            (tx_curr["Member_ID"] == member_id) &
            (tx_curr["Type"] == "ආදායම") &
            (tx_curr["Category"] == "මාසික සාමාජික මුදල්")
        ]
        paid_total = float(paid_df["Amount"].sum()) if not paid_df.empty else 0.0
        balance_diff = paid_total - expected_total

        st.info(
            f"**{selected_member_lbl}** — මසකට රු. {m_fee:,.2f} බැගින් ({join_ym} සිට {curr_ym} දක්වා මාස {expected_months}කට): "
            f"තිබිය යුතු මුදල **රු. {expected_total:,.2f}** | "
            f"මේ වන විට ගෙවා ඇති මුදල **රු. {paid_total:,.2f}** | "
            + (f"**ඉතිරිය: රු. {balance_diff:,.2f}**" if balance_diff >= 0 else f"**හිඟ මුදල: රු. {abs(balance_diff):,.2f}**")
        )

    amount = st.number_input("මුදල (රු.)", min_value=0.0, step=50.0, format="%.2f")
    description = st.text_input(
        "විස්තරය",
        placeholder="සාමාජිකයාගේ නම / වවුචර් අංකය / අමතර සටහන්"
    )

    if st.button("✅ දත්ත ඇතුළත් කරන්න", type="primary", use_container_width=True):
        if amount <= 0:
            st.error("කරුණාකර 0 ට වැඩි මුදලක් ඇතුළත් කරන්න.")
        elif is_other and not custom_item.strip():
            st.error("'වෙනත් (Other)' තේරූ විට අදාළ ආදායමේ හෝ වියදමේ නම ඇතුළත් කරන්න.")
        else:
            existing_df = load_transactions()[TX_COLS]
            next_id = 1 if existing_df.empty else int(pd.to_numeric(existing_df["ID"], errors="coerce").max() or 0) + 1
            clean_ym = collection_month.strip()[:7] if len(collection_month.strip()) >= 7 else t_date.strftime("%Y-%m")

            new_row = pd.DataFrame([{
                "ID": next_id,
                "Date": str(t_date),
                "Month_Key": clean_ym,
                "Type": t_type,
                "Category": category,
                "Member_ID": member_id,
                "Custom_Item": custom_item.strip() if is_other else "",
                "Description": description.strip(),
                "Payment_Mode": payment_mode,
                "Amount": float(amount)
            }])

            updated_df = pd.concat([existing_df, new_row], ignore_index=True)
            conn.update(worksheet="Transactions", data=updated_df)
            st.cache_data.clear()
            st.success(f"සාර්ථකව ඇතුළත් විය! (ID #{next_id} — රු. {amount:,.2f})")


members_df = load_members()
query_params = st.query_params
is_form_only = query_params.get("mode") == "form"

if is_form_only:
    show_header("📒 සමිති දත්ත ඇතුළත් කිරීමේ පෝරමය")
    show_entry_form(members_df)
else:
    show_header("🏛️ සමිති ගිණුම් කළමනාකරණ පද්ධතිය")

    tabs = st.tabs([
        "📝 දත්ත ඇතුළත් කිරීම",
        "👥 සාමාජික හිඟ / ඉතිරි (මාසික)",
        "📖 මුදල් පොත",
        "📊 ආදායම් / වියදම් ගිණුම",
        "⚖️ වාර්ෂික Balance Sheet",
        "🔗 WhatsApp ලින්ක්"
    ])

    df = load_transactions()
    _, id_to_label, _ = member_label_map(members_df)
    if not df.empty:
        df["Member_Display"] = df["Member_ID"].map(lambda x: id_to_label.get(str(x).strip(), str(x)))
        df["Effective_Item"] = df.apply(
            lambda r: r["Custom_Item"] if r["Category"] == "වෙනත් (Other)" and str(r["Custom_Item"]).strip() else r["Category"],
            axis=1
        )

    # TAB 1: ENTRY FORM
    with tabs[0]:
        show_entry_form(members_df)

    # TAB 2: MEMBER ARREARS & SURPLUS (MONTH BY MONTH)
    with tabs[1]:
        st.subheader("👥 සාමාජිකයින්ගේ මාසික හිඟ / ඉතිරි වාර්තාව (රු. 300/මසට)")
        as_of_ym = st.text_input("ගණනය කරන අවසන් මාසය (YYYY-MM)", value=date.today().strftime("%Y-%m"))
        m_list = month_range_list("2026-01", as_of_ym)

        fee_tx = df[
            (df["Type"] == "ආදායම") &
            (df["Category"] == "මාසික සාමාජික මුදල්")
        ] if not df.empty else pd.DataFrame()

        summary_rows = []
        month_matrix_rows = []

        for _, mrow in members_df.iterrows():
            mid = str(mrow["Member_ID"]).strip()
            mname = str(mrow["Name"]).strip()
            m_fee = float(mrow.get("Monthly_Fee", 300.0))
            join_ym = str(mrow.get("Join_Date", "2026-01-01"))[:7]

            m_tx = fee_tx[fee_tx["Member_ID"] == mid] if not fee_tx.empty else pd.DataFrame()
            paid_total = float(m_tx["Amount"].sum()) if not m_tx.empty else 0.0

            exp_months = months_elapsed_inclusive(join_ym, as_of_ym)
            expected_total = exp_months * m_fee
            diff = paid_total - expected_total

            summary_rows.append({
                "සාමාජික අංකය": mid,
                "නම": mname,
                "තිබිය යුතු මුළු මුදල": expected_total,
                "ගෙවා ඇති මුදල": paid_total,
                "හිඟ මුදල": abs(diff) if diff < 0 else 0.0,
                "ඉතිරි මුදල": diff if diff > 0 else 0.0
            })

            row_m = {"සාමාජිකයා": f"{mid} - {mname}"}
            cum_expected = 0.0
            cum_paid = 0.0
            for ym in m_list:
                if ym >= join_ym:
                    cum_expected += m_fee
                m_paid_ym = float(m_tx[m_tx["Month_Key"] == ym]["Amount"].sum()) if not m_tx.empty else 0.0
                cum_paid += m_paid_ym
                net_ym = cum_paid - cum_expected
                row_m[ym] = f"ගෙවූ: {m_paid_ym:,.0f} | ශේෂ: {net_ym:+,.0f}"
            month_matrix_rows.append(row_m)

        sum_df = pd.DataFrame(summary_rows)
        c1, c2, c3 = st.columns(3)
        c1.metric("මුළු තිබිය යුතු මුදල", f"රු. {sum_df['තිබිය යුතු මුළු මුදල'].sum():,.2f}")
        c2.metric("මුළු එකතු වූ මුදල", f"රු. {sum_df['ගෙවා ඇති මුදල'].sum():,.2f}")
        c3.metric("මුළු හිඟ මුදල", f"රු. {sum_df['හිඟ මුදල'].sum():,.2f}")

        st.markdown("### සාමාජිකයාගෙන් සාමාජිකයාට සාරාංශය")
        st.dataframe(sum_df, use_container_width=True, hide_index=True)

        st.markdown("### මාසයෙන් මාසයට වෙන වෙනම විස්තරය")
        st.dataframe(pd.DataFrame(month_matrix_rows), use_container_width=True, hide_index=True)

    # TAB 3: CASH BOOK
    with tabs[2]:
        st.subheader("📖 මුදල් පොත (Cash Book)")
        if df.empty:
            st.info("ගනුදෙනු සටහන් නොමැත.")
        else:
            cb = df.sort_values(by=["Date_Str", "ID"], ascending=[True, True]).copy()
            cb["ලැබීම් (Dr)"] = cb.apply(lambda r: r["Amount"] if r["Type"] == "ආදායම" else 0.0, axis=1)
            cb["ගෙවීම් (Cr)"] = cb.apply(lambda r: r["Amount"] if r["Type"] == "වියදම" else 0.0, axis=1)
            cb["ශේෂය (Balance)"] = (cb["ලැබීම් (Dr)"] - cb["ගෙවීම් (Cr)"]).cumsum()

            view_cols = ["ID", "Date_Str", "Month_Key", "Member_Display", "Effective_Item", "Description", "Payment_Mode", "ලැබීම් (Dr)", "ගෙවීම් (Cr)", "ශේෂය (Balance)"]
            st.dataframe(cb[view_cols], use_container_width=True, hide_index=True)

            buf = io.BytesIO()
            with pd.ExcelWriter(buf, engine="openpyxl") as writer:
                cb[view_cols].to_excel(writer, index=False, sheet_name="Cash_Book")
            st.download_button(
                "📥 මුදල් පොත Excel ලෙස Download කරන්න",
                data=buf.getvalue(),
                file_name=f"Mudhal_Potha_{date.today()}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

            with st.expander("🗑️ වැරදි සටහනක් මකන්න"):
                del_id = st.number_input("මකන ID අංකය", min_value=1, step=1)
                if st.button("මකන්න"):
                    rem = df[df["ID"] != del_id][TX_COLS]
                    conn.update(worksheet="Transactions", data=rem)
                    st.cache_data.clear()
                    st.warning(f"ID #{del_id} මකන ලදී. පිටුව Refresh කරන්න.")

    # TAB 4: INCOME & EXPENDITURE ACCOUNT
    with tabs[3]:
        st.subheader("📊 ආදායම් හා වියදම් ගිණුම")
        if df.empty:
            st.info("දත්ත නොමැත.")
        else:
            inc = df[df["Type"] == "ආදායම"].groupby("Effective_Item", as_index=False)["Amount"].sum().rename(columns={"Effective_Item": "ආදායම් විස්තරය", "Amount": "මුදල (රු.)"})
            exp = df[df["Type"] == "වියදම"].groupby("Effective_Item", as_index=False)["Amount"].sum().rename(columns={"Effective_Item": "වියදම් විස්තරය", "Amount": "මුදල (රු.)"})

            tot_inc = float(inc["මුදල (රු.)"].sum()) if not inc.empty else 0.0
            tot_exp = float(exp["මුදල (රු.)"].sum()) if not exp.empty else 0.0
            surplus_deficit = tot_inc - tot_exp

            col_a, col_b = st.columns(2)
            with col_a:
                st.markdown("#### ආදායම්")
                st.dataframe(inc, use_container_width=True, hide_index=True)
                st.metric("මුළු ආදායම", f"රු. {tot_inc:,.2f}")
            with col_b:
                st.markdown("#### වියදම්")
                st.dataframe(exp, use_container_width=True, hide_index=True)
                st.metric("මුළු වියදම", f"රු. {tot_exp:,.2f}")

            st.divider()
            if surplus_deficit >= 0:
                st.success(f"📈 **ආදායමට වඩා වියදම අඩුයි — ශුද්ධ අතිරික්තය: රු. {surplus_deficit:,.2f}**")
            else:
                st.error(f"📉 **වියදමට වඩා ආදායම අඩුයි — ශුද්ධ ඌණතාවය: රු. {abs(surplus_deficit):,.2f}**")

    # TAB 5: ANNUAL BALANCE SHEET
    with tabs[4]:
        st.subheader("⚖️ වාර්ෂික Balance Sheet (Statement of Financial Position)")
        loan_principal_out = float(df[df["Category"] == "ණය නිලධාරියාට ණය මුදල් දීම"]["Amount"].sum()) if not df.empty else 0.0
        loan_interest_in = float(df[df["Category"] == "ණය පොලී ආදායම"]["Amount"].sum()) if not df.empty else 0.0
        loan_receivable = max(0.0, loan_principal_out - loan_interest_in)

        cash_in = float(df[(df["Type"] == "ආදායම") & (df["Payment_Mode"] == "අතේ මුදල්")]["Amount"].sum()) if not df.empty else 0.0
        cash_out = float(df[(df["Type"] == "වියදම") & (df["Payment_Mode"] == "අතේ මුදල්")]["Amount"].sum()) if not df.empty else 0.0
        cash_in_hand = cash_in - cash_out

        bank_in = float(df[(df["Type"] == "ආදායම") & (df["Payment_Mode"] == "බැංකු ගිණුම")]["Amount"].sum()) if not df.empty else 0.0
        bank_out = float(df[(df["Type"] == "වියදම") & (df["Payment_Mode"] == "බැංකු ගිණුම")]["Amount"].sum()) if not df.empty else 0.0
        bank_balance = bank_in - bank_out

        total_assets = cash_in_hand + bank_balance + loan_receivable

        bs_df = pd.DataFrame([
            {"වත්කම් (Assets)": "අතේ ඇති මුදල", "මුදල (රු.)": cash_in_hand, "වගකීම් සහ අරමුදල්": "සමුච්චිත සමිති අරමුදල / ශේෂය", "වගකීම් මුදල (රු.)": total_assets},
            {"වත්කම් (Assets)": "බැංකු ගිණුම් ශේෂය", "මුදල (රු.)": bank_balance, "වගකීම් සහ අරමුදල්": "", "වගකීම් මුදල (රු.)": 0.0},
            {"වත්කම් (Assets)": "ණය නිලධාරියා සතු ණය ශේෂය", "මුදල (රු.)": loan_receivable, "වගකීම් සහ අරමුදල්": "", "වගකීම් මුදල (රු.)": 0.0},
            {"වත්කම් (Assets)": "මුළු වත්කම්", "මුදල (රු.)": total_assets, "වගකීම් සහ අරමුදල්": "මුළු අරමුදල් / වගකීම්", "වගකීම් මුදල (රු.)": total_assets}
        ])
        st.dataframe(bs_df, use_container_width=True, hide_index=True)

    # TAB 6: WHATSAPP LINK
    with tabs[5]:
        st.subheader("🔗 WhatsApp Form Link")
        st.code("https://samithi-system-duyjlqcykegqr2k7keqjsd.streamlit.app/?mode=form")

    st.divider()
    if st.button("🔄 දත්ත නැවත පූරණය කරන්න"):
        st.cache_data.clear()
        st.rerun()
