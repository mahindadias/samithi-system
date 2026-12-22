import io
import re
from datetime import date, datetime, timedelta
from dateutil.relativedelta import relativedelta
import gspread
from google.oauth2.service_account import Credentials
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="වැල්ලවාය කලාප අධ්‍යාපන කාර්යාලය - ගුරු තොරතුරු පද්ධතිය",
    page_icon="🏫",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        .main-header {
            background: linear-gradient(90deg, #1e3a8a 0%, #2563eb 100%);
            color: #fff;
            padding: 14px 22px;
            border-radius: 10px;
            margin-bottom: 14px;
            text-align: center;
        }
        .duration-box {
            background: #f0f9ff;
            border-left: 4px solid #0284c7;
            padding: 8px 12px;
            border-radius: 5px;
            font-weight: 600;
            color: #0369a1;
            margin-top: 4px;
            margin-bottom: 8px;
        }
        .retirement-box {
            background: #fdf4ff;
            border-left: 4px solid #9333ea;
            padding: 8px 12px;
            border-radius: 5px;
            font-weight: 600;
            color: #6b21a8;
            margin-top: 4px;
            margin-bottom: 8px;
        }
        .census-box {
            background: #f0fdf4;
            border-left: 4px solid #16a34a;
            padding: 8px 12px;
            border-radius: 5px;
            font-weight: 600;
            color: #15803d;
            margin-top: 26px;
        }
        .total-banner {
            background: #fefce8;
            border-left: 5px solid #ca8a04;
            padding: 10px 14px;
            border-radius: 6px;
            font-size: 16px;
            font-weight: 700;
            color: #854d0e;
            margin-top: 10px;
            margin-bottom: 12px;
        }
        section[data-testid="stSidebar"] {
            background-color: #f8fafc;
            border-right: 1px solid #e2e8f0;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

SHEET_NAME = "Wellawaya_Teacher_Info"
TEACHERS_WS_NAME = "Teachers"

TEACHER_COLS = [
    "Timestamp",
    "Division",
    "School",
    "Census_No",
    "Teacher_Name",
    "Gender",
    "NIC",
    "DOB",
    "Phone",
    "Address",
    "Qualification",
    "First_Appointment_Date",
    "Total_Service_Duration",
    "Present_School_Date",
    "School_Service_Duration",
    "Appointment_Subject",
    "Appointment_Subject_Other",
    "Other_Subject_1",
    "Other_Subject_2",
    "Other_Subject_3",
    "Transfer_Request",
    "Other_Details",
]

COL_LABELS_SI = {
    "Timestamp": "ඇතුළත් කළ වේලාව",
    "Division": "කොට්ඨාසය",
    "School": "පාසලේ නම",
    "Census_No": "සංගණන අංකය",
    "Teacher_Name": "ගුරුභවතාගේ නම",
    "Gender": "ස්ත්‍රී/පුරුෂ",
    "NIC": "ජා.හැ. අංකය",
    "DOB": "විශ්‍රාම යන දිනය (DOB)",
    "Phone": "දුරකථන අංකය",
    "Address": "ලිපිනය",
    "Qualification": "සුදුසුකම",
    "First_Appointment_Date": "මුල් පත්වීම් දිනය",
    "Total_Service_Duration": "කලාපයේ සේවා කාලය",
    "Present_School_Date": "පාසලට පැමිණි දිනය",
    "School_Service_Duration": "පාසලේ සේවා කාලය",
    "Appointment_Subject": "පත්වීම් විෂය",
    "Appointment_Subject_Other": "වෙනත් ගුරුවරුන් හේතුව",
    "Other_Subject_1": "වෙනත් විෂය 1",
    "Other_Subject_2": "වෙනත් විෂය 2",
    "Other_Subject_3": "වෙනත් විෂය 3",
    "Transfer_Request": "මාරුවීම් ඉල්ලුම්",
    "Other_Details": "වෙනත් විස්තර",
}

SUBJECT_ORDER_LIST = [
    "ප්‍රාථමික ගුරු",
    "ප්‍රාථමික ඉංග්‍රීසි ගුරු",
    "ප්‍රාථමික සෞන්දර්යය ගුරු",
    "විද්‍යාව ගුරු",
    "ගණිතය ගුරු",
    "සිංහල භාෂාව හා සාහිත්‍යය ගුරු",
    "දෙමළ භාෂාව හා සාහිත්‍යය ගුරු",
    "ඉංග්‍රීසි භාෂාව ගුරු",
    "ඉතිහාසය ගුරු",
    "බුද්ධ ධර්මය ගුරු",
    "ශෛවනෙරි ගුරු",
    "ඉස්ලාම් ගුරු",
    "කතෝලික ධර්මය ගුරු",
    "ක්‍රිස්තියානි ධර්මය ගුරු",
    "භූගෝල විද්‍යාව ගුරු",
    "පුරවැසි අධ්‍යාපනය ගුරු",
    "ව්‍යාපාර හා ගිණුම්කරණය ගුරු",
    "ව්‍යවසායකත්ව අධ්‍යානය ගුරු",
    "පාලි ගුරු",
    "සංස්කෘත ගුරු",
    "ප්‍රංශ ගුරු",
    "හින්දි ගුරු",
    "ජපන් ගුරු",
    "අරාබි ගුරු",
    "ජර්මන් ගුරු",
    "චීන ගුරු",
    "රුසියන් ගුරු",
    "කොරියන් ගුරු",
    "දෙවන බස සිංහල ගුරු",
    "දෙවන බස දෙමළ ගුරු",
    "සංගීතය(පෙරදිග) ගුරු",
    "සංගීතය (අපරදිග) ගුරු",
    "සංගීතය (කර්ණාටක) ගුරු",
    "චිත්‍ර ගුරු",
    "නැටුම් (දේශීය) ගුරු",
    "නැටුම්(භාරතීය) ගුරු",
    "නාට්‍ය හා රංග කලාව (සි/දෙ/ඉ)ගුරු",
    "සාහිත්‍ය රසාස්වාදය (සි/දෙ/ඉ) ගුරු",
    "සාහිත්‍ය රසාස්වාදය (අරාබි) ගුරු",
    "තොරතුරු හා සන්නිවේදන තාක්ෂණය ගුරු",
    "කෘෂි හා ආහාර තාක්ෂණය ගුරු",
    "ජලජ ජීව සම්පත් තාක්ෂණය ගුරු",
    "ශිල්ප කලා ගුරු",
    "ගෘහ ආර්ථික විද්‍යාව ගුරු",
    "ප්‍රායෝගික හා තාක්ෂණික කුසලතා ගුරු",
    "නිර්මාණකරණය හා ඉදිකිරීම් තාක්ෂණවේදය",
    "නිර්මාණකරණය හා යාන්ත්‍රික",
    "නිර්මාණකරණය ,විදුලිය හා ඉලෙක්ට්‍රොනික",
    "සෞඛ්‍ය හා ශාරීරික අධ්‍යාපනය ගුරු",
    "සන්නිවේදනය හා මාධ්‍ය අධ්‍යයනය ගුරු",
    "විද්‍යුත් ලේඛනකරණය හා ලඝුලේඛනය ගුරු",
    "රසායන විද්‍යාව ගුරු",
    "භෞතික විද්‍යාව ගුරු",
    "ජීව විද්‍යාව ගුරු",
    "කෘෂි විද්‍යාව ගුරු",
    "සංයුක්ත ගණිතය ගුරු",
    "උසස් ගණිතය ගුරු",
    "උ/පෙළ ගණිතය ගුරු",
    "ඉංජිනේරු තාක්ෂණවේදය ගුරු",
    "ජෛව පද්ධති තාක්ෂණවේදය ගුරු",
    "තාක්ෂණවේදය සඳහා විද්‍යාව ගුරු",
    "උ/පෙළ තොරතුරු සන්නිවේදන තාක්ෂණය",
    "ගිණුම්කරණය ගුරු",
    "ව්‍යාපාර අධ්‍යනය ගුරු",
    "ව්‍යාපාර සංඛ්‍යානය ගුරු",
    "තර්ක ශාස්ත්‍රය හා විද්‍යාත්මක ක්‍රමය ගුරු",
    "ආර්ථික විද්‍යාව ගුරු",
    "උ/පෙළ භූගෝල විද්‍යාව ගුරු",
    "දේශපාලන විද්‍යාව ගුරු",
    "උ/පෙළ ගෘහ ආර්ථික විද්‍යාව ගුරු",
    "ඉතිහාසය (ඉන්දීය/යුරෝපා/නූතන ලෝක) ගුරු",
    "සිවිල් තාක්ෂණ වේදය ගුරු",
    "යාන්ත්‍රික තාක්ෂණ වේදය ගුරු",
    "විදුලිය,ඉලෙක්ට්‍රොනික සහ තොරතුරු",
    "ආහාර හා තාක්ෂණ වේදය ගුරු",
    "කෘෂි තාක්ෂණ වේදය ගුරු",
    "ජෛව සම්පත් තාක්ෂණ වේදය ගුරු",
    "උ/පෙළ සන්නිවේදනය හා මාධ්‍ය අධ්‍යනය ගුරු",
    "බෞද්ධ ශිෂ්ටාචාරය ගුරු",
    "ක්‍රිස්තියානි ශිෂ්ටාචාරය ගුරු",
    "හින්දු ශිෂ්ටාචාරය ගුරු",
    "ඉස්ලාම් ශිෂ්ටාචාරය ගුරු",
    "ග්‍රීක් හා රෝම ශිෂ්ටාචාරය ගුරු",
    "උ/පෙළ බුද්ධ ධර්මය ශිෂ්ටාචාරය ගුරු",
    "උ/පෙළ හින්දු ධර්මය",
    "උ/පෙළ ක්‍රිස්තියානි ධර්මය ශිෂ්ටාචාරය",
    "උ/පෙළ ඉස්ලාම් ශිෂ්ටාචාරය ගුරු",
    "උ/පෙළ චිත්‍ර ගුරු",
    "උ/පෙළ නර්තනය (දේශීය) ගුරු",
    "උ/පෙළ නර්තනය (භරත) ගුරු",
    "උ/පෙළ පෙරදිග සංගීතය ගුරු",
    "උ/පෙළ කර්ණාටක සංගීතය ගුරු",
    "උ/පෙළ බටහිර සංගීතය ගුරු",
    "උ/පෙළ නාට්‍ය හා රංග කලාව ගුරු",
    "උ/පෙළ සිංහල ගුරු",
    "උ/පෙළ දෙමළ ගුරු",
    "උ/පෙළ ඉංග්‍රීසි ගුරු",
    "උ/පෙළ පාලි ගුරු",
    "උ/පෙළ සංස්කෘත ගුරු",
    "උ/පෙළ අරාබි ගුරු",
    "උ/පෙළ ප්‍රංශ ගුරු",
    "උ/පෙළ චීන ගුරු",
    "උ/පෙළ ජපන් ගුරු",
    "උ/පෙළ ජර්මන් ගුරු",
    "උ/පෙළ රුසියන් ගුරු",
    "උ/පෙළ මැලේ ගුරු",
    "උ/පෙළ හින්දි ගුරු",
    "උ/පෙළ කොරියන් ගුරු",
    "ළමා මනෝවිද්‍යාව ආරක්ෂණය ගුරු",
    "සෞඛ්‍ය හා සමාජ ආරක්ෂණය ගුරු",
    "ශාරීරික අධ්‍යාපනය හා ක්‍රීඩා ගුරු",
    "ප්‍රාසාංගික කලාව",
    "කාර්ය සිද්ධි කළමණාකරණය ගුරු",
    "උ/පෙළ ශිල්ප කලා ගුරු",
    "අභ්‍යන්තර නිර්මාණකරණය ගුරු",
    "විලාසිතා නිර්මාණකරණය ගුරු",
    "ග්‍රැෆික් නිර්මාණකරණය ගුරු",
    "අලෙවිකරණය ගුරු",
    "ප්‍රදර්ශන නිර්මාණකරණය ගුරු",
    "ව්‍යවහාරික උද්‍යාන විද්‍යා තාක්ෂණ අධ්‍යනය",
    "පශු සම්පත්නිෂ්පාදන තාක්ෂණ අධ්‍යානය ගුරු",
    "ආහාර නිෂ්පාදන තාක්ෂණ අධ්‍යානය ගුරු",
    "ජලජ සම්පත් තාක්ෂණ අධ්‍යානය ගුරු",
    "වැවිලි බෝග නිෂ්පාදන තාක්ෂණ අධ්‍යානය ගුරු",
    "ඉදිකිරීම් තාක්ෂණ අධ්‍යානය ගුරු",
    "මෝටර් යාන්ත්‍රික තාක්ෂණ අධ්‍යනය ගුරු",
    "විදුලිය හා ඉලෙක්ට්‍රොනික තාක්ෂණ",
    "පේෂකර්මා හා ඇගලුම් තාක්ෂණ අධ්‍යයනය",
    "ලෝහ සැකසුම් තාක්ෂණ අධ්‍යායනය ගුරු",
    "ඇලුමිනියම් පිරිසැකසුම් තාක්ෂණ අධ්‍යායනය",
    "පරිගණක දෘඩාංග සහ ජාලකරණය ගුරු",
    "නිෂ්පාදනය ගුරු",
    "සංචරණය හා ආගන්තුක සත්කාර ගුරු",
    "සැපයුම් කළමනාකරණය ගුරු",
    "සාමාන්‍ය තොරතුරු තාක්ෂණය (GIT) ගුරු",
    "සාමාන්‍ය ඉංග්‍රීසි ගුරු",
    "ද්විතීයික (6 - 11) අධීක්ෂක ගුරුවරු",
    "උ/පෙළ අධීක්ෂක ගුරුවරුන්",
    "පරිගණක විද්‍යාගාරය සඳහා ගුරුවරුන් (IT)",
    "විද්‍යා ක්ෂේත්‍ර මධ්‍යස්ථානයක් සඳහා ගුරුවරුන්",
    "ශිෂ්‍ය උපදේශන කාර්යයේ නියුතු ගුරුවරුන්",
    "පුස්තකාල කටයුතු භාර ගුරුවරුන්",
    "විශේෂ අධ්‍යාපන ගුරුවරුන්",
    "වැඩබලන විදුහල්පති",
    "වෙනත් ගුරුවරුන්",
    "සහකාර විදුහල්පති",
    "*නියෝජ්‍ය විදුහල්පති",
    "*විදුහල්පති",
]

PRINCIPAL_ORDER_INDEX = SUBJECT_ORDER_LIST.index("*විදුහල්පති")
UNLISTED_AFTER_PRINCIPAL_RANK = PRINCIPAL_ORDER_INDEX + 1
EMPTY_SUBJECT_RANK = PRINCIPAL_ORDER_INDEX + 2

_EXACT_OR_ALIAS_MAP = {
    "ප්‍රාථමික": "ප්‍රාථමික ගුරු",
    "විද්‍යාව": "විද්‍යාව ගුරු",
    "ගණිතය": "ගණිතය ගුරු",
    "සිංහල": "සිංහල භාෂාව හා සාහිත්‍යය ගුරු",
    "ඉංග්‍රීසි": "ඉංග්‍රීසි භාෂාව ගුරු",
    "ඉතිහාසය": "ඉතිහාසය ගුරු",
    "බුද්ධ ධර්මය": "බුද්ධ ධර්මය ගුරු",
    "වැ.බ විදුහල්පති": "වැඩබලන විදුහල්පති",
    "නි.විදුහල්පති": "*නියෝජ්‍ය විදුහල්පති",
    "විදුහල්පති": "*විදුහල්පති",
}

DEFAULT_LISTS = {
    "Divisions": ["වැල්ලවාය", "බුත්තල"],
    "Subjects": list(SUBJECT_ORDER_LIST),
    "Qualifications": [
        "ජාතික අධ්‍යාපන විද්‍යාපීඨ ඩිප්ලෝමා (NCOE)",
        "විද්‍යාපීඨ / ගුරු අභ්‍යාස විද්‍යාල සහතිකය",
        "උපාධිය (B.A. / B.Sc. / B.Com.)",
        "පශ්චාත් උපාධි අධ්‍යාපන ඩිප්ලෝමා (PGDE)",
        "ශ්‍රී ලංකා ගුරු සේවා ඩිප්ලෝමා / අධ්‍යාපනපති (M.Ed.)",
        "වෙනත්",
    ],
    "Transfer_Types": [
        "ඉල්ලුම් කර නැත",
        "අන්තර් කලාප",
        "අන්තර් පළාත්",
        "ජාතික පාසල්",
    ],
}


def normalize_subject_text(val: str) -> str:
    txt = re.sub(r"\s+", " ", str(val or "").strip())
    return re.sub(r"\s*,\s*", ",", txt).lower()


def canonical_subject_label(sub_name: str) -> str:
    raw = re.sub(r"\s+", " ", str(sub_name or "").strip())
    if not raw or raw == "සඳහන් කර නැත":
        return "සඳහන් කර නැත"
    return _EXACT_OR_ALIAS_MAP.get(raw, raw)


def subject_rank(sub_name: str) -> tuple[int, str]:
    raw = re.sub(r"\s+", " ", str(sub_name or "").strip())
    if not raw or raw == "සඳහන් කර නැත":
        return (EMPTY_SUBJECT_RANK, raw)
    canon = canonical_subject_label(raw)
    if canon in SUBJECT_ORDER_LIST:
        return (SUBJECT_ORDER_LIST.index(canon), raw)
    if raw in SUBJECT_ORDER_LIST:
        return (SUBJECT_ORDER_LIST.index(raw), raw)
    return (UNLISTED_AFTER_PRINCIPAL_RANK, raw)


def sort_subjects_by_custom_order(subjects: list[str]) -> list[str]:
    return sorted(subjects, key=subject_rank)


def normalize_school_label(val: str) -> str:
    txt = str(val or "").strip()
    if not txt or txt.lower() in ("nan", "none", "null", "-"):
        return "පාසල සඳහන් කර නැත"
    return txt


def normalize_nic(nic_val: str) -> str:
    return re.sub(r"[\s\-'\"]+", "", str(nic_val or "")).rstrip(",").upper()


def is_valid_nic(nic_val: str) -> bool:
    s = normalize_nic(nic_val)
    return bool(re.match(r"^\d{9}[VX]$", s) or re.match(r"^\d{12}$", s))


def parse_date_safe(val) -> date | None:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    txt = str(val).strip()
    if not txt or txt.lower() in ("nan", "none", "null", "-", "nat"):
        return None
    txt = txt.split(" ")[0].strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(txt, fmt).date()
        except ValueError:
            pass
    try:
        ts = pd.to_datetime(txt, errors="coerce")
        return None if pd.isna(ts) else ts.date()
    except Exception:
        return None


def parse_flexible_date(val) -> date | None:
    if val is None or val == "":
        return None
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    txt = str(val).strip()
    if not txt:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%Y/%m/%d", "%d-%m-%Y", "%m-%d-%Y"):
        try:
            return datetime.strptime(txt, fmt).date()
        except ValueError:
            pass
    return parse_date_safe(txt)


def format_date_input_text(val) -> str:
    d = parse_flexible_date(val)
    return d.strftime("%Y-%m-%d") if d else (str(val).strip() if val else "")


def parse_dob_from_nic(nic_val: str) -> date | None:
    s = normalize_nic(nic_val)
    if not is_valid_nic(s):
        return None

    m12 = re.match(r"^(\d{4})(\d{3})\d{5}$", s)
    m9 = re.match(r"^(\d{2})(\d{3})\d{3}[VX]$", s)

    if m12:
        year = int(m12.group(1))
        days = int(m12.group(2))
    elif m9:
        year = 1900 + int(m9.group(1))
        days = int(m9.group(2))
    else:
        return None

    if days > 500:
        days -= 500

    is_leap = (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)
    max_days = 366 if is_leap else 365
    if days < 1 or days > max_days:
        return None

    if not is_leap and days > 59:
        days -= 1

    try:
        return date(year, 1, 1) + timedelta(days=days - 1)
    except Exception:
        return None


def calc_pension_date_from_nic(nic_val: str) -> str:
    dob = parse_dob_from_nic(nic_val)
    if not dob:
        return ""
    return (dob + relativedelta(years=60)).strftime("%Y-%m-%d")


def calc_duration(d):
    if not d:
        return ""
    dt = d if isinstance(d, date) else parse_flexible_date(d)
    if not dt:
        return ""
    today = date.today()
    if dt > today:
        return "වලංගු නොවන දිනයකි"
    diff = relativedelta(today, dt)
    return f"වසර {diff.years}, මාස {diff.months}, දින {diff.days}"


def enrich_teachers_df(df_t: pd.DataFrame) -> tuple[pd.DataFrame, bool]:
    if df_t is None or df_t.empty:
        return pd.DataFrame(columns=TEACHER_COLS), False
    work = df_t.copy().reindex(columns=TEACHER_COLS, fill_value="").fillna("").astype(str)
    changed = False
    for idx, r in work.iterrows():
        nic_s = str(r.get("NIC", "")).strip()
        pension_s = calc_pension_date_from_nic(nic_s)
        if str(r.get("DOB", "")).strip() != pension_s:
            work.at[idx, "DOB"] = pension_s
            changed = True

        fd_d = parse_flexible_date(r.get("First_Appointment_Date", ""))
        if fd_d:
            dur = calc_duration(fd_d)
            if str(r.get("Total_Service_Duration", "")).strip() != dur:
                work.at[idx, "Total_Service_Duration"] = dur
                changed = True

        sd_d = parse_flexible_date(r.get("Present_School_Date", ""))
        if sd_d:
            dur = calc_duration(sd_d)
            if str(r.get("School_Service_Duration", "")).strip() != dur:
                work.at[idx, "School_Service_Duration"] = dur
                changed = True
    return work, changed


def deduplicate_teachers_df(df_t: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    if df_t is None or df_t.empty:
        return pd.DataFrame(columns=TEACHER_COLS), 0
    work, _ = enrich_teachers_df(df_t)
    work["_nic_norm"] = work["NIC"].apply(normalize_nic)
    non_empty = work[work["_nic_norm"] != ""]
    empty = work[work["_nic_norm"] == ""]
    before_cnt = len(non_empty)
    dedup_non_empty = non_empty.drop_duplicates(subset=["_nic_norm"], keep="last")
    removed_cnt = before_cnt - len(dedup_non_empty)
    combined = pd.concat([dedup_non_empty, empty], ignore_index=True).drop(columns=["_nic_norm"])
    return combined, removed_cnt


def enable_keyboard_nav():
    components.html(
        """
        <script>
        const doc = window.parent.document;
        if (!doc.__wellawayaKeyNav) {
            doc.__wellawayaKeyNav = true;
            doc.addEventListener("keydown", function(e) {
                const el = doc.activeElement;
                if (!el) return;
                const tag = el.tagName.toLowerCase();
                if (tag === "textarea" && e.key === "Enter") return;
                if (tag === "button") return;
                if (el.getAttribute("role") === "combobox" && (e.key === "ArrowDown" || e.key === "ArrowUp")) return;
                if (e.key === "Enter" || e.key === "ArrowDown" || e.key === "ArrowUp") {
                    if (e.key === "Enter") e.preventDefault();
                    const list = Array.from(doc.querySelectorAll('input:not([disabled]):not([type="hidden"]), textarea:not([disabled])'));
                    const i = list.indexOf(el);
                    if (i === -1) return;
                    if (e.key === "ArrowUp" && i > 0) {
                        e.preventDefault();
                        list[i - 1].focus();
                    } else if ((e.key === "Enter" || e.key === "ArrowDown") && i < list.length - 1) {
                        e.preventDefault();
                        list[i + 1].focus();
                    }
                }
            });
        }
        </script>
        """,
        height=0,
        width=0,
    )


def _normalize_service_account_info(raw_info: dict) -> dict:
    info = dict(raw_info)
    pk = info.get("private_key", "")
    if isinstance(pk, str):
        pk = pk.replace("\r\n", "\n").replace("\\r\\n", "\n").replace("\\n", "\n").strip()
        if pk and not pk.endswith("\n"):
            pk += "\n"
        info["private_key"] = pk
    return info


@st.cache_resource
def get_client():
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]
    if "gcp_service_account" in st.secrets:
        info = _normalize_service_account_info(st.secrets["gcp_service_account"])
        creds = Credentials.from_service_account_info(info, scopes=scopes)
    else:
        creds = Credentials.from_service_account_file("credentials.json", scopes=scopes)
    return gspread.authorize(creds)


def get_sheet():
    return get_client().open(SHEET_NAME)


def ensure_ws(sh, title: str, headers: list[str], rows: int = 1500):
    try:
        ws = sh.worksheet(title)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(title=title, rows=rows, cols=max(24, len(headers) + 2))
        ws.update("A1", [headers], value_input_option="USER_ENTERED")
        return ws
    if not [str(h).strip() for h in ws.row_values(1)]:
        ws.update("A1", [headers], value_input_option="USER_ENTERED")
    return ws


def _col_letter(col_idx_1based: int) -> str:
    letters = ""
    n = col_idx_1based
    while n > 0:
        n, rem = divmod(n - 1, 26)
        letters = chr(65 + rem) + letters
    return letters


def sync_dob_column_to_sheet(ws_t, df_clean: pd.DataFrame):
    headers_raw = ws_t.row_values(1)
    headers_norm = [str(h).strip().upper() for h in headers_raw]
    if "DOB" not in headers_norm or df_clean.empty:
        return
    dob_col_idx = headers_norm.index("DOB") + 1
    col_let = _col_letter(dob_col_idx)
    vals = [[str(x).strip()] for x in df_clean["DOB"].tolist()]
    ws_t.update(f"{col_let}2:{col_let}{len(vals) + 1}", vals, value_input_option="USER_ENTERED")


def load_sheet_data(auto_sync_dob: bool = True, force_sync: bool = False):
    sh = get_sheet()
    ws_t = ensure_ws(sh, TEACHERS_WS_NAME, TEACHER_COLS, rows=1500)
    t_vals = ws_t.get_all_values()
    changed = False
    if len(t_vals) > 1:
        raw_hdrs = [str(h).strip() for h in t_vals[0]]
        non_empty_rows = [
            (list(r) + [""] * len(raw_hdrs))[: len(raw_hdrs)]
            for r in t_vals[1:]
            if any(str(x).strip() for x in r)
        ]
        if non_empty_rows:
            df_t, changed = enrich_teachers_df(pd.DataFrame(non_empty_rows, columns=raw_hdrs))
            if auto_sync_dob and (changed or force_sync):
                sync_dob_column_to_sheet(ws_t, df_t)
        else:
            df_t = pd.DataFrame(columns=TEACHER_COLS)
    else:
        df_t = pd.DataFrame(columns=TEACHER_COLS)

    ws_s = ensure_ws(sh, "Schools", ["Division", "School", "Census_No"], rows=300)
    s_vals = ws_s.get_all_values()
    if len(s_vals) > 1:
        s_hdrs = [str(h).strip() for h in s_vals[0]]
        non_empty_s = [(list(r) + [""] * len(s_hdrs))[: len(s_hdrs)] for r in s_vals[1:] if any(str(x).strip() for x in r)]
        df_s = pd.DataFrame(non_empty_s, columns=s_hdrs).reindex(columns=["Division", "School", "Census_No"], fill_value="").fillna("").astype(str) if non_empty_s else pd.DataFrame(columns=["Division", "School", "Census_No"])
    else:
        df_s = pd.DataFrame(columns=["Division", "School", "Census_No"])

    ws_l = ensure_ws(sh, "Lists", ["Divisions", "Subjects", "Qualifications", "Transfer_Types"], rows=250)
    l_vals = ws_l.get_all_values()
    lists_dict = {k: list(v) for k, v in DEFAULT_LISTS.items()}
    if len(l_vals) > 1 and "Divisions" in [str(x).strip() for x in l_vals[0]]:
        l_hdrs = [str(h).strip() for h in l_vals[0]]
        df_l = pd.DataFrame([(list(r) + [""] * len(l_hdrs))[: len(l_hdrs)] for r in l_vals[1:]], columns=l_hdrs)
        for k in DEFAULT_LISTS:
            if k in df_l.columns:
                vals = [str(x).strip() for x in df_l[k].tolist() if str(x).strip()]
                if vals:
                    lists_dict[k] = list(dict.fromkeys(vals))
    lists_dict["Subjects"] = sort_subjects_by_custom_order(list(dict.fromkeys(SUBJECT_ORDER_LIST + lists_dict["Subjects"])))
    return df_t, df_s, lists_dict, changed


def append_teacher_row(row_dict: dict):
    sh = get_sheet()
    ws_t = ensure_ws(sh, TEACHERS_WS_NAME, TEACHER_COLS, rows=1500)
    enriched, _ = enrich_teachers_df(pd.DataFrame([row_dict]))
    row_map = {c: str(enriched.iloc[0].get(c, "")).strip() for c in TEACHER_COLS}

    sheet_hdrs = [str(h).strip() for h in ws_t.row_values(1)]
    if sheet_hdrs:
        ordered = [row_map.get(h, "") for h in sheet_hdrs]
    else:
        ordered = [row_map.get(c, "") for c in TEACHER_COLS]

    ws_t.append_row(ordered, value_input_option="USER_ENTERED")
    cur_df = st.session_state.get("df_teachers", pd.DataFrame(columns=TEACHER_COLS))
    new_row_df = pd.DataFrame([row_map], columns=TEACHER_COLS)
    st.session_state["df_teachers"] = pd.concat([cur_df, new_row_df], ignore_index=True)


def build_excel_download(df_out: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    safe_out = df_out.reindex(columns=[c for c in TEACHER_COLS if c != "Timestamp"], fill_value="")
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        safe_out.rename(columns=COL_LABELS_SI).to_excel(writer, index=False, sheet_name="Teachers")
    return buf.getvalue()


def render_grouped_school_view(df_in: pd.DataFrame, title: str = "🏫 පාසල් අනුව වාර්තාව"):
    st.markdown(f"#### {title}")
    if df_in is None or df_in.empty:
        st.info("පෙන්වීමට දත්ත නැත.")
        return

    view_df = df_in.copy()
    if "School" not in view_df.columns:
        view_df["School"] = "පාසල සඳහන් කර නැත"
    view_df["_sch_grp"] = view_df["School"].apply(normalize_school_label)

    display_cols = [c for c in TEACHER_COLS if c != "Timestamp"]
    for school_name, grp in view_df.groupby("_sch_grp", sort=False):
        with st.expander(f"{school_name} ({len(grp)})", expanded=False):
            safe_grp = grp.reindex(columns=display_cols, fill_value="")
            st.dataframe(safe_grp.rename(columns=COL_LABELS_SI), use_container_width=True, hide_index=True)


if "loaded" not in st.session_state:
    try:
        t_df, s_df, l_dict, _ = load_sheet_data(auto_sync_dob=True, force_sync=False)
        st.session_state["df_teachers"] = t_df
        st.session_state["df_schools"] = s_df
        st.session_state["lists_dict"] = l_dict
        st.session_state["loaded"] = True
    except Exception as e:
        st.error(f"Google Sheet සම්බන්ධ වීමේ දෝෂයක්: {e}")
        st.stop()

st.session_state.setdefault("nav", "🔍 සෙවීම (Search & Pension Year Range)")
st.session_state.setdefault("entry_draft", {
    "division": None,
    "school": "-- පාසල තෝරන්න --",
    "name": "",
    "gender": "ස්ත්‍රී",
    "nic": "",
    "phone": "",
    "address": "",
    "qual": None,
    "transfer": None,
    "first_date": "",
    "sch_date": "",
    "app_sub": None,
    "app_sub_other": "",
    "os1": "නැත",
    "os2": "නැත",
    "os3": "නැත",
    "other_details": "",
})
st.session_state.setdefault("search_filters", {
    "nic": "",
    "name": "",
    "schools": [],
    "subjs": [],
    "genders": [],
    "divs": [],
    "use_year_range": False,
    "year_from": 2026,
    "year_to": 2035,
    "ret_from": None,
    "ret_to": None,
    "only_invalid_nic": False,
})

with st.sidebar:
    st.markdown("### 🏫 කාර්යාල පද්ධතිය")
    nav = st.radio(
        "ප්‍රධාන මෙනුව",
        [
            "🔍 සෙවීම (Search & Pension Year Range)",
            "📝 ඇතුළත් කිරීම",
            "📋 නාමලේඛනය",
        ],
        key="nav",
    )
    st.divider()
    st.caption(f"Sheet: **{SHEET_NAME}** → **{TEACHERS_WS_NAME}**")
    if st.button("🔄 Force Sync DOB Pension Dates", use_container_width=True):
        t_df, s_df, l_dict, _ = load_sheet_data(auto_sync_dob=True, force_sync=True)
        st.session_state["df_teachers"] = t_df
        st.session_state["df_schools"] = s_df
        st.session_state["lists_dict"] = l_dict
        st.toast("DOB column force-synced from system!")

st.markdown(
    """
    <div class="main-header">
        <h2>🏫 වැල්ලවාය කලාප අධ්‍යාපන කාර්යාලය</h2>
        <p style="margin:0;">ගුරු තොරතුරු කළමනාකරණ පද්ධතිය (System Auto DOB Pension Date)</p>
    </div>
    """,
    unsafe_allow_html=True,
)

enable_keyboard_nav()

df_teachers, _ = enrich_teachers_df(st.session_state["df_teachers"])
df_schools = st.session_state["df_schools"]
lists_dict = st.session_state["lists_dict"]
draft = st.session_state["entry_draft"]

if nav == "🔍 සෙවීම (Search & Pension Year Range)":
    st.subheader("🔍 Pension Year Range / Date Search")
    if df_teachers.empty:
        st.info("Google Sheet එකේ දත්ත නැත.")
    else:
        clean_df, _ = deduplicate_teachers_df(df_teachers)
        invalid_cnt = int((~clean_df["NIC"].apply(is_valid_nic)).sum())
        if invalid_cnt > 0:
            st.warning(f"⚠️ වැරදි NIC තියෙන rows {invalid_cnt}ක් හමුවුණා — ඒවායේ Pension Date හිස්ව තබා ඇත.")

        sf = st.session_state["search_filters"]
        school_opts = sorted({normalize_school_label(x) for x in clean_df["School"].unique()})
        raw_subs = [str(x).strip() for x in clean_df["Appointment_Subject"].unique() if str(x).strip()]
        subj_unique = sort_subjects_by_custom_order(list(dict.fromkeys(raw_subs + [canonical_subject_label(x) for x in raw_subs])))
        gender_unique = sorted([x for x in clean_df["Gender"].unique() if str(x).strip()])

        with st.form("search_form"):
            s1, s2, s3 = st.columns(3)
            with s1:
                f_nic = st.text_input("🆔 NIC (පරණ V/X හෝ අලුත් 12)", value=sf["nic"]).strip()
            with s2:
                f_name = st.text_input("👤 නම", value=sf["name"]).strip()
            with s3:
                f_schools = st.multiselect("🏫 පාසල්", school_opts, default=[x for x in sf["schools"] if x in school_opts])

            s4, s5, s6 = st.columns([2.5, 1.25, 1.25])
            with s4:
                f_subjs = st.multiselect("📚 විෂය", subj_unique, default=[x for x in sf["subjs"] if x in subj_unique])
            with s5:
                f_genders = st.multiselect("⚧ Gender", gender_unique, default=[x for x in sf["genders"] if x in gender_unique])
            with s6:
                f_divs = st.multiselect("📍 කොට්ඨාස", lists_dict["Divisions"], default=[x for x in sf["divs"] if x in lists_dict["Divisions"]])

            y1, y2, y3, y4, y5 = st.columns([1.3, 1.5, 1.5, 1.8, 1.8])
            with y1:
                f_use_yr = st.checkbox("Year Range Enable", value=bool(sf["use_year_range"]))
            with y2:
                f_yr_from = st.number_input("Pension Year සිට", min_value=1990, max_value=2100, value=int(sf["year_from"]), step=1)
            with y3:
                f_yr_to = st.number_input("Pension Year දක්වා", min_value=1990, max_value=2100, value=int(sf["year_to"]), step=1)
            with y4:
                f_ret_from = st.date_input("Exact Date සිට", value=sf["ret_from"], min_value=date(1990, 1, 1), max_value=date(2100, 12, 31))
            with y5:
                f_ret_to = st.date_input("Exact Date දක්වා", value=sf["ret_to"], min_value=date(1990, 1, 1), max_value=date(2100, 12, 31))

            f_only_inv = st.checkbox("⚠️ වැරදි NIC තියෙන අය පමණක් පෙන්වන්න", value=bool(sf.get("only_invalid_nic", False)))

            b1, b2 = st.columns([2, 1])
            with b1:
                apply_btn = st.form_submit_button("🔍 Search Apply", type="primary", use_container_width=True)
            with b2:
                reset_btn = st.form_submit_button("🧹 Reset Filters", use_container_width=True)

        if apply_btn:
            st.session_state["search_filters"] = {
                "nic": f_nic, "name": f_name, "schools": f_schools, "subjs": f_subjs,
                "genders": f_genders, "divs": f_divs, "use_year_range": bool(f_use_yr),
                "year_from": int(f_yr_from), "year_to": int(f_yr_to),
                "ret_from": f_ret_from, "ret_to": f_ret_to,
                "only_invalid_nic": bool(f_only_inv),
            }
            sf = st.session_state["search_filters"]
        elif reset_btn:
            st.session_state["search_filters"] = {
                "nic": "", "name": "", "schools": [], "subjs": [], "genders": [], "divs": [],
                "use_year_range": False, "year_from": 2026, "year_to": 2035,
                "ret_from": None, "ret_to": None, "only_invalid_nic": False,
            }
            sf = st.session_state["search_filters"]

        res_df = clean_df.copy()
        if sf.get("only_invalid_nic"):
            res_df = res_df[~res_df["NIC"].apply(is_valid_nic)]
        if sf["divs"]:
            res_df = res_df[res_df["Division"].astype(str).str.strip().isin(set(sf["divs"]))]
        if sf["schools"]:
            res_df = res_df[res_df["School"].apply(normalize_school_label).isin(set(sf["schools"]))]
        if sf["subjs"]:
            q_norms = {normalize_subject_text(x) for x in sf["subjs"]}
            q_canons = {canonical_subject_label(x) for x in sf["subjs"]}
            res_df = res_df[res_df["Appointment_Subject"].apply(lambda v: normalize_subject_text(v) in q_norms or canonical_subject_label(v) in q_canons)]
        if sf["genders"]:
            res_df = res_df[res_df["Gender"].astype(str).str.strip().isin(set(sf["genders"]))]
        if sf["nic"]:
            res_df = res_df[res_df["NIC"].apply(normalize_nic).str.contains(normalize_nic(sf["nic"]), na=False, regex=False)]
        if sf["name"]:
            res_df = res_df[res_df["Teacher_Name"].str.contains(sf["name"], case=False, na=False, regex=False)]

        if sf["use_year_range"]:
            yr_min = min(int(sf["year_from"]), int(sf["year_to"]))
            yr_max = max(int(sf["year_from"]), int(sf["year_to"]))
            def _in_yr_range(row) -> bool:
                d_p = parse_date_safe(row.get("DOB", "")) or parse_date_safe(calc_pension_date_from_nic(row.get("NIC", "")))
                return d_p is not None and yr_min <= d_p.year <= yr_max
            res_df = res_df[res_df.apply(_in_yr_range, axis=1)]

        ret_from_d = parse_date_safe(sf.get("ret_from"))
        ret_to_d = parse_date_safe(sf.get("ret_to"))
        if ret_from_d or ret_to_d:
            def _in_date_range(row) -> bool:
                d_p = parse_date_safe(row.get("DOB", "")) or parse_date_safe(calc_pension_date_from_nic(row.get("NIC", "")))
                if d_p is None:
                    return False
                if ret_from_d and d_p < ret_from_d:
                    return False
                if ret_to_d and d_p > ret_to_d:
                    return False
                return True
            res_df = res_df[res_df.apply(_in_date_range, axis=1)]

        display_cols = [c for c in TEACHER_COLS if c != "Timestamp"]
        st.dataframe(res_df[display_cols].rename(columns=COL_LABELS_SI), use_container_width=True, hide_index=True, height=420)
        render_grouped_school_view(res_df, title="🏫 පාසල් අනුව Search ප්‍රතිඵල")
        st.markdown(f'<div class="total-banner">📊 මුළු ගුරුවරු ගණන: {len(res_df)}</div>', unsafe_allow_html=True)
        st.download_button(
            "📊 Excel (.xlsx) Download",
            data=build_excel_download(res_df[display_cols]),
            file_name="wellawaya_pension_search.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

elif nav == "📝 ඇතුළත් කිරීම":
    st.subheader("📝 ගුරු තොරතුරු ඇතුළත් කිරීම")
    divs = lists_dict["Divisions"]
    cur_div = draft["division"] if draft["division"] in divs else divs[0]
    c1, c2, c3 = st.columns([2, 3, 2])
    with c1:
        division = st.selectbox("කොට්ඨාසය *", divs, index=divs.index(cur_div))
        draft["division"] = division
    sch_df = df_schools[df_schools["Division"] == division].sort_values("School")
    sch_opts = ["-- පාසල තෝරන්න --"] + sch_df["School"].tolist()
    cur_sch = draft["school"] if draft["school"] in sch_opts else "-- පාසල තෝරන්න --"
    with c2:
        school = st.selectbox("පාසලේ නම *", sch_opts, index=sch_opts.index(cur_sch))
        draft["school"] = school
    census_no = ""
    if school != "-- පාසල තෝරන්න --":
        m = sch_df[sch_df["School"] == school]
        if not m.empty:
            census_no = str(m.iloc[0]["Census_No"]).strip()
    with c3:
        st.markdown(f'<div class="census-box">සංගණන අංකය: {census_no or "---"}</div>', unsafe_allow_html=True)

    date_mode = st.radio(
        "දිනය ඇතුළත් කරන ක්‍රමය",
        ["⌨️ Type Date (YYYY-MM-DD / DD/MM/YYYY)", "📅 Calendar Picker"],
        horizontal=True,
        index=0,
    )

    p1, p2, p3 = st.columns([3, 1.5, 2])
    with p1:
        name = st.text_input("ගුරුභවතාගේ සම්පූර්ණ නම *", value=draft["name"], placeholder="නම type කරන්න")
        draft["name"] = name
    with p2:
        g_opts = ["ස්ත්‍රී", "පුරුෂ"]
        gender = st.selectbox("ස්ත්‍රී / පුරුෂ භාවය", g_opts, index=g_opts.index(draft["gender"]) if draft["gender"] in g_opts else 0)
        draft["gender"] = gender
    with p3:
        nic = st.text_input(
            "ජාතික හැඳුනුම්පත් අංකය (NIC) *",
            value=draft["nic"],
            placeholder="උදා: 847420545V හෝ 198060302310",
        )
        draft["nic"] = nic

    nic_clean = nic.strip()
    pension_dob_str = calc_pension_date_from_nic(nic_clean) if nic_clean else ""
    if nic_clean and not is_valid_nic(nic_clean):
        st.caption("⚠️ NIC format එක සම්පූර්ණ නැත්නම්/වැරදි නම් save වුණත් DOB හිස්ව තබනු ලැබේ.")
    st.markdown(f'<div class="retirement-box">DOB (විශ්‍රාම යන දිනය - 60): {pension_dob_str or "---"}</div>', unsafe_allow_html=True)

    p4, p5 = st.columns(2)
    with p4:
        phone = st.text_input("දුරකථන අංකය", value=draft["phone"], placeholder="උදා: 071-1234567")
        draft["phone"] = phone
    with p5:
        address = st.text_input("පෞද්ගලික ලිපිනය", value=draft["address"], placeholder="ලිපිනය type කරන්න")
        draft["address"] = address

    s1, s2 = st.columns([3, 2])
    with s1:
        q_list = lists_dict["Qualifications"]
        cur_q = draft["qual"] if draft["qual"] in q_list else q_list[0]
        qual = st.selectbox("සුදුසුකම", q_list, index=q_list.index(cur_q))
        draft["qual"] = qual
    with s2:
        t_list = lists_dict["Transfer_Types"]
        cur_t = draft["transfer"] if draft["transfer"] in t_list else t_list[0]
        transfer = st.selectbox("මාරුවීම් ඉල්ලුම්", t_list, index=t_list.index(cur_t))
        draft["transfer"] = transfer

    d1, d2 = st.columns(2)
    with d1:
        if date_mode.startswith("⌨️"):
            first_date_raw = st.text_input(
                "මුල් පත්වීම් දිනය (Type)",
                value=format_date_input_text(draft["first_date"]),
                placeholder="YYYY-MM-DD හෝ DD/MM/YYYY",
            )
            first_date = parse_flexible_date(first_date_raw)
            draft["first_date"] = first_date_raw
        else:
            first_date = st.date_input(
                "මුල් පත්වීම් දිනය",
                value=parse_flexible_date(draft["first_date"]),
                min_value=date(1975, 1, 1),
                max_value=date.today(),
            )
            draft["first_date"] = first_date.strftime("%Y-%m-%d") if first_date else ""
        total_dur = calc_duration(first_date)
        st.markdown(f'<div class="duration-box">කලාපයේ සේවා කාලය: {total_dur or "---"}</div>', unsafe_allow_html=True)

    with d2:
        if date_mode.startswith("⌨️"):
            sch_date_raw = st.text_input(
                "පාසලට පැමිණි දිනය (Type)",
                value=format_date_input_text(draft["sch_date"]),
                placeholder="YYYY-MM-DD හෝ DD/MM/YYYY",
            )
            sch_date = parse_flexible_date(sch_date_raw)
            draft["sch_date"] = sch_date_raw
        else:
            sch_date = st.date_input(
                "පාසලට පැමිණි දිනය",
                value=parse_flexible_date(draft["sch_date"]),
                min_value=date(1975, 1, 1),
                max_value=date.today(),
            )
            draft["sch_date"] = sch_date.strftime("%Y-%m-%d") if sch_date else ""
        sch_dur = calc_duration(sch_date)
        st.markdown(f'<div class="duration-box">පාසලේ සේවා කාලය: {sch_dur or "---"}</div>', unsafe_allow_html=True)

    master_subjects = sort_subjects_by_custom_order(lists_dict["Subjects"])
    opt_subjects = ["නැත"] + master_subjects
    cur_asub = draft["app_sub"] if draft["app_sub"] in master_subjects else master_subjects[0]

    sub1, sub2 = st.columns([2, 2])
    with sub1:
        app_sub = st.selectbox("පත්වීම් විෂය *", master_subjects, index=master_subjects.index(cur_asub))
        draft["app_sub"] = app_sub
    with sub2:
        app_sub_other = ""
        if app_sub in ("වෙනත් ගුරුවරුන්", "වෙනත්"):
            app_sub_other = st.text_input("හේතුව *", value=draft["app_sub_other"])
            draft["app_sub_other"] = app_sub_other

    o1, o2, o3 = st.columns(3)
    with o1:
        os1 = st.selectbox("වෙනත් විෂය 1", opt_subjects, index=opt_subjects.index(draft["os1"]) if draft["os1"] in opt_subjects else 0)
        draft["os1"] = os1
    with o2:
        os2 = st.selectbox("වෙනත් විෂය 2", opt_subjects, index=opt_subjects.index(draft["os2"]) if draft["os2"] in opt_subjects else 0)
        draft["os2"] = os2
    with o3:
        os3 = st.selectbox("වෙනත් විෂය 3", opt_subjects, index=opt_subjects.index(draft["os3"]) if draft["os3"] in opt_subjects else 0)
        draft["os3"] = os3

    other_details = st.text_area("වෙනත් විස්තර", value=draft["other_details"], height=80)
    draft["other_details"] = other_details

    if st.button("💾 Save to Google Sheet", type="primary", use_container_width=True):
        if school == "-- පාසල තෝරන්න --" or not name.strip() or not nic_clean:
            st.error("⚠️ පාසල, නම සහ NIC අනිවාර්යයි.")
        else:
            row = {
                "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "Division": division,
                "School": school,
                "Census_No": census_no,
                "Teacher_Name": name.strip(),
                "Gender": gender,
                "NIC": nic_clean,
                "DOB": calc_pension_date_from_nic(nic_clean),
                "Phone": phone.strip(),
                "Address": address.strip(),
                "Qualification": qual,
                "First_Appointment_Date": first_date.strftime("%Y-%m-%d") if first_date else "",
                "Total_Service_Duration": total_dur,
                "Present_School_Date": sch_date.strftime("%Y-%m-%d") if sch_date else "",
                "School_Service_Duration": sch_dur,
                "Appointment_Subject": app_sub,
                "Appointment_Subject_Other": app_sub_other.strip() if app_sub in ("වෙනත් ගුරුවරුන්", "වෙනත්") else "",
                "Other_Subject_1": "" if os1 == "නැත" else os1,
                "Other_Subject_2": "" if os2 == "නැත" else os2,
                "Other_Subject_3": "" if os3 == "නැත" else os3,
                "Transfer_Request": transfer,
                "Other_Details": other_details.strip(),
            }
            try:
                append_teacher_row(row)
            except Exception as e:
                st.error(f"⚠️ Save වීමේ දෝෂයක්: {e}")
                st.stop()
            st.session_state["entry_draft"] = {
                "division": division, "school": "-- පාසල තෝරන්න --", "name": "", "gender": "ස්ත්‍රී",
                "nic": "", "phone": "", "address": "", "qual": q_list[0], "transfer": t_list[0],
                "first_date": "", "sch_date": "", "app_sub": master_subjects[0],
                "app_sub_other": "", "os1": "නැත", "os2": "නැත", "os3": "නැත", "other_details": "",
            }
            st.success("✅ Save විය & System එකෙන් `DOB` column එකට Pension Date auto වැටුණා.")
            st.rerun()

elif nav == "📋 නාමලේඛනය":
    st.subheader("📋 ගුරු නාමලේඛනය")
    clean_df, _ = deduplicate_teachers_df(df_teachers)
    show_cols = [c for c in TEACHER_COLS if c != "Timestamp"]
    st.dataframe(clean_df[show_cols].rename(columns=COL_LABELS_SI), use_container_width=True, hide_index=True)
    render_grouped_school_view(clean_df, title="🏫 පාසල් අනුව නාමලේඛනය")
