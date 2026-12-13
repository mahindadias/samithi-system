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

MEMBER_COLS = [
    "Member_ID", "Name", "Opening_Paid", "Opening_Expected", "Start_Date"
]

OPENING_ACC_COLS = [
    "Account", "Amount"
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


def _default_members_df():
    today_str = str(date.today())
    return pd.DataFrame([
        {
            "Member_ID": f"M{i:02d}",
            "Name": f"සාමාජික {i:02d}",
            "Opening_Paid": 0.0,
            "Opening_Expected": 0.0,
            "Start_Date": today_str
        }
        for i in range(1, 41)
    ])


def _clean_members_df(mdf: pd.DataFrame) -> pd.DataFrame:
    today_str = str(date.today())
    if mdf is None or mdf.empty:
        return pd.DataFrame(columns=MEMBER_COLS)
    df_c = mdf.dropna(how="all").copy()
    for col in MEMBER_COLS:
        if col not in df_c.columns:
            if col in ("Opening_Paid", "Opening_Expected"):
                df_c[col] = 0.0
            elif col == "Start_Date":
                df_c[col] = today_str
            else:
                df_c[col] = ""
    df_c["Member_ID"] = df_c["Member_ID"].fillna("").astype(str).str.strip()
    df_c["Name"] = df_c["Name"].fillna("").astype(str).str.strip()
    df_c = df_c[(df_c["Member_ID"] != "") & (df_c["Member_ID"].str.lower() != "nan")].copy()
    if df_c.empty:
        return pd.DataFrame(columns=MEMBER_COLS)
    df_c = df_c.drop_duplicates(subset=["Member_ID"], keep="first")
    df_c.loc[df_c["Name"] == "", "Name"] = df_c.loc[df_c["Name"] == "", "Member_ID"]
    df_c["Opening_Paid"] = pd.to_numeric(df_c["Opening_Paid"], errors="coerce").fillna(0.0)
    df_c["Opening_Expected"] = pd.to_numeric(df_c["Opening_Expected"], errors="coerce").fillna(0.0)
    df_c["Start_Date"] = df_c["Start_Date"].fillna(today_str).astype(str).str.strip().apply(
        lambda x: x[:10] if len(x) >= 7 and x.lower() not in ("nan", "none", "") else today_str
    )
    return df_c[MEMBER_COLS].reset_index(drop=True)


@st.cache_data(ttl=15)
def load_members():
    default_members = _default_members_df()
    try:
        mdf = conn.read(worksheet="Members", ttl=0)
        if mdf is None or mdf.empty or "Member_ID" not in mdf.columns:
            return default_members
        cleaned = _clean_members_df(mdf)
        return cleaned if not cleaned.empty else default_members
    except Exception:
        return default_members


@st.cache_data(ttl=15)
def load_opening_accounts():
    default_acc = pd.DataFrame([
        {"Account": "අතේ ඇති මුදල (Cash Opening)", "Amount": 0.0},
        {"Account": "බැංකු ශේෂය (Bank Opening)", "Amount": 0.0},
        {"Account": "ණය නිලධාරියා සතු ණය ශේෂය (Loan Opening)", "Amount": 0.0},
    ])
    try:
        adf = conn.read(worksheet="Opening_Accounts", ttl=0)
        if adf is None or adf.empty or "Account" not in adf.columns:
            return default_acc
        adf = adf.dropna(subset=["Account"]).copy()
        adf["Amount"] = pd.to_numeric(adf["Amount"], errors="coerce").fillna(0.0)
        return adf[OPENING_ACC_COLS].reset_index(drop=True)
    except Exception:
        return default_acc


def load_transactions():
    try:
        df = conn.read(worksheet="Transactions", ttl=0)
        if df is None or df.empty or len(df.columns) == 0:
            return pd.DataFrame(columns=TX_COLS + ["Date_Str"])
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


def months_between(start_date_str: str, check_date_str: str) -> int:
    try:
        sy, sm = map(int, start_date_str[:7].split("-"))
        cy, cm = map(int, check_date_str[:7].split("-"))
        diff = (cy - sy) * 12 + (cm - sm)
        return max(0, diff)
    except Exception:
        return 0


def month_range_list(start_ym: str, end_ym: str) -> list:
    try:
        sy, sm = map(int, start_ym[:7].split("-"))
        ey, em = map(int, end_ym[:7].split("-"))
        if (sy > ey) or (sy == ey and sm > em):
            return [end_ym[:7]]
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
    na_label = "අදාළ නොවේ (N/A)"
    options = [na_label]
    id_to_label = {na_label: na_label}
    label_to_id = {na_label: na_label}
    member_only_options = []

    if members_df is None or members_df.empty:
        members_df = _default_members_df()

    for _, row in members_df.iterrows():
        mid = str(row.get("Member_ID", "")).strip()
        if not mid or mid.lower() == "nan":
            continue
        mname = str(row.get("Name", "")).strip()
        if not mname or mname.lower() == "nan":
            mname = mid
        lbl = f"{mid} - {mname}"
        if lbl not in label_to_id:
            options.append(lbl)
            member_only_options.append(lbl)
            id_to_label[mid] = lbl
            label_to_id[lbl] = mid

    if not member_only_options:
        fallback_df = _default_members_df()
        for _, row in fallback_df.iterrows():
            mid = row["Member_ID"]
            lbl = f"{mid} - {row['Name']}"
            options.append(lbl)
            member_only_options.append(lbl)
            id_to_label[mid] = lbl
            label_to_id[lbl] = mid

    return options, member_only_options, id_to_label, label_to_id


def show_entry_form(members_df: pd.DataFrame):
    all_options, member_only_options, _, label_to_id = member_label_map(members_df)

    st.subheader("1️⃣ සාමාජිකයින් මාසපතා දෙන මුදල් ඇතුළත් කිරීම (වෙනම පෝරමය)")

    with st.container(border=True):
        c_f1, c_f2, c_f3 = st.columns(3)
        with c_f1:
            check_date = st.date_input("ගණනය කරන / ගෙවන දිනය", value=date.today(), key="mem_fee_date")
        with c_f2:
            monthly_fee_rate = st.number_input(
                "වත්මන් මාසික සාමාජික ගාස්තුව (රු.)",
                min_value=0.0,
                value=300.0,
                step=50.0,
                help="වසරකට සැරයක් සමිතියෙන් ගාස්තුව වෙනස් කළ විට මෙතනින් නව ගාස්තුව දමන්න."
            )
        with c_f3:
            sel_mem_lbl = st.selectbox("සාමාජික අංකය සහ නම", member_only_options, key="mem_fee_member")

        default_mid = label_to_id[member_only_options[0]]
        sel_mid = label_to_id.get(sel_mem_lbl, default_mid)

        tx_
