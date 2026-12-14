import streamlit as st
import streamlit.components.v1 as components
from streamlit_gsheets import GSheetsConnection
import pandas as pd
from datetime import date, datetime
import io
import os
import time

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
        @page {
            size: A4 landscape;
            margin: 8mm;
        }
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
            padding-top: 0.25rem !important;
            padding-bottom: 0.25rem !important;
            max-width: 100% !important;
        }
    }

    .a4-summary-wrap {
        width: 100%;
        overflow-x: auto;
        background: #ffffff;
        padding: 6px;
        border: 1px solid #666;
    }
    .a4-summary-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 11px;
        line-height: 1.25;
        color: #000000;
    }
    .a4-summary-table th {
        background-color: #b8cce4;
        color: #000000;
        font-weight: 700;
        border: 1px solid #4a4a4a;
        padding: 5px 4px;
        text-align: center;
        vertical-align: middle;
    }
    .a4-summary-table td {
        border: 1px solid #5a5a5a;
        padding: 4px 5px;
        vertical-align: middle;
    }
    .a4-summary-table tr:nth-child(even) td {
        background-color: #f9fbff;
    }
    .a4-summary-table .col-idx {
        text-align: center;
        width: 34px;
    }
    .a4-summary-table .col-name {
        text-align: left;
        min-width: 165px;
        font-weight: 500;
    }
    .a4-summary-table .col-due {
        background-color: #dce6f1 !important;
        text-align: right;
        white-space: nowrap;
        min-width: 72px;
    }
    .a4-summary-table .col-paid {
        background-color: #ffffff !important;
        text-align: right;
        min-width: 68px;
    }
    .a4-summary-table tr:nth-child(even) td.col-paid {
        background-color: #fcfdff !important;
    }
    .a4-summary-table tr.a4-total-row td {
        background-color: #ffff00 !important;
        color: #000000 !important;
        font-weight: 800;
        border-top: 2px solid #000000;
        border-bottom: 2px solid #000000;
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

SEETTU_RATE_COLS = [
    "Effective_Month", "Monthly_Seettu_Fee"
]

SEETTU_OPEN_COLS = [
    "Member_ID", "Opening_Seettu_Due", "Opening_Seettu_Paid", "As_Of_Month"
]

SEETTU_EXCL_COLS = [
    "Month_Key", "Excluded_Members", "Reason"
]

OPENING_ACC_COLS = [
    "Account", "Amount"
]

SPLIT_ARREARS_COLS = [
    "Split_ID", "Date", "Title", "Category", "Total_Amount",
    "Is_Opening", "Source_Tx_ID", "Excluded_Members"
]

SPLIT_OPEN_PAID_COLS = [
    "Split_ID", "Member_ID", "Opening_Paid"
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

ALL_CATEGORIES = [
    "මාසික සාමාජික මුදල්",
    "මරණාධාර එකතු කිරීම්",
    "දඩ මුදල්",
    "පරිත්‍යාග (ආදායම්)",
    "ණය පොලී ආදායම",
    "සීට්ටු මුදල් (ආදායම්)",
    "මරණාධාර ගෙවීම්",
    "පරිත්‍යාග (වියදම්)",
    "ණය නිලධාරියාට ණය මුදල් දීම",
    "සීට්ටු මුදල් ගෙවීම",
    "ලිපිද්‍රව්‍ය හා මුද්‍රණ",
    "රැස්වීම් වියදම්",
    "වෙනත් (Other)"
]

SPLIT_RECOVERY_TAG = "[SPLIT_FOR:"


def _get_spreadsheet_id():
    try:
        opts = conn._instance.options
        return opts.get("spreadsheet")
    except Exception:
        return None


def _open_gspread_sheet():
    """Opens the gspread Spreadsheet object using st.secrets or conn internals."""
    try:
        spreadsheet_url = None
        if hasattr(st, "secrets") and "connections" in st.secrets and "gsheets" in st.secrets["connections"]:
            spreadsheet_url = st.secrets["connections"]["gsheets"].get("spreadsheet")
        if not spreadsheet_url:
            spreadsheet_url = _get_spreadsheet_id()

        client = getattr(conn, "client", None)
        gc = getattr(client, "gc", None)
        if spreadsheet_url and gc is not None:
            s_str = str(spreadsheet_url).strip()
            if s_str.startswith("http"):
                return gc.open_by_url(s_str)
            return gc.open_by_key(s_str)
    except Exception:
        return None
    return None


def _write_df_to_gspread_worksheet(sh, worksheet_name: str, df_data: pd.DataFrame):
    """Writes a DataFrame directly to a gspread worksheet, creating it if missing."""
    try:
        ws = sh.worksheet(worksheet_name)
    except Exception:
        rows_needed = max(len(df_data) + 25, 100)
        cols_needed = max(len(df_data.columns) + 5, 10)
        ws = sh.add_worksheet(title=worksheet_name, rows=rows_needed, cols=cols_needed)

    if ws.col_count < len(df_data.columns):
        ws.add_cols(len(df_data.columns) - ws.col_count + 2)

    clean_df = df_data.fillna("")
    rows_payload = [clean_df.columns.tolist()] + clean_df.values.tolist()
    ws.clear()
    ws.update(range_name="A1", values=rows_payload, value_input_option="USER_ENTERED")


def batch_update_worksheets(sheet_map: dict, max_retries: int = 3):
    """
    Updates one or more worksheets using a SINGLE spreadsheet open call,
    dramatically reducing Google Sheets API read requests and handling 429 rate limits.
    """
    last_err = None
    for attempt in range(max_retries):
        try:
            sh = _open_gspread_sheet()
            if sh is not None:
                for ws_name, df_data in sheet_map.items():
                    _write_df_to_gspread_worksheet(sh, ws_name, df_data)
                    time.sleep(0.3)
                return True, ""
            else:
                for ws_name, df_data in sheet_map.items():
                    conn.update(worksheet=ws_name, data=df_data)
                    time.sleep(0.5)
                return True, ""
        except Exception as err:
            last_err = err
            err_str = str(err)
            if "429" in err_str or "RATE_LIMIT_EXCEEDED" in err_str or "Quota exceeded" in err_str:
                wait_sec = 12 * (attempt + 1)
                time.sleep(wait_sec)
            else:
                time.sleep(1.5 * (attempt + 1))

    detail = str(last_err) if last_err else "Unknown Google Sheets API error"
    if "429" in detail or "Quota exceeded" in detail:
        hint = (
            "Google Sheets API මිනිත්තුවක Read සීමාව (60 requests/min) තාවකාලිකව පිරී ඇත.\n"
            "• කරුණාකර **තත්පර 30–60 ක් රැඳී සිට** නැවත Save button එක ඔබන්න (ඔබ ඇතුළත් කළ දත්ත මැකෙන්නේ නැත)."
        )
    else:
        hint = (
            f"Google Sheets Save කිරීමේදී දෝෂයක් ඇති විය: {detail}\n"
            "• Google Sheet එකේ Share → Service Account email එකට **Editor** permission තියෙනවද බලන්න."
        )
    return False, hint


def safe_update_worksheet(worksheet_name: str, df_data: pd.DataFrame):
    return batch_update_worksheets({worksheet_name: df_data})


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
            "Opening_Paid": 0.00,
            "Start_Date": today_str
        }
        for i in range(1, 41)
    ])


def _default_fee_rates_df():
    curr_ym = str(date.today())[:7]
    return pd.DataFrame([
        {"Effective_Month": curr_ym, "Monthly_Fee": 300.00, "Target_Basis_Fee": 28700.00}
    ])


def _clean_fee_rates_df(fdf: pd.DataFrame) -> pd.DataFrame:
    curr_ym = str(date.today())[:7]
    if fdf is None or fdf.empty:
        return _default_fee_rates_df()
    df_f = fdf.dropna(how="all").copy()
    if "Effective_Month" not in df_f.columns:
        df_f["Effective_Month"] = curr_ym
    if "Monthly_Fee" not in df_f.columns:
        df_f["Monthly_Fee"] = 300.00
    if "Target_Basis_Fee" not in df_f.columns:
        df_f["Target_Basis_Fee"] = 0.00

    df_f["Effective_Month"] = df_f["Effective_Month"].fillna(curr_ym).astype(str).str.strip().str[:7]
    df_f = df_f[df_f["Effective_Month"].str.len() == 7].copy()
    df_f["Monthly_Fee"] = pd.to_numeric(df_f["Monthly_Fee"], errors="coerce").fillna(300.00).round(2)
    df_f["Target_Basis_Fee"] = pd.to_numeric(df_f["Target_Basis_Fee"], errors="coerce").fillna(0.00).round(2)
    df_f = df_f[df_f["Monthly_Fee"] >= 0.00].copy()
    if df_f.empty:
        return _default_fee_rates_df()
    df_f = df_f.drop_duplicates(subset=["Effective_Month"], keep="last").sort_values("Effective_Month").reset_index(drop=True)
    return df_f[FEE_RATE_COLS]


def _default_seettu_rates_df():
    curr_ym = str(date.today())[:7]
    return pd.DataFrame([
        {"Effective_Month": curr_ym, "Monthly_Seettu_Fee": 0.00}
    ])


def _clean_seettu_rates_df(srdf: pd.DataFrame) -> pd.DataFrame:
    curr_ym = str(date.today())[:7]
    if srdf is None or srdf.empty:
        return _default_seettu_rates_df()
    df_s = srdf.dropna(how="all").copy()
    if "Effective_Month" not in df_s.columns:
        df_s["Effective_Month"] = curr_ym
    if "Monthly_Seettu_Fee" not in df_s.columns:
        df_s["Monthly_Seettu_Fee"] = 0.00

    df_s["Effective_Month"] = df_s["Effective_Month"].fillna(curr_ym).astype(str).str.strip().str[:7]
    df_s = df_s[df_s["Effective_Month"].str.len() == 7].copy()
    df_s["Monthly_Seettu_Fee"] = pd.to_numeric(df_s["Monthly_Seettu_Fee"], errors="coerce").fillna(0.00).round(2)
    df_s = df_s[df_s["Monthly_Seettu_Fee"] >= 0.00].copy()
    if df_s.empty:
        return _default_seettu_rates_df()
    df_s = df_s.drop_duplicates(subset=["Effective_Month"], keep="last").sort_values("Effective_Month").reset_index(drop=True)
    return df_s[SEETTU_RATE_COLS]


def _clean_seettu_open_df(sodf: pd.DataFrame) -> pd.DataFrame:
    curr_ym = str(date.today())[:7]
    if sodf is None or sodf.empty:
        return pd.DataFrame(columns=SEETTU_OPEN_COLS)
    df_o = sodf.dropna(how="all").copy()
    for col in SEETTU_OPEN_COLS:
        if col not in df_o.columns:
            if col == "As_Of_Month":
                df_o[col] = curr_ym
            else:
                df_o[col] = 0.00
    df_o["Member_ID"] = df_o["Member_ID"].fillna("").astype(str).str.strip()
    df_o = df_o[(df_o["Member_ID"] != "") & (df_o["Member_ID"].str.lower() != "nan")].copy()
    df_o["Opening_Seettu_Due"] = pd.to_numeric(df_o["Opening_Seettu_Due"], errors="coerce").fillna(0.00).round(2)
    df_o["Opening_Seettu_Paid"] = pd.to_numeric(df_o["Opening_Seettu_Paid"], errors="coerce").fillna(0.00).round(2)
    df_o["As_Of_Month"] = df_o["As_Of_Month"].fillna(curr_ym).astype(str).str.strip().str[:7]
    df_o.loc[df_o["As_Of_Month"].str.len() != 7, "As_Of_Month"] = curr_ym
    return df_o[SEETTU_OPEN_COLS].reset_index(drop=True)


def _clean_seettu_excl_df(sedf: pd.DataFrame) -> pd.DataFrame:
    if sedf is None or sedf.empty:
        return pd.DataFrame(columns=SEETTU_EXCL_COLS)
    df_e = sedf.dropna(how="all").copy()
    for col in SEETTU_EXCL_COLS:
        if col not in df_e.columns:
            df_e[col] = ""
    df_e["Month_Key"] = df_e["Month_Key"].fillna("").astype(str).str.strip().str[:7]
    df_e = df_e[df_e["Month_Key"].str.len() == 7].copy()
    df_e["Excluded_Members"] = df_e["Excluded_Members"].fillna("").astype(str).apply(
        lambda x: "" if x.strip().lower() in ("nan", "none") else x.strip()
    )
    df_e["Reason"] = df_e["Reason"].fillna("").astype(str).apply(
        lambda x: "" if x.strip().lower() in ("nan", "none") else x.strip()
    )
    if df_e.empty:
        return pd.DataFrame(columns=SEETTU_EXCL_COLS)
    df_e = df_e.drop_duplicates(subset=["Month_Key"], keep="last").sort_values("Month_Key").reset_index(drop=True)
    return df_e[SEETTU_EXCL_COLS]


def _clean_members_df(mdf: pd.DataFrame) -> pd.DataFrame:
    today_str = str(date.today())
    if mdf is None or mdf.empty:
        return pd.DataFrame(columns=MEMBER_COLS)
    df_c = mdf.dropna(how="all").copy()
    for col in MEMBER_COLS:
        if col not in df_c.columns:
            if col == "Opening_Paid":
                df_c[col] = 0.00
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
    df_c["Opening_Paid"] = pd.to_numeric(df_c["Opening_Paid"], errors="coerce").fillna(0.00).round(2)
    df_c["Start_Date"] = df_c["Start_Date"].fillna(today_str).astype(str).str.strip().apply(
        lambda x: x[:10] if len(x) >= 7 and x.lower() not in ("nan", "none", "") else today_str
    )
    return df_c[MEMBER_COLS].reset_index(drop=True)


@st.cache_data(ttl=300, show_spinner=False)
def load_members():
    default_members = _default_members_df()
    try:
        mdf = conn.read(worksheet="Members", ttl=300)
        if mdf is None or mdf.empty or "Member_ID" not in mdf.columns:
            return default_members
        cleaned = _clean_members_df(mdf)
        return cleaned if not cleaned.empty else default_members
    except Exception:
        return default_members


@st.cache_data(ttl=300, show_spinner=False)
def load_fee_rates():
    try:
        fdf = conn.read(worksheet="Fee_Rates", ttl=300)
        return _clean_fee_rates_df(fdf)
    except Exception:
        return _default_fee_rates_df()


@st.cache_data(ttl=300, show_spinner=False)
def load_seettu_rates():
    try:
        srdf = conn.read(worksheet="Seettu_Rates", ttl=300)
        return _clean_seettu_rates_df(srdf)
    except Exception:
        return _default_seettu_rates_df()


@st.cache_data(ttl=300, show_spinner=False)
def load_seettu_open():
    try:
        sodf = conn.read(worksheet="Seettu_Opening", ttl=300)
        return _clean_seettu_open_df(sodf)
    except Exception:
        return pd.DataFrame(columns=SEETTU_OPEN_COLS)


@st.cache_data(ttl=300, show_spinner=False)
def load_seettu_excl():
    try:
        sedf = conn.read(worksheet="Seettu_Exclusions", ttl=300)
        return _clean_seettu_excl_df(sedf)
    except Exception:
        return pd.DataFrame(columns=SEETTU_EXCL_COLS)


@st.cache_data(ttl=300, show_spinner=False)
def load_opening_accounts():
    default_acc = pd.DataFrame([
        {"Account": "අතේ ඇති මුදල (Cash Opening)", "Amount": 0.00},
        {"Account": "බැංකු ශේෂය (Bank Opening)", "Amount": 0.00},
        {"Account": "ණය නිලධාරියා සතු ණය ශේෂය (Loan Opening)", "Amount": 0.00},
    ])
    try:
        adf = conn.read(worksheet="Opening_Accounts", ttl=300)
        if adf is None or adf.empty or "Account" not in adf.columns:
            return default_acc
        adf = adf.dropna(subset=["Account"]).copy()
        adf["Amount"] = pd.to_numeric(adf["Amount"], errors="coerce").fillna(0.00).round(2)
        return adf[OPENING_ACC_COLS].reset_index(drop=True)
    except Exception:
        return default_acc


@st.cache_data(ttl=300, show_spinner=False)
def load_split_arrears():
    """Loads registered split expenses (both society-paid and mid-year opening arrears)."""
    try:
        sdf = conn.read(worksheet="Split_Arrears", ttl=300)
        if sdf is None or sdf.empty or "Split_ID" not in sdf.columns:
            return pd.DataFrame(columns=SPLIT_ARREARS_COLS)
        sdf = sdf.dropna(how="all").copy()
        for col in SPLIT_ARREARS_COLS:
            if col not in sdf.columns:
                sdf[col] = ""
        sdf["Split_ID"] = sdf["Split_ID"].fillna("").astype(str).str.strip()
        sdf = sdf[(sdf["Split_ID"] != "") & (sdf["Split_ID"].str.lower() != "nan")].copy()
        sdf["Date"] = sdf["Date"].fillna(str(date.today())).astype(str).str.strip()
        sdf["Title"] = sdf["Title"].fillna("").astype(str).str.strip()
        sdf["Category"] = sdf["Category"].fillna("වෙනත් (Other)").astype(str).str.strip()
        sdf["Total_Amount"] = pd.to_numeric(sdf["Total_Amount"], errors="coerce").fillna(0.00).round(2)
        sdf["Is_Opening"] = sdf["Is_Opening"].fillna("NO").astype(str).str.strip().str.upper()
        sdf["Source_Tx_ID"] = sdf["Source_Tx_ID"].fillna("").astype(str).str.replace(".0", "", regex=False).str.strip()
        sdf["Excluded_Members"] = sdf["Excluded_Members"].fillna("").astype(str).apply(
            lambda x: "" if x.strip().lower() in ("nan", "none") else x.strip()
        )
        return sdf[SPLIT_ARREARS_COLS].reset_index(drop=True)
    except Exception:
        return pd.DataFrame(columns=SPLIT_ARREARS_COLS)


@st.cache_data(ttl=300, show_spinner=False)
def load_split_opening_paid():
    """Loads prior/opening paid amounts per member for mid-year opening split expenses."""
    try:
        podf = conn.read(worksheet="Split_Opening_Paid", ttl=300)
        if podf is None or podf.empty or "Split_ID" not in podf.columns:
            return pd.DataFrame(columns=SPLIT_OPEN_PAID_COLS)
        podf = podf.dropna(how="all").copy()
        for col in SPLIT_OPEN_PAID_COLS:
            if col not in podf.columns:
                podf[col] = ""
        podf["Split_ID"] = podf["Split_ID"].fillna("").astype(str).str.strip()
        podf["Member_ID"] = podf["Member_ID"].fillna("").astype(str).str.strip()
        podf = podf[(podf["Split_ID"] != "") & (podf["Member_ID"] != "")].copy()
        podf["Opening_Paid"] = pd.to_numeric(podf["Opening_Paid"], errors="coerce").fillna(0.00).round(2)
        return podf[SPLIT_OPEN_PAID_COLS].reset_index(drop=True)
    except Exception:
        return pd.DataFrame(columns=SPLIT_OPEN_PAID_COLS)


@st.cache_data(ttl=300, show_spinner=False)
def load_transactions():
    try:
        df = conn.read(worksheet="Transactions", ttl=300)
        if df is None or df.empty or len(df.columns) == 0:
            return pd.DataFrame(columns=TX_COLS + ["Date_Str"])
        df = df.dropna(how="all").copy()
        for col in TX_COLS:
            if col not in df.columns:
                df[col] = ""
        df["ID"] = pd.to_numeric(df["ID"], errors="coerce")
        df["Amount"] = pd.to_numeric(df["Amount"], errors="coerce").fillna(0.00).round(2)
        df["Date_Str"] = df["Date"].astype(str).str.strip()
        df["Month_Key"] = df.apply(
            lambda r: str(r["Month_Key"]).strip()[:7]
            if len(str(r["Month_Key"]).strip()) >= 7 and str(r["Month_Key"]).strip().lower() not in ("nan", "none")
            else r["Date_Str"][:7],
            axis=1
        )
        return df[TX_COLS + ["Date_Str"]]
    except Exception:
        return pd.DataFrame(columns=TX_COLS + ["Date_Str"])


def _extract_mid_from_option(raw_item: str, label_to_id: dict) -> str:
    s = str(raw_item or "").strip()
    if not s or s.lower() in ("nan", "none"):
        return ""
    if s in label_to_id:
        return str(label_to_id[s]).strip()
    if " - " in s:
        return s.split(" - ", 1)[0].strip()
    return s


def _parse_excluded_ids(raw_val) -> set:
    if raw_val is None:
        return set()
    if isinstance(raw_val, (list, tuple, set)):
        parts_iter = list(raw_val)
    else:
        s = str(raw_val).strip()
        if not s or s.lower() in ("nan", "none"):
            return set()
        parts_iter = s.replace(";", ",").replace("\n", ",").split(",")
    out = set()
    for part in parts_iter:
        p = str(part).strip()
        if not p or p.lower() in ("nan", "none"):
            continue
        if " - " in p:
            p = p.split(" - ", 1)[0].strip()
        out.add(p)
    return out


def _format_excluded_ids(id_list) -> str:
    cleaned = sorted({str(x).split(" - ", 1)[0].strip() for x in (id_list or []) if str(x).strip()})
    return ", ".join(cleaned)


def _get_split_share_map(clean_m: pd.DataFrame, total_amount: float, excluded_raw):
    all_ids = [str(r["Member_ID"]).strip() for _, r in clean_m.iterrows()]
    excl_set = _parse_excluded_ids(excluded_raw)
    eligible_ids = [mid for mid in all_ids if mid not in excl_set]

    if not eligible_ids:
        return {mid: 0.00 for mid in all_ids}, 0

    elig_count = len(eligible_ids)
    per_elig_share = round(float(total_amount) / elig_count, 2)

    share_map = {}
    for mid in all_ids:
        share_map[mid] = 0.00 if mid in excl_set else per_elig_share
    return share_map, elig_count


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


def next_month_ym(ym: str) -> str:
    try:
        y, m = map(int, ym[:7].split("-"))
        m += 1
        if m > 12:
            m = 1
            y += 1
        return f"{y:04d}-{m:02d}"
    except Exception:
        return ym[:7]


def _iter_months_inclusive(start_ym: str, end_ym: str):
    """Yields YYYY-MM strings from start_ym through end_ym inclusive (safe up to 120 months)."""
    try:
        sy, sm = map(int, start_ym[:7].split("-"))
        ey, em = map(int, end_ym[:7].split("-"))
    except Exception:
        return [end_ym[:7]]
    if (sy, sm) > (ey, em):
        return []
    months = []
    cy, cm = sy, sm
    steps = 0
    while (cy, cm) <= (ey, em) and steps < 120:
        months.append(f"{cy:04d}-{cm:02d}")
        cm += 1
        if cm > 12:
            cm = 1
            cy += 1
        steps += 1
    return months


def get_rate_for_month(ym: str, fee_rates_df: pd.DataFrame) -> float:
    clean_r = _clean_fee_rates_df(fee_rates_df)
    applicable = clean_r[clean_r["Effective_Month"] <= ym[:7]]
    if not applicable.empty:
        return round(float(applicable.iloc[-1]["Monthly_Fee"]), 2)
    return round(float(clean_r.iloc[0]["Monthly_Fee"]), 2)


def get_target_fee_for_month(ym: str, fee_rates_df: pd.DataFrame) -> float:
    clean_r = _clean_fee_rates_df(fee_rates_df)
    applicable = clean_r[clean_r["Effective_Month"] <= ym[:7]]
    if not applicable.empty:
        last_row = applicable.iloc[-1]
        basis = float(last_row.get("Target_Basis_Fee", 0.00))
        if basis > 0:
            return round(basis, 2)
        return round(float(last_row["Monthly_Fee"]), 2)
    return round(float(clean_r.iloc[0]["Monthly_Fee"]), 2)


def get_seettu_rate_for_month(ym: str, seettu_rates_df: pd.DataFrame) -> float:
    clean_sr = _clean_seettu_rates_df(seettu_rates_df)
    applicable = clean_sr[clean_sr["Effective_Month"] <= ym[:7]]
    if not applicable.empty:
        return round(float(applicable.iloc[-1]["Monthly_Seettu_Fee"]), 2)
    return round(float(clean_sr.iloc[0]["Monthly_Seettu_Fee"]), 2)


def compute_per_member_common_seettu_ledger(
    members_df: pd.DataFrame,
    df: pd.DataFrame,
    target_ym: str,
    seettu_rates_df: pd.DataFrame = None,
    seettu_open_df: pd.DataFrame = None
):
    """
    Calculates per-member and total Seettu obligation & arrears where a common
    monthly Seettu fee (per member) auto-accumulates each month from Effective_Month
    (or from any opening arrears/transactions), and each month's new charge plus
    prior months' unpaid arrears forms the total Seettu due (හිඟ සීට්ටු මුදල).
    """
    clean_m = _clean_members_df(members_df)
    if clean_m.empty:
        clean_m = _default_members_df()

    sr_df = _clean_seettu_rates_df(seettu_rates_df) if seettu_rates_df is not None else _default_seettu_rates_df()
    so_df = _clean_seettu_open_df(seettu_open_df) if seettu_open_df is not None else pd.DataFrame(columns=SEETTU_OPEN_COLS)

    month_end_str = f"{target_ym}-31"
    tx_sub = df[df["Date_Str"] <= month_end_str].copy() if (df is not None and not df.empty) else pd.DataFrame(columns=TX_COLS + ["Date_Str"])

    seettu_inc_tx = tx_sub[
        (tx_sub["Type"] == "ආදායම") &
        (tx_sub["Category"] == "සීට්ටු මුදල් (ආදායම්)")
    ] if not tx_sub.empty else pd.DataFrame()

    open_due_map = {}
    open_paid_map = {}
    open_as_of_map = {}
    common_open_due = 0.00
    common_open_paid = 0.00
    common_as_of = ""

    if not so_df.empty:
        for _, orow in so_df.iterrows():
            mid_k = str(orow["Member_ID"]).strip()
            od_v = round(float(orow.get("Opening_Seettu_Due", 0.00)), 2)
            op_v = round(float(orow.get("Opening_Seettu_Paid", 0.00)), 2)
            aof_v = str(orow.get("As_Of_Month", target_ym)).strip()[:7]
            if mid_k.upper() == "COMMON":
                common_open_due = round(common_open_due + od_v, 2)
                common_open_paid = round(common_open_paid + op_v, 2)
                if len(aof_v) == 7:
                    common_as_of = max(common_as_of, aof_v) if common_as_of else aof_v
            else:
                open_due_map[mid_k] = round(open_due_map.get(mid_k, 0.00) + od_v, 2)
                open_paid_map[mid_k] = round(open_paid_map.get(mid_k, 0.00) + op_v, 2)
                if len(aof_v) == 7:
                    open_as_of_map[mid_k] = aof_v

    first_rate_ym = str(sr_df.iloc[0]["Effective_Month"]).strip()[:7]
    earliest_tx_ym = ""
    if not seettu_inc_tx.empty:
        valid_mks = [str(x).strip()[:7] for x in seettu_inc_tx["Month_Key"] if len(str(x).strip()) >= 7]
        if valid_mks:
            earliest_tx_ym = min(valid_mks)

    m_count = max(1, len(clean_m))
    unassigned_tx_paid_tot = 0.00
    unassigned_tx_paid_month = 0.00
    if not seettu_inc_tx.empty:
        valid_mids_set = {str(r["Member_ID"]).strip() for _, r in clean_m.iterrows()}
        unassigned_rows = seettu_inc_tx[~seettu_inc_tx["Member_ID"].astype(str).str.strip().isin(valid_mids_set)]
        if not unassigned_rows.empty:
            unassigned_tx_paid_tot = round(float(unassigned_rows["Amount"].sum()), 2)
            unassigned_tx_paid_month = round(float(unassigned_rows[unassigned_rows["Month_Key"] == target_ym]["Amount"].sum()), 2)

    per_member_unassigned_tot = round(unassigned_tx_paid_tot / m_count, 2)
    per_member_unassigned_month = round(unassigned_tx_paid_month / m_count, 2)
    per_member_common_open_due = round(common_open_due / m_count, 2)
    per_member_common_open_paid = round(common_open_paid / m_count, 2)

    result_by_member = {}
    total_due_all = 0.00
    total_paid_month_all = 0.00
    total_paid_all = 0.00
    total_expected_all = 0.00

    for _, mrow in clean_m.iterrows():
        mid = str(mrow["Member_ID"]).strip()
        m_start_ym = str(mrow.get("Start_Date", "")).strip()[:7]
        as_of_ym = open_as_of_map.get(mid, common_as_of)

        candidate_starts = [x for x in [first_rate_ym, m_start_ym, as_of_ym, earliest_tx_ym, target_ym] if len(x) == 7]
        start_ym = min(candidate_starts) if candidate_starts else target_ym

        months_seq = _iter_months_inclusive(start_ym, target_ym)
        cum_recurring_fee = 0.00
        month_fee_now = get_seettu_rate_for_month(target_ym, sr_df)
        for m_item in months_seq:
            if as_of_ym and len(as_of_ym) == 7 and m_item <= as_of_ym:
                continue
            cum_recurring_fee = round(cum_recurring_fee + get_seettu_rate_for_month(m_item, sr_df), 2)

        op_due = round(open_due_map.get(mid, 0.00) + per_member_common_open_due, 2)
        op_paid = round(open_paid_map.get(mid, 0.00) + per_member_common_open_paid, 2)

        m_inc = seettu_inc_tx[seettu_inc_tx["Member_ID"].astype(str).str.strip() == mid] if not seettu_inc_tx.empty else pd.DataFrame()
        tx_paid_tot = round(float(m_inc["Amount"].sum()) + per_member_unassigned_tot, 2) if not seettu_inc_tx.empty else per_member_unassigned_tot
        tx_paid_month = round(float(m_inc[m_inc["Month_Key"] == target_ym]["Amount"].sum()) + per_member_unassigned_month, 2) if not seettu_inc_tx.empty else per_member_unassigned_month

        tot_obligation = round(op_due + cum_recurring_fee, 2)
        tot_paid = round(op_paid + tx_paid_tot, 2)
        rem_due = round(max(0.00, tot_obligation - tot_paid), 2)
        due_signed = -rem_due if rem_due > 0 else 0.00

        result_by_member[mid] = {
            "monthly_fee": month_fee_now,
            "cum_fee": tot_obligation,
            "paid_tot": tot_paid,
            "paid_month": tx_paid_month,
            "due": rem_due,
            "due_signed": due_signed
        }
        total_due_all = round(total_due_all + rem_due, 2)
        total_paid_month_all = round(total_paid_month_all + tx_paid_month, 2)
        total_paid_all = round(total_paid_all + tot_paid, 2)
        total_expected_all = round(total_expected_all + tot_obligation, 2)

    summary_totals = {
        "monthly_fee_per_member": get_seettu_rate_for_month(target_ym, sr_df),
        "member_count": len(clean_m),
        "monthly_pool_total": round(get_seettu_rate_for_month(target_ym, sr_df) * len(clean_m), 2),
        "expected_total": total_expected_all,
        "paid_total": total_paid_all,
        "paid_month": total_paid_month_all,
        "due": total_due_all,
        "due_signed": -total_due_all if total_due_all > 0 else 0.00
    }
    return result_by_member, summary_totals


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


def parse_decimal_amount(raw_val):
    if isinstance(raw_val, (int, float)):
        val = float(raw_val)
        if val != val or val == float("inf") or val == float("-inf"):
            return None
        return round(val, 2)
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


def fmt_dec(val) -> str:
    parsed = parse_decimal_amount(val)
    return f"{0.00 if parsed is None else parsed:.2f}"


def _fmt_r_signed(val: float) -> str:
    r_val = round(float(val), 1)
    if abs(r_val) < 0.05:
        r_val = 0.0
    if r_val < 0:
        return f"-R. {abs(r_val):g}"
    return f"R. {r_val:g}"


def _parse_date_safe(date_str: str) -> date:
    try:
        return datetime.strptime(str(date_str).strip()[:10], "%Y-%m-%d").date()
    except Exception:
        return date.today()


def _decimal_column_config(df_target: pd.DataFrame):
    cfg = {}
    for col in df_target.columns:
        if pd.api.types.is_numeric_dtype(df_target[col]) and col != "අනු අංකය":
            cfg[col] = st.column_config.NumberColumn(col, format="%.2f")
    return cfg


def get_unified_split_items(df: pd.DataFrame, split_arrears_df: pd.DataFrame) -> pd.DataFrame:
    items = []
    seen_tx_ids = set()

    if split_arrears_df is not None and not split_arrears_df.empty:
        for _, srow in split_arrears_df.iterrows():
            sid = str(srow["Split_ID"]).strip()
            src_tx = str(srow.get("Source_Tx_ID", "")).strip()
            if src_tx:
                seen_tx_ids.add(src_tx)
            excl_raw = str(srow.get("Excluded_Members", "")).strip()
            if excl_raw.lower() in ("nan", "none"):
                excl_raw = ""
            items.append({
                "Split_ID": sid,
                "Date": str(srow["Date"]).strip(),
                "Title": str(srow["Title"]).strip() or f"වියදම ({sid})",
                "Category": str(srow["Category"]).strip() or "වෙනත් (Other)",
                "Total_Amount": round(float(srow["Total_Amount"]), 2),
                "Is_Opening": str(srow.get("Is_Opening", "NO")).strip().upper() == "YES",
                "Source_Tx_ID": src_tx,
                "Excluded_Members": excl_raw
            })

    if df is not None and not df.empty:
        non_split_cats = {"ණය නිලධාරියාට ණය මුදල් දීම"}
        exp_df = df[
            (df["Type"] == "වියදම") &
            (~df["Category"].isin(non_split_cats))
        ].copy()
        for _, erow in exp_df.iterrows():
            eid_num = erow["ID"]
            eid_str = str(int(eid_num)) if pd.notna(eid_num) else str(erow.name)
            if eid_str in seen_tx_ids:
                continue
            cust = str(erow.get("Custom_Item", "")).strip()
            desc = str(erow.get("Description", "")).strip()
            cat = str(erow.get("Category", "")).strip()
            if cat == "වෙනත් (Other)" and cust and cust.lower() not in ("nan", "none"):
                title_lbl = cust
            elif desc and desc.lower() not in ("nan", "none"):
                title_lbl = f"{cat} - {desc}"
            else:
                title_lbl = cat
            items.append({
                "Split_ID": f"TX_{eid_str}",
                "Date": str(erow["Date_Str"]).strip(),
                "Title": title_lbl,
                "Category": cat,
                "Total_Amount": round(float(erow["Amount"]), 2),
                "Is_Opening": False,
                "Source_Tx_ID": eid_str,
                "Excluded_Members": ""
            })

    if not items:
        return pd.DataFrame(columns=[
            "Split_ID", "Date", "Title", "Category", "Total_Amount",
            "Is_Opening", "Source_Tx_ID", "Excluded_Members"
        ])

    res_df = pd.DataFrame(items).sort_values(by=["Date", "Split_ID"], ascending=[True, True]).reset_index(drop=True)
    return res_df


def _get_split_recoveries_for_id(df: pd.DataFrame, split_id: str, source_tx_id: str = "") -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame(columns=TX_COLS + ["Date_Str"])
    tags = [f"{SPLIT_RECOVERY_TAG}{split_id}]"]
    if source_tx_id and f"TX_{source_tx_id}" != split_id:
        tags.append(f"{SPLIT_RECOVERY_TAG}{source_tx_id}]")
    desc_series = df["Description"].astype(str)
    mask = pd.Series(False, index=df.index)
    for t in tags:
        mask = mask | desc_series.str.contains(t, regex=False, na=False)
    return df[(df["Type"] == "ආදායම") & mask].copy()


def _split_recovery_mask_series(df: pd.DataFrame, split_ids_list) -> pd.Series:
    if df is None or df.empty:
        return pd.Series([], dtype=bool)
    desc_series = df["Description"].astype(str)
    mask = pd.Series(False, index=df.index)
    for sid in split_ids_list:
        sid_s = str(sid).strip()
        if sid_s:
            mask = mask | desc_series.str.contains(f"{SPLIT_RECOVERY_TAG}{sid_s}]", regex=False, na=False)
            if sid_s.startswith("SP_") or sid_s.startswith("TX_"):
                raw_num = sid_s.split("_", 1)[1]
                mask = mask | desc_series.str.contains(f"{SPLIT_RECOVERY_TAG}{raw_num}]", regex=False, na=False)
    return mask


def compute_split_arrears_by_item(
    members_df: pd.DataFrame,
    df: pd.DataFrame,
    split_arrears_df: pd.DataFrame,
    split_open_paid_df: pd.DataFrame,
    up_to_date_str: str = ""
):
    clean_m = _clean_members_df(members_df)
    if clean_m.empty:
        clean_m = _default_members_df()

    tx_sub = df.copy() if (df is not None and not df.empty) else pd.DataFrame(columns=TX_COLS + ["Date_Str"])
    if up_to_date_str and not tx_sub.empty:
        tx_sub = tx_sub[tx_sub["Date_Str"] <= up_to_date_str].copy()

    unified = get_unified_split_items(tx_sub, split_arrears_df)
    if up_to_date_str and not unified.empty:
        unified = unified[unified["Date"] <= up_to_date_str].reset_index(drop=True)

    all_mids = [str(r["Member_ID"]).strip() for _, r in clean_m.iterrows()]
    arrears_by_member = {mid: 0.00 for mid in all_mids}
    item_arrears_list = []

    if unified.empty:
        return arrears_by_member, item_arrears_list

    for _, srow in unified.iterrows():
        sid = str(srow["Split_ID"]).strip()
        src_tx_id = str(srow.get("Source_Tx_ID", "")).strip()
        title = str(srow.get("Title", sid)).strip()
        cat = str(srow.get("Category", "වෙනත් (Other)")).strip()
        share_map, _ = _get_split_share_map(clean_m, float(srow["Total_Amount"]), srow.get("Excluded_Members", ""))

        open_p_sub = split_open_paid_df[split_open_paid_df["Split_ID"] == sid] if not split_open_paid_df.empty else pd.DataFrame()
        open_p_by_m = {}
        if not open_p_sub.empty:
            for _, por in open_p_sub.iterrows():
                open_p_by_m[str(por["Member_ID"]).strip()] = round(float(por["Opening_Paid"]), 2)

        rec_sub = _get_split_recoveries_for_id(tx_sub, sid, src_tx_id)
        rec_by_m = {}
        if not rec_sub.empty:
            for mid_k, grp in rec_sub.groupby(rec_sub["Member_ID"].astype(str).str.strip()):
                rec_by_m[mid_k] = round(float(grp["Amount"].sum()), 2)

        item_total_due = 0.00
        per_member_detail = {}
        for mid in all_mids:
            share_each = round(float(share_map.get(mid, 0.00)), 2)
            paid_tot = round(open_p_by_m.get(mid, 0.00) + rec_by_m.get(mid, 0.00), 2)
            rem = round(max(0.00, share_each - paid_tot), 2)
            arrears_by_member[mid] = round(arrears_by_member[mid] + rem, 2)
            item_total_due = round(item_total_due + rem, 2)
            per_member_detail[mid] = {
                "share": share_each,
                "paid": paid_tot,
                "due": rem
            }

        item_arrears_list.append({
            "split_id": sid,
            "label": title,
            "category": cat,
            "total_due": item_total_due,
            "per_member": per_member_detail
        })

    return arrears_by_member, item_arrears_list


def compute_member_split_arrears_map(
    members_df: pd.DataFrame,
    df: pd.DataFrame,
    split_arrears_df: pd.DataFrame,
    split_open_paid_df: pd.DataFrame,
    up_to_date_str: str = ""
) -> dict:
    arrears_by_member, _ = compute_split_arrears_by_item(
        members_df, df, split_arrears_df, split_open_paid_df, up_to_date_str=up_to_date_str
    )
    return arrears_by_member


def build_monthly_member_ledger_df(
    members_df: pd.DataFrame,
    df: pd.DataFrame,
    target_ym: str,
    fee_rates_df: pd.DataFrame,
    split_arrears_df: pd.DataFrame = None,
    split_open_paid_df: pd.DataFrame = None,
    seettu_rates_df: pd.DataFrame = None,
    seettu_open_df: pd.DataFrame = None,
    seettu_excl_df: pd.DataFrame = None
) -> pd.DataFrame:
    prev_ym = previous_month_ym(target_ym)
    month_end_str = f"{target_ym}-31"
    prev_month_end_str = f"{prev_ym}-31"

    fee_tx_all = df[
        (df["Type"] == "ආදායම") &
        (df["Category"] == "මාසික සාමාජික මුදල්") &
        (df["Date_Str"] <= month_end_str)
    ] if not df.empty else pd.DataFrame()

    target_fee_val = round(get_target_fee_for_month(target_ym, fee_rates_df), 2)

    sp_arr_df = split_arrears_df if split_arrears_df is not None else pd.DataFrame(columns=SPLIT_ARREARS_COLS)
    sp_op_df = split_open_paid_df if split_open_paid_df is not None else pd.DataFrame(columns=SPLIT_OPEN_PAID_COLS)
    split_due_map = compute_member_split_arrears_map(members_df, df, sp_arr_df, sp_op_df, up_to_date_str=month_end_str)

    seettu_map, _ = compute_per_member_common_seettu_ledger(
        members_df, df, target_ym, seettu_rates_df, seettu_open_df
    )

    col_prev_bal = f"{prev_ym} වන විට තිබෙන සාමාජික මුදල"
    col_target_fee = f"{target_ym} මාසයේ තිබිය යුතු මුළු සාමාජික මුදල"
    col_paid_now = "සාමාජිකයින් ගෙවන ලද මුදල"
    col_curr_bal = f"{target_ym} වන විට තිබෙන සාමාජික මුදල"
    col_diff = "අතිරික්තය / ඌණතාවය"
    col_split_due = "බෙදූ වියදම් හිඟය (රු.)"
    col_seettu_due = "හිඟ සීට්ටු මුදල (රු.)"

    rows = []
    for idx, mrow in members_df.iterrows():
        mid = str(mrow["Member_ID"]).strip()
        mname = str(mrow["Name"]).strip()
        open_paid = round(float(mrow.get("Opening_Paid", 0.00)), 2)

        m_tx = fee_tx_all[fee_tx_all["Member_ID"].astype(str).str.strip() == mid] if not fee_tx_all.empty else pd.DataFrame()

        prior_paid = round(float(m_tx[m_tx["Date_Str"] <= prev_month_end_str]["Amount"].sum()), 2) if not m_tx.empty else 0.00
        paid_in_month = round(float(m_tx[m_tx["Month_Key"] == target_ym]["Amount"].sum()), 2) if not m_tx.empty else 0.00

        prev_bal = round(open_paid + prior_paid, 2)
        curr_bal = round(prev_bal + paid_in_month, 2)
        diff = round(curr_bal - target_fee_val, 2)
        sp_due_val = round(float(split_due_map.get(mid, 0.00)), 2)
        seettu_due_val = round(float(seettu_map.get(mid, {}).get("due", 0.00)), 2)

        rows.append({
            "අනු අංකය": idx + 1,
            "සාමාජික අංකය": mid,
            "සාමාජිකයාගේ නම": mname,
            col_prev_bal: prev_bal,
            col_target_fee: target_fee_val,
            col_paid_now: paid_in_month,
            col_curr_bal: curr_bal,
            col_diff: diff,
            col_split_due: sp_due_val,
            col_seettu_due: seettu_due_val
        })

    return pd.DataFrame(rows)


def build_cash_book_df(df: pd.DataFrame, total_open_cb: float) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=[
            "ID", "Date_Str", "Month_Key", "Member_Display", "Effective_Item",
            "Description", "Payment_Mode", "ලැබීම් (Dr)", "ගෙවීම් (Cr)", "ශේෂය (Balance)"
        ])
    cb = df.sort_values(by=["Date_Str", "ID"], ascending=[True, True]).copy()
    cb["ලැබීම් (Dr)"] = cb.apply(lambda r: round(float(r["Amount"]), 2) if r["Type"] == "ආදායම" else 0.00, axis=1)
    cb["ගෙවීම් (Cr)"] = cb.apply(lambda r: round(float(r["Amount"]), 2) if r["Type"] == "වියදම" else 0.00, axis=1)
    cb["ශේෂය (Balance)"] = (round(float(total_open_cb), 2) + (cb["ලැබීම් (Dr)"] - cb["ගෙවීම් (Cr)"]).cumsum()).round(2)
    return cb[[
        "ID", "Date_Str", "Month_Key", "Member_Display", "Effective_Item",
        "Description", "Payment_Mode", "ලැබීම් (Dr)", "ගෙවීම් (Cr)", "ශේෂය (Balance)"
    ]]


def build_balance_sheet_df(
    df: pd.DataFrame,
    opening_acc_df: pd.DataFrame,
    members_df: pd.DataFrame = None,
    split_arrears_df: pd.DataFrame = None,
    split_open_paid_df: pd.DataFrame = None,
    seettu_rates_df: pd.DataFrame = None,
    seettu_open_df: pd.DataFrame = None,
    seettu_excl_df: pd.DataFrame = None
):
    cash_open = round(float(opening_acc_df.iloc[0]["Amount"]), 2) if len(opening_acc_df) > 0 else 0.00
    bank_open = round(float(opening_acc_df.iloc[1]["Amount"]), 2) if len(opening_acc_df) > 1 else 0.00
    loan_open = round(float(opening_acc_df.iloc[2]["Amount"]), 2) if len(opening_acc_df) > 2 else 0.00

    loan_principal_out = round(float(df[df["Category"] == "ණය නිලධාරියාට ණය මුදල් දීම"]["Amount"].sum()), 2) if not df.empty else 0.00
    loan_interest_in = round(float(df[df["Category"] == "ණය පොලී ආදායම"]["Amount"].sum()), 2) if not df.empty else 0.00
    loan_receivable = round(max(0.00, loan_open + loan_principal_out - loan_interest_in), 2)

    cash_in = round(float(df[(df["Type"] == "ආදායම") & (df["Payment_Mode"] == "අතේ මුදල්")]["Amount"].sum()), 2) if not df.empty else 0.00
    cash_out = round(float(df[(df["Type"] == "වියදම") & (df["Payment_Mode"] == "අතේ මුදල්")]["Amount"].sum()), 2) if not df.empty else 0.00
    cash_in_hand = round(cash_open + cash_in - cash_out, 2)

    bank_in = round(float(df[(df["Type"] == "ආදායම") & (df["Payment_Mode"] == "බැංකු ගිණුම")]["Amount"].sum()), 2) if not df.empty else 0.00
    bank_out = round(float(df[(df["Type"] == "වියදම") & (df["Payment_Mode"] == "බැංකු ගිණුම")]["Amount"].sum()), 2) if not df.empty else 0.00
    bank_balance = round(bank_open + bank_in - bank_out, 2)

    m_df = members_df if members_df is not None else _default_members_df()
    sp_a_df = split_arrears_df if split_arrears_df is not None else pd.DataFrame(columns=SPLIT_ARREARS_COLS)
    sp_p_df = split_open_paid_df if split_open_paid_df is not None else pd.DataFrame(columns=SPLIT_OPEN_PAID_COLS)
    _, item_arrears_list = compute_split_arrears_by_item(m_df, df, sp_a_df, sp_p_df)

    grouped_expense_due = {}
    for item in item_arrears_list:
        lbl_name = str(item.get("label", "")).strip() or str(item.get("category", "වියදම් හිඟය")).strip()
        due_val = round(float(item.get("total_due", 0.00)), 2)
        asset_line_name = f"හිඟය — {lbl_name}"
        grouped_expense_due[asset_line_name] = round(grouped_expense_due.get(asset_line_name, 0.00) + due_val, 2)

    curr_ym = str(date.today())[:7]
    _, seettu_totals = compute_per_member_common_seettu_ledger(m_df, df, curr_ym, seettu_rates_df, seettu_open_df)
    total_seettu_due_val = round(float(seettu_totals.get("due", 0.00)), 2)

    total_split_arrears = round(sum(grouped_expense_due.values()), 2)
    total_assets = round(cash_in_hand + bank_balance + loan_receivable + total_split_arrears + total_seettu_due_val, 2)

    asset_rows = [
        {"asset_name": "අතේ ඇති මුදල", "asset_amt": cash_in_hand},
        {"asset_name": "බැංකු ගිණුම් ශේෂය", "asset_amt": bank_balance},
        {"asset_name": "ණය නිලධාරියා සතු ණය ශේෂය", "asset_amt": loan_receivable},
        {"asset_name": "සීට්ටු මුදල", "asset_amt": total_seettu_due_val},
    ]

    for exp_line_name, exp_due_amt in grouped_expense_due.items():
        asset_rows.append({"asset_name": exp_line_name, "asset_amt": exp_due_amt})

    liability_rows = [
        {"liab_name": "සමුච්චිත සමිති අරමුදල / ශේෂය", "liab_amt": total_assets}
    ]

    max_len = max(len(asset_rows), len(liability_rows))
    bs_rows = []
    for i in range(max_len):
        a_name = asset_rows[i]["asset_name"] if i < len(asset_rows) else ""
        a_amt = asset_rows[i]["asset_amt"] if i < len(asset_rows) else 0.00
        l_name = liability_rows[i]["liab_name"] if i < len(liability_rows) else ""
        l_amt = liability_rows[i]["liab_amt"] if i < len(liability_rows) else 0.00
        bs_rows.append({
            "වත්කම් (Assets)": a_name,
            "මුදල (රු.)": round(float(a_amt), 2),
            "වගකීම් සහ අරමුදල්": l_name,
            "වගකීම් මුදල (රු.)": round(float(l_amt), 2)
        })

    bs_rows.append({
        "වත්කම් (Assets)": "මුළු වත්කම්",
        "මුදල (රු.)": total_assets,
        "වගකීම් සහ අරමුදල්": "මුළු අරමුදල් / වගකීම්",
        "වගකීම් මුදල (රු.)": total_assets
    })

    bs_df = pd.DataFrame(bs_rows)
    return bs_df, cash_open, bank_open, total_assets


def _render_common_seettu_dashboard_and_entry(
    clean_m: pd.DataFrame,
    df: pd.DataFrame,
    seettu_rates_df: pd.DataFrame = None,
    seettu_open_df: pd.DataFrame = None
):
    """
    Dashboard for monthly per-member common Seettu fee:
    - Shows monthly Seettu amount per single member directly on the dashboard
    - Update monthly per-member Seettu fee & effective YYYY-MM directly here
    - Enter monthly Seettu payments per member
    - Shows each member's cumulative obligation, paid amount, and total Seettu due
      (current month addition + prior months' arrears)
    """
    curr_ym = str(date.today())[:7]
    sr_df = _clean_seettu_rates_df(seettu_rates_df) if seettu_rates_df is not None else _default_seettu_rates_df()
    so_df = _clean_seettu_open_df(seettu_open_df) if seettu_open_df is not None else pd.DataFrame(columns=SEETTU_OPEN_COLS)

    seettu_map, s_info = compute_per_member_common_seettu_ledger(clean_m, df, curr_ym, sr_df, so_df)

    st.markdown("### 🪙 සීට්ටු මුදල් Dashboard (සෑම සාමාජිකයෙකුටම මාසික පොදු සීට්ටු මුදල & හිඟය)")
    st.caption(
        "• සෑම සාමාජිකයෙකුටම මාසපතා (`YYYY-MM`) මෙම පොදු සීට්ටු මුදල Auto එකතු වේ.\n"
        "• එම මාසයේ අලුතින් එකතු වන මුදලත්, පෙර මාසවල හිඟ මුදලත් එකතු වී **මුළු හිඟ සීට්ටු මුදල** සෑදේ."
    )

    sm1, sm2, sm3, sm4, sm5 = st.columns(5)
    sm1.metric("එක් සාමාජිකයෙකුගේ මාසික සීට්ටු මුදල", f"රු. {s_info['monthly_fee_per_member']:,.2f}")
    sm2.metric("මාසයකට මුළු සීට්ටු එකතුව", f"රු. {s_info['monthly_pool_total']:,.2f}")
    sm3.metric("මේ මාසයේ ගෙවූ මුදල", f"රු. {s_info['paid_month']:,.2f}")
    sm4.metric("මුළු ගෙවා ඇති මුදල", f"රු. {s_info['paid_total']:,.2f}")
    sm5.metric("මුළු හිඟ සීට්ටු මුදල", f"රු. {s_info['due']:,.2f}")

    st.markdown("#### ✏️ 1. එක් සාමාජිකයෙකුට මාසපතා එකතු විය යුතු සීට්ටු මුදල Update කරන්න")
    sr_last = sr_df.iloc[-1]
    init_open_due_sum = round(float(so_df["Opening_Seettu_Due"].sum()), 2) if not so_df.empty else 0.00
    init_open_paid_sum = round(float(so_df["Opening_Seettu_Paid"].sum()), 2) if not so_df.empty else 0.00
    init_as_of_ym = str(so_df.iloc[0]["As_Of_Month"]) if not so_df.empty else curr_ym

    with st.form("common_seettu_rate_update_form", clear_on_submit=False):
        u1, u2, u3, u4 = st.columns(4)
        with u1:
            upd_seettu_eff_ym = st.text_input(
                "බලපැවැත්වෙන මාසය (YYYY-MM)",
                value=str(sr_last["Effective_Month"]),
                key="dash_seettu_eff_ym"
            )
        with u2:
            upd_seettu_monthly_amt = st.text_input(
                "එක් සාමාජිකයෙකුගේ මාසික සීට්ටු මුදල (රු.)",
                value=fmt_dec(sr_last["Monthly_Seettu_Fee"]),
                key="dash_seettu_monthly_amt"
            )
        with u3:
            upd_seettu_open_ym = st.text_input(
                "ආරම්භක / මැදින් පටන් ගන්නා මාසය (YYYY-MM)",
                value=init_as_of_ym,
                key="dash_seettu_open_ym"
            )
        with u4:
            upd_seettu_open_due = st.text_input(
                "පවතින පෙර හිඟ සීට්ටු මුදල (රු. — ඇත්නම්)",
                value=fmt_dec(init_open_due_sum),
                key="dash_seettu_open_due"
            )

        save_common_seettu_btn = st.form_submit_button(
            "💾 සාමාජිකයාගේ මාසික සීට්ටු මුදල Update කර Save කරන්න",
            type="primary",
            use_container_width=True
        )

    if save_common_seettu_btn:
        m_amt_p = parse_decimal_amount(upd_seettu_monthly_amt)
        o_due_p = parse_decimal_amount(upd_seettu_open_due)
        clean_eff_m = str(upd_seettu_eff_ym).strip()[:7] if len(str(upd_seettu_eff_ym).strip()) >= 7 else curr_ym
        clean_open_m = str(upd_seettu_open_ym).strip()[:7] if len(str(upd_seettu_open_ym).strip()) >= 7 else curr_ym

        if m_amt_p is None or m_amt_p < 0 or o_due_p is None or o_due_p < 0:
            st.error("කරුණාකර 0 හෝ ඊට වැඩි වලංගු මුදල් අංක ඇතුළත් කරන්න.")
        else:
            new_sr_df = _clean_seettu_rates_df(pd.concat([
                sr_df,
                pd.DataFrame([{"Effective_Month": clean_eff_m, "Monthly_Seettu_Fee": round(float(m_amt_p), 2)}])
            ], ignore_index=True))

            new_so_df = _clean_seettu_open_df(pd.DataFrame([{
                "Member_ID": "COMMON",
                "Opening_Seettu_Due": round(float(o_due_p), 2),
                "Opening_Seettu_Paid": init_open_paid_sum,
                "As_Of_Month": clean_open_m
            }]))

            with st.spinner("සීට්ටු මුදල Save වෙමින් පවතී..."):
                ok_s, err_s = batch_update_worksheets({
                    "Seettu_Rates": new_sr_df[SEETTU_RATE_COLS],
                    "Seettu_Opening": new_so_df[SEETTU_OPEN_COLS]
                })
            if ok_s:
                st.cache_data.clear()
                st.success(f"✅ එක් සාමාජිකයෙකුගේ මාසික සීට්ටු මුදල රු. {m_amt_p:,.2f} ({clean_eff_m} සිට) ලෙස Update විය!")
                st.rerun()
            else:
                st.error(err_s)

    st.markdown("#### 💵 2. මාසපතා ගෙවන සීට්ටු මුදල් ඇතුළත් කරන්න")
    _, member_only_options, _, label_to_id = member_label_map(clean_m)
    with st.form("common_seettu_payment_form", clear_on_submit=False):
        p1, p2, p3, p4 = st.columns([1.5, 2.2, 1.8, 2.0])
        with p1:
            sp_date = st.date_input("ගෙවූ දිනය (සමිතිය තිබූ දිනය)", value=date.today(), key="dash_sp_date")
        with p2:
            sp_mem_lbl = st.selectbox("ගෙවූ සාමාජිකයා", member_only_options, key="dash_sp_mem")
            sp_mid = label_to_id.get(sp_mem_lbl, clean_m.iloc[0]["Member_ID"])
        with p3:
            sp_amt_raw = st.text_input("ගෙවන සීට්ටු මුදල (රු.)", value=f"{s_info['monthly_fee_per_member']:.2f}", key="dash_sp_amt")
        with p4:
            sp_mode = st.radio("ගෙවූ ක්‍රමය", ["අතේ මුදල්", "බැංකු ගිණුම"], horizontal=True, key="dash_sp_mode")

        sp_note = st.text_input("සටහන (අවශ්‍ය නම්)", placeholder="උදා: මාසික සීට්ටු ගෙවීම", key="dash_sp_note")
        save_sp_pay_btn = st.form_submit_button("✅ සීට්ටු ගෙවීම ඇතුළත් කරන්න", type="primary", use_container_width=True)

    if save_sp_pay_btn:
        sp_amt_val = parse_decimal_amount(sp_amt_raw)
        if sp_amt_val is None or sp_amt_val <= 0:
            st.error("කරුණාකර 0 ට වැඩි වලංගු සීට්ටු මුදලක් ඇතුළත් කරන්න.")
        else:
            ex_tx = load_transactions()[TX_COLS]
            next_id = 1 if ex_tx.empty else int(pd.to_numeric(ex_tx["ID"], errors="coerce").max() or 0) + 1
            new_row = pd.DataFrame([{
                "ID": next_id,
                "Date": str(sp_date),
                "Month_Key": str(sp_date)[:7],
                "Type": "ආදායම",
                "Category": "සීට්ටු මුදල් (ආදායම්)",
                "Member_ID": sp_mid,
                "Custom_Item": "",
                "Description": sp_note.strip() if sp_note.strip() else f"{str(sp_date)[:7]} සීට්ටු මුදල් ගෙවීම",
                "Payment_Mode": sp_mode,
                "Amount": round(float(sp_amt_val), 2)
            }])
            upd_tx = pd.concat([ex_tx, new_row], ignore_index=True)
            upd_tx["Amount"] = pd.to_numeric(upd_tx["Amount"], errors="coerce").fillna(0.00).round(2)
            with st.spinner("සීට්ටු ගෙවීම Save වෙමින් පවතී..."):
                ok_p, err_p = safe_update_worksheet("Transactions", upd_tx)
            if ok_p:
                st.cache_data.clear()
                st.success(f"✅ {sp_mem_lbl} ගේ රු. {sp_amt_val:,.2f} සීට්ටු ගෙවීම ({str(sp_date)[:7]}) සාර්ථකව ඇතුළත් විය!")
                st.rerun()
            else:
                st.error(err_p)

    st.markdown("#### 📋 සාමාජිකයින්ගේ සීට්ටු ගෙවීම් සහ හිඟ ශේෂ ලැයිස්තුව (මේ මාසය + පෙර මාස හිඟ)")
    seettu_table_rows = []
    for idx_t, mrow_t in clean_m.iterrows():
        mid_t = str(mrow_t["Member_ID"]).strip()
        mname_t = str(mrow_t["Name"]).strip()
        m_s = seettu_map.get(mid_t, {"monthly_fee": 0.00, "cum_fee": 0.00, "paid_tot": 0.00, "due": 0.00})
        seettu_table_rows.append({
            "අනු අංකය": idx_t + 1,
            "සාමාජික අංකය": mid_t,
            "සාමාජිකයාගේ නම": mname_t,
            "මාසික සීට්ටු මුදල (රු.)": round(float(m_s.get("monthly_fee", 0.00)), 2),
            "මුළු එකතු විය යුතු මුදල (රු.)": round(float(m_s.get("cum_fee", 0.00)), 2),
            "මුළු ගෙවා ඇති මුදල (රු.)": round(float(m_s.get("paid_tot", 0.00)), 2),
            "මුළු හිඟ සීට්ටු මුදල (රු.)": round(float(m_s.get("due", 0.00)), 2)
        })
    seettu_df = pd.DataFrame(seettu_table_rows)
    st.dataframe(seettu_df, use_container_width=True, hide_index=True, column_config=_decimal_column_config(seettu_df))


def _render_per_member_arrears_breakdown(
    clean_m: pd.DataFrame,
    df: pd.DataFrame,
    split_arrears_df: pd.DataFrame,
    split_open_paid_df: pd.DataFrame,
    selected_split_id: str = "",
    seettu_rates_df: pd.DataFrame = None,
    seettu_open_df: pd.DataFrame = None,
    seettu_excl_df: pd.DataFrame = None
):
    _, item_arrears_list = compute_split_arrears_by_item(
        clean_m, df, split_arrears_df, split_open_paid_df
    )
    curr_ym = str(date.today())[:7]
    seettu_map, seettu_totals = compute_per_member_common_seettu_ledger(clean_m, df, curr_ym, seettu_rates_df, seettu_open_df)
    tot_seettu_due_all = round(float(seettu_totals.get("due", 0.00)), 2)

    st.markdown("#### 👥 සාමාජිකයාගෙන් සාමාජිකයාට හිඟ ශේෂ ලැයිස්තුව (Member-by-Member Arrears)")

    all_item_due_sum = {str(r["Member_ID"]).strip(): 0.00 for _, r in clean_m.iterrows()}
    for it in item_arrears_list:
        pm = it.get("per_member", {})
        for mid in all_item_due_sum.keys():
            d_info = pm.get(mid, {"due": 0.00})
            all_item_due_sum[mid] = round(all_item_due_sum[mid] + float(d_info.get("due", 0.00)), 2)

    active_item = None
    if item_arrears_list:
        if selected_split_id:
            for it in item_arrears_list:
                if str(it["split_id"]).strip() == str(selected_split_id).strip():
                    active_item = it
                    break
        if active_item is None:
            active_item = item_arrears_list[-1]

    act_pm = active_item.get("per_member", {}) if active_item else {}
    act_label = active_item["label"] if active_item else "තෝරාගත් වියදම"

    member_rows = []
    for idx, mrow in clean_m.iterrows():
        mid = str(mrow["Member_ID"]).strip()
        mname = str(mrow["Name"]).strip()
        act_info = act_pm.get(mid, {"share": 0.00, "paid": 0.00, "due": 0.00})
        s_info = seettu_map.get(mid, {"due": 0.00})

        member_rows.append({
            "අනු අංකය": idx + 1,
            "සාමාජික අංකය": mid,
            "සාමාජිකයාගේ නම": mname,
            f"{act_label} — අය කොටස (රු.)": round(float(act_info.get("share", 0.00)), 2),
            f"{act_label} — ගෙවා ඇති මුදල (රු.)": round(float(act_info.get("paid", 0.00)), 2),
            f"{act_label} — වත්මන් හිඟය (රු.)": round(float(act_info.get("due", 0.00)), 2),
            "හිඟ සීට්ටු මුදල (රු.)": round(float(s_info.get("due", 0.00)), 2),
            "සියලු බෙදූ වියදම් හිඟය (රු.)": round(float(all_item_due_sum.get(mid, 0.00)), 2)
        })

    mem_arr_df = pd.DataFrame(member_rows)
    st.caption(
        f"• තෝරාගත් වියදම: **{act_label}** (හිඟය: **රු. {(active_item['total_due'] if active_item else 0.0):,.2f}**) "
        f"| මුළු හිඟ සීට්ටු මුදල: **රු. {tot_seettu_due_all:,.2f}** "
        f"| සියලු බෙදූ වියදම් හිඟය: **රු. {sum(all_item_due_sum.values()):,.2f}**"
    )
    st.dataframe(
        mem_arr_df,
        use_container_width=True,
        hide_index=True,
        column_config=_decimal_column_config(mem_arr_df)
    )


def _edit_split_expense_item(
    target_srow: pd.Series,
    new_date_str: str,
    new_title: str,
    new_cat: str,
    new_total_amt: float,
    new_mode: str,
    new_excluded_str: str = ""
):
    sid = str(target_srow["Split_ID"]).strip()
    src_tx_id = str(target_srow.get("Source_Tx_ID", "")).strip()
    is_opening = str(target_srow.get("Is_Opening", "NO")).strip().upper()

    cur_sp = load_split_arrears()
    if cur_sp.empty or sid not in set(cur_sp["Split_ID"].astype(str).str.strip()):
        new_sp_row = pd.DataFrame([{
            "Split_ID": sid,
            "Date": new_date_str,
            "Title": new_title,
            "Category": new_cat,
            "Total_Amount": round(float(new_total_amt), 2),
            "Is_Opening": is_opening,
            "Source_Tx_ID": src_tx_id,
            "Excluded_Members": new_excluded_str
        }])
        upd_sp = pd.concat([cur_sp, new_sp_row], ignore_index=True)[SPLIT_ARREARS_COLS]
    else:
        upd_sp = cur_sp.copy()
        if "Excluded_Members" not in upd_sp.columns:
            upd_sp["Excluded_Members"] = ""
        mask_sp = upd_sp["Split_ID"].astype(str).str.strip() == sid
        upd_sp.loc[mask_sp, "Date"] = new_date_str
        upd_sp.loc[mask_sp, "Title"] = new_title
        upd_sp.loc[mask_sp, "Category"] = new_cat
        upd_sp.loc[mask_sp, "Total_Amount"] = round(float(new_total_amt), 2)
        upd_sp.loc[mask_sp, "Excluded_Members"] = new_excluded_str
        upd_sp = upd_sp[SPLIT_ARREARS_COLS]

    sheets_to_save = {"Split_Arrears": upd_sp}

    if src_tx_id:
        cur_tx = load_transactions()[TX_COLS].copy()
        if not cur_tx.empty:
            tx_num_series = pd.to_numeric(cur_tx["ID"], errors="coerce")
            try:
                src_num = int(float(src_tx_id))
                m_tx = tx_num_series == src_num
                if m_tx.any():
                    upd_sp.loc[upd_sp["Split_ID"].astype(str).str.strip() == sid, "Source_Tx_ID"] = str(src_num)
                    cur_tx.loc[m_tx, "Date"] = new_date_str
                    cur_tx.loc[m_tx, "Month_Key"] = new_date_str[:7]
                    cur_tx.loc[m_tx, "Category"] = new_cat
                    cur_tx.loc[m_tx, "Custom_Item"] = new_title if new_cat == "වෙනත් (Other)" else ""
                    cur_tx.loc[m_tx, "Description"] = new_title
                    if new_mode:
                        cur_tx.loc[m_tx, "Payment_Mode"] = new_mode
                    cur_tx.loc[m_tx, "Amount"] = round(float(new_total_amt), 2)
                    cur_tx["Amount"] = pd.to_numeric(cur_tx["Amount"], errors="coerce").fillna(0.00).round(2)
                    sheets_to_save["Transactions"] = cur_tx[TX_COLS]
            except Exception:
                pass

    return batch_update_worksheets(sheets_to_save)


def _delete_single_split_item(target_srow: pd.Series):
    sid = str(target_srow["Split_ID"]).strip()
    src_tx_id = str(target_srow.get("Source_Tx_ID", "")).strip()

    cur_sp = load_split_arrears()
    if not cur_sp.empty:
        upd_sp = cur_sp[cur_sp["Split_ID"].astype(str).str.strip() != sid].copy()[SPLIT_ARREARS_COLS]
    else:
        upd_sp = pd.DataFrame(columns=SPLIT_ARREARS_COLS)

    cur_op = load_split_opening_paid()
    if not cur_op.empty:
        upd_op = cur_op[cur_op["Split_ID"].astype(str).str.strip() != sid].copy()[SPLIT_OPEN_PAID_COLS]
    else:
        upd_op = pd.DataFrame(columns=SPLIT_OPEN_PAID_COLS)

    cur_tx = load_transactions()[TX_COLS].copy()
    if not cur_tx.empty:
        drop_mask = _split_recovery_mask_series(cur_tx, [sid])
        if src_tx_id:
            tx_num_series = pd.to_numeric(cur_tx["ID"], errors="coerce")
            try:
                src_num = int(float(src_tx_id))
                drop_mask = drop_mask | (tx_num_series == src_num)
            except Exception:
                pass
        upd_tx = cur_tx[~drop_mask].copy()[TX_COLS]
    else:
        upd_tx = pd.DataFrame(columns=TX_COLS)

    return batch_update_worksheets({
        "Split_Arrears": upd_sp,
        "Split_Opening_Paid": upd_op,
        "Transactions": upd_tx
    })


def _delete_all_split_items(unified_splits_df: pd.DataFrame):
    all_sids = list(unified_splits_df["Split_ID"].astype(str).str.strip()) if not unified_splits_df.empty else []
    src_tx_ids = set()
    if not unified_splits_df.empty and "Source_Tx_ID" in unified_splits_df.columns:
        for val in unified_splits_df["Source_Tx_ID"]:
            s_val = str(val).strip()
            if s_val:
                try:
                    src_tx_ids.add(int(float(s_val)))
                except Exception:
                    pass

    empty_sp = pd.DataFrame(columns=SPLIT_ARREARS_COLS)
    empty_op = pd.DataFrame(columns=SPLIT_OPEN_PAID_COLS)

    cur_tx = load_transactions()[TX_COLS].copy()
    if not cur_tx.empty:
        drop_mask = _split_recovery_mask_series(cur_tx, all_sids)
        if src_tx_ids:
            tx_num_series = pd.to_numeric(cur_tx["ID"], errors="coerce")
            drop_mask = drop_mask | tx_num_series.isin(src_tx_ids)
        upd_tx = cur_tx[~drop_mask].copy()[TX_COLS]
    else:
        upd_tx = pd.DataFrame(columns=TX_COLS)

    return batch_update_worksheets({
        "Split_Arrears": empty_sp,
        "Split_Opening_Paid": empty_op,
        "Transactions": upd_tx
    })


def show_expense_split_and_recovery_tab(
    members_df: pd.DataFrame,
    df: pd.DataFrame,
    split_arrears_df: pd.DataFrame,
    split_open_paid_df: pd.DataFrame,
    seettu_rates_df: pd.DataFrame = None,
    seettu_open_df: pd.DataFrame = None,
    seettu_excl_df: pd.DataFrame = None
):
    clean_m = _clean_members_df(members_df)
    if clean_m.empty:
        clean_m = _default_members_df()

    _render_common_seettu_dashboard_and_entry(clean_m, df, seettu_rates_df, seettu_open_df)
    st.divider()

    _, member_only_options, id_to_label, label_to_id = member_label_map(clean_m)
    member_count = len(clean_m)

    st.subheader("🧾 වියදම් සමානව බෙදීම & සාමාජික මුදල් ගිණුම් පෝරමය")
    st.info(
        f"• සමිතියෙන් ගෙවූ වියදමක් / **පරිත්‍යාගයක්** හෝ **අවුරුද්ද මැදදී දැනටමත් තියෙන හිඟ වියදමක්** ඇතුළත් කරන විට, **බෙදීමෙන් බැහැර කළ යුතු සාමාජිකයින්** තෝරා ඉතිරි සාමාජිකයින් අතර මුදල සමානව බෙදන්න පුළුවන්.\n"
        "• එම වියදමේ නමින්ම **Balance Sheet** එකේ වෙනම හිඟ line එකක් සෑදෙන අතර, **සාමාජිකයාගෙන් සාමාජිකයාට** හිඟ ශේෂයන් පහළින් පෙන්වයි."
    )

    col_add_new, col_add_open = st.columns(2)
    exp_cat_choices = [c for c in EXPENSE_CATEGORIES if c not in ("ණය නිලධාරියාට ණය මුදල් දීම", "සීට්ටු මුදල් ගෙවීම")]

    with col_add_new:
        with st.expander("➕ 1. නව සමිති වියදමක් / පරිත්‍යාගයක් ඇතුළත් කර බෙදන්න"):
            with st.form("quick_split_expense_form", clear_on_submit=False):
                q_date = st.date_input("වියදම් දිනය (සමිතිය තිබූ දිනය)", value=date.today(), key="q_split_date")
                q_cat = st.selectbox("වියදම් කාණ්ඩය", exp_cat_choices, key="q_split_cat")
                q_title = st.text_input(
                    "Balance Sheet & Summary Sheet වල පෙනෙන නම (හිස්ව තැබුවොත් කාණ්ඩයේ නම ගනී)",
                    value="",
                    key="q_split_title"
                )
                q_amt_raw = st.text_input("සමිතියෙන් ගෙවූ මුළු වියදම (රු.)", value="0.00", key="q_split_amt")
                q_excl_lbls = st.multiselect(
                    "🚫 මුදල බෙදීමෙන් බැහැර කළ යුතු සාමාජිකයින් (මෙම අයගෙන් අය නොකෙරේ)",
                    member_only_options,
                    default=[],
                    key="q_split_excl"
                )
                q_mode = st.radio("ගෙවූ ක්‍රමය", ["අතේ මුදල්", "බැංකු ගිණුම"], horizontal=True, key="q_split_mode")
                q_sub = st.form_submit_button("✅ වියදම Save කර සාමාජික ගිණුම Open කරන්න", type="primary", use_container_width=True)

            if q_sub:
                q_amt = parse_decimal_amount(q_amt_raw)
                title_clean = q_title.strip() if q_title.strip() else q_cat
                excl_ids = [
                    mid for mid in (_extract_mid_from_option(x, label_to_id) for x in q_excl_lbls)
                    if mid
                ]
                elig_cnt = max(1, member_count - len(set(excl_ids)))
                if len(set(excl_ids)) >= member_count:
                    st.error("සියලුම සාමාජිකයින් බැහැර කළ නොහැක — අවම වශයෙන් එක් සාමාජිකයෙකුවත් බෙදීමට සිටිය යුතුයි.")
                elif q_amt is None or q_amt <= 0:
                    st.error("කරුණාකර 0 ට වැඩි වලංගු මුදලක් ඇතුළත් කරන්න.")
                else:
                    ex_tx = load_transactions()[TX_COLS]
                    new_exp_id = 1 if ex_tx.empty else int(pd.to_numeric(ex_tx["ID"], errors="coerce").max() or 0) + 1
                    split_id_str = f"SP_{new_exp_id}"
                    excl_formatted_str = _format_excluded_ids(excl_ids)

                    new_exp_row = pd.DataFrame([{
                        "ID": new_exp_id,
                        "Date": str(q_date),
                        "Month_Key": str(q_date)[:7],
                        "Type": "වියදම",
                        "Category": q_cat,
                        "Member_ID": "අදාළ නොවේ (N/A)",
                        "Custom_Item": title_clean if q_cat == "වෙනත් (Other)" else "",
                        "Description": title_clean,
                        "Payment_Mode": q_mode,
                        "Amount": round(float(q_amt), 2)
                    }])
                    upd_tx = pd.concat([ex_tx, new_exp_row], ignore_index=True)
                    upd_tx["Amount"] = pd.to_numeric(upd_tx["Amount"], errors="coerce").fillna(0.00).round(2)

                    cur_sp = load_split_arrears()
                    new_sp_row = pd.DataFrame([{
                        "Split_ID": split_id_str,
                        "Date": str(q_date),
                        "Title": title_clean,
                        "Category": q_cat,
                        "Total_Amount": round(float(q_amt), 2),
                        "Is_Opening": "NO",
                        "Source_Tx_ID": str(new_exp_id),
                        "Excluded_Members": excl_formatted_str
                    }])
                    upd_sp = pd.concat([cur_sp, new_sp_row], ignore_index=True)[SPLIT_ARREARS_COLS]

                    with st.spinner("Google Sheet එකට Save වෙමින් පවතී..."):
                        ok_q, err_q = batch_update_worksheets({
                            "Transactions": upd_tx,
                            "Split_Arrears": upd_sp
                        })
                    if ok_q:
                        st.cache_data.clear()
                        st.session_state["active_split_id"] = split_id_str
                        st.success(f"✅ '{title_clean}' Save විය! සාමාජිකයින් {elig_cnt} දෙනාට සමානව බෙදා ඇත.")
                        st.rerun()
                    else:
                        st.error(err_q)

    with col_add_open:
        with st.expander("📌 2. අවුරුද්ද මැදදී දැනටමත් තියෙන හිඟ වියදමක් ඇතුළත් කරන්න"):
            st.caption("• මීට පෙර ගෙවා ඇති වියදමක දැනට තියෙන හිඟය ඇතුළත් කිරීමට මෙය භාවිතා කරන්න (මුදල් පොතේ නැවත වියදමක් ලෙස අඩු නොවේ).")
            with st.form("opening_split_arrears_form", clear_on_submit=False):
                op_date = st.date_input("අදාළ දිනය", value=date.today(), key="op_split_date")
                op_cat = st.selectbox("වියදම් කාණ්ඩය", exp_cat_choices, key="op_split_cat")
                op_title = st.text_input(
                    "හිඟ වියදමේ නම (Balance Sheet & Summary Sheet වලට)",
                    placeholder="උදා: පරිත්‍යාගය / මරණාධාර",
                    key="op_split_title"
                )
                op_amt_raw = st.text_input("මුළු වියදම (රු.)", value="0.00", key="op_split_amt")
                op_excl_lbls = st.multiselect(
                    "🚫 මුදල බෙදීමෙන් බැහැර කළ යුතු සාමාජිකයින්",
                    member_only_options,
                    default=[],
                    key="op_split_excl"
                )
                op_sub = st.form_submit_button("📥 හිඟ වියදම ඇතුළත් කර සාමාජික ගිණුම Open කරන්න", type="primary", use_container_width=True)

            if op_sub:
                op_amt = parse_decimal_amount(op_amt_raw)
                op_title_clean = op_title.strip() if op_title.strip() else op_cat
                op_excl_ids = [
                    mid for mid in (_extract_mid_from_option(x, label_to_id) for x in op_excl_lbls)
                    if mid
                ]
                if len(set(op_excl_ids)) >= member_count:
                    st.error("සියලුම සාමාජිකයින් බැහැර කළ නොහැක — අවම වශයෙන් එක් සාමාජිකයෙකුවත් බෙදීමට සිටිය යුතුයි.")
                elif op_amt is None or op_amt <= 0:
                    st.error("කරුණාකර 0 ට වැඩි වලංගු මුළු වියදම් මුදලක් ඇතුළත් කරන්න.")
                else:
                    cur_sp = load_split_arrears()
                    op_sid = f"OPEN_{int(time.time())}"
                    new_op_row = pd.DataFrame([{
                        "Split_ID": op_sid,
                        "Date": str(op_date),
                        "Title": op_title_clean,
                        "Category": op_cat,
                        "Total_Amount": round(float(op_amt), 2),
                        "Is_Opening": "YES",
                        "Source_Tx_ID": "",
                        "Excluded_Members": _format_excluded_ids(op_excl_ids)
                    }])
                    upd_sp = pd.concat([cur_sp, new_op_row], ignore_index=True)[SPLIT_ARREARS_COLS]
                    with st.spinner("Google Sheet එකට Save වෙමින් පවතී..."):
                        ok_op, err_op = safe_update_worksheet("Split_Arrears", upd_sp)
                    if ok_op:
                        st.cache_data.clear()
                        st.session_state["active_split_id"] = op_sid
                        st.success(f"✅ පෙර හිඟ වියදම '{op_title_clean}' ඇතුළත් විය!")
                        st.rerun()
                    else:
                        st.error(err_op)

    unified_splits = get_unified_split_items(df, split_arrears_df)
    if unified_splits.empty:
        _render_per_member_arrears_breakdown(
            clean_m, df, split_arrears_df, split_open_paid_df,
            selected_split_id="", seettu_rates_df=seettu_rates_df,
            seettu_open_df=seettu_open_df, seettu_excl_df=seettu_excl_df
        )
        return

    split_labels = []
    label_to_sid = {}
    for _, srow in unified_splits.iterrows():
        sid = str(srow["Split_ID"])
        badge = " [හිඟ]" if srow["Is_Opening"] else ""
        lbl = f"{srow['Title']}{badge} (රු. {fmt_dec(srow['Total_Amount'])})"
        split_labels.append(lbl)
        label_to_sid[lbl] = sid

    pref_sid = str(st.session_state.get("active_split_id", "")).strip()
    if pref_sid and pref_sid in set(unified_splits["Split_ID"].astype(str)):
        chosen_sid = pref_sid
    else:
        chosen_sid = str(unified_splits.iloc[-1]["Split_ID"]).strip()

    if len(split_labels) > 1:
        default_lbl_idx = 0
        for idx_l, lbl_l in enumerate(split_labels):
            if label_to_sid[lbl_l] == chosen_sid:
                default_lbl_idx = idx_l
                break
        picked_lbl = st.radio(
            "පවතින වියදම් අතරින් බලන එක:",
            split_labels,
            index=default_lbl_idx,
            horizontal=True,
            key="active_split_radio_bar"
        )
        chosen_sid = label_to_sid[picked_lbl]
        st.session_state["active_split_id"] = chosen_sid

    s_info = unified_splits[unified_splits["Split_ID"] == chosen_sid].iloc[0]
    total_exp_amt = round(float(s_info["Total_Amount"]), 2)
    exp_title = str(s_info["Title"]).strip()
    exp_cat_name = str(s_info["Category"]).strip()
    src_tx_id = str(s_info.get("Source_Tx_ID", "")).strip()
    excl_set_active = _parse_excluded_ids(s_info.get("Excluded_Members", ""))

    share_map_active, elig_count_active = _get_split_share_map(clean_m, total_exp_amt, excl_set_active)
    elig_share_display = round(total_exp_amt / max(1, elig_count_active), 2) if elig_count_active > 0 else 0.00

    rec_df = _get_split_recoveries_for_id(df, chosen_sid, src_tx_id)
    open_paid_sub = split_open_paid_df[split_open_paid_df["Split_ID"] == chosen_sid] if not split_open_paid_df.empty else pd.DataFrame()

    open_paid_map = {}
    if not open_paid_sub.empty:
        for _, porow in open_paid_sub.iterrows():
            open_paid_map[str(porow["Member_ID"]).strip()] = round(float(porow["Opening_Paid"]), 2)

    tot_open_paid_all = round(sum(open_paid_map.values()), 2)
    tot_tx_paid_all = round(float(rec_df["Amount"].sum()), 2) if not rec_df.empty else 0.00
    remaining_to_collect = round(max(0.00, total_exp_amt - tot_open_paid_all - tot_tx_paid_all), 2)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("මුළු වියදම", f"රු. {total_exp_amt:,.2f}")
    k2.metric("බෙදන සාමාජිකයින්", f"{elig_count_active} / {member_count}")
    k3.metric("බෙදන සාමාජිකයෙකුගේ කොටස", f"රු. {elig_share_display:,.2f}")
    k4.metric("තව එකතු විය යුතු හිඟ ශේෂය", f"රු. {remaining_to_collect:,.2f}")

    if excl_set_active:
        excl_names_str = ", ".join([id_to_label.get(x, x) for x in sorted(excl_set_active)])
        st.caption(f"🚫 **බැහැර කළ සාමාජිකයින් ({len(excl_set_active)} දෙනා — රු. 0.00):** {excl_names_str}")

    st.markdown(f"#### 📖 සාමාජික මුදල් ගිණුම් පෝරමය — **{exp_title}**")
    st.caption("• සමිතිය තිබුණු දිනය (`ගෙවීම් සටහන් දිනය`) තෝරා පසුගිය මාසයක වුවද ගෙවීම් Enter කරන්න පුළුවන්.")

    with st.form(f"member_split_recovery_form_{chosen_sid}", clear_on_submit=False):
        fc1, fc2 = st.columns([2, 3])
        with fc1:
            rec_date = st.date_input("ගෙවීම් සටහන් දිනය (සමිතිය තිබූ දිනය)", value=date.today(), key=f"rec_date_{chosen_sid}")
        with fc2:
            rec_mode = st.radio("ගෙවීම් ක්‍රමය", ["අතේ මුදල්", "බැංකු ගිණුම"], horizontal=True, key=f"rec_mode_{chosen_sid}")

        gh1, gh2, gh3, gh4, gh5, gh6 = st.columns([0.9, 2.5, 1.3, 1.5, 1.3, 1.5])
        gh1.markdown("**අංකය**")
        gh2.markdown("**සාමාජිකයාගේ නම**")
        gh3.markdown("**අය කොටස**")
        gh4.markdown("**පෙර ගෙවූ (Opening)**")
        gh5.markdown("**පද්ධතියෙන් ගෙවූ**")
        gh6.markdown("**අද ගෙවන මුදල**")

        member_pay_inputs = []
        for _, mrow in clean_m.iterrows():
            mid = str(mrow["Member_ID"]).strip()
            mname = str(mrow["Name"]).strip()
            m_share = share_map_active.get(mid, 0.00)
            is_excl_m = mid in excl_set_active

            cur_open_p = open_paid_map.get(mid, 0.00)
            prev_tx_p = 0.00
            if not rec_df.empty:
                prev_tx_p = round(float(rec_df[rec_df["Member_ID"].astype(str).str.strip() == mid]["Amount"].sum()), 2)

            c1, c2, c3, c4, c5, c6 = st.columns([0.9, 2.5, 1.3, 1.5, 1.3, 1.5])
            with c1:
                st.text(mid)
            with c2:
                st.text(f"{mname} (බැහැරයි)" if is_excl_m else mname)
            with c3:
                st.text(f"{m_share:.2f}")
            with c4:
                op_p_txt = st.text_input(
                    f"පෙර ගෙවූ {mid}",
                    value=f"{cur_open_p:.2f}",
                    key=f"split_open_p_{chosen_sid}_{mid}",
                    label_visibility="collapsed"
                )
            with c5:
                st.text(f"{prev_tx_p:.2f}")
            with c6:
                pay_txt = st.text_input(
                    f"අද ගෙවන {mid}",
                    value="0.00",
                    key=f"split_pay_{chosen_sid}_{mid}",
                    label_visibility="collapsed"
                )
            member_pay_inputs.append((mid, mname, op_p_txt, pay_txt))

        save_split_btn = st.form_submit_button(
            "💾 සාමාජික ගෙවීම් & පෙර ගෙවූ ශේෂ Save කරන්න",
            type="primary",
            use_container_width=True
        )

    if save_split_btn:
        new_rec_rows = []
        new_open_paid_rows = []
        bad_pay_members = []

        base_tx_df = load_transactions()[TX_COLS]
        next_tx_id = 1 if base_tx_df.empty else int(pd.to_numeric(base_tx_df["ID"], errors="coerce").max() or 0) + 1

        if exp_cat_name == "මරණාධාර ගෙවීම්":
            recovery_cat = "මරණාධාර එකතු කිරීම්"
            recovery_custom = ""
        else:
            recovery_cat = "වෙනත් (Other)"
            recovery_custom = exp_title

        for mid, mname, op_raw, p_raw in member_pay_inputs:
            op_val = parse_decimal_amount(op_raw)
            p_val = parse_decimal_amount(p_raw)
            if op_val is None or op_val < 0 or p_val is None or p_val < 0:
                bad_pay_members.append(f"{mid} ({mname})")
                continue
            if op_val > 0:
                new_open_paid_rows.append({
                    "Split_ID": chosen_sid,
                    "Member_ID": mid,
                    "Opening_Paid": round(float(op_val), 2)
                })
            if p_val > 0:
                new_rec_rows.append({
                    "ID": next_tx_id,
                    "Date": str(rec_date),
                    "Month_Key": str(rec_date)[:7],
                    "Type": "ආදායම",
                    "Category": recovery_cat,
                    "Member_ID": mid,
                    "Custom_Item": recovery_custom,
                    "Description": f"{SPLIT_RECOVERY_TAG}{chosen_sid}] {exp_title} සාමාජික ගෙවීම",
                    "Payment_Mode": rec_mode,
                    "Amount": round(float(p_val), 2)
                })
                next_tx_id += 1

        if bad_pay_members:
            st.error("පහත සාමාජිකයින්ගේ මුදල් වලංගු නැහැ: " + ", ".join(bad_pay_members))
        else:
            existing_op_df = load_split_opening_paid()
            if not existing_op_df.empty:
                existing_op_df = existing_op_df[existing_op_df["Split_ID"] != chosen_sid].copy()
            upd_op_df = pd.concat([existing_op_df, pd.DataFrame(new_open_paid_rows)], ignore_index=True)
            if upd_op_df.empty:
                upd_op_df = pd.DataFrame(columns=SPLIT_OPEN_PAID_COLS)
            else:
                upd_op_df = upd_op_df[SPLIT_OPEN_PAID_COLS]

            sheets_payload = {"Split_Opening_Paid": upd_op_df}
            if new_rec_rows:
                final_tx_df = pd.concat([base_tx_df, pd.DataFrame(new_rec_rows)], ignore_index=True)
                final_tx_df["Amount"] = pd.to_numeric(final_tx_df["Amount"], errors="coerce").fillna(0.00).round(2)
                sheets_payload["Transactions"] = final_tx_df

            with st.spinner("Google Sheet එකට Save වෙමින් පවතී..."):
                ok_r, err_r = batch_update_worksheets(sheets_payload)
            if ok_r:
                st.cache_data.clear()
                st.success("✅ සාමාජික ගෙවීම් සහ හිඟ ශේෂ සාර්ථකව Save විය! Balance Sheet සහ Summary Sheet යාවත්කාලීන වේ.")
                st.rerun()
            else:
                st.error(err_r)

    st.divider()
    _render_per_member_arrears_breakdown(
        clean_m, df, split_arrears_df, split_open_paid_df,
        selected_split_id=chosen_sid, seettu_rates_df=seettu_rates_df,
        seettu_open_df=seettu_open_df, seettu_excl_df=seettu_excl_df
    )

    st.divider()
    st.markdown("#### ✏️ වියදම Edit කිරීම (නම / මුදල / දිනය / කාණ්ඩය / බැහැර කළ සාමාජිකයින් වෙනස් කරන්න)")

    edit_split_map = {}
    edit_split_opts = []
    for _, srow in unified_splits.iterrows():
        lbl_e = f"{srow['Title']} ({srow['Date']} — රු. {fmt_dec(srow['Total_Amount'])})"
        edit_split_opts.append(lbl_e)
        edit_split_map[lbl_e] = srow

    default_edit_idx = 0
    for idx_e, lbl_e in enumerate(edit_split_opts):
        if str(edit_split_map[lbl_e]["Split_ID"]).strip() == chosen_sid:
            default_edit_idx = idx_e
            break

    sel_edit_lbl = st.selectbox(
        "Edit කිරීමට අවශ්‍ය වියදම තෝරන්න",
        edit_split_opts,
        index=default_edit_idx,
        key="edit_split_item_selector"
    )
    target_edit_srow = edit_split_map[sel_edit_lbl]
    edit_sid_val = str(target_edit_srow["Split_ID"]).strip()

    cur_e_date = _parse_date_safe(target_edit_srow.get("Date", str(date.today())))
    cur_e_cat = str(target_edit_srow.get("Category", exp_cat_choices[0])).strip()
    e_cat_list = list(exp_cat_choices)
    if cur_e_cat not in e_cat_list:
        e_cat_list.append(cur_e_cat)
    cur_e_cat_idx = e_cat_list.index(cur_e_cat) if cur_e_cat in e_cat_list else 0

    cur_e_title = str(target_edit_srow.get("Title", "")).strip()
    cur_e_amt_str = fmt_dec(target_edit_srow.get("Total_Amount", 0.00))
    cur_excl_ids = _parse_excluded_ids(target_edit_srow.get("Excluded_Members", ""))
    cur_excl_default_lbls = [id_to_label[x] for x in sorted(cur_excl_ids) if id_to_label.get(x) in member_only_options]

    cur_e_mode = "අතේ මුදල්"
    src_tx_for_edit = str(target_edit_srow.get("Source_Tx_ID", "")).strip()
    if src_tx_for_edit and not df.empty:
        tx_num_col = pd.to_numeric(df["ID"], errors="coerce")
        try:
            m_tx_row = df[tx_num_col == int(float(src_tx_for_edit))]
            if not m_tx_row.empty:
                pm_val = str(m_tx_row.iloc[0].get("Payment_Mode", "අතේ මුදල්")).strip()
                if pm_val in ("අතේ මුදල්", "බැංකු ගිණුම"):
                    cur_e_mode = pm_val
        except Exception:
            pass

    with st.form(f"edit_split_expense_form_{edit_sid_val}", clear_on_submit=False):
        ec_a, ec_b, ec_c = st.columns([1.6, 2.0, 2.4])
        with ec_a:
            ed_date = st.date_input("වියදම් දිනය", value=cur_e_date, key=f"ed_sp_date_{edit_sid_val}")
        with ec_b:
            ed_cat = st.selectbox("වියදම් කාණ්ඩය", e_cat_list, index=cur_e_cat_idx, key=f"ed_sp_cat_{edit_sid_val}")
        with ec_c:
            ed_title = st.text_input("වියදමේ නම (Balance Sheet & Summary Sheet තීරුවට)", value=cur_e_title, key=f"ed_sp_title_{edit_sid_val}")

        ec_d, ec_e = st.columns([2.0, 2.5])
        with ec_d:
            ed_amt_raw = st.text_input("මුළු වියදම (රු.)", value=cur_e_amt_str, key=f"ed_sp_amt_{edit_sid_val}")
        with ec_e:
            ed_mode = st.radio(
                "ගෙවූ ක්‍රමය",
                ["අතේ මුදල්", "බැංකු ගිණුම"],
                index=0 if cur_e_mode == "අතේ මුදල්" else 1,
                horizontal=True,
                key=f"ed_sp_mode_{edit_sid_val}"
            )

        ed_excl_lbls = st.multiselect(
            "🚫 මුදල බෙදීමෙන් බැහැර කළ යුතු සාමාජිකයින්",
            member_only_options,
            default=cur_excl_default_lbls,
            key=f"ed_sp_excl_{edit_sid_val}"
        )

        edit_sp_submit_btn = st.form_submit_button(
            "💾 වියදම Edit කර Save කරන්න (Edit Expense)",
            type="primary",
            use_container_width=True
        )

    if edit_sp_submit_btn:
        ed_amt_val = parse_decimal_amount(ed_amt_raw)
        ed_title_clean = ed_title.strip() if ed_title.strip() else ed_cat
        ed_excl_ids = [
            mid for mid in (_extract_mid_from_option(x, label_to_id) for x in ed_excl_lbls)
            if mid
        ]
        if len(set(ed_excl_ids)) >= member_count:
            st.error("සියලුම සාමාජිකයින් බැහැර කළ නොහැක — අවම වශයෙන් එක් සාමාජිකයෙකුවත් බෙදීමට සිටිය යුතුයි.")
        elif ed_amt_val is None or ed_amt_val <= 0:
            st.error("කරුණාකර 0 ට වැඩි වලංගු මුළු වියදම් මුදලක් ඇතුළත් කරන්න.")
        else:
            with st.spinner("වියදම Edit වෙමින් පවතී..."):
                ok_ed, err_ed = _edit_split_expense_item(
                    target_edit_srow,
                    str(ed_date),
                    ed_title_clean,
                    ed_cat,
                    ed_amt_val,
                    ed_mode,
                    _format_excluded_ids(ed_excl_ids)
                )
            if ok_ed:
                st.cache_data.clear()
                st.session_state["active_split_id"] = edit_sid_val
                st.success(f"✅ '{ed_title_clean}' (රු. {ed_amt_val:,.2f}) සාර්ථකව Edit/Update කරන ලදී!")
                st.rerun()
            else:
                st.error(err_ed)

    st.divider()
    st.markdown("#### 🗑️ වියදම් Delete කිරීම (එකක් හෝ සියල්ල All Delete)")

    del_col_one, del_col_all = st.columns(2)

    with del_col_one:
        st.markdown("**1. තෝරාගත් එක් වියදමක් Delete කරන්න**")
        one_del_map = {}
        one_del_opts = []
        for _, srow in unified_splits.iterrows():
            lbl_d = f"{srow['Title']} ({srow['Date']} — රු. {fmt_dec(srow['Total_Amount'])})"
            one_del_opts.append(lbl_d)
            one_del_map[lbl_d] = srow

        sel_one_del = st.selectbox("Delete කරන වියදම", one_del_opts, key="delete_single_split_sel")
        chk_one_del = st.checkbox("තෝරාගත් මෙම වියදම Delete කරන බව තහවුරු කරන්න", key="chk_delete_single_split")
        if st.button("🗑️ තෝරාගත් වියදම Delete කරන්න", key="btn_delete_single_split"):
            if not chk_one_del:
                st.error("කරුණාකර තහවුරු කිරීමේ checkbox එක tick කරන්න.")
            else:
                with st.spinner("වියදම Delete වෙමින් පවතී..."):
                    ok_d1, err_d1 = _delete_single_split_item(one_del_map[sel_one_del])
                if ok_d1:
                    st.cache_data.clear()
                    st.session_state.pop("active_split_id", None)
                    st.success("✅ තෝරාගත් වියදම සාර්ථකව Delete කරන ලදී!")
                    st.rerun()
                else:
                    st.error(err_d1)

    with del_col_all:
        st.markdown("**2. සියලුම වියදම් එකවර Delete කරන්න (All Delete)**")
        st.caption(f"• දැනට ඇති සියලුම බෙදූ/හිඟ වියදම් ({len(unified_splits)} ක්) සහ ඒවාට අදාළ සාමාජික ගෙවීම් මැකේ.")
        chk_all_del = st.checkbox("සියලුම වියදම් (All) Delete කරන බව තහවුරු කරන්න", key="chk_delete_all_splits")
        if st.button("🔥 සියලුම වියදම් Delete කරන්න (All Delete)", type="secondary", key="btn_delete_all_splits"):
            if not chk_all_del:
                st.error("All Delete කිරීමට පෙර තහවුරු කිරීමේ checkbox එක tick කරන්න.")
            else:
                with st.spinner("සියලුම වියදම් Delete වෙමින් පවතී..."):
                    ok_da, err_da = _delete_all_split_items(unified_splits)
                if ok_da:
                    st.cache_data.clear()
                    st.session_state.pop("active_split_id", None)
                    st.success("✅ සියලුම වියදම් (All) සාර්ථකව Delete කරන ලදී!")
                    st.rerun()
                else:
                    st.error(err_da)


def show_collection_summary_a4_sheet(
    members_df: pd.DataFrame,
    df: pd.DataFrame,
    fee_rates_df: pd.DataFrame,
    target_ym: str,
    split_arrears_df: pd.DataFrame,
    split_open_paid_df: pd.DataFrame,
    key_prefix: str = "a4_sum",
    seettu_rates_df: pd.DataFrame = None,
    seettu_open_df: pd.DataFrame = None,
    seettu_excl_df: pd.DataFrame = None
):
    clean_m = _clean_members_df(members_df)
    if clean_m.empty:
        clean_m = _default_members_df()

    ledger_df = build_monthly_member_ledger_df(
        clean_m, df, target_ym, fee_rates_df, split_arrears_df, split_open_paid_df,
        seettu_rates_df, seettu_open_df, seettu_excl_df
    )
    prev_ym = previous_month_ym(target_ym)
    c_prev = f"{prev_ym} වන විට තිබෙන සාමාජික මුදල"
    c_targ = f"{target_ym} මාසයේ තිබිය යුතු මුළු සාමාජික මුදල"
    c_paid = "සාමාජිකයින් ගෙවන ලද මුදල"

    month_end_str = f"{target_ym}-31"
    tx_sub = df[df["Date_Str"] <= month_end_str].copy() if not df.empty else pd.DataFrame(columns=TX_COLS + ["Date_Str"])

    unified_splits = get_unified_split_items(tx_sub, split_arrears_df)
    if not unified_splits.empty:
        unified_splits = unified_splits[unified_splits["Date"] <= month_end_str].reset_index(drop=True)

    dynamic_cols_meta = []
    for _, srow in unified_splits.iterrows():
        sid = str(srow["Split_ID"]).strip()
        src_tx_id = str(srow.get("Source_Tx_ID", "")).strip()
        title = str(srow["Title"]).strip()
        share_map_col, _ = _get_split_share_map(clean_m, float(srow["Total_Amount"]), srow.get("Excluded_Members", ""))

        open_p_sub = split_open_paid_df[split_open_paid_df["Split_ID"] == sid] if not split_open_paid_df.empty else pd.DataFrame()
        open_p_by_m = {}
        if not open_p_sub.empty:
            for _, por in open_p_sub.iterrows():
                open_p_by_m[str(por["Member_ID"]).strip()] = round(float(por["Opening_Paid"]), 2)

        rec_sub = _get_split_recoveries_for_id(tx_sub, sid, src_tx_id)
        prior_tx_by_m = {}
        curr_month_paid_by_m = {}
        if not rec_sub.empty:
            for mid_k, grp in rec_sub.groupby(rec_sub["Member_ID"].astype(str).str.strip()):
                prior_tx_by_m[mid_k] = round(float(grp[grp["Month_Key"] < target_ym]["Amount"].sum()), 2)
                curr_month_paid_by_m[mid_k] = round(float(grp[grp["Month_Key"] == target_ym]["Amount"].sum()), 2)

        member_due_map = {}
        member_paid_map = {}
        for _, mrow in clean_m.iterrows():
            mid = str(mrow["Member_ID"]).strip()
            share_each = share_map_col.get(mid, 0.00)
            paid_before = open_p_by_m.get(mid, 0.00) + prior_tx_by_m.get(mid, 0.00)
            paid_now = curr_month_paid_by_m.get(mid, 0.00)
            rem_due = round(max(0.00, share_each - paid_before - paid_now), 2)
            member_due_map[mid] = -rem_due if rem_due > 0 else 0.00
            member_paid_map[mid] = paid_now

        dynamic_cols_meta.append({
            "sid": sid,
            "title": title,
            "due_map": member_due_map,
            "paid_map": member_paid_map,
            "tot_due": 0.00,
            "tot_paid": 0.00
        })

    seettu_map_a4, _ = compute_per_member_common_seettu_ledger(clean_m, df, target_ym, seettu_rates_df, seettu_open_df)

    st.markdown("#### 📋 මාසික එකතු කිරීමේ සහ හිඟ ශේෂ Summary Sheet (A4 Print)")
    st.markdown(
        """
        <div class="no-print" style="margin: 8px 0 12px 0;">
            <button onclick="window.print()" style="background-color:#1f6feb;color:white;border:none;padding:9px 18px;border-radius:6px;font-size:14px;font-weight:600;cursor:pointer;">
                🖨️ Summary Sheet A4 Print කරන්න (Ctrl + P)
            </button>
        </div>
        """,
        unsafe_allow_html=True
    )

    def _member_fine_only(mid: str):
        if tx_sub.empty:
            return 0.00, 0.00
        m_rows = tx_sub[tx_sub["Member_ID"].astype(str).str.strip() == mid]
        if m_rows.empty:
            return 0.00, 0.00
        non_split_mask = ~m_rows["Description"].astype(str).str.contains(SPLIT_RECOVERY_TAG, regex=False, na=False)
        m_rows = m_rows[non_split_mask]
        paid_now = float(m_rows[(m_rows["Type"] == "ආදායම") & (m_rows["Category"] == "දඩ මුදල්") & (m_rows["Month_Key"] == target_ym)]["Amount"].sum())
        return 0.00, round(paid_now, 2)

    tot_mem_diff = 0.00
    tot_mem_paid = 0.00
    tot_fine_due = 0.00
    tot_fine_paid = 0.00
    tot_seettu_due = 0.00
    tot_seettu_paid = 0.00

    body_html_rows = []
    for idx, mrow in clean_m.iterrows():
        mid = str(mrow["Member_ID"]).strip()
        mname = str(mrow["Name"]).strip()

        if not ledger_df.empty and idx < len(ledger_df):
            lrow = ledger_df.iloc[idx]
            prev_b = float(lrow[c_prev])
            targ_b = float(lrow[c_targ])
            paid_now = float(lrow[c_paid])
            curr_b = prev_b + paid_now
            mem_diff = round(curr_b - targ_b, 2)
        else:
            mem_diff = 0.00
            paid_now = 0.00

        fine_due, fine_paid = _member_fine_only(mid)
        s_entry = seettu_map_a4.get(mid, {"due_signed": 0.00, "paid_month": 0.00})
        seettu_due = float(s_entry.get("due_signed", 0.00))
        seettu_paid = float(s_entry.get("paid_month", 0.00))

        tot_mem_diff += mem_diff
        tot_mem_paid += paid_now
        tot_fine_due += fine_due
        tot_fine_paid += fine_paid
        tot_seettu_due += seettu_due
        tot_seettu_paid += seettu_paid

        dyn_cells_html = ""
        for dcol in dynamic_cols_meta:
            d_due = dcol["due_map"].get(mid, 0.00)
            d_paid = dcol["paid_map"].get(mid, 0.00)
            dcol["tot_due"] += d_due
            dcol["tot_paid"] += d_paid
            d_paid_str = _fmt_r_signed(d_paid) if d_paid > 0 else ""
            dyn_cells_html += (
                f"<td class='col-due'>{_fmt_r_signed(d_due)}</td>"
                f"<td class='col-paid'>{d_paid_str}</td>"
            )

        paid_mem_cell = _fmt_r_signed(paid_now) if paid_now > 0 else ""
        paid_fine_cell = _fmt_r_signed(fine_paid) if fine_paid > 0 else ""
        paid_seettu_cell = _fmt_r_signed(seettu_paid) if seettu_paid > 0 else ""

        body_html_rows.append(
            f"<tr>"
            f"<td class='col-idx'>{idx + 1}</td>"
            f"<td class='col-name'>{mname}</td>"
            f"<td class='col-due'>{_fmt_r_signed(mem_diff)}</td>"
            f"<td class='col-paid'>{paid_mem_cell}</td>"
            f"{dyn_cells_html}"
            f"<td class='col-due'>{_fmt_r_signed(fine_due)}</td>"
            f"<td class='col-paid'>{paid_fine_cell}</td>"
            f"<td class='col-due'>{_fmt_r_signed(seettu_due)}</td>"
            f"<td class='col-paid'>{paid_seettu_cell}</td>"
            f"</tr>"
        )

    dyn_headers_html = ""
    dyn_totals_html = ""
    for dcol in dynamic_cols_meta:
        dyn_headers_html += (
            f"<th>{dcol['title']}</th>"
            f"<th>{dcol['title']}<br>ගෙවන ලද<br>මුදල</th>"
        )
        dyn_totals_html += (
            f"<td class='col-due'>{_fmt_r_signed(dcol['tot_due'])}</td>"
            f"<td class='col-paid'>{_fmt_r_signed(dcol['tot_paid'])}</td>"
        )

    total_html_row = (
        f"<tr class='a4-total-row'>"
        f"<td class='col-idx'></td>"
        f"<td class='col-name'>එකතුව</td>"
        f"<td class='col-due'>{_fmt_r_signed(tot_mem_diff)}</td>"
        f"<td class='col-paid'>{_fmt_r_signed(tot_mem_paid)}</td>"
        f"{dyn_totals_html}"
        f"<td class='col-due'>{_fmt_r_signed(tot_fine_due)}</td>"
        f"<td class='col-paid'>{_fmt_r_signed(tot_fine_paid)}</td>"
        f"<td class='col-due'>{_fmt_r_signed(tot_seettu_due)}</td>"
        f"<td class='col-paid'>{_fmt_r_signed(tot_seettu_paid)}</td>"
        f"</tr>"
    )

    table_html = (
        f"<div class='a4-summary-wrap'>"
        f"<table class='a4-summary-table'>"
        f"<thead>"
        f"<tr>"
        f"<th>අනු/<br>අං</th>"
        f"<th>සාමාජිකයාගේ නම</th>"
        f"<th>හිඟ/අතිරික්ත<br>සාමාජික<br>මුදල</th>"
        f"<th>ගෙවන<br>සාමාජික<br>මුදල</th>"
        f"{dyn_headers_html}"
        f"<th>හිඟ දඩ<br>මුදල</th>"
        f"<th>ගෙවන<br>දඩ මුදල</th>"
        f"<th>හිඟ සීට්ටු<br>මුදල</th>"
        f"<th>ගෙවන<br>සීට්ටු මුදල</th>"
        f"</tr>"
        f"</thead>"
        f"<tbody>"
        + "".join(body_html_rows)
        + total_html_row
        + f"</tbody></table></div>"
    )

    st.markdown(table_html, unsafe_allow_html=True)


def show_dashboard_overview(
    members_df: pd.DataFrame,
    df: pd.DataFrame,
    fee_rates_df: pd.DataFrame,
    opening_acc_df: pd.DataFrame,
    split_arrears_df: pd.DataFrame = None,
    split_open_paid_df: pd.DataFrame = None,
    seettu_rates_df: pd.DataFrame = None,
    seettu_open_df: pd.DataFrame = None,
    seettu_excl_df: pd.DataFrame = None
):
    curr_ym = str(date.today())[:7]
    active_monthly_rate = get_rate_for_month(curr_ym, fee_rates_df)
    active_seettu_rate = get_seettu_rate_for_month(curr_ym, seettu_rates_df)
    ledger_df = build_monthly_member_ledger_df(
        members_df, df, curr_ym, fee_rates_df, split_arrears_df, split_open_paid_df,
        seettu_rates_df, seettu_open_df, seettu_excl_df
    )

    col_prev_bal = f"{previous_month_ym(curr_ym)} වන විට තිබෙන සාමාජික මුදල"
    col_target_fee = f"{curr_ym} මාසයේ තිබිය යුතු මුළු සාමාජික මුදල"
    col_paid_now = "සාමාජිකයින් ගෙවන ලද මුදල"
    col_curr_bal = f"{curr_ym} වන විට තිබෙන සාමාජික මුදල"
    col_diff = "අතිරික්තය / ඌණතාවය"

    tot_prev = round(float(ledger_df[col_prev_bal].sum()), 2) if not ledger_df.empty else 0.00
    tot_target = round(float(ledger_df[col_target_fee].sum()), 2) if not ledger_df.empty else 0.00
    tot_paid_m = round(float(ledger_df[col_paid_now].sum()), 2) if not ledger_df.empty else 0.00
    tot_curr = round(float(ledger_df[col_curr_bal].sum()), 2) if not ledger_df.empty else 0.00
    tot_diff = round(float(ledger_df[col_diff].sum()), 2) if not ledger_df.empty else 0.00

    _, _, _, total_assets = build_balance_sheet_df(
        df, opening_acc_df, members_df, split_arrears_df, split_open_paid_df,
        seettu_rates_df, seettu_open_df, seettu_excl_df
    )

    st.markdown(
        f"### 📌 Dashboard ({curr_ym} — සාමාජික ගාස්තුව: රු. {active_monthly_rate:,.2f} | "
        f"එක් සාමාජිකයෙකුගේ මාසික සීට්ටු මුදල: රු. {active_seettu_rate:,.2f})"
    )
    d1, d2, d3, d4, d5 = st.columns(5)
    d1.metric("කලින් මාසය වන විට මුදල", f"රු. {tot_prev:,.2f}")
    d2.metric("මාසයේ තිබිය යුතු මුළු මුදල", f"රු. {tot_target:,.2f}")
    d3.metric("ගෙවන ලද මුදල", f"රු. {tot_paid_m:,.2f}")
    d4.metric("වත්මන් මාසය වන විට මුදල", f"රු. {tot_curr:,.2f}")
    d5.metric("අතිරික්තය / ඌණතාවය", f"රු. {tot_diff:,.2f}")

    st.caption(f"• මහා සභාවෙන් වෙනස් කරනකම් මාසික සාමාජික මුදල (රු. {active_monthly_rate:,.2f}) සහ සීට්ටු මුදල (රු. {active_seettu_rate:,.2f}) ස්වයංක්‍රීයව එකතු වේ • සමිතියේ මුළු වත්කම් / අරමුදල: **රු. {total_assets:,.2f}**")


@st.fragment
def show_entry_form(members_df: pd.DataFrame, fee_rates_df: pd.DataFrame):
    all_options, member_only_options, _, label_to_id = member_label_map(members_df)

    st.subheader("1️⃣ සාමාජිකයින් සමිතියේදී ගෙවන මුදල වෙනම ඇතුළත් කිරීම (පසුගිය මාසයක සමිතිය තිබුණත් දිනය තෝරා Enter කරන්න)")

    c_f1, c_f2 = st.columns(2)
    with c_f1:
        check_date = st.date_input("සමිතිය තිබූ / ගෙවන දිනය", value=date.today(), key="mem_fee_date")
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

    open_paid = round(float(mrow.get("Opening_Paid", 0.00)), 2)
    tx_paid_sum = round(float(fee_tx["Amount"].sum()), 2) if not fee_tx.empty else 0.00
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
                "Amount": round(float(fee_amount_now), 2)
            }])
            updated_df = pd.concat([existing_df, new_row], ignore_index=True)
            updated_df["Amount"] = pd.to_numeric(updated_df["Amount"], errors="coerce").fillna(0.00).round(2)
            ok, err_msg = safe_update_worksheet("Transactions", updated_df)
            if ok:
                st.cache_data.clear()
                st.success(f"{sel_mem_lbl} ගේ රු. {fee_amount_now:,.2f} ගෙවීම ({ym_now}) සාර්ථකව ඇතුළත් විය!")
            else:
                st.error(err_msg)

    st.divider()

    st.subheader("2️⃣ වෙනත් ආදායම් සහ වියදම් ඇතුළත් කිරීම (සීට්ටු ගෙවීම්, පරිත්‍යාග, මරණාධාර, දඩ, ණය, වෙනත්)")

    with st.form("general_tx_form", clear_on_submit=False):
        c_top1, c_top2, c_top3 = st.columns(3)
        with c_top1:
            t_date = st.date_input("ගනුදෙනු දිනය (සමිතිය තිබූ දිනය)", value=date.today())
        with c_top2:
            t_type = st.selectbox("ගනුදෙනු වර්ගය", ["ආදායම", "වියදම"])
        with c_top3:
            all_cats = [c for c in INCOME_CATEGORIES if c != "මාසික සාමාජික මුදල්"] + [c for c in EXPENSE_CATEGORIES if c not in INCOME_CATEGORIES]
            category = st.selectbox("කාණ්ඩය", all_cats)

        custom_item = st.text_input(
            "අදාළ ආදායමේ / වියදමේ නම (Balance Sheet හිඟ නමට / 'වෙනත් (Other)' තේරූ විට)",
            placeholder="උදා: සමිති ශාලා කුලී / පරිත්‍යාගය"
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
            title_for_split = custom_item.strip() if custom_item.strip() else (description.strip() if description.strip() else category)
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
                "Amount": round(float(amount), 2)
            }])
            updated_df = pd.concat([existing_df, new_row], ignore_index=True)
            updated_df["Amount"] = pd.to_numeric(updated_df["Amount"], errors="coerce").fillna(0.00).round(2)

            sheets_to_save = {"Transactions": updated_df}
            if t_type == "වියදම" and category not in ("ණය නිලධාරියාට ණය මුදල් දීම", "සීට්ටු මුදල් ගෙවීම"):
                cur_sp = load_split_arrears()
                sp_id_new = f"SP_{next_id}"
                new_sp_entry = pd.DataFrame([{
                    "Split_ID": sp_id_new,
                    "Date": str(t_date),
                    "Title": title_for_split,
                    "Category": category,
                    "Total_Amount": round(float(amount), 2),
                    "Is_Opening": "NO",
                    "Source_Tx_ID": str(next_id),
                    "Excluded_Members": ""
                }])
                sheets_to_save["Split_Arrears"] = pd.concat([cur_sp, new_sp_entry], ignore_index=True)[SPLIT_ARREARS_COLS]
                st.session_state["active_split_id"] = sp_id_new

            ok, err_msg = batch_update_worksheets(sheets_to_save)
            if ok:
                st.cache_data.clear()
                st.success(f"සාර්ථකව ඇතුළත් විය! (ID #{next_id} — රු. {amount:,.2f} — {str(t_date)[:7]})")
                if t_type == "වියදම" and category not in ("ණය නිලධාරියාට ණය මුදල් දීම", "සීට්ටු මුදල් ගෙවීම"):
                    st.rerun()
            else:
                st.error(err_msg)


def show_entered_data_edit_section(df: pd.DataFrame, members_df: pd.DataFrame):
    st.divider()
    st.subheader("✏️ Enter කරපු Data ටික බලන්න & වැරදි තැන් Edit කරන්න")

    if df.empty:
        st.info("තවම කිසිදු ගනුදෙනුවක් Enter කරලා නැහැ.")
        return

    all_options, _, id_to_label, label_to_id = member_label_map(members_df)

    view_df = df.sort_values(by=["Date_Str", "ID"], ascending=[False, False]).copy()
    view_df["ID_Num"] = pd.to_numeric(view_df["ID"], errors="coerce")

    search_q = st.text_input(
        "🔍 Enter කරපු Data අතරින් සොයන්න (සාමාජික අංකය / නම / කාණ්ඩය / විස්තරය / මුදල)",
        value="",
        key="edit_data_search_box",
        placeholder="උදා: M01 හෝ මරණාධාර හෝ 300.00"
    ).strip()

    if search_q:
        q_low = search_q.lower()
        mask = (
            view_df["ID"].astype(str).str.lower().str.contains(q_low, na=False)
            | view_df["Date_Str"].astype(str).str.lower().str.contains(q_low, na=False)
            | view_df["Type"].astype(str).str.lower().str.contains(q_low, na=False)
            | view_df["Category"].astype(str).str.lower().str.contains(q_low, na=False)
            | view_df["Member_ID"].astype(str).str.lower().str.contains(q_low, na=False)
            | view_df["Member_Display"].astype(str).str.lower().str.contains(q_low, na=False)
            | view_df["Custom_Item"].astype(str).str.lower().str.contains(q_low, na=False)
            | view_df["Description"].astype(str).str.lower().str.contains(q_low, na=False)
            | view_df["Amount"].astype(str).str.lower().str.contains(q_low, na=False)
        )
        filtered_view = view_df[mask].copy()
    else:
        filtered_view = view_df.copy()

    st.caption(f"• දැනට Enter කර ඇති Data ({len(filtered_view)} / {len(view_df)} සටහන් පෙන්වයි):")
    display_cols_df = filtered_view[[
        "ID", "Date_Str", "Month_Key", "Type", "Category", "Member_Display",
        "Custom_Item", "Description", "Payment_Mode", "Amount"
    ]].rename(columns={
        "Date_Str": "දිනය",
        "Month_Key": "මාසය",
        "Type": "වර්ගය",
        "Category": "කාණ්ඩය",
        "Member_Display": "සාමාජිකයා",
        "Custom_Item": "වෙනත් නම",
        "Description": "විස්තරය",
        "Payment_Mode": "ගෙවීම් ක්‍රමය",
        "Amount": "මුදල (රු.)"
    })
    st.dataframe(
        display_cols_df,
        use_container_width=True,
        hide_index=True,
        column_config=_decimal_column_config(display_cols_df)
    )

    if filtered_view.empty:
        st.warning("සෙවූ වචනයට ගැළපෙන Data හමු වුණේ නැහැ.")
        return

    record_labels = []
    label_to_record_idx = {}
    for orig_idx, r in filtered_view.iterrows():
        rec_id = r["ID"]
        rec_id_str = str(int(rec_id)) if pd.notna(rec_id) else str(orig_idx)
        lbl = (
            f"ID #{rec_id_str} | {r['Date_Str']} | {r['Type']} | "
            f"{r['Effective_Item']} | {r['Member_Display']} | රු. {fmt_dec(r['Amount'])}"
        )
        record_labels.append(lbl)
        label_to_record_idx[lbl] = orig_idx

    selected_rec_lbl = st.selectbox(
        "✏️ Edit කිරීමට අවශ්‍ය Data සටහන තෝරන්න",
        record_labels,
        key="edit_record_selector"
    )
    target_orig_idx = label_to_record_idx[selected_rec_lbl]
    target_row = df.loc[target_orig_idx]

    cur_date = _parse_date_safe(target_row.get("Date_Str", str(date.today())))
    cur_type = str(target_row.get("Type", "ආදායම")).strip()
    type_options = ["ආදායම", "වියදම"]
    type_idx = type_options.index(cur_type) if cur_type in type_options else 0

    cur_cat = str(target_row.get("Category", ALL_CATEGORIES[0])).strip()
    cat_list = list(ALL_CATEGORIES)
    if cur_cat and cur_cat not in cat_list:
        cat_list.append(cur_cat)
    cat_idx = cat_list.index(cur_cat) if cur_cat in cat_list else 0

    cur_mid = str(target_row.get("Member_ID", "අදාළ නොවේ (N/A)")).strip()
    cur_mem_lbl = id_to_label.get(cur_mid, "අදාළ නොවේ (N/A)")
    mem_idx = all_options.index(cur_mem_lbl) if cur_mem_lbl in all_options else 0

    cur_mode = str(target_row.get("Payment_Mode", "අතේ මුදල්")).strip()
    mode_options = ["අතේ මුදල්", "බැංකු ගිණුම"]
    mode_idx = mode_options.index(cur_mode) if cur_mode in mode_options else 0

    cur_custom = "" if str(target_row.get("Custom_Item", "")).lower() in ("nan", "none") else str(target_row.get("Custom_Item", ""))
    cur_desc = "" if str(target_row.get("Description", "")).lower() in ("nan", "none") else str(target_row.get("Description", ""))
    cur_amt_str = fmt_dec(target_row.get("Amount", 0.00))

    st.markdown("##### තෝරාගත් සටහන Edit කරන්න:")
    with st.form(f"edit_tx_form_{target_orig_idx}", clear_on_submit=False):
        ec1, ec2, ec3 = st.columns(3)
        with ec1:
            e_date = st.date_input("ගනුදෙනු දිනය", value=cur_date, key=f"e_date_{target_orig_idx}")
        with ec2:
            e_type = st.selectbox("ගනුදෙනු වර්ගය", type_options, index=type_idx, key=f"e_type_{target_orig_idx}")
        with ec3:
            e_cat = st.selectbox("කාණ්ඩය", cat_list, index=cat_idx, key=f"e_cat_{target_orig_idx}")

        ec4, ec5, ec6 = st.columns(3)
        with ec4:
            e_mem_lbl = st.selectbox("සාමාජික අංකය සහ නම", all_options, index=mem_idx, key=f"e_mem_{target_orig_idx}")
            e_mid = label_to_id.get(e_mem_lbl, "අදාළ නොවේ (N/A)")
        with ec5:
            e_mode = st.radio("ගෙවීම් ක්‍රමය", mode_options, index=mode_idx, horizontal=True, key=f"e_mode_{target_orig_idx}")
        with ec6:
            e_amt_raw = st.text_input("මුදල (රු.)", value=cur_amt_str, key=f"e_amt_{target_orig_idx}")

        ec7, ec8 = st.columns(2)
        with ec7:
            e_custom = st.text_input("වෙනත් ආදායමේ / වියදමේ නම", value=cur_custom, key=f"e_custom_{target_orig_idx}")
        with ec8:
            e_desc = st.text_input("විස්තරය", value=cur_desc, key=f"e_desc_{target_orig_idx}")

        save_edit_btn = st.form_submit_button(
            "💾 වෙනස්කම් Save කරන්න (Update Record)",
            type="primary",
            use_container_width=True
        )

    if save_edit_btn:
        parsed_amt = parse_decimal_amount(e_amt_raw)
        if parsed_amt is None or parsed_amt < 0:
            st.error("කරුණාකර වලංගු මුදලක් ඇතුළත් කරන්න (උදා: 300.00 හෝ 300.50).")
        elif e_cat == "වෙනත් (Other)" and not e_custom.strip():
            st.error("'වෙනත් (Other)' තේරූ විට නම ඇතුළත් කරන්න.")
        else:
            full_tx_df = load_transactions()[TX_COLS].copy()
            if target_orig_idx in full_tx_df.index:
                full_tx_df.loc[target_orig_idx, "Date"] = str(e_date)
                full_tx_df.loc[target_orig_idx, "Month_Key"] = str(e_date)[:7]
                full_tx_df.loc[target_orig_idx, "Type"] = e_type
                full_tx_df.loc[target_orig_idx, "Category"] = e_cat
                full_tx_df.loc[target_orig_idx, "Member_ID"] = e_mid
                full_tx_df.loc[target_orig_idx, "Custom_Item"] = e_custom.strip()
                full_tx_df.loc[target_orig_idx, "Description"] = e_desc.strip()
                full_tx_df.loc[target_orig_idx, "Payment_Mode"] = e_mode
                full_tx_df.loc[target_orig_idx, "Amount"] = round(float(parsed_amt), 2)
                full_tx_df["Amount"] = pd.to_numeric(full_tx_df["Amount"], errors="coerce").fillna(0.00).round(2)

                ok_u, err_u = safe_update_worksheet("Transactions", full_tx_df)
                if ok_u:
                    st.cache_data.clear()
                    st.success(f"✅ Data සටහන සාර්ථකව Edit/Update විය! (රු. {parsed_amt:,.2f})")
                    st.rerun()
                else:
                    st.error(err_u)
            else:
                st.error("තෝරාගත් සටහන සොයාගත නොහැකි විය. පිටුව Refresh කරන්න.")


def _inject_global_decimal_and_arrow_nav():
    components.html(
        """
        <script>
        (function() {
            function getParentDoc() {
                try {
                    return window.parent && window.parent.document ? window.parent.document : document;
                } catch (e) {
                    return document;
                }
            }

            function appendDotZeroIfNeeded(el) {
                if (!el || el.tagName !== "INPUT") return;
                const orig = (el.value || "").trim();
                if (orig === "") return;
                if (/^\\d{4}-\\d{2}(-\\d{2})?$/.test(orig)) return;
                if (/^[A-Za-z]+\\d+$/.test(orig)) return;

                const cleaned = orig.replace(/,/g, "").replace(/රු\\./g, "").replace(/Rs\\./g, "").trim();
                if (!/^[-+]?\\d+(\\.\\d+)?$/.test(cleaned)) return;

                let formatted = cleaned;
                if (!cleaned.includes(".")) {
                    formatted = cleaned + ".00";
                } else {
                    const parts = cleaned.split(".");
                    const dec = (parts[1] || "").padEnd(2, "0").slice(0, 2);
                    formatted = parts[0] + "." + dec;
                }

                if (el.value !== formatted) {
                    const nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
                    nativeSetter.call(el, formatted);
                    el.dispatchEvent(new Event("input", { bubbles: true }));
                    el.dispatchEvent(new Event("change", { bubbles: true }));
                }
            }

            function getVisibleInputs(doc) {
                return Array.from(doc.querySelectorAll('input[type="text"], input[type="number"]')).filter(
                    el => !el.disabled && !el.readOnly && el.offsetParent !== null
                );
            }

            function findVerticalNeighbor(inputs, currentIdx, direction) {
                const cur = inputs[currentIdx];
                const curRect = cur.getBoundingClientRect();
                const curCenterX = curRect.left + curRect.width / 2;
                const curCenterY = curRect.top + curRect.height / 2;

                let bestIdx = -1;
                let bestScore = Infinity;

                for (let j = 0; j < inputs.length; j++) {
                    if (j === currentIdx) continue;
                    const r = inputs[j].getBoundingClientRect();
                    const cy = r.top + r.height / 2;
                    const cx = r.left + r.width / 2;

                    const dy = direction === "down" ? (cy - curCenterY) : (curCenterY - cy);
                    if (dy <= 6) continue;

                    const dx = Math.abs(cx - curCenterX);
                    const score = dy + dx * 2.2;
                    if (score < bestScore) {
                        bestScore = score;
                        bestIdx = j;
                    }
                }

                if (bestIdx !== -1) return bestIdx;
                if (direction === "down" && currentIdx + 1 < inputs.length) return currentIdx + 1;
                if (direction === "up" && currentIdx - 1 >= 0) return currentIdx - 1;
                return -1;
            }

            function attachGlobalHandlers() {
                const doc = getParentDoc();
                if (!doc || !doc.body) return;

                if (!doc.body.dataset.globalDecimalBound) {
                    doc.body.dataset.globalDecimalBound = "1";

                    doc.addEventListener("focusout", function(e) {
                        const target = e.target;
                        if (target && target.matches && target.matches('input[type="text"], input[type="number"]')) {
                            appendDotZeroIfNeeded(target);
                        }
                    }, true);

                    doc.addEventListener("keydown", function(e) {
                        const target = e.target;
                        if (!target || !target.matches || !target.matches('input[type="text"], input[type="number"]')) {
                            return;
                        }
                        if (target.disabled || target.readOnly) return;

                        const inputs = getVisibleInputs(doc);
                        const idx = inputs.indexOf(target);
                        if (idx === -1) return;

                        let targetIdx = -1;
                        if (e.key === "Enter") {
                            e.preventDefault();
                            e.stopPropagation();
                            appendDotZeroIfNeeded(target);
                            targetIdx = idx + 1 < inputs.length ? idx + 1 : -1;
                        } else if (e.key === "ArrowDown") {
                            e.preventDefault();
                            appendDotZeroIfNeeded(target);
                            targetIdx = findVerticalNeighbor(inputs, idx, "down");
                        } else if (e.key === "ArrowUp") {
                            e.preventDefault();
                            appendDotZeroIfNeeded(target);
                            targetIdx = findVerticalNeighbor(inputs, idx, "up");
                        } else if (e.key === "ArrowRight") {
                            const valLen = (target.value || "").length;
                            const atEnd = target.selectionStart === valLen && target.selectionEnd === valLen;
                            if (atEnd || e.ctrlKey || e.altKey) {
                                e.preventDefault();
                                appendDotZeroIfNeeded(target);
                                targetIdx = idx + 1 < inputs.length ? idx + 1 : -1;
                            }
                        } else if (e.key === "ArrowLeft") {
                            const atStart = target.selectionStart === 0 && target.selectionEnd === 0;
                            if (atStart || e.ctrlKey || e.altKey) {
                                e.preventDefault();
                                appendDotZeroIfNeeded(target);
                                targetIdx = idx - 1 >= 0 ? idx - 1 : -1;
                            }
                        }

                        if (targetIdx >= 0 && targetIdx < inputs.length) {
                            const nextEl = inputs[targetIdx];
                            nextEl.focus();
                            try {
                                nextEl.select();
                            } catch (err) {}
                            nextEl.scrollIntoView({ block: "nearest", behavior: "smooth" });
                        }
                    }, true);
                }
            }

            attachGlobalHandlers();
            const observer = new MutationObserver(() => attachGlobalHandlers());
            observer.observe(getParentDoc().body, { childList: true, subtree: true });
        })();
        </script>
        """,
        height=0,
    )


def show_opening_and_members_tab(
    members_df: pd.DataFrame,
    fee_rates_df: pd.DataFrame,
    opening_acc_df: pd.DataFrame,
    seettu_rates_df: pd.DataFrame = None,
    seettu_open_df: pd.DataFrame = None,
    seettu_excl_df: pd.DataFrame = None
):
    if "extra_member_count" not in st.session_state:
        st.session_state["extra_member_count"] = 0

    clean_m = _clean_members_df(members_df)
    if clean_m.empty:
        clean_m = _default_members_df()

    base_count = len(clean_m)
    extra_cnt = st.session_state["extra_member_count"]
    total_rows = base_count + extra_cnt

    st.subheader("⚙️ මහා සභා මාසික ගාස්තුව, සීට්ටු මුදල, ගිණුම් ශේෂ සහ සාමාජික ආරම්භක දත්ත")
    st.info("💡 දශම නැතුව දාන හැම වටිනාකමකම අගට **`.00`** (`28772` → `28772.00`) ඊළඟ box එකට යනකොටම වැටෙනවා! **Enter** සහ **Arrow Keys (↑ ↓ ← →)** වලින් boxes අතර යන්නත් පුළුවන්. අන්තිමටම **`💾 සියලුම දත්ත එකවර Google Sheet එකට Save කරන්න`** ඔබන්න.")

    st.markdown("#### 1. මහා සභාවෙන් තීරණය කරන මාසික සාමාජික ගාස්තුව සහ මාසයේ තිබිය යුතු මුදල")
    clean_rates = _clean_fee_rates_df(fee_rates_df)
    r0 = clean_rates.iloc[0]

    rc1, rc2, rc3 = st.columns(3)
    with rc1:
        eff_month_val = st.text_input("මාසය (YYYY-MM)", value=str(r0["Effective_Month"]), key="fee_eff_month_txt")
    with rc2:
        monthly_fee_val = st.text_input("මාසික සාමාජික ගාස්තුව (රු.)", value=fmt_dec(r0["Monthly_Fee"]), key="fee_monthly_txt")
    with rc3:
        target_basis_val = st.text_input("මාසයේ තිබිය යුතු මුළු මුදල (රු.)", value=fmt_dec(r0["Target_Basis_Fee"]), key="fee_target_txt")

    st.divider()

    st.markdown("#### 1B. එක් සාමාජිකයෙකුට මාසපතා එකතු විය යුතු සීට්ටු මුදල")
    clean_sr = _clean_seettu_rates_df(seettu_rates_df)
    clean_so = _clean_seettu_open_df(seettu_open_df)
    sr_last = clean_sr.iloc[-1]
    init_open_due_sum = round(float(clean_so["Opening_Seettu_Due"].sum()), 2) if not clean_so.empty else 0.00
    init_open_paid_sum = round(float(clean_so["Opening_Seettu_Paid"].sum()), 2) if not clean_so.empty else 0.00
    init_as_of_ym = str(clean_so.iloc[0]["As_Of_Month"]) if not clean_so.empty else str(date.today())[:7]

    sc1, sc2, sc3 = st.columns(3)
    with sc1:
        seettu_eff_ym = st.text_input("සීට්ටු මුදල බලපැවැත්වෙන මාසය (YYYY-MM)", value=str(sr_last["Effective_Month"]), key="seettu_eff_ym_txt")
    with sc2:
        seettu_monthly_fee_txt = st.text_input("එක් සාමාජිකයෙකුගේ මාසික සීට්ටු මුදල (රු.)", value=fmt_dec(sr_last["Monthly_Seettu_Fee"]), key="seettu_monthly_fee_txt")
    with sc3:
        seettu_open_due_txt = st.text_input("පවතින පෙර හිඟ සීට්ටු මුදල (රු. — ඇත්නම්)", value=fmt_dec(init_open_due_sum), key="seettu_open_due_txt")

    st.divider()

    st.markdown("#### 2. සමිතියේ ගිණුම්වල ආරම්භක ශේෂ")
    acc_inputs = []
    for idx_a, arow in opening_acc_df.iterrows():
        ac1, ac2 = st.columns([3, 2])
        with ac1:
            st.text_input("ගිණුම", value=str(arow["Account"]), disabled=True, key=f"acc_lbl_{idx_a}")
        with ac2:
            aval_txt = st.text_input(
                "ආරම්භක ශේෂය (රු.)",
                value=fmt_dec(arow["Amount"]),
                key=f"acc_amt_txt_{idx_a}"
            )
        acc_inputs.append((str(arow["Account"]), aval_txt))

    st.divider()

    st.markdown("#### 3. සියලුම සාමාජිකයින්ගේ ආරම්භක මුදල් එකදිගට ඇතුළත් කිරීම")
    st.caption("• `Enter` ඔබා ඊළඟ box එකට යන්න; `↑` / `↓` / `←` / `→` Arrow keys වලින්ද rows/columns අතර ගමන් කරන්න පුළුවන්.")

    h1, h2, h3, h4 = st.columns([1.2, 3.0, 2.0, 1.8])
    h1.markdown("**සාමාජික අංකය**")
    h2.markdown("**සාමාජිකයාගේ නම**")
    h3.markdown("**ආරම්භක මුදල (රු.)**")
    h4.markdown("**ආරම්භක දිනය (YYYY-MM-DD)**")

    member_input_rows = []
    today_str = str(date.today())

    for i in range(total_rows):
        if i < base_count:
            init_id = str(clean_m.iloc[i]["Member_ID"])
            init_name = str(clean_m.iloc[i]["Name"])
            init_paid = fmt_dec(clean_m.iloc[i]["Opening_Paid"])
            init_sdate = str(clean_m.iloc[i]["Start_Date"])
        else:
            next_num = i + 1
            init_id = f"M{next_num:02d}"
            init_name = f"සාමාජික {next_num:02d}"
            init_paid = "0.00"
            init_sdate = today_str

        c1, c2, c3, c4 = st.columns([1.2, 3.0, 2.0, 1.8])
        with c1:
            m_id_v = st.text_input("අංකය", value=init_id, key=f"m_row_id_{i}", label_visibility="collapsed")
        with c2:
            m_nm_v = st.text_input("නම", value=init_name, key=f"m_row_nm_{i}", label_visibility="collapsed")
        with c3:
            m_pd_v = st.text_input("මුදල", value=init_paid, key=f"m_row_pd_{i}", label_visibility="collapsed")
        with c4:
            m_dt_v = st.text_input("දිනය", value=init_sdate, key=f"m_row_dt_{i}", label_visibility="collapsed")

        member_input_rows.append((m_id_v, m_nm_v, m_pd_v, m_dt_v))

    if st.button("➕ තව අලුත් සාමාජික row එකක් එක් කරන්න", key="add_extra_member_row_btn"):
        st.session_state["extra_member_count"] += 1
        st.rerun()

    st.divider()

    if st.button("💾 සියලුම දත්ත එකවර Google Sheet එකට Save කරන්න", type="primary", use_container_width=True, key="final_save_all_btn"):
        parsed_rows = []
        bad_rows = []
        for idx_r, (r_id, r_nm, r_pd, r_dt) in enumerate(member_input_rows):
            cid = str(r_id).strip()
            if not cid:
                continue
            amt_p = parse_decimal_amount(r_pd)
            if amt_p is None or amt_p < 0:
                bad_rows.append(f"{cid} (row {idx_r + 1})")
                continue
            cnm = str(r_nm).strip() if str(r_nm).strip() else cid
            cdt = str(r_dt).strip() if str(r_dt).strip() else today_str
            parsed_rows.append({
                "Member_ID": cid,
                "Name": cnm,
                "Opening_Paid": round(float(amt_p), 2),
                "Start_Date": cdt
            })

        m_fee_p = parse_decimal_amount(monthly_fee_val)
        t_fee_p = parse_decimal_amount(target_basis_val)
        clean_eff_m = str(eff_month_val).strip()[:7] if len(str(eff_month_val).strip()) >= 7 else str(date.today())[:7]

        s_fee_p = parse_decimal_amount(seettu_monthly_fee_txt)
        s_open_due_p = parse_decimal_amount(seettu_open_due_txt)
        clean_seettu_eff_m = str(seettu_eff_ym).strip()[:7] if len(str(seettu_eff_ym).strip()) >= 7 else str(date.today())[:7]

        acc_parsed = []
        acc_bad = False
        for a_name, a_raw in acc_inputs:
            a_val = parse_decimal_amount(a_raw)
            if a_val is None:
                acc_bad = True
                break
            acc_parsed.append({"Account": a_name, "Amount": round(float(a_val), 2)})

        if bad_rows:
            st.error("පහත සාමාජිකයින්ගේ ආරම්භක මුදල වලංගු නැහැ: " + ", ".join(bad_rows))
        elif m_fee_p is None or m_fee_p < 0 or t_fee_p is None or t_fee_p < 0:
            st.error("මාසික සාමාජික ගාස්තුව හෝ මාසයේ තිබිය යුතු මුළු මුදල වලංගු අංකයක් විය යුතුයි.")
        elif s_fee_p is None or s_fee_p < 0 or s_open_due_p is None or s_open_due_p < 0:
            st.error("සීට්ටු මුදල සඳහා වලංගු මුදල් අංක (0 හෝ ඊට වැඩි) ඇතුළත් කරන්න.")
        elif acc_bad:
            st.error("ගිණුම්වල ආරම්භක ශේෂ සඳහා වලංගු මුදල් අංක ඇතුළත් කරන්න.")
        elif not parsed_rows:
            st.error("අවම වශයෙන් එක් සාමාජිකයෙකුවත් තිබිය යුතුයි.")
        else:
            cleaned_members = _clean_members_df(pd.DataFrame(parsed_rows))
            rates_to_save = _clean_fee_rates_df(pd.concat([
                clean_rates,
                pd.DataFrame([{"Effective_Month": clean_eff_m, "Monthly_Fee": round(float(m_fee_p), 2), "Target_Basis_Fee": round(float(t_fee_p), 2)}])
            ], ignore_index=True))
            seettu_rates_to_save = _clean_seettu_rates_df(pd.concat([
                clean_sr,
                pd.DataFrame([{"Effective_Month": clean_seettu_eff_m, "Monthly_Seettu_Fee": round(float(s_fee_p), 2)}])
            ], ignore_index=True))
            seettu_open_to_save = _clean_seettu_open_df(pd.DataFrame([{
                "Member_ID": "COMMON",
                "Opening_Seettu_Due": round(float(s_open_due_p), 2),
                "Opening_Seettu_Paid": init_open_paid_sum,
                "As_Of_Month": init_as_of_ym
            }]))
            acc_to_save = pd.DataFrame(acc_parsed)[OPENING_ACC_COLS]
            acc_to_save["Amount"] = pd.to_numeric(acc_to_save["Amount"], errors="coerce").fillna(0.00).round(2)

            with st.spinner("Google Sheet එකට දත්ත Save වෙමින් පවතී..."):
                ok_all, err_all = batch_update_worksheets({
                    "Members": cleaned_members[MEMBER_COLS],
                    "Fee_Rates": rates_to_save[FEE_RATE_COLS],
                    "Seettu_Rates": seettu_rates_to_save[SEETTU_RATE_COLS],
                    "Seettu_Opening": seettu_open_to_save[SEETTU_OPEN_COLS],
                    "Opening_Accounts": acc_to_save[OPENING_ACC_COLS],
                })

            if not ok_all:
                st.error(err_all)
                return

            st.cache_data.clear()
            st.success("✅ සියලුම සාමාජික ආරම්භක මුදල්, සීට්ටු මුදල, ගාස්තු සහ ගිණුම් ශේෂ Google Sheet එකේ සාර්ථකව Save විය!")

    st.divider()
    st.markdown("#### 4. සාමාජිකයෙකු Delete කිරීම")
    if len(clean_m) <= 1:
        st.info("අවම වශයෙන් එක් සාමාජිකයෙකුවත් සිටිය යුතු බැවින් Delete කළ නොහැක.")
    else:
        _, del_mem_opts, _, del_label_to_id = member_label_map(clean_m)
        sel_del_lbl = st.selectbox(
            "Delete කිරීමට අවශ්‍ය සාමාජිකයා තෝරන්න",
            del_mem_opts,
            key="delete_member_selector"
        )
        del_mid = del_label_to_id.get(sel_del_lbl, "")
        confirm_del_mem = st.checkbox(
            f"'{sel_del_lbl}' සාමාජිකයා Members ලැයිස්තුවෙන් Delete කරන බව තහවුරු කරන්න",
            key="confirm_delete_member_chk"
        )
        if st.button("🗑️ තෝරාගත් සාමාජිකයා Delete කරන්න", type="secondary", key="delete_member_btn"):
            if not confirm_del_mem:
                st.error("කරුණාකර Delete තහවුරු කිරීමේ checkbox එක tick කරන්න.")
            else:
                remaining_m = clean_m[clean_m["Member_ID"].astype(str).str.strip() != del_mid].copy()
                remaining_m = _clean_members_df(remaining_m)
                with st.spinner("සාමාජිකයා Delete වෙමින් පවතී..."):
                    ok_del_m, err_del_m = safe_update_worksheet("Members", remaining_m[MEMBER_COLS])
                if ok_del_m:
                    st.cache_data.clear()
                    st.success(f"✅ '{sel_del_lbl}' සාමාජිකයා සාර්ථකව Delete කරන ලදී!")
                    st.rerun()
                else:
                    st.error(err_del_m)


_inject_global_decimal_and_arrow_nav()

members_df = load_members()
fee_rates_df = load_fee_rates()
seettu_rates_df = load_seettu_rates()
seettu_open_df = load_seettu_open()
seettu_excl_df = load_seettu_excl()
opening_acc_df = load_opening_accounts()
split_arrears_df = load_split_arrears()
split_open_paid_df = load_split_opening_paid()
query_params = st.query_params
is_form_only = query_params.get("mode") == "form"

if is_form_only:
    show_header("📒 සමිති දත්ත ඇතුළත් කිරීමේ පෝරමය")
    show_entry_form(members_df, fee_rates_df)
else:
    show_header("🏛️ සමිති ගිණුම් කළමනාකරණ පද්ධතිය")

    df = load_transactions()
    show_dashboard_overview(
        members_df, df, fee_rates_df, opening_acc_df,
        split_arrears_df, split_open_paid_df,
        seettu_rates_df, seettu_open_df, seettu_excl_df
    )

    tabs = st.tabs([
        "📝 දත්ත ඇතුළත් කිරීම",
        "🧾 වියදම් බෙදීම් & සාමාජික අයකිරීම්",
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
        show_expense_split_and_recovery_tab(
            members_df, df, split_arrears_df, split_open_paid_df,
            seettu_rates_df, seettu_open_df, seettu_excl_df
        )

    with tabs[2]:
        st.subheader("👥 සාමාජිකයින්ගේ තිබිය යුතු මුදල, ගෙවූ මුදල සහ අතිරික්තය / ඌණතාවය")
        sel_ym = st.text_input("මාසය තෝරන්න (YYYY-MM)", value=str(date.today())[:7], key="ledger_ym_input")[:7]
        if len(sel_ym) != 7 or "-" not in sel_ym:
            sel_ym = str(date.today())[:7]

        ledger_df = build_monthly_member_ledger_df(
            members_df, df, sel_ym, fee_rates_df, split_arrears_df, split_open_paid_df,
            seettu_rates_df, seettu_open_df, seettu_excl_df
        )
        prev_ym_lbl = previous_month_ym(sel_ym)
        c_prev = f"{prev_ym_lbl} වන විට තිබෙන සාමාජික මුදල"
        c_targ = f"{sel_ym} මාසයේ තිබිය යුතු මුළු සාමාජික මුදල"
        c_paid = "සාමාජිකයින් ගෙවන ලද මුදල"
        c_curr = f"{sel_ym} වන විට තිබෙන සාමාජික මුදල"
        c_diff = "අතිරික්තය / ඌණතාවය"
        c_sp_due = "බෙදූ වියදම් හිඟය (රු.)"
        c_seettu_due = "හිඟ සීට්ටු මුදල (රු.)"

        t_prev = round(float(ledger_df[c_prev].sum()), 2) if not ledger_df.empty else 0.00
        t_targ = round(float(ledger_df[c_targ].sum()), 2) if not ledger_df.empty else 0.00
        t_paid = round(float(ledger_df[c_paid].sum()), 2) if not ledger_df.empty else 0.00
        t_curr = round(float(ledger_df[c_curr].sum()), 2) if not ledger_df.empty else 0.00
        t_diff = round(float(ledger_df[c_diff].sum()), 2) if not ledger_df.empty else 0.00
        t_sp_due = round(float(ledger_df[c_sp_due].sum()), 2) if not ledger_df.empty else 0.00
        t_seettu_due = round(float(ledger_df[c_seettu_due].sum()), 2) if not ledger_df.empty else 0.00

        s1, s2, s3, s4, s5, s6, s7 = st.columns(7)
        s1.metric(f"{prev_ym_lbl} මුදල", f"රු. {t_prev:,.2f}")
        s2.metric(f"{sel_ym} තිබිය යුතු මුදල", f"රු. {t_targ:,.2f}")
        s3.metric("ගෙවන ලද මුදල", f"රු. {t_paid:,.2f}")
        s4.metric(f"{sel_ym} වන විට මුදල", f"රු. {t_curr:,.2f}")
        s5.metric("අතිරික්තය / ඌණතාවය", f"රු. {t_diff:,.2f}")
        s6.metric("බෙදූ වියදම් හිඟය", f"රු. {t_sp_due:,.2f}")
        s7.metric("සීට්ටු මුදල හිඟය", f"රු. {t_seettu_due:,.2f}")

        st.dataframe(ledger_df, use_container_width=True, hide_index=True, column_config=_decimal_column_config(ledger_df))

        total_row = pd.DataFrame([{
            "අනු අංකය": "",
            "සාමාජික අංකය": "",
            "සාමාජිකයාගේ නම": "එකතුව",
            c_prev: t_prev,
            c_targ: t_targ,
            c_paid: t_paid,
            c_curr: t_curr,
            c_diff: t_diff,
            c_sp_due: t_sp_due,
            c_seettu_due: t_seettu_due
        }])
        st.dataframe(total_row, use_container_width=True, hide_index=True, column_config=_decimal_column_config(total_row))

        st.divider()
        show_collection_summary_a4_sheet(
            members_df, df, fee_rates_df, sel_ym,
            split_arrears_df, split_open_paid_df,
            key_prefix="ledger_a4",
            seettu_rates_df=seettu_rates_df, seettu_open_df=seettu_open_df,
            seettu_excl_df=seettu_excl_df
        )

    with tabs[3]:
        show_opening_and_members_tab(
            members_df, fee_rates_df, opening_acc_df,
            seettu_rates_df, seettu_open_df, seettu_excl_df
        )

    with tabs[4]:
        st.subheader("📖 මුදල් පොත (Cash Book)")
        cash_open = round(float(opening_acc_df.iloc[0]["Amount"]), 2) if len(opening_acc_df) > 0 else 0.00
        bank_open = round(float(opening_acc_df.iloc[1]["Amount"]), 2) if len(opening_acc_df) > 1 else 0.00
        total_open_cb = round(cash_open + bank_open, 2)

        st.info(f"ආරම්භක මුදල් ශේෂය — අතේ මුදල්: **රු. {cash_open:,.2f}** | බැංකු ශේෂය: **රු. {bank_open:,.2f}** | මුළු ආරම්භක ශේෂය: **රු. {total_open_cb:,.2f}**")

        if df.empty:
            st.info("නව ගනුදෙනු සටහන් නොමැත.")
        else:
            cb = build_cash_book_df(df, total_open_cb)
            st.dataframe(cb, use_container_width=True, hide_index=True, column_config=_decimal_column_config(cb))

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
                    ok_d, err_d = safe_update_worksheet("Transactions", rem)
                    if ok_d:
                        st.cache_data.clear()
                        st.warning(f"ID #{del_id} මකන ලදී. පිටුව Refresh කරන්න.")
                    else:
                        st.error(err_d)

        show_entered_data_edit_section(df, members_df)

    with tabs[5]:
        st.subheader("📊 ආදායම් හා වියදම් ගිණුම")
        if df.empty:
            st.info("දත්ත නොමැත.")
        else:
            inc = df[df["Type"] == "ආදායම"].groupby("Effective_Item", as_index=False)["Amount"].sum().rename(columns={"Effective_Item": "ආදායම් විස්තරය", "Amount": "මුදල (රු.)"})
            exp = df[df["Type"] == "වියදම"].groupby("Effective_Item", as_index=False)["Amount"].sum().rename(columns={"Effective_Item": "වියදම් විස්තරය", "Amount": "මුදල (රු.)"})
            inc["මුදල (රු.)"] = inc["මුදල (රු.)"].round(2)
            exp["මුදල (රු.)"] = exp["මුදල (රු.)"].round(2)

            tot_inc = round(float(inc["මුදල (රු.)"].sum()), 2) if not inc.empty else 0.00
            tot_exp = round(float(exp["මුදල (රු.)"].sum()), 2) if not exp.empty else 0.00
            surplus_deficit = round(tot_inc - tot_exp, 2)

            col_a, col_b = st.columns(2)
            with col_a:
                st.markdown("#### ආදායම්")
                st.dataframe(inc, use_container_width=True, hide_index=True, column_config=_decimal_column_config(inc))
                st.metric("මුළු ආදායම", f"රු. {tot_inc:,.2f}")
            with col_b:
                st.markdown("#### වියදම්")
                st.dataframe(exp, use_container_width=True, hide_index=True, column_config=_decimal_column_config(exp))
                st.metric("මුළු වියදම", f"රු. {tot_exp:,.2f}")

            st.divider()
            if surplus_deficit >= 0:
                st.success(f"📈 **ආදායමට වඩා වියදම අඩුයි — ශුද්ධ අතිරික්තය: රු. {surplus_deficit:,.2f}**")
            else:
                st.error(f"📉 **වියදමට වඩා ආදායම අඩුයි — ශුද්ධ ඌණතාවය: රු. {abs(surplus_deficit):,.2f}**")

    with tabs[6]:
        st.subheader("⚖️ වාර්ෂික Balance Sheet (Statement of Financial Position)")
        bs_df, _, _, _ = build_balance_sheet_df(
            df, opening_acc_df, members_df, split_arrears_df, split_open_paid_df,
            seettu_rates_df, seettu_open_df, seettu_excl_df
        )
        st.dataframe(bs_df, use_container_width=True, hide_index=True, column_config=_decimal_column_config(bs_df))

    with tabs[7]:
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
            p_tot_inc = round(float(p_inc["මුදල (රු.)"].sum()), 2) if not p_inc.empty else 0.00
            p_tot_exp = round(float(p_exp["මුදල (රු.)"].sum()), 2) if not p_exp.empty else 0.00
            p_net = round(p_tot_inc - p_tot_exp, 2)

            pc1, pc2 = st.columns(2)
            with pc1:
                st.write("**ආදායම්**")
                st.dataframe(p_inc, use_container_width=True, hide_index=True, column_config=_decimal_column_config(p_inc))
                st.write(f"**මුළු ආදායම: රු. {p_tot_inc:,.2f}**")
            with pc2:
                st.write("**වියදම්**")
                st.dataframe(p_exp, use_container_width=True, hide_index=True, column_config=_decimal_column_config(p_exp))
                st.write(f"**මුළු වියදම: රු. {p_tot_exp:,.2f}**")
            st.write(f"**ශුද්ධ අතිරික්තය / (ඌණතාවය): රු. {p_net:,.2f}**")

        st.divider()

        st.markdown("#### 2. වාර්ෂික Balance Sheet")
        p_bs, p_cash_o, p_bank_o, _ = build_balance_sheet_df(
            df, opening_acc_df, members_df, split_arrears_df, split_open_paid_df,
            seettu_rates_df, seettu_open_df, seettu_excl_df
        )
        st.dataframe(p_bs, use_container_width=True, hide_index=True, column_config=_decimal_column_config(p_bs))

        st.divider()

        st.markdown("#### 3. මුදල් පොත (Cash Book)")
        p_cb = build_cash_book_df(df, round(p_cash_o + p_bank_o, 2))
        if p_cb.empty:
            st.write("මුදල් පොත් සටහන් නොමැත.")
        else:
            st.dataframe(p_cb, use_container_width=True, hide_index=True, column_config=_decimal_column_config(p_cb))

        st.divider()

        st.markdown("#### 4. සාමාජික ශේෂ / අතිරික්ත / ඌණතා වාර්තාව")
        p_mem_sum = build_monthly_member_ledger_df(
            members_df, df, p_ym, fee_rates_df, split_arrears_df, split_open_paid_df,
            seettu_rates_df, seettu_open_df, seettu_excl_df
        )
        st.dataframe(p_mem_sum, use_container_width=True, hide_index=True, column_config=_decimal_column_config(p_mem_sum))

        st.divider()
        show_collection_summary_a4_sheet(
            members_df, df, fee_rates_df, p_ym,
            split_arrears_df, split_open_paid_df,
            key_prefix="print_a4",
            seettu_rates_df=seettu_rates_df, seettu_open_df=seettu_open_df,
            seettu_excl_df=seettu_excl_df
        )

    with tabs[8]:
        st.subheader("🔗 WhatsApp Form Link")
        st.code("https://samithi-system-duyjlqcykegqr2k7keqjsd.streamlit.app/?mode=form")

    st.divider()
    if st.button("🔄 දත්ත නැවත පූරණය කරන්න"):
        st.cache_data.clear()
        st.rerun()
