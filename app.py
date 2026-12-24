import io
import re
import unicodedata
from datetime import date, datetime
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
        .pension-box {
            background: #fdf4ff;
            border-left: 4px solid #9333ea;
            padding: 8px 12px;
            border-radius: 5px;
            font-weight: 600;
            color: #6b21a8;
            margin-top: 4px;
            margin-bottom: 8px;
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
        @media print {
            section[data-testid="stSidebar"],
            header[data-testid="stHeader"],
            .stDeployButton,
            .main-header,
            .no-print-ui {
                display: none !important;
            }
            .main .block-container {
                padding: 0 !important;
                margin: 0 !important;
                max-width: 100% !important;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)

SHEET_NAME = "Wellawaya_Teacher_Info"
TEACHERS_WS_NAME = "Teachers"
SUMMARY_WS_NAME = "Summary"
CADRE_WS_NAME = "Approved_Cadre"

TEACHER_COLS = [
    "Timestamp",
    "Division",
    "School",
    "Census_No",
    "Teacher_Name",
    "Gender",
    "NIC",
    "Birth_Date",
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

CADRE_COLS = ["Census_No", "Division", "School", "Approved_Cadre"]

COL_LABELS_SI = {
    "Timestamp": "ඇතුළත් කළ වේලාව",
    "Division": "කොට්ඨාසය",
    "School": "පාසලේ නම",
    "Census_No": "සංගණන අංකය",
    "Teacher_Name": "ගුරුභවතාගේ නම",
    "Gender": "ස්ත්‍රී/පුරුෂ",
    "NIC": "ජා.හැ. අංකය",
    "Birth_Date": "උපන් දිනය (Birth Date)",
    "DOB": "විශ්‍රාම යන දිනය (Pension Date)",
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
    "Divisions": ["නැත", "වැල්ලවාය", "බුත්තල"],
    "Subjects": ["නැත"] + list(SUBJECT_ORDER_LIST),
    "Qualifications": [
        "නැත",
        "ජාතික අධ්‍යාපන විද්‍යාපීඨ ඩිප්ලෝමා (NCOE)",
        "විද්‍යාපීඨ / ගුරු අභ්‍යාස විද්‍යාල සහතිකය",
        "උපාධිය (B.A. / B.Sc. / B.Com.)",
        "පශ්චාත් උපාධි අධ්‍යාපන ඩිප්ලෝමා (PGDE)",
        "ශ්‍රී ලංකා ගුරු සේවා ඩිප්ලෝමා / අධ්‍යාපනපති (M.Ed.)",
        "වෙනත්",
    ],
    "Transfer_Types": [
        "නැත",
        "ඉල්ලුම් කර නැත",
        "අන්තර් කලාප",
        "අන්තර් පළාත්",
        "ජාතික පාසල්",
    ],
}

GENDER_OPTIONS = ["නැත", "ස්ත්‍රී", "පුරුෂ"]

_SCHOOL_ALIAS_MAP = {}
_EMPTY_NIC_TOKENS = {"", "නැත", "NONE", "NULL", "NAN", "N/A", "NA", "-"}


def normalize_subject_text(val: str) -> str:
    txt = re.sub(r"\s+", " ", str(val or "").strip())
    return re.sub(r"\s*,\s*", ",", txt).lower()


def canonical_subject_label(sub_name: str) -> str:
    raw = re.sub(r"\s+", " ", str(sub_name or "").strip())
    if not raw or raw in ("සඳහන් කර නැත", "නැත"):
        return "නැත"
    return _EXACT_OR_ALIAS_MAP.get(raw, raw)


def subject_rank(sub_name: str) -> tuple[int, str]:
    raw = re.sub(r"\s+", " ", str(sub_name or "").strip())
    if not raw or raw in ("සඳහන් කර නැත", "නැත"):
        return (EMPTY_SUBJECT_RANK, raw)
    canon = canonical_subject_label(raw)
    if canon in SUBJECT_ORDER_LIST:
        return (SUBJECT_ORDER_LIST.index(canon), raw)
    if raw in SUBJECT_ORDER_LIST:
        return (SUBJECT_ORDER_LIST.index(raw), raw)
    return (UNLISTED_AFTER_PRINCIPAL_RANK, raw)


def sort_subjects_by_custom_order(subjects: list[str]) -> list[str]:
    return sorted(subjects, key=subject_rank)


def ensure_none_first_subjects(subjects: list[str]) -> list[str]:
    cleaned = []
    for s in subjects:
        t = str(s).strip()
        if t and t != "නැත" and t not in cleaned:
            cleaned.append(t)
    return ["නැත"] + sort_subjects_by_custom_order(cleaned)


def _clean_unicode_spaces(val: str) -> str:
    txt = unicodedata.normalize("NFC", str(val or ""))
    txt = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", txt)
    txt = txt.replace("\u00a0", " ")
    txt = re.sub(r"\s+", " ", txt).strip()
    txt = re.sub(r"\s*/\s*", " / ", txt)
    txt = re.sub(r"\s*-\s*", " - ", txt)
    return txt


def normalize_school_label(val: str) -> str:
    txt = _clean_unicode_spaces(val)
    if not txt or txt.lower() in ("nan", "none", "null", "-", "නැත"):
        return "නැත"
    key_norm = txt.lower()
    for alias, canon in _SCHOOL_ALIAS_MAP.items():
        if key_norm == _clean_unicode_spaces(alias).lower():
            return _clean_unicode_spaces(canon) or "නැත"
    return txt


def normalize_census_no(val: str) -> str:
    txt = _clean_unicode_spaces(val)
    if not txt or txt.lower() in ("nan", "none", "null", "-", "නැත"):
        return ""
    if re.fullmatch(r"\d+\.0+", txt):
        txt = txt.split(".", 1)[0]
    txt = re.sub(r"[\s\-]+", "", txt).upper()
    return txt


def school_name_fallback_key(val: str) -> str:
    s = normalize_school_label(val)
    if s == "නැත":
        return ""
    return "NAME:" + re.sub(r"[\s\W_]+", "", s, flags=re.UNICODE).lower()


def build_census_lookup(df_schools: pd.DataFrame, df_teachers: pd.DataFrame) -> dict[str, str]:
    lookup: dict[str, str] = {}
    if df_schools is not None and not df_schools.empty:
        for _, r in df_schools.iterrows():
            s_key = school_name_fallback_key(r.get("School", ""))
            c_norm = normalize_census_no(r.get("Census_No", ""))
            if s_key and c_norm and s_key not in lookup:
                lookup[s_key] = c_norm
    if df_teachers is not None and not df_teachers.empty:
        for _, r in df_teachers.iterrows():
            s_key = school_name_fallback_key(r.get("School", ""))
            c_norm = normalize_census_no(r.get("Census_No", ""))
            if s_key and c_norm and s_key not in lookup:
                lookup[s_key] = c_norm
    return lookup


def resolve_census_no_for_school(
    school_val: str,
    census_val: str,
    df_schools: pd.DataFrame | None = None,
    df_teachers: pd.DataFrame | None = None,
) -> str:
    c_norm = normalize_census_no(census_val)
    if c_norm:
        return c_norm
    s_key = school_name_fallback_key(school_val)
    if not s_key:
        return "නැත"
    lookup = build_census_lookup(
        df_schools if df_schools is not None else st.session_state.get("df_schools"),
        df_teachers if df_teachers is not None else st.session_state.get("df_teachers"),
    )
    return lookup.get(s_key, "නැත")


def count_schools_from_teachers_census(df_in: pd.DataFrame) -> int:
    if df_in is None or df_in.empty or "Census_No" not in df_in.columns:
        return 0
    census_set = {
        normalize_census_no(v)
        for v in df_in["Census_No"].tolist()
        if normalize_census_no(v)
    }
    return len(census_set)


def _to_int_safe(val) -> int:
    txt = str(val or "").strip()
    if not txt or txt.lower() in ("nan", "none", "null", "-", "නැත"):
        return 0
    try:
        return int(float(txt))
    except Exception:
        return 0


def format_balance_status(approved: int, teachers: int) -> str:
    diff = int(approved) - int(teachers)
    if diff > 0:
        return f"ඌන ({diff})"
    if diff < 0:
        return f"අතිරික්ත ({abs(diff)})"
    return "සමානයි (0)"


def build_cadre_lookup(df_cadre: pd.DataFrame | None) -> dict[str, int]:
    lookup: dict[str, int] = {}
    if df_cadre is None or df_cadre.empty:
        return lookup
    for _, r in df_cadre.iterrows():
        cen = normalize_census_no(r.get("Census_No", ""))
        if cen:
            lookup[cen] = _to_int_safe(r.get("Approved_Cadre", 0))
    return lookup


def build_schools_catalog_df(
    df_teachers: pd.DataFrame,
    df_schools: pd.DataFrame | None = None,
    df_cadre: pd.DataFrame | None = None,
) -> pd.DataFrame:
    cadre_map = build_cadre_lookup(df_cadre)
    records: dict[str, dict] = {}

    def _register(cen_raw: str, div_raw: str, sch_raw: str, cadre_val: int | None = None):
        cen = normalize_census_no(cen_raw)
        if not cen:
            return
        sch = normalize_school_label(sch_raw)
        div = str(div_raw or "").strip()
        if cen not in records:
            records[cen] = {
                "Census_No": cen,
                "Division": div if div and div != "නැත" else "නැත",
                "School": sch if sch != "නැත" else "නැත",
                "Approved_Cadre": int(cadre_val if cadre_val is not None else cadre_map.get(cen, 0)),
            }
        else:
            if records[cen]["Division"] == "නැත" and div and div != "නැත":
                records[cen]["Division"] = div
            if records[cen]["School"] == "නැත" and sch and sch != "නැත":
                records[cen]["School"] = sch
            if cadre_val is not None:
                records[cen]["Approved_Cadre"] = int(cadre_val)

    if df_cadre is not None and not df_cadre.empty:
        for _, r in df_cadre.iterrows():
            _register(r.get("Census_No", ""), r.get("Division", ""), r.get("School", ""), _to_int_safe(r.get("Approved_Cadre", 0)))

    if df_schools is not None and not df_schools.empty:
        for _, r in df_schools.iterrows():
            _register(r.get("Census_No", ""), r.get("Division", ""), r.get("School", ""), None)

    if df_teachers is not None and not df_teachers.empty:
        for _, r in df_teachers.iterrows():
            _register(r.get("Census_No", ""), r.get("Division", ""), r.get("School", ""), None)

    if not records:
        return pd.DataFrame(columns=CADRE_COLS)

    out = pd.DataFrame(list(records.values()), columns=CADRE_COLS)
    out = out.sort_values(by=["Census_No", "School"], kind="stable").reset_index(drop=True)
    return out


def build_school_summary_from_teachers(
    df_in: pd.DataFrame,
    df_cadre: pd.DataFrame | None = None,
) -> pd.DataFrame:
    cols = ["Census_No", "Division", "School", "Approved_Cadre", "Teachers_Count", "Balance_Status"]
    cadre_map = build_cadre_lookup(
        df_cadre if df_cadre is not None else st.session_state.get("df_cadre")
    )

    if df_in is None or df_in.empty:
        return pd.DataFrame(columns=cols)

    work = df_in.copy().reindex(columns=TEACHER_COLS, fill_value="").fillna("").astype(str)
    work["_cen_norm"] = work["Census_No"].apply(normalize_census_no)
    work = work[work["_cen_norm"] != ""]
    if work.empty:
        return pd.DataFrame(columns=cols)

    rows = []
    for cen_no, grp in work.groupby("_cen_norm", sort=True):
        divs = sorted({d.strip() for d in grp["Division"].tolist() if d.strip() and d.strip() != "නැත"})
        schools = [normalize_school_label(s) for s in grp["School"].tolist() if normalize_school_label(s) != "නැත"]
        school_label = schools[0] if schools else "නැත"
        approved = int(cadre_map.get(cen_no, 0))
        teachers_cnt = int(len(grp))
        rows.append(
            {
                "Census_No": cen_no,
                "Division": ", ".join(divs) if divs else "නැත",
                "School": school_label,
                "Approved_Cadre": approved,
                "Teachers_Count": teachers_cnt,
                "Balance_Status": format_balance_status(approved, teachers_cnt),
            }
        )

    return pd.DataFrame(rows, columns=cols)


def deduplicate_school_options(schools: list[str]) -> list[str]:
    seen_keys = set()
    cleaned = []
    for raw in schools:
        lbl = normalize_school_label(raw)
        key = school_name_fallback_key(lbl)
        if not key or key in seen_keys:
            continue
        seen_keys.add(key)
        cleaned.append(lbl)
    return ["නැත"] + sorted(cleaned)


def normalize_nic(nic_val: str) -> str:
    cleaned = re.sub(r"[\s\-'\"]+", "", str(nic_val or "")).rstrip(",").upper()
    if cleaned in _EMPTY_NIC_TOKENS:
        return ""
    return cleaned


def parse_date_safe(val) -> date | None:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    txt = str(val).strip()
    if not txt or txt.lower() in ("nan", "none", "null", "-", "nat", "නැත"):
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


def format_date_input_text(val) -> str:
    d = parse_date_safe(val)
    if d:
        return d.strftime("%Y-%m-%d")
    txt = str(val).strip() if val else ""
    return txt if txt else "නැත"


def calc_pension_date_from_birth_date(birth_val) -> str:
    bday = parse_date_safe(birth_val)
    if not bday:
        return ""
    return (bday + relativedelta(years=60)).strftime("%Y-%m-%d")


def calc_duration(d):
    dt = d if isinstance(d, date) else parse_date_safe(d)
    if not dt:
        return ""
    today = date.today()
    if dt > today:
        return "වලංගු නොවන දිනයකි"
    diff = relativedelta(today, dt)
    return f"වසර {diff.years}, මාස {diff.months}, දින {diff.days}"


def enrich_teachers_df(
    df_t: pd.DataFrame, df_schools: pd.DataFrame | None = None
) -> tuple[pd.DataFrame, bool]:
    if df_t is None or df_t.empty:
        return pd.DataFrame(columns=TEACHER_COLS), False
    work = df_t.copy().reindex(columns=TEACHER_COLS, fill_value="").fillna("").astype(str)
    lookup = build_census_lookup(df_schools, work)
    changed = False
    for idx, r in work.iterrows():
        sch_raw = str(r.get("School", ""))
        sch_norm = normalize_school_label(sch_raw)
        if sch_norm != sch_raw:
            work.at[idx, "School"] = sch_norm
            changed = True

        cen_raw = str(r.get("Census_No", "")).strip()
        cen_norm = normalize_census_no(cen_raw)
        if not cen_norm:
            s_key = school_name_fallback_key(sch_norm)
            cen_norm = lookup.get(s_key, "")
        cen_final = cen_norm or "නැත"
        if cen_final != cen_raw:
            work.at[idx, "Census_No"] = cen_final
            changed = True

        b_raw = str(r.get("Birth_Date", "")).strip()
        b_parsed = parse_date_safe(b_raw)
        b_norm = b_parsed.strftime("%Y-%m-%d") if b_parsed else b_raw
        if b_norm != b_raw:
            work.at[idx, "Birth_Date"] = b_norm
            changed = True

        pension_s = calc_pension_date_from_birth_date(b_parsed) if b_parsed else ""
        if pension_s and str(r.get("DOB", "")).strip() != pension_s:
            work.at[idx, "DOB"] = pension_s
            changed = True

        fd_d = parse_date_safe(r.get("First_Appointment_Date", ""))
        if fd_d:
            dur = calc_duration(fd_d)
            if str(r.get("Total_Service_Duration", "")).strip() != dur:
                work.at[idx, "Total_Service_Duration"] = dur
                changed = True

        sd_d = parse_date_safe(r.get("Present_School_Date", ""))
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


def get_duplicate_nic_records(df_t: pd.DataFrame) -> pd.DataFrame:
    if df_t is None or df_t.empty or "NIC" not in df_t.columns:
        return pd.DataFrame(columns=["Sheet_Row", "_nic_norm"] + TEACHER_COLS)
    work = df_t.copy().reindex(columns=TEACHER_COLS, fill_value="").fillna("").astype(str)
    work = work.reset_index(drop=True)
    work["Sheet_Row"] = work.index + 2
    work["_nic_norm"] = work["NIC"].apply(normalize_nic)
    valid = work[work["_nic_norm"] != ""].copy()
    if valid.empty:
        return pd.DataFrame(columns=["Sheet_Row", "_nic_norm"] + TEACHER_COLS)
    dup_mask = valid.duplicated(subset=["_nic_norm"], keep=False)
    dups = valid[dup_mask].sort_values(by=["_nic_norm", "Sheet_Row"], kind="stable")
    return dups[["Sheet_Row", "_nic_norm"] + TEACHER_COLS]


def get_teacher_count_stats(df_in: pd.DataFrame) -> dict[str, int]:
    if df_in is None or df_in.empty:
        return {"total_rows": 0, "unique_nic": 0, "missing_nic": 0, "dup_nic_rows": 0, "schools": 0}
    nic_norms = [normalize_nic(v) for v in df_in["NIC"].tolist()] if "NIC" in df_in.columns else []
    valid_nics = [n for n in nic_norms if n]
    unique_nic = len(set(valid_nics))
    missing_nic = sum(1 for n in nic_norms if not n)
    dup_nic_rows = max(0, len(valid_nics) - unique_nic)
    return {
        "total_rows": int(len(df_in)),
        "unique_nic": int(unique_nic),
        "missing_nic": int(missing_nic),
        "dup_nic_rows": int(dup_nic_rows),
        "schools": int(count_schools_from_teachers_census(df_in)),
    }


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
        ws = sh.add_worksheet(title=title, rows=rows, cols=max(26, len(headers) + 2))
        ws.update("A1", [headers], value_input_option="USER_ENTERED")
        return ws
    hdrs = [str(h).strip() for h in ws.row_values(1)]
    if not hdrs:
        ws.update("A1", [headers], value_input_option="USER_ENTERED")
    elif "Birth_Date" not in hdrs and title == TEACHERS_WS_NAME:
        if "DOB" in hdrs:
            idx = hdrs.index("DOB")
            hdrs.insert(idx, "Birth_Date")
        else:
            hdrs.append("Birth_Date")
        ws.update("A1", [hdrs], value_input_option="USER_ENTERED")
    return ws


def _col_letter(col_idx_1based: int) -> str:
    letters = ""
    n = col_idx_1based
    while n > 0:
        n, rem = divmod(n - 1, 26)
        letters = chr(65 + rem) + letters
    return letters


def sync_pension_column_to_sheet(ws_t, df_clean: pd.DataFrame):
    headers_raw = ws_t.row_values(1)
    headers_norm = [str(h).strip().upper() for h in headers_raw]
    if "DOB" not in headers_norm or df_clean.empty:
        return
    dob_col_idx = headers_norm.index("DOB") + 1
    col_let = _col_letter(dob_col_idx)
    vals = [[str(x).strip()] for x in df_clean["DOB"].tolist()]
    ws_t.update(f"{col_let}2:{col_let}{len(vals) + 1}", vals, value_input_option="USER_ENTERED")


def save_cadre_df_to_sheet(df_cadre: pd.DataFrame, sh=None) -> pd.DataFrame:
    clean_c = df_cadre.copy().reindex(columns=CADRE_COLS, fill_value="").fillna("").astype(str)
    clean_c["Census_No"] = clean_c["Census_No"].apply(normalize_census_no)
    clean_c = clean_c[clean_c["Census_No"] != ""]
    clean_c["Division"] = clean_c["Division"].apply(lambda x: x.strip() or "නැත")
    clean_c["School"] = clean_c["School"].apply(normalize_school_label)
    clean_c["Approved_Cadre"] = clean_c["Approved_Cadre"].apply(_to_int_safe)
    clean_c = clean_c.drop_duplicates(subset=["Census_No"], keep="last").sort_values(by=["Census_No", "School"]).reset_index(drop=True)

    target_sh = sh or get_sheet()
    ws_c = ensure_ws(target_sh, CADRE_WS_NAME, CADRE_COLS, rows=max(300, len(clean_c) + 30))
    rows_out = [
        [str(r["Census_No"]), str(r["Division"]), str(r["School"]), int(r["Approved_Cadre"])]
        for _, r in clean_c.iterrows()
    ]
    ws_c.clear()
    ws_c.update("A1", [CADRE_COLS] + rows_out, value_input_option="USER_ENTERED")
    st.session_state["df_cadre"] = clean_c
    return clean_c


def sync_summary_sheet(df_teachers: pd.DataFrame, sh=None, df_cadre: pd.DataFrame | None = None) -> pd.DataFrame:
    clean_df, _ = deduplicate_teachers_df(df_teachers)
    cadre_df = df_cadre if df_cadre is not None else st.session_state.get("df_cadre")
    summary_df = build_school_summary_from_teachers(clean_df, df_cadre=cadre_df)
    stats = get_teacher_count_stats(clean_df)

    total_approved = int(summary_df["Approved_Cadre"].sum()) if not summary_df.empty else 0
    total_teachers = int(summary_df["Teachers_Count"].sum()) if not summary_df.empty else 0

    target_sh = sh or get_sheet()
    ws_sum = ensure_ws(
        target_sh,
        SUMMARY_WS_NAME,
        ["Metric", "Value", "Updated_At"],
        rows=max(200, len(summary_df) + 20),
    )

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    kpi_rows = [
        ["Teachers_Total", stats["total_rows"], now_str],
        ["Approved_Cadre_Total", total_approved, now_str],
        ["Balance_Total", format_balance_status(total_approved, total_teachers), now_str],
        ["Teachers_Unique_NIC", stats["unique_nic"], now_str],
        ["Teachers_Missing_NIC", stats["missing_nic"], now_str],
        ["", "", ""],
        ["Census_No", "Division", "School", "Approved_Cadre", "Teachers_Count", "Balance_Status"],
    ]
    detail_rows = [
        [
            str(r["Census_No"]),
            str(r["Division"]),
            str(r["School"]),
            int(r["Approved_Cadre"]),
            int(r["Teachers_Count"]),
            str(r["Balance_Status"]),
        ]
        for _, r in summary_df.iterrows()
    ]
    total_row = [
        "TOTAL",
        "",
        "",
        total_approved,
        total_teachers,
        format_balance_status(total_approved, total_teachers),
    ]
    ws_sum.clear()
    ws_sum.update("A1", kpi_rows + detail_rows + [total_row], value_input_option="USER_ENTERED")
    return summary_df


def load_sheet_data(auto_sync_dob: bool = True, force_sync: bool = False):
    sh = get_sheet()
    ws_s = ensure_ws(sh, "Schools", ["Division", "School", "Census_No"], rows=300)
    s_vals = ws_s.get_all_values()
    if len(s_vals) > 1:
        s_hdrs = [str(h).strip() for h in s_vals[0]]
        non_empty_s = [(list(r) + [""] * len(s_hdrs))[: len(s_hdrs)] for r in s_vals[1:] if any(str(x).strip() for x in r)]
        df_s = (
            pd.DataFrame(non_empty_s, columns=s_hdrs)
            .reindex(columns=["Division", "School", "Census_No"], fill_value="")
            .fillna("")
            .astype(str)
            if non_empty_s
            else pd.DataFrame(columns=["Division", "School", "Census_No"])
        )
        if not df_s.empty:
            df_s["School"] = df_s["School"].apply(normalize_school_label)
            df_s["Census_No"] = df_s["Census_No"].apply(lambda x: normalize_census_no(x) or "නැත")
    else:
        df_s = pd.DataFrame(columns=["Division", "School", "Census_No"])

    ws_c = ensure_ws(sh, CADRE_WS_NAME, CADRE_COLS, rows=300)
    c_vals = ws_c.get_all_values()
    if len(c_vals) > 1:
        c_hdrs = [str(h).strip() for h in c_vals[0]]
        non_empty_c = [(list(r) + [""] * len(c_hdrs))[: len(c_hdrs)] for r in c_vals[1:] if any(str(x).strip() for x in r)]
        df_c = (
            pd.DataFrame(non_empty_c, columns=c_hdrs)
            .reindex(columns=CADRE_COLS, fill_value="")
            .fillna("")
            .astype(str)
            if non_empty_c
            else pd.DataFrame(columns=CADRE_COLS)
        )
        if not df_c.empty:
            df_c["Census_No"] = df_c["Census_No"].apply(normalize_census_no)
            df_c["School"] = df_c["School"].apply(normalize_school_label)
            df_c["Approved_Cadre"] = df_c["Approved_Cadre"].apply(_to_int_safe)
    else:
        df_c = pd.DataFrame(columns=CADRE_COLS)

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
            df_t, changed = enrich_teachers_df(pd.DataFrame(non_empty_rows, columns=raw_hdrs), df_s)
            if auto_sync_dob and (changed or force_sync):
                sync_pension_column_to_sheet(ws_t, df_t)
                sync_summary_sheet(df_t, sh=sh, df_cadre=df_c)
        else:
            df_t = pd.DataFrame(columns=TEACHER_COLS)
    else:
        df_t = pd.DataFrame(columns=TEACHER_COLS)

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
                    lists_dict[k] = ["නැත"] + [v for v in dict.fromkeys(vals) if v != "නැත"]
    lists_dict["Subjects"] = ensure_none_first_subjects(SUBJECT_ORDER_LIST + lists_dict["Subjects"])
    return df_t, df_s, df_c, lists_dict, changed


def write_teachers_df_to_sheet(df_to_save: pd.DataFrame):
    enriched_df, _ = enrich_teachers_df(df_to_save, st.session_state.get("df_schools"))
    sh = get_sheet()
    ws_t = ensure_ws(sh, TEACHERS_WS_NAME, TEACHER_COLS, rows=1500)
    sheet_hdrs = [str(h).strip() for h in ws_t.row_values(1)] or TEACHER_COLS
    rows_out = [
        [str(r.get(h, "")).strip() for h in sheet_hdrs]
        for _, r in enriched_df.iterrows()
    ]
    ws_t.clear()
    ws_t.update("A1", [sheet_hdrs] + rows_out, value_input_option="USER_ENTERED")
    st.session_state["df_teachers"] = enriched_df
    sync_summary_sheet(enriched_df, sh=sh, df_cadre=st.session_state.get("df_cadre"))
    return enriched_df


def append_teacher_row(row_dict: dict):
    sh = get_sheet()
    ws_t = ensure_ws(sh, TEACHERS_WS_NAME, TEACHER_COLS, rows=1500)
    row_copy = dict(row_dict)
    row_copy["School"] = normalize_school_label(row_copy.get("School", ""))
    row_copy["Census_No"] = resolve_census_no_for_school(
        row_copy.get("School", ""),
        row_copy.get("Census_No", ""),
        st.session_state.get("df_schools"),
        st.session_state.get("df_teachers"),
    )
    enriched, _ = enrich_teachers_df(pd.DataFrame([row_copy]), st.session_state.get("df_schools"))
    row_map = {c: str(enriched.iloc[0].get(c, "")).strip() for c in TEACHER_COLS}

    sheet_hdrs = [str(h).strip() for h in ws_t.row_values(1)]
    ordered = [row_map.get(h, "") for h in sheet_hdrs] if sheet_hdrs else [row_map.get(c, "") for c in TEACHER_COLS]

    ws_t.append_row(ordered, value_input_option="USER_ENTERED")
    cur_df = st.session_state.get("df_teachers", pd.DataFrame(columns=TEACHER_COLS))
    new_row_df = pd.DataFrame([row_map], columns=TEACHER_COLS)
    updated_df = pd.concat([cur_df, new_row_df], ignore_index=True)
    st.session_state["df_teachers"] = updated_df
    sync_summary_sheet(updated_df, sh=sh, df_cadre=st.session_state.get("df_cadre"))


def build_excel_download(df_out: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    safe_out = df_out.reindex(columns=[c for c in TEACHER_COLS if c != "Timestamp"], fill_value="")
    summary_out = build_school_summary_from_teachers(safe_out, df_cadre=st.session_state.get("df_cadre"))
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        safe_out.rename(columns=COL_LABELS_SI).to_excel(writer, index=False, sheet_name="Teachers")
        summary_out.to_excel(writer, index=False, sheet_name="Summary")
    return buf.getvalue()


def build_blank_a4_form_html(divisions: list[str], qualifications: list[str], transfers: list[str]) -> str:
    def _checks(items: list[str]) -> str:
        clean = [x for x in items if x and x != "නැත"]
        clean.append("නැත")
        return "".join(
            f'<span class="chk"><span class="box"></span>{x}</span>' for x in dict.fromkeys(clean)
        )

    div_html = _checks(divisions)
    gen_html = _checks(["ස්ත්‍රී", "පුරුෂ"])
    qual_html = _checks(qualifications)
    tr_html = _checks(transfers)

    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    @page {{ size: A4 portrait; margin: 10mm; }}
    body {{
      font-family: "Noto Sans Sinhala", "Nirmala UI", Arial, sans-serif;
      color: #111827;
      margin: 0;
      padding: 12px;
      font-size: 12px;
    }}
    .hdr {{
      text-align: center;
      border-bottom: 2px solid #1e3a8a;
      padding-bottom: 8px;
      margin-bottom: 12px;
    }}
    .hdr h2 {{ margin: 0; font-size: 17px; color: #1e3a8a; }}
    .hdr p {{ margin: 2px 0 0; font-size: 12px; color: #374151; }}
    table {{ width: 100%; border-collapse: collapse; }}
    td {{
      border: 1px solid #4b5563;
      padding: 7px 8px;
      vertical-align: top;
    }}
    .lbl {{ font-weight: 700; width: 28%; background: #f8fafc; }}
    .chk {{ display: inline-flex; align-items: center; margin-right: 12px; margin-bottom: 4px; }}
    .box {{
      display: inline-block;
      width: 12px; height: 12px;
      border: 1.4px solid #111827;
      margin-right: 5px;
    }}
    .date-boxes span {{
