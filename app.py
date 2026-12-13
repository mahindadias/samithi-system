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

st.markdown(
    """
    <style>
    @media print {
        [data-testid="stSidebar"],
        [data-testid="stHeader"],
        [data-testid="stToolbar"],
        [data-testid="stDecoration"],
        [data-testid="stStatusWidget"],
        .stTabs [data-baseweb="tab-list"],
        .stButton,
        .stDownloadButton,
        .no-print {
            display: none !important;
        }
        .main .block-container {
            padding-top: 0.5rem !important;
            padding-bottom: 0.5rem !important;
            max-width: 100% !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True
)

conn = st.connection("gsheets", type=GSheetsConnection)

TX_COLS = [
    "ID", "Date", "Month_Key", "Type", "Category",
    "Member_ID", "Custom_Item", "Description", "Payment_Mode", "Amount"
]

MEMBER_COLS = [
    "Member_ID", "Name", "Opening_Paid", "Start_Date"
]

FEE_RATE_COLS = [
    "Effective_Month", "Monthly_Fee", "Target_Basis_Fee"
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
            "Start_Date": today_str
        }
        for i in range(1, 41)
    ])


def _default_fee_rates_df():
    curr_ym = str(date.today())[:7]
    return pd.DataFrame([
        {"Effective_Month": curr_ym, "Monthly_Fee": 300.0, "Target_Basis_Fee": 28700.0}
    ])


def _clean_fee_rates_df(fdf: pd.DataFrame) -> pd.DataFrame:
    curr_ym = str(date.today())[:7]
    if fdf is None or fdf.empty:
        return _default_fee_rates_df()
    df_f = fdf.dropna(how="all").copy()
    if "Effective_Month" not in df_f.columns:
        df_f["Effective_Month"] = curr_ym
    if "Monthly_Fee" not in df_f.columns:
        df_f["Monthly_Fee"] = 300.0
    if "Target_Basis_Fee" not in df_f.columns:
        df_f["Target_Basis_Fee"] = 0.0

    df_f["Effective_Month"] = df_f["Effective_Month"].fillna(curr_ym).astype(str).str.strip().str[:7]
    df_f = df_f[df_f["Effective_Month"].str.len() == 7].copy()
    df_f["Monthly_Fee"] = pd.to_numeric(df_f["Monthly_Fee"], errors="coerce").fillna(300.0).round(2)
    df_f["Target_Basis_Fee"] = pd.to_numeric(df_f["Target_Basis_Fee"], errors="coerce").fillna(0.0).round(2)
    df_f = df_f[df_f["Monthly_Fee"] >= 0.0].copy()
    if df_f.empty:
        return _default_fee_rates_df()
    df_f = df_f.drop_duplicates(subset=["Effective_Month"], keep="last").sort_values("Effective_Month").reset_index(drop=True)
    return df_f[FEE_RATE_COLS]


def _clean_members_df(mdf: pd.DataFrame) -> pd.DataFrame:
    today_str = str(date.today())
    if mdf is None or mdf.empty:
        return pd.DataFrame(columns=MEMBER_COLS)
    df_c = mdf.dropna(how="all").copy()
    for col in MEMBER_COLS:
        if col not in df_c.columns:
            if col == "Opening_Paid":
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
    df_c["Opening_Paid"] = pd.to_numeric(df_c["Opening_Paid"], errors="coerce").fillna(0.0).round(2)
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
def load_fee_rates():
    try:
        fdf = conn.read(worksheet="Fee_Rates", ttl=0)
        return _clean_fee_rates_df(fdf)
    except Exception:
        return _default_fee_rates_df()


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
        adf["Amount"] = pd.to_numeric(adf["Amount"], errors="coerce").fillna(0.0).round(2)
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
        df["Amount"] = pd.to_numeric(df["Amount"], errors="coerce").fillna(0.0).round(2)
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


def previous_month_ym(ym: str) -> str:
    try:
        y, m = map(int, ym[:7].split("-"))
        m -= 1
        if m < 1:
            m = 12
            y -= 1
        return f"{y:04d}-{m:02d}"
    except Exception:
        return ym[:7]


def get_rate_for_month(ym: str, fee_rates_df: pd.DataFrame) -> float:
    clean_r = _clean_fee_rates_df(fee_rates_df)
    applicable = clean_r[clean_r["Effective_Month"] <= ym[:7]]
    if not applicable.empty:
        return float(applicable.iloc[-1]["Monthly_Fee"])
    return float(clean_r.iloc[0]["Monthly_Fee"])


def get_target_fee_for_month(ym: str, fee_rates_df: pd.DataFrame) -> float:
    """
    Return the target membership fee amount ('තිබිය යුතු සාමාජික මුදල') for a given month YYYY-MM.
    Uses Target_Basis_Fee if set for that month/earlier; otherwise carries forward previous target + Monthly_Fee.
    """
    clean_r = _clean_fee_rates_df(fee_rates_df)
    applicable = clean_r[clean_r["Effective_Month"] <= ym[:7]]
    if not applicable.empty:
        last_row = applicable.iloc[-1]
        basis = float(last_row.get("Target_Basis_Fee", 0.0))
        if basis > 0:
            return round(basis, 2)
        return round(float(last_row["Monthly_Fee"]), 2)
    return round(float(clean_r.iloc[0]["Monthly_Fee"]), 2)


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


def parse_decimal_amount(raw_val: str):
    cleaned = str(raw_val).replace(",", "").replace("රු.", "").replace("Rs.", "").strip()
    if cleaned == "":
        return None
    try:
        val = float(cleaned)
        if val != val or val == float("inf") or val == float("-inf"):
            return None
        return round(val, 2)
    except ValueError:
        return None


def build_monthly_member_ledger_df(members_df: pd.DataFrame, df: pd.DataFrame, target_ym: str, fee_rates_df: pd.DataFrame) -> pd.DataFrame:
    """
    Build the member ledger table matching the structure:
    1) Previous month balance (ඔක්තෝම්බර් මාසය වන විට තිබෙන සාමාජික මුදල / Opening + prior months)
    2) Target fee for selected month (නොවැම්බර් මාසයේ තිබිය යුතු මුළු සාමාජික මුදල)
    3) Paid in selected month (සාමාජිකයින් ගෙවන ලද මුදල - entered separately)
    4) Updated balance in selected month (නොවැම්බර් මාසය වන විට තිබෙන සාමාජික මුදල = Prev + Paid)
    5) Surplus / Deficit (අතිරික්තය / ඌණතාවය = Updated - Target)
    """
    prev_ym = previous_month_ym(target_ym)
    month_end_str = f"{target_ym}-31"
    prev_month_end_str = f"{prev_ym}-31"

    fee_tx_all = df[
        (df["Type"] == "ආදායම") &
        (df["Category"] == "මාසික සාමාජික මුදල්") &
        (df["Date_Str"] <= month_end_str)
    ] if not df.empty else pd.DataFrame()

    target_fee_val = get_target_fee_for_month(target_ym, fee_rates_df)

    col_prev_bal = f"{prev_ym} වන විට තිබෙන සාමාජික මුදල"
    col_target_fee = f"{target_ym} මාසයේ තිබිය යුතු මුළු සාමාජික මුදල"
    col_paid_now = "සාමාජිකයින් ගෙවන ලද මුදල"
    col_curr_bal = f"{target_ym} වන විට තිබෙන සාමාජික මුදල"
    col_diff = "අතිරික්තය / ඌණතාවය"

    rows = []
    for idx, mrow in members_df.iterrows():
        mid = str(mrow["Member_ID"]).strip()
        mname = str(mrow["Name"]).strip()
        open_paid = float(mrow.get("Opening_Paid", 0.0))

        m_tx = fee_tx_all[fee_tx_all["Member_ID"].astype(str).str.strip() == mid] if not fee_tx_all.empty else pd.DataFrame()

        prior_paid = float(m_tx[m_tx["Date_Str"] <= prev_month_end_str]["Amount"].sum()) if not m_tx.empty else 0.0
        paid_in_month = float(m_tx[m_tx["Month_Key"] == target_ym]["Amount"].sum()) if not m_tx.empty else 0.0

        prev_bal = round(open_paid + prior_paid, 2)
        curr_bal = round(prev_bal + paid_in_month, 2)
        diff = round(curr_bal - target_fee_val, 2)

        rows.append({
            "අනු අංකය": idx + 1,
            "සාමාජික අංකය": mid,
            "සාමාජිකයාගේ නම": mname,
            col_prev_bal: prev_bal,
            col_target_fee: target_fee_val,
            col_paid_now: round(paid_in_month, 2),
            col_curr_bal: curr_bal,
            col_diff: diff
        })

    return pd.DataFrame(rows)


def build_cash_book_df(df: pd.DataFrame, total_open_cb: float) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=[
            "ID", "Date_Str", "Month_Key", "Member_Display", "Effective_Item",
            "Description", "Payment_Mode", "ලැබීම් (Dr)", "ගෙවීම් (Cr)", "ශේෂය (Balance)"
        ])
    cb = df.sort_values(by=["Date_Str", "ID"], ascending=[True, True]).copy()
    cb["ලැබීම් (Dr)"] = cb.apply(lambda r: r["Amount"] if r["Type"] == "ආදායම" else 0.0, axis=1)
    cb["ගෙවීම් (Cr)"] = cb.apply(lambda r: r["Amount"] if r["Type"] == "වියදම" else 0.0, axis=1)
    cb["ශේෂය (Balance)"] = (total_open_cb + (cb["ලැබීම් (Dr)"] - cb["ගෙවීම් (Cr)"]).cumsum()).round(2)
    return cb[[
        "ID", "Date_Str", "Month_Key", "Member_Display", "Effective_Item",
        "Description", "Payment_Mode", "ලැබීම් (Dr)", "ගෙවීම් (Cr)", "ශේෂය (Balance)"
    ]]


def build_balance_sheet_df(df: pd.DataFrame, opening_acc_df: pd.DataFrame):
    cash_open = float(opening_acc_df.iloc[0]["Amount"]) if len(opening_acc_df) > 0 else 0.0
    bank_open = float(opening_acc_df.iloc[1]["Amount"]) if len(opening_acc_df) > 1 else 0.0
    loan_open = float(opening_acc_df.iloc[2]["Amount"]) if len(opening_acc_df) > 2 else 0.0

    loan_principal_out = float(df[df["Category"] == "ණය නිලධාරියාට ණය මුදල් දීම"]["Amount"].sum()) if not df.empty else 0.0
    loan_interest_in = float(df[df["Category"] == "ණය පොලී ආදායම"]["Amount"].sum()) if not df.empty else 0.0
    loan_receivable = round(max(0.0, loan_open + loan_principal_out - loan_interest_in), 2)

    cash_in = float(df[(df["Type"] == "ආදායම") & (df["Payment_Mode"] == "අතේ මුදල්")]["Amount"].sum()) if not df.empty else 0.0
    cash_out = float(df[(df["Type"] == "වියදම") & (df["Payment_Mode"] == "අතේ මුදල්")]["Amount"].sum()) if not df.empty else 0.0
    cash_in_hand = round(cash_open + cash_in - cash_out, 2)

    bank_in = float(df[(df["Type"] == "ආදායම") & (df["Payment_Mode"] == "බැංකු ගිණුම")]["Amount"].sum()) if not df.empty else 0.0
    bank_out = float(df[(df["Type"] == "වියදම") & (df["Payment_Mode"] == "බැංකු ගිණුම")]["Amount"].sum()) if not df.empty else 0.0
    bank_balance = round(bank_open + bank_in - bank_out, 2)

    total_assets = round(cash_in_hand + bank_balance + loan_receivable, 2)

    bs_df = pd.DataFrame([
        {"වත්කම් (Assets)": "අතේ ඇති මුදල", "මුදල (රු.)": cash_in_hand, "වගකීම් සහ අරමුදල්": "සමුච්චිත සමිති අරමුදල / ශේෂය", "වගකීම් මුදල (රු.)": total_assets},
        {"වත්කම් (Assets)": "බැංකු ගිණුම් ශේෂය", "මුදල (රු.)": bank_balance, "වගකීම් සහ අරමුදල්": "", "වගකීම් මුදල (රු.)": 0.0},
        {"වත්කම් (Assets)": "ණය නිලධාරියා සතු ණය ශේෂය", "මුදල (රු.)": loan_receivable, "වගකීම් සහ අරමුදල්": "", "වගකීම් මුදල (රු.)": 0.0},
        {"වත්කම් (Assets)": "මුළු වත්කම්", "මුදල (රු.)": total_assets, "වගකීම් සහ අරමුදල්": "මුළු අරමුදල් / වගකීම්", "වගකීම් මුදල (රු.)": total_assets}
    ])
    return bs_df, cash_open, bank_open, total_assets


def show_dashboard_overview(members_df: pd.DataFrame, df: pd.DataFrame, fee_rates_df: pd.DataFrame, opening_acc_df: pd.DataFrame):
    curr_ym = str(date.today())[:7]
    active_monthly_rate = get_rate_for_month(curr_ym, fee_rates_df)
    ledger_df = build_monthly_member_ledger_df(members_df, df, curr_ym, fee_rates_df)

    col_prev_bal = f"{previous_month_ym(curr_ym)} වන විට තිබෙන සාමාජික මුදල"
    col_target_fee = f"{curr_ym} මාසයේ තිබිය යුතු මුළු සාමාජික මුදල"
    col_paid_now = "සාමාජිකයින් ගෙවන ලද මුදල"
    col_curr_bal = f"{curr_ym} වන විට තිබෙන සාමාජික මුදල"
    col_diff = "අතිරික්තය / ඌණතාවය"

    tot_prev = round(float(ledger_df[col_prev_bal].sum()), 2) if not ledger_df.empty else 0.0
    tot_target = round(float(ledger_df[col_target_fee].sum()), 2) if not ledger_df.empty else 0.0
    tot_paid_m = round(float(ledger_df[col_paid_now].sum()), 2) if not ledger_df.empty else 0.0
    tot_curr = round(float(ledger_df[col_curr_bal].sum()), 2) if not ledger_df.empty else 0.0
    tot_diff = round(float(ledger_df[col_diff].sum()), 2) if not ledger_df.empty else 0.0

    _, _, _, total_assets = build_balance_sheet_df(df, opening_acc_df)

    st.markdown(f"### 📌 Dashboard ({curr_ym} — මාසික ගාස්තුව: රු. {active_monthly_rate:,.2f})")
    d1, d2, d3, d4, d5 = st.columns(5)
    d1.metric("කලින් මාසය වන විට මුදල", f"රු. {tot_prev:,.2f}")
    d2.metric("මාසයේ තිබිය යුතු මුළු මුදල", f"රු. {tot_target:,.2f}")
    d3.metric("ගෙවන ලද මුදල", f"රු. {tot_paid_m:,.2f}")
    d4.metric("වත්මන් මාසය වන විට මුදල", f"රු. {tot_curr:,.2f}")
    d5.metric("අතිරික්තය / ඌණතාවය", f"රු. {tot_diff:,.2f}")

    st.caption(f"• මහා සභාවෙන් වෙනස් කරනකම් මාසික සාමාජික මුදල (රු. {active_monthly_rate:,.2f}) ස්වයංක්‍රීයව එකතු වේ • සමිතියේ මුළු වත්කම් / අරමුදල: **රු. {total_assets:,.2f}**")


@st.fragment
def show_entry_form(members_df: pd.DataFrame, fee_rates_df: pd.DataFrame):
    all_options, member_only_options, _, label_to_id = member_label_map(members_df)

    st.subheader("1️⃣ සාමාජිකයින් සමිතියේදී ගෙවන මුදල වෙනම ඇතුළත් කිරීම")

    c_f1, c_f2 = st.columns(2)
    with c_f1:
        check_date = st.date_input("ගෙවන දිනය", value=date.today(), key="mem_fee_date")
    with c_f2:
        sel_mem_lbl = st.selectbox("සාමාජික අංකය සහ නම", member_only_options, key="mem_fee_member")

    default_mid = label_to_id[member_only_options[0]]
    sel_mid = label_to_id.get(sel_mem_lbl, default_mid)

    ym_now = str(check_date)[:7]
    active_monthly_rate = get_rate_for_month(ym_now, fee_rates_df)
    target_fee_val = get_target_fee_for_month(ym_now, fee_rates_df)

    tx_curr = load_transactions()
    fee_tx = tx_curr[
        (tx_curr["Member_ID"].astype(str).str.strip() == sel_mid) &
        (tx_curr["Type"] == "ආදායම") &
        (tx_curr["Category"] == "මාසික සාමාජික මුදල්") &
        (tx_curr["Date_Str"] <= str(check_date))
    ] if not tx_curr.empty else pd.DataFrame()

    matched_rows = members_df[members_df["Member_ID"].astype(str).str.strip() == sel_mid]
    mrow = matched_rows.iloc[0] if not matched_rows.empty else _default_members_df().iloc[0]

    open_paid = float(mrow.get("Opening_Paid", 0.0))
    tx_paid_sum = float(fee_tx["Amount"].sum()) if not fee_tx.empty else 0.0
    member_total_now = round(open_paid + tx_paid_sum, 2)
    diff_now = round(member_total_now - target_fee_val, 2)

    m1, m2, m3 = st.columns(3)
    m1.metric(f"{ym_now} තිබිය යුතු මුළු මුදල", f"රු. {target_fee_val:,.2f}")
    m2.metric("සාමාජිකයාගේ දැනට ඇති මුදල", f"රු. {member_total_now:,.2f}")
    if diff_now >= 0:
        m3.metric("අතිරික්තය (+)", f"රු. {diff_now:,.2f}")
    else:
        m3.metric("ඌණතාවය / හිඟය (-)", f"රු. {diff_now:,.2f}")

    with st.form("member_fee_form", clear_on_submit=False):
        c_p1, c_p2, c_p3 = st.columns([2, 2, 3])
        with c_p1:
            fee_amount_raw = st.text_input(
                f"සාමාජිකයා ගෙවන මුදල (මාසික ගාස්තුව: රු. {active_monthly_rate:,.2f})",
                value=f"{active_monthly_rate:.2f}"
            )
        with c_p2:
            fee_mode = st.radio("ගෙවීම් ක්‍රමය", ["අතේ මුදල්", "බැංකු ගිණුම"], horizontal=True)
        with c_p3:
            fee_note = st.text_input("සටහන (අවශ්‍ය නම්)", placeholder="උදා: නොවැම්බර් මාසික මුදල්")

        submitted_fee = st.form_submit_button("✅ සාමාජික ගෙවීම ඇතුළත් කරන්න (Save Payment)", type="primary", use_container_width=True)

    if submitted_fee:
        fee_amount_now = parse_decimal_amount(fee_amount_raw)
        if fee_amount_now is None or fee_amount_now < 0:
            st.error("කරුණාකර වලංගු මුදලක් ඇතුළත් කරන්න (උදා: 300.00 හෝ 300.50).")
        else:
            existing_df = load_transactions()[TX_COLS]
            next_id = 1 if existing_df.empty else int(pd.to_numeric(existing_df["ID"], errors="coerce").max() or 0) + 1
            new_row = pd.DataFrame([{
                "ID": next_id,
                "Date": str(check_date),
                "Month_Key": ym_now,
                "Type": "ආදායම",
                "Category": "මාසික සාමාජික මුදල්",
                "Member_ID": sel_mid,
                "Custom_Item": "",
                "Description": fee_note.strip() if fee_note.strip() else f"{ym_now} සාමාජික ගෙවීම",
                "Payment_Mode": fee_mode,
                "Amount": float(fee_amount_now)
            }])
            updated_df = pd.concat([existing_df, new_row], ignore_index=True)
            conn.update(worksheet="Transactions", data=updated_df)
            st.cache_data.clear()
            st.success(f"{sel_mem_lbl} ගේ රු. {fee_amount_now:,.2f} ගෙවීම සාර්ථකව ඇතුළත් විය!")

    st.divider()

    st.subheader("2️⃣ වෙනත් ආදායම් සහ වියදම් ඇතුළත් කිරීම (මරණාධාර, දඩ, ණය, සීට්ටු, වෙනත්)")

    with st.form("general_tx_form", clear_on_submit=False):
        c_top1, c_top2, c_top3 = st.columns(3)
        with c_top1:
            t_date = st.date_input("ගනුදෙනු දිනය", value=date.today())
        with c_top2:
            t_type = st.selectbox("ගනුදෙනු වර්ගය", ["ආදායම", "වියදම"])
        with c_top3:
            all_cats = [c for c in INCOME_CATEGORIES if c != "මාසික සාමාජික මුදල්"] + [c for c in EXPENSE_CATEGORIES if c not in INCOME_CATEGORIES]
            category = st.selectbox("කාණ්ඩය", all_cats)

        custom_item = st.text_input(
            "අදාළ ආදායමේ / වියදමේ නම ('වෙනත් (Other)' තේරූ විට අනිවාර්යයි)",
            placeholder="උදා: සමිති ශාලා කුලී / උත්සව වියදම"
        )

        c_mid1, c_mid2, c_mid3 = st.columns(3)
        with c_mid1:
            selected_member_lbl = st.selectbox("සාමාජික අංකය සහ නම (අදාළ නම්)", all_options)
            member_id = label_to_id.get(selected_member_lbl, "අදාළ නොවේ (N/A)")
        with c_mid2:
            payment_mode = st.radio("ගෙවීම් ක්‍රමය", ["අතේ මුදල්", "බැංකු ගිණුම"], horizontal=True)
        with c_mid3:
            amt_raw = st.text_input(
                "මුදල (රු. — සත සමඟ, උදා: 150.25)",
                value="0.00"
            )

        description = st.text_input(
            "විස්තරය",
            placeholder="වවුචර් අංකය / අමතර විස්තර"
        )

        submitted_tx = st.form_submit_button("✅ ගනුදෙනුව ඇතුළත් කරන්න (Save Transaction)", use_container_width=True)

    if submitted_tx:
        amount = parse_decimal_amount(amt_raw)
        is_other = (category == "වෙනත් (Other)")
        if amount is None or amount <= 0:
            st.error("කරුණාකර 0 ට වැඩි වලංගු මුදලක් ඇතුළත් කරන්න (උදා: 150.25).")
        elif is_other and not custom_item.strip():
            st.error("'වෙනත් (Other)' තේරූ විට අදාළ ආදායමේ හෝ වියදමේ නම ඇතුළත් කරන්න.")
        else:
            existing_df = load_transactions()[TX_COLS]
            next_id = 1 if existing_df.empty else int(pd.to_numeric(existing_df["ID"], errors="coerce").max() or 0) + 1
            new_row = pd.DataFrame([{
                "ID": next_id,
                "Date": str(t_date),
                "Month_Key": str(t_date)[:7],
                "Type": t_type,
                "Category": category,
                "Member_ID": member_id,
                "Custom_Item": custom_item.strip(),
                "Description": description.strip(),
                "Payment_Mode": payment_mode,
                "Amount": float(amount)
            }])
            updated_df = pd.concat([existing_df, new_row], ignore_index=True)
            conn.update(worksheet="Transactions", data=updated_df)
            st.cache_data.clear()
            st.success(f"සාර්ථකව ඇතුළත් විය! (ID #{next_id} — රු. {amount:,.2f})")


def _sync_quick_opening_fields_for_member(mid: str):
    d_df = st.session_state.get("opening_draft_df", _default_members_df())
    matched = d_df[d_df["Member_ID"].astype(str).str.strip() == mid]
    if not matched.empty:
        mrow = matched.iloc[0]
        st.session_state["q_open_name"] = str(mrow.get("Name", mid))
        st.session_state["q_open_sdate"] = str(mrow.get("Start_Date", str(date.today())))
        st.session_state["q_open_paid"] = f"{float(mrow.get('Opening_Paid', 0.0)):.2f}"
    else:
        st.session_state["q_open_name"] = mid
        st.session_state["q_open_sdate"] = str(date.today())
        st.session_state["q_open_paid"] = "0.00"


@st.fragment
def show_opening_and_members_tab(members_df: pd.DataFrame, fee_rates_df: pd.DataFrame, opening_acc_df: pd.DataFrame):
    if "opening_draft_df" not in st.session_state:
        st.session_state["opening_draft_df"] = _clean_members_df(members_df).copy()

    if "fee_rates_draft_df" not in st.session_state:
        st.session_state["fee_rates_draft_df"] = _clean_fee_rates_df(fee_rates_df).copy()

    if "acc_draft_df" not in st.session_state:
        st.session_state["acc_draft_df"] = opening_acc_df.copy()

    draft_df = st.session_state["opening_draft_df"]
    _, member_only_options, _, label_to_id = member_label_map(draft_df)

    default_lbl = member_only_options[0]
    default_mid = label_to_id.get(default_lbl, "M01")

    if "q_open_member_sel" not in st.session_state:
        st.session_state["q_open_member_sel"] = default_lbl
    if "q_open_name" not in st.session_state:
        _sync_quick_opening_fields_for_member(label_to_id.get(st.session_state["q_open_member_sel"], default_mid))

    def _on_member_dropdown_change():
        chosen_lbl = st.session_state.get("q_open_member_sel", default_lbl)
        chosen_mid = label_to_id.get(chosen_lbl, default_mid)
        _sync_quick_opening_fields_for_member(chosen_mid)

    st.subheader("⚙️ මහා සභා මාසික ගාස්තුව, ගිණුම් ශේෂ සහ සාමාජික ආරම්භක දත්ත")

    # 1. General Meeting Monthly Fee & Target Schedule
    st.markdown("#### 1. මහා සභාවෙන් තීරණය කරන මාසික සාමාජික ගාස්තුව සහ මාසයේ තිබිය යුතු මුදල")
    st.caption(
        "• මහා සභාවෙන් වෙනස් කරනකම් `Monthly_Fee` (මාසික සාමාජික ගාස්තුව) ස්වයංක්‍රීයව එකතු වේ.\n"
        "• `Target_Basis_Fee` මගින් එම මාසයේ 'තිබිය යුතු මුළු සාමාජික මුදල' (උදා: `28700.00`) සකසන්න; මහා සභාවෙන් වෙනස් කළොත් අලුත් මාසය (`YYYY-MM`) එක් කර Save කරන්න."
    )
    edited_rates = st.data_editor(
        st.session_state["fee_rates_draft_df"],
        use_container_width=True,
        hide_index=True,
        num_rows="dynamic",
        key="fee_rates_editor_draft",
        column_config={
            "Effective_Month": st.column_config.TextColumn("මාසය (YYYY-MM)"),
            "Monthly_Fee": st.column_config.NumberColumn("මාසික සාමාජික මුදල (රු.)", min_value=0.0, step=0.01, format="%.2f"),
            "Target_Basis_Fee": st.column_config.NumberColumn("මාසයේ තිබිය යුතු මුළු මුදල (රු.)", min_value=0.0, step=0.01, format="%.2f")
        }
    )
    st.session_state["fee_rates_draft_df"] = edited_rates.copy()

    if st.button("💾 මාසික ගාස්තු සටහන Save කරන්න", key="save_fee_rates_btn"):
        cleaned_rates = _clean_fee_rates_df(st.session_state["fee_rates_draft_df"])
        conn.update(worksheet="Fee_Rates", data=cleaned_rates[FEE_RATE_COLS])
        st.cache_data.clear()
        st.session_state["fee_rates_draft_df"] = cleaned_rates.copy()
        st.success("මාසික ගාස්තු සටහන සාර්ථකව Save විය!")

    st.divider()

    # 2. Opening Accounts Draft
    st.markdown("#### 2. සමිතියේ ගිණුම්වල ආරම්භක ශේෂ")
    edited_acc = st.data_editor(
        st.session_state["acc_draft_df"],
        use_container_width=True,
        hide_index=True,
        num_rows="fixed",
        key="acc_editor_widget",
        column_config={
            "Account": st.column_config.TextColumn("ගිණුම", disabled=True),
            "Amount": st.column_config.NumberColumn("ආරම්භක ශේෂය (රු.)", step=0.01, format="%.2f")
        }
    )
    st.session_state["acc_draft_df"] = edited_acc.copy()

    if st.button("💾 ගිණුම් ආරම්භක ශේෂ Save කරන්න", key="save_acc_btn"):
        cleaned_acc = st.session_state["acc_draft_df"].copy()
        cleaned_acc["Amount"] = pd.to_numeric(cleaned_acc["Amount"], errors="coerce").fillna(0.0).round(2)
        conn.update(worksheet="Opening_Accounts", data=cleaned_acc[OPENING_ACC_COLS])
        st.cache_data.clear()
        st.session_state["acc_draft_df"] = cleaned_acc[OPENING_ACC_COLS].copy()
        st.success("ගිණුම්වල ආරම්භක ශේෂ සාර්ථකව Google Sheet එකේ Save විය!")

    st.divider()

    # 3. Quick Member Opening Form
    st.markdown("#### 3. සාමාජිකයින්ගේ ආරම්භක මුදල සහ නම ඇතුළත් කිරීම (Draft)")
    st.selectbox(
        "සාමාජිකයා තෝරන්න (තෝරපු සැණින් අදාළ නම සහ විස්තර පහළින් පෙන්වයි)",
        member_only_options,
        key="q_open_member_sel",
        on_change=_on_member_dropdown_change
    )
    q_mid = label_to_id.get(st.session_state["q_open_member_sel"], default_mid)

    with st.form("quick_member_opening_form", clear_on_submit=False):
        q1, q2, q3 = st.columns(3)
        with q1:
            q_name = st.text_input("සාමාජිකයාගේ නම", key="q_open_name")
        with q2:
            q_sdate = st.text_input("ආරම්භක දිනය (YYYY-MM-DD)", key="q_open_sdate")
        with q3:
            q_paid_raw = st.text_input("ආරම්භක සාමාජික මුදල (රු. — සත සමඟ)", key="q_open_paid")

        q_add_btn = st.form_submit_button("➕ මෙම සාමාජිකයාගේ විස්තර Draft එකට යොදන්න", use_container_width=True)

    if q_add_btn:
        p_val = parse_decimal_amount(q_paid_raw)
        if p_val is None or p_val < 0:
            st.error("කරුණාකර වලංගු මුදල් අගයක් ඇතුළත් කරන්න (උදා: 0.00 හෝ 28607.00).")
        else:
            d_copy = st.session_state["opening_draft_df"].copy()
            mask = d_copy["Member_ID"].astype(str).str.strip() == q_mid
            clean_name = q_name.strip() if q_name.strip() else q_mid
            clean_sdate = q_sdate.strip() if q_sdate.strip() else str(date.today())
            if mask.any():
                d_copy.loc[mask, "Name"] = clean_name
                d_copy.loc[mask, "Opening_Paid"] = float(p_val)
                d_copy.loc[mask, "Start_Date"] = clean_sdate
            else:
                new_m = pd.DataFrame([{
                    "Member_ID": q_mid,
                    "Name": clean_name,
                    "Opening_Paid": float(p_val),
                    "Start_Date": clean_sdate
                }])
                d_copy = pd.concat([d_copy, new_m], ignore_index=True)
            st.session_state["opening_draft_df"] = _clean_members_df(d_copy)
            st.success(f"{q_mid} ({clean_name}) ගේ විස්තර Draft එකේ Update විය! (Google Sheet එකට Save කිරීමට පහළ Save බොත්තම ඔබන්න)")

    # 4. Full Member Table Editor (Draft)
    st.markdown("#### 4. සම්පූර්ණ සාමාජික ලැයිස්තුව (එකතු කිරීම / වෙනස් කිරීම / අයින් කිරීම)")
    edited_members = st.data_editor(
        st.session_state["opening_draft_df"],
        use_container_width=True,
        hide_index=True,
        num_rows="dynamic",
        key="members_editor_draft",
        column_config={
            "Member_ID": st.column_config.TextColumn("සාමාජික අංකය"),
            "Name": st.column_config.TextColumn("සාමාජිකයාගේ නම"),
            "Opening_Paid": st.column_config.NumberColumn("ආරම්භක මුදල (රු.)", min_value=0.0, step=0.01, format="%.2f"),
            "Start_Date": st.column_config.TextColumn("ආරම්භක දිනය (YYYY-MM-DD)")
        }
    )
    st.session_state["opening_draft_df"] = edited_members.copy()

    s_col1, s_col2 = st.columns([3, 1])
    with s_col1:
        if st.button("💾 සියලු සාමාජික දත්ත Google Sheet එකට Save කරන්න", type="primary", use_container_width=True):
            cleaned_to_save = _clean_members_df(st.session_state["opening_draft_df"])
            if cleaned_to_save.empty:
                st.error("අවම වශයෙන් එක් සාමාජිකයෙකුවත් තිබිය යුතුයි.")
            else:
                conn.update(worksheet="Members", data=cleaned_to_save[MEMBER_COLS])
                st.cache_data.clear()
                st.session_state["opening_draft_df"] = cleaned_to_save.copy()
                _sync_quick_opening_fields_for_member(q_mid)
                st.success("සියලු සාමාජික දත්ත Google Sheet එකේ සාර්ථකව Save විය!")
    with s_col2:
        if st.button("↩️ Draft Reset කරන්න", use_container_width=True):
            st.session_state["opening_draft_df"] = _clean_members_df(load_members()).copy()
            _sync_quick_opening_fields_for_member(q_mid)
            st.rerun()

    with st.expander("🗑️ Dropdown එකෙන් සාමාජිකයෙක් Draft එකෙන් අයින් කරන්න"):
        _, rem_options, _, rem_label_to_id = member_label_map(st.session_state["opening_draft_df"])
        del_mem_lbl = st.selectbox("අයින් කරන සාමාජිකයා", rem_options, key="del_mem_select")
        if st.button("⚠️ තෝරාගත් සාමාජිකයා Draft එකෙන් අයින් කරන්න"):
            del_mid = rem_label_to_id.get(del_mem_lbl, "")
            curr_d = st.session_state["opening_draft_df"]
            filtered_df = curr_d[curr_d["Member_ID"].astype(str).str.strip() != del_mid].copy()
            if filtered_df.empty:
                st.error("අවසාන සාමාජිකයා අයින් කරන්න බැහැ.")
            else:
                st.session_state["opening_draft_df"] = filtered_df.reset_index(drop=True)
                st.success(f"{del_mem_lbl} Draft එකෙන් අයින් කරන ලදී! Google Sheet එකේ Save කිරීමට Save බොත්තම ඔබන්න.")


members_df = load_members()
fee_rates_df = load_fee_rates()
opening_acc_df = load_opening_accounts()
query_params = st.query_params
is_form_only = query_params.get("mode") == "form"

if is_form_only:
    show_header("📒 සමිති දත්ත ඇතුළත් කිරීමේ පෝරමය")
    show_entry_form(members_df, fee_rates_df)
else:
    show_header("🏛️ සමිති ගිණුම් කළමනාකරණ පද්ධතිය")

    df = load_transactions()
    show_dashboard_overview(members_df, df, fee_rates_df, opening_acc_df)

    tabs = st.tabs([
        "📝 දත්ත ඇතුළත් කිරීම",
        "👥 සාමාජික ශේෂ / අතිරික්ත / ඌණතාවය",
        "⚙️ මාසික ගාස්තු හා ආරම්භක ශේෂ",
        "📖 මුදල් පොත",
        "📊 ආදායම් / වියදම් ගිණුම",
        "⚖️ වාර්ෂික Balance Sheet",
        "🖨️ සියලු ගිණුම් Print",
        "🔗 WhatsApp ලින්ක්"
    ])

    _, _, id_to_label, _ = member_label_map(members_df)
    if not df.empty:
        df["Member_Display"] = df["Member_ID"].map(lambda x: id_to_label.get(str(x).strip(), str(x)))
        df["Effective_Item"] = df.apply(
            lambda r: r["Custom_Item"] if r["Category"] == "වෙනත් (Other)" and str(r["Custom_Item"]).strip() else r["Category"],
            axis=1
        )

    with tabs[0]:
        show_entry_form(members_df, fee_rates_df)

    with tabs[1]:
        st.subheader("👥 සාමාජිකයින්ගේ තිබිය යුතු මුදල, ගෙවූ මුදල සහ අතිරික්තය / ඌණතාවය")
        sel_ym = st.text_input("මාසය තෝරන්න (YYYY-MM)", value=str(date.today())[:7], key="ledger_ym_input")[:7]
        if len(sel_ym) != 7 or "-" not in sel_ym:
            sel_ym = str(date.today())[:7]

        ledger_df = build_monthly_member_ledger_df(members_df, df, sel_ym, fee_rates_df)
        prev_ym_lbl = previous_month_ym(sel_ym)
        c_prev = f"{prev_ym_lbl} වන විට තිබෙන සාමාජික මුදල"
        c_targ = f"{sel_ym} මාසයේ තිබිය යුතු මුළු සාමාජික මුදල"
        c_paid = "සාමාජිකයින් ගෙවන ලද මුදල"
        c_curr = f"{sel_ym} වන විට තිබෙන සාමාජික මුදල"
        c_diff = "අතිරික්තය / ඌණතාවය"

        t_prev = round(float(ledger_df[c_prev].sum()), 2) if not ledger_df.empty else 0.0
        t_targ = round(float(ledger_df[c_targ].sum()), 2) if not ledger_df.empty else 0.0
        t_paid = round(float(ledger_df[c_paid].sum()), 2) if not ledger_df.empty else 0.0
        t_curr = round(float(ledger_df[c_curr].sum()), 2) if not ledger_df.empty else 0.0
        t_diff = round(float(ledger_df[c_diff].sum()), 2) if not ledger_df.empty else 0.0

        s1, s2, s3, s4, s5 = st.columns(5)
        s1.metric(f"{prev_ym_lbl} මුදල", f"රු. {t_prev:,.2f}")
        s2.metric(f"{sel_ym} තිබිය යුතු මුදල", f"රු. {t_targ:,.2f}")
        s3.metric("ගෙවන ලද මුදල", f"රු. {t_paid:,.2f}")
        s4.metric(f"{sel_ym} වන විට මුදල", f"රු. {t_curr:,.2f}")
        s5.metric("අතිරික්තය / ඌණතාවය", f"රු. {t_diff:,.2f}")

        st.dataframe(ledger_df, use_container_width=True, hide_index=True)

        total_row = pd.DataFrame([{
            "අනු අංකය": "",
            "සාමාජික අංකය": "",
            "සාමාජිකයාගේ නම": "එකතුව",
            c_prev: t_prev,
            c_targ: t_targ,
            c_paid: t_paid,
            c_curr: t_curr,
            c_diff: t_diff
        }])
        st.dataframe(total_row, use_container_width=True, hide_index=True)

    with tabs[2]:
        show_opening_and_members_tab(members_df, fee_rates_df, opening_acc_df)

    with tabs[3]:
        st.subheader("📖 මුදල් පොත (Cash Book)")
        cash_open = float(opening_acc_df.iloc[0]["Amount"]) if len(opening_acc_df) > 0 else 0.0
        bank_open = float(opening_acc_df.iloc[1]["Amount"]) if len(opening_acc_df) > 1 else 0.0
        total_open_cb = round(cash_open + bank_open, 2)

        st.info(f"ආරම්භක මුදල් ශේෂය — අතේ මුදල්: **රු. {cash_open:,.2f}** | බැංකු ශේෂය: **රු. {bank_open:,.2f}** | මුළු ආරම්භක ශේෂය: **රු. {total_open_cb:,.2f}**")

        if df.empty:
            st.info("නව ගනුදෙනු සටහන් නොමැත.")
        else:
            cb = build_cash_book_df(df, total_open_cb)
            st.dataframe(cb, use_container_width=True, hide_index=True)

            buf = io.BytesIO()
            with pd.ExcelWriter(buf, engine="openpyxl") as writer:
                cb.to_excel(writer, index=False, sheet_name="Cash_Book")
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

    with tabs[4]:
        st.subheader("📊 ආදායම් හා වියදම් ගිණුම")
        if df.empty:
            st.info("දත්ත නොමැත.")
        else:
            inc = df[df["Type"] == "ආදායම"].groupby("Effective_Item", as_index=False)["Amount"].sum().rename(columns={"Effective_Item": "ආදායම් විස්තරය", "Amount": "මුදල (රු.)"})
            exp = df[df["Type"] == "වියදම"].groupby("Effective_Item", as_index=False)["Amount"].sum().rename(columns={"Effective_Item": "වියදම් විස්තරය", "Amount": "මුදල (රු.)"})
            inc["මුදල (රු.)"] = inc["මුදල (රු.)"].round(2)
            exp["මුදල (රු.)"] = exp["මුදල (රු.)"].round(2)

            tot_inc = round(float(inc["මුදල (රු.)"].sum()), 2) if not inc.empty else 0.0
            tot_exp = round(float(exp["මුදල (රු.)"].sum()), 2) if not exp.empty else 0.0
            surplus_deficit = round(tot_inc - tot_exp, 2)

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

    with tabs[5]:
        st.subheader("⚖️ වාර්ෂික Balance Sheet (Statement of Financial Position)")
        bs_df, _, _, _ = build_balance_sheet_df(df, opening_acc_df)
        st.dataframe(bs_df, use_container_width=True, hide_index=True)

    with tabs[6]:
        st.subheader("🖨️ සියලුම ගිණුම් එකට Print කිරීමේ පිටුව")
        p_ym = st.text_input("වාර්තා මාසය (YYYY-MM)", value=str(date.today())[:7], key="print_ym_input")[:7]
        if len(p_ym) != 7 or "-" not in p_ym:
            p_ym = str(date.today())[:7]

        st.markdown(
            """
            <div class="no-print" style="margin-bottom: 12px;">
                <button onclick="window.print()" style="background-color:#1f6feb;color:white;border:none;padding:10px 20px;border-radius:6px;font-size:15px;cursor:pointer;">
                    🖨️ සියලු ගිණුම් Print කරන්න (Ctrl + P)
                </button>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.markdown(f"### සමිති ගිණුම් වාර්තාව — මාසය: {p_ym}")
        st.divider()

        st.markdown("#### 1. ආදායම් හා වියදම් ගිණුම")
        if df.empty:
            st.write("ගනුදෙනු දත්ත නොමැත.")
        else:
            p_inc = df[df["Type"] == "ආදායම"].groupby("Effective_Item", as_index=False)["Amount"].sum().rename(columns={"Effective_Item": "ආදායම් විස්තරය", "Amount": "මුදල (රු.)"})
            p_exp = df[df["Type"] == "වියදම"].groupby("Effective_Item", as_index=False)["Amount"].sum().rename(columns={"Effective_Item": "වියදම් විස්තරය", "Amount": "මුදල (රු.)"})
            p_inc["මුදල (රු.)"] = p_inc["මුදල (රු.)"].round(2)
            p_exp["මුදල (රු.)"] = p_exp["මුදල (රු.)"].round(2)
            p_tot_inc = round(float(p_inc["මුදල (රු.)"].sum()), 2) if not p_inc.empty else 0.0
            p_tot_exp = round(float(p_exp["මුදල (රු.)"].sum()), 2) if not p_exp.empty else 0.0
            p_net = round(p_tot_inc - p_tot_exp, 2)

            pc1, pc2 = st.columns(2)
            with pc1:
                st.write("**ආදායම්**")
                st.dataframe(p_inc, use_container_width=True, hide_index=True)
                st.write(f"**මුළු ආදායම: රු. {p_tot_inc:,.2f}**")
            with pc2:
                st.write("**වියදම්**")
                st.dataframe(p_exp, use_container_width=True, hide_index=True)
                st.write(f"**මුළු වියදම: රු. {p_tot_exp:,.2f}**")
            st.write(f"**ශුද්ධ අතිරික්තය / (ඌණතාවය): රු. {p_net:,.2f}**")

        st.divider()

        st.markdown("#### 2. වාර්ෂික Balance Sheet")
        p_bs, p_cash_o, p_bank_o, _ = build_balance_sheet_df(df, opening_acc_df)
        st.dataframe(p_bs, use_container_width=True, hide_index=True)

        st.divider()

        st.markdown("#### 3. මුදල් පොත (Cash Book)")
        p_cb = build_cash_book_df(df, round(p_cash_o + p_bank_o, 2))
        if p_cb.empty:
            st.write("මුදල් පොත් සටහන් නොමැත.")
        else:
            st.dataframe(p_cb, use_container_width=True, hide_index=True)

        st.divider()

        st.markdown("#### 4. සාමාජික ශේෂ / අතිරික්ත / ඌණතා වාර්තාව")
        p_mem_sum = build_monthly_member_ledger_df(members_df, df, p_ym, fee_rates_df)
        st.dataframe(p_mem_sum, use_container_width=True, hide_index=True)

    with tabs[7]:
        st.subheader("🔗 WhatsApp Form Link")
        st.code("https://samithi-system-duyjlqcykegqr2k7keqjsd.streamlit.app/?mode=form")

    st.divider()
    if st.button("🔄 දත්ත නැවත පූරණය කරන්න"):
        st.cache_data.clear()
        for k in ("opening_draft_df", "fee_rates_draft_df", "acc_draft_df", "q_open_member_sel", "q_open_name", "q_open_sdate", "q_open_paid"):
            st.session_state.pop(k, None)
        st.rerun()
