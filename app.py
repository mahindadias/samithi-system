import html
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
    "Retirement_Date",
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
    "DOB": "උපන් දිනය",
    "Retirement_Date": "විශ්‍රාම යන දිනය",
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
    "ප්‍රාථමික ඉංග්‍රීසි": "ප්‍රාථමික ඉංග්‍රීසි ගුරු",
    "විද්‍යාව": "විද්‍යාව ගුරු",
    "ගණිතය": "ගණිතය ගුරු",
    "සිංහල": "සිංහල භාෂාව හා සාහිත්‍යය ගුරු",
    "දෙමළ": "දෙමළ භාෂාව හා සාහිත්‍යය ගුරු",
    "ඉංග්‍රීසි": "ඉංග්‍රීසි භාෂාව ගුරු",
    "ඉතිහාසය": "ඉතිහාසය ගුරු",
    "බුද්ධ ධර්මය": "බුද්ධ ධර්මය ගුරු",
    "ඉස්ලාම්": "ඉස්ලාම් ගුරු",
    "ව්‍යාපාර හා ගිණුම්කරණය": "ව්‍යාපාර හා ගිණුම්කරණය ගුරු",
    "ව්‍යාපාර හා ගිණුම්": "ව්‍යාපාර හා ගිණුම්කරණය ගුරු",
    "කොරියන්": "කොරියන් ගුරු",
    "දෙවන බස සිංහල": "දෙවන බස සිංහල ගුරු",
    "පෙරදිග සංගීතය": "සංගීතය(පෙරදිග) ගුරු",
    "චිත්‍ර": "චිත්‍ර ගුරු",
    "නර්තනය": "නැටුම් (දේශීය) ගුරු",
    "නාට්‍ය හා රංග කලාව": "නාට්‍ය හා රංග කලාව (සි/දෙ/ඉ)ගුරු",
    "නට්‍ය හා රංග කලාව": "නාට්‍ය හා රංග කලාව (සි/දෙ/ඉ)ගුරු",
    "තොරතුරු හා සන්නිවේදන තාක්ෂණය": "තොරතුරු හා සන්නිවේදන තාක්ෂණය ගුරු",
    "කෘෂි හා ආහාර තාක්ෂණය": "කෘෂි හා ආහාර තාක්ෂණය ගුරු",
    "ගෘහ ආර්ථික විද්‍යාව": "ගෘහ ආර්ථික විද්‍යාව ගුරු",
    "සෞඛ්‍ය හා ශාරීරික අධ්‍යනය": "සෞඛ්‍ය හා ශාරීරික අධ්‍යාපනය ගුරු",
    "රසායන විද්‍යාව": "රසායන විද්‍යාව ගුරු",
    "භෞතික විද්‍යාව": "භෞතික විද්‍යාව ගුරු",
    "ජීව විද්‍යාව": "ජීව විද්‍යාව ගුරු",
    "කෘෂි විද්‍යාව": "කෘෂි විද්‍යාව ගුරු",
    "සංයුක්ත ගණිතය": "සංයුක්ත ගණිතය ගුරු",
    "තාක්ෂණවේදය සඳහා විද්‍යාව": "තාක්ෂණවේදය සඳහා විද්‍යාව ගුරු",
    "ගිණුම්කරණය": "ගිණුම්කරණය ගුරු",
    "ව්‍යාපාර අධ්‍යයනය": "ව්‍යාපාර අධ්‍යනය ගුරු",
    "ආර්ථික විද්‍යාව": "ආර්ථික විද්‍යාව ගුරු",
    "දේශපාලන විද්‍යාව": "දේශපාලන විද්‍යාව ගුරු",
    "බෞද්ධ ශ්ෂ්ඨිචාරය": "බෞද්ධ ශිෂ්ටාචාරය ගුරු",
    "අභ්‍යන්තර නිර්මාණකරණය": "අභ්‍යන්තර නිර්මාණකරණය ගුරු",
    "වැ.බ විදුහල්පති": "වැඩබලන විදුහල්පති",
    "නි.විදුහල්පති": "*නියෝජ්‍ය විදුහල්පති",
    "නියෝජ්‍ය විදුහල්පති": "*නියෝජ්‍ය විදුහල්පති",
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
    txt = re.sub(r"\s*,\s*", ",", txt)
    return txt.lower()


def canonical_subject_label(sub_name: str) -> str:
    raw = re.sub(r"\s+", " ", str(sub_name or "").strip())
    if not raw or raw == "සඳහන් කර නැත":
        return "සඳහන් කර නැත"
    if raw in _EXACT_OR_ALIAS_MAP:
        return _EXACT_OR_ALIAS_MAP[raw]
    norm = normalize_subject_text(raw)
    for k, v in _EXACT_OR_ALIAS_MAP.items():
        if normalize_subject_text(k) == norm:
            return v
    stripped = re.sub(r"\s*(ගුරුවරුන්|ගුරුවරු|ගුරු)$", "", raw).strip()
    if stripped in _EXACT_OR_ALIAS_MAP:
        return _EXACT_OR_ALIAS_MAP[stripped]
    return raw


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
    return re.sub(r"[\s\-]+", "", str(nic_val or "")).upper()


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
        if pd.isna(ts):
            return None
        return ts.date()
    except Exception:
        return None


def parse_dob_from_nic(nic_val: str) -> date | None:
    s = normalize_nic(nic_val)
    if not s:
        return None
    m12 = re.match(r"^(\d{4})(\d{3})\d{5}$", s)
    m9 = re.match(r"^(\d{2})(\d{3})\d{3}[VX]$", s)
    if m12:
        year = int(m12.group(1))
        days = int(m12.group(2))
        is_leap = (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)
    elif m9:
        year = 1900 + int(m9.group(1))
        days = int(m9.group(2))
        is_leap = (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)
    else:
        return None
    if days > 500:
        days -= 500
    max_days = 366 if is_leap else 365
    if days < 1 or days > max_days:
        return None
    if not is_leap and days > 59:
        days -= 1
    try:
        return date(year, 1, 1) + timedelta(days=days - 1)
    except Exception:
        return None


def calc_retirement_date(dob_val=None, nic_val: str = "") -> str:
    d = dob_val if isinstance(dob_val, date) else parse_date_safe(dob_val)
    if not d and nic_val:
        d = parse_dob_from_nic(nic_val)
    if not d:
        return ""
    return (d + relativedelta(years=60)).strftime("%Y-%m-%d")


def calc_duration(d):
    if not d:
        return ""
    dt = d if isinstance(d, date) else parse_date_safe(d)
    if not dt:
        return ""
    today = date.today()
    if dt > today:
        return "වලංගු නොවන දිනයකි"
    diff = relativedelta(today, dt)
    return f"වසර {diff.years}, මාස {diff.months}, දින {diff.days}"


def calc_service_years_float(d) -> float | None:
    if not d:
        return None
    dt = d if isinstance(d, date) else parse_date_safe(d)
    if not dt:
        return None
    today = date.today()
    if dt > today:
        return None
    diff = relativedelta(today, dt)
    return diff.years + diff.months / 12.0 + diff.days / 365.25


def enrich_teachers_df(df_t: pd.DataFrame) -> pd.DataFrame:
    if df_t is None or df_t.empty:
        return pd.DataFrame(columns=TEACHER_COLS)
    work = df_t.copy().reindex(columns=TEACHER_COLS, fill_value="").fillna("").astype(str)
    for idx, r in work.iterrows():
        nic_s = str(r.get("NIC", "")).strip()
        dob_d = parse_date_safe(r.get("DOB", ""))
        if not dob_d and nic_s:
            nic_dob = parse_dob_from_nic(nic_s)
            if nic_dob:
                dob_d = nic_dob
                work.at[idx, "DOB"] = nic_dob.strftime("%Y-%m-%d")
        ret_s = calc_retirement_date(dob_d, nic_s)
        if ret_s:
            work.at[idx, "Retirement_Date"] = ret_s
        fd_d = parse_date_safe(r.get("First_Appointment_Date", ""))
        if fd_d:
            work.at[idx, "Total_Service_Duration"] = calc_duration(fd_d)
        sd_d = parse_date_safe(r.get("Present_School_Date", ""))
        if sd_d:
            work.at[idx, "School_Service_Duration"] = calc_duration(sd_d)
    return work


def deduplicate_teachers_df(df_t: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    if df_t is None or df_t.empty:
        return pd.DataFrame(columns=TEACHER_COLS), 0
    work = enrich_teachers_df(df_t)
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


def ensure_ws(sh, title: str, headers: list[str], rows: int = 1000):
    try:
        ws = sh.worksheet(title)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(title=title, rows=rows, cols=max(25, len(headers) + 3))
        ws.update("A1", [headers], value_input_option="USER_ENTERED")
        return ws
    if not [str(h).strip() for h in ws.row_values(1)]:
        ws.update("A1", [headers], value_input_option="USER_ENTERED")
    return ws


def load_sheet_data():
    sh = get_sheet()
    ws_t = ensure_ws(sh, TEACHERS_WS_NAME, TEACHER_COLS, rows=1000)
    t_vals = ws_t.get_all_values()
    if len(t_vals) > 1:
        raw_hdrs = [str(h).strip() for h in t_vals[0]]
        non_empty_rows = [
            (list(r) + [""] * len(raw_hdrs))[: len(raw_hdrs)]
            for r in t_vals[1:]
            if any(str(x).strip() for x in r)
        ]
        df_t = enrich_teachers_df(pd.DataFrame(non_empty_rows, columns=raw_hdrs)) if non_empty_rows else pd.DataFrame(columns=TEACHER_COLS)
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
    else:
        save_lists(lists_dict, update_session=False)

    lists_dict["Subjects"] = sort_subjects_by_custom_order(list(dict.fromkeys(SUBJECT_ORDER_LIST + lists_dict["Subjects"])))
    return df_t, df_s, lists_dict


def save_lists(lists_dict, update_session=True):
    sh = get_sheet()
    ws_l = ensure_ws(sh, "Lists", ["Divisions", "Subjects", "Qualifications", "Transfer_Types"], rows=250)
    lists_dict["Subjects"] = sort_subjects_by_custom_order(lists_dict["Subjects"])
    keys = ["Divisions", "Subjects", "Qualifications", "Transfer_Types"]
    max_len = max(len(lists_dict[k]) for k in keys)
    rows = [keys] + [[lists_dict[k][i] if i < len(lists_dict[k]) else "" for k in keys] for i in range(max_len)]
    ws_l.clear()
    ws_l.update("A1", rows, value_input_option="USER_ENTERED")
    if update_session:
        st.session_state["lists_dict"] = lists_dict


def save_teachers(df_t: pd.DataFrame):
    sh = get_sheet()
    ws_t = ensure_ws(sh, TEACHERS_WS_NAME, TEACHER_COLS, rows=1000)
    df_clean, _ = deduplicate_teachers_df(df_t)
    rows = [TEACHER_COLS] + df_clean.values.tolist()
    ws_t.clear()
    ws_t.update("A1", rows, value_input_option="USER_ENTERED")
    st.session_state["df_teachers"] = df_clean.copy()


def append_teacher_row(row_dict: dict):
    sh = get_sheet()
    ws_t = ensure_ws(sh, TEACHERS_WS_NAME, TEACHER_COLS, rows=1000)
    enriched = enrich_teachers_df(pd.DataFrame([row_dict])).iloc[0].to_dict()
    ordered = [str(enriched.get(c, "")).strip() for c in TEACHER_COLS]
    ws_t.append_row(ordered, value_input_option="USER_ENTERED")
    cur_df = st.session_state.get("df_teachers", pd.DataFrame(columns=TEACHER_COLS))
    st.session_state["df_teachers"] = pd.concat([cur_df, pd.DataFrame([ordered], columns=TEACHER_COLS)], ignore_index=True)


def save_schools(df_s: pd.DataFrame):
    sh = get_sheet()
    ws_s = ensure_ws(sh, "Schools", ["Division", "School", "Census_No"], rows=300)
    df_clean = df_s.reindex(columns=["Division", "School", "Census_No"], fill_value="").fillna("").astype(str)
    rows = [["Division", "School", "Census_No"]] + df_clean.values.tolist()
    ws_s.clear()
    ws_s.update("A1", rows, value_input_option="USER_ENTERED")
    st.session_state["df_schools"] = df_clean.copy()


def sort_df_by_school_and_subject(df_in: pd.DataFrame) -> pd.DataFrame:
    if df_in is None or df_in.empty:
        return enrich_teachers_df(df_in)
    work = enrich_teachers_df(df_in)
    work["_sch_grp"] = work["School"].apply(normalize_school_label)
    work["_sch_is_missing"] = (work["_sch_grp"] == "පාසල සඳහන් කර නැත").astype(int)
    work["_sub_r"] = work["Appointment_Subject"].apply(lambda x: subject_rank(x)[0])
    work["_name_k"] = work["Teacher_Name"].astype(str).str.strip()
    work = work.sort_values(by=["_sch_is_missing", "_sch_grp", "_sub_r", "_name_k"], kind="stable")
    return work.drop(columns=["_sch_is_missing", "_name_k"])


def get_ordered_subject_counts(series: pd.Series) -> list[tuple[str, int]]:
    cleaned = series.astype(str).str.strip().replace("", "සඳහන් කර නැත")
    vc = cleaned.value_counts().to_dict()
    return [(k, int(vc[k])) for k in sort_subjects_by_custom_order(list(vc.keys()))]


def build_excel_download(df_out: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    safe_out = df_out.reindex(columns=[c for c in TEACHER_COLS if c != "Timestamp"], fill_value="")
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        safe_out.rename(columns=COL_LABELS_SI).to_excel(writer, index=False, sheet_name="Teachers")
        ws = writer.sheets["Teachers"]
        ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
        ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
    return buf.getvalue()


if "loaded" not in st.session_state:
    try:
        t_df, s_df, l_dict = load_sheet_data()
        st.session_state["df_teachers"] = t_df
        st.session_state["df_schools"] = s_df
        st.session_state["lists_dict"] = l_dict
        st.session_state["loaded"] = True
    except Exception as e:
        st.error(f"Google Sheet සම්බන්ධ වීමේ දෝෂයක්: {e}")
        st.stop()

st.session_state.setdefault("nav", "📝 ඇතුළත් කිරීම")
st.session_state.setdefault("entry_draft", {
    "division": None,
    "school": "-- පාසල තෝරන්න --",
    "name": "",
    "gender": "ස්ත්‍රී",
    "nic": "",
    "dob": None,
    "phone": "",
    "address": "",
    "qual": None,
    "transfer": None,
    "first_date": None,
    "sch_date": None,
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
    "ret_year": "",
    "ret_from": None,
    "ret_to": None,
    "sch_min": 0.0,
    "sch_max": 0.0,
})

with st.sidebar:
    st.markdown("### 🏫 කාර්යාල පද්ධතිය")
    nav = st.radio(
        "ප්‍රධාන මෙනුව",
        [
            "📝 ඇතුළත් කිරීම",
            "🔍 සෙවීම (Search, Print & Download)",
            "📋 නාමලේඛනය & Print",
            "🏫 පාසල් & සංගණන",
            "⚙️ Master Dropdowns",
            "📤 Excel Upload",
        ],
        key="nav",
    )
    st.divider()
    st.caption(f"Sheet: **{SHEET_NAME}**")
    st.caption(f"Tab: **{TEACHERS_WS_NAME}** (Unique NIC)")
    if st.button("🔄 Sheet Reload", use_container_width=True):
        t_df, s_df, l_dict = load_sheet_data()
        st.session_state["df_teachers"] = t_df
        st.session_state["df_schools"] = s_df
        st.session_state["lists_dict"] = l_dict
        st.toast("Sheet data reloaded")

st.markdown(
    """
    <div class="main-header">
        <h2>🏫 වැල්ලවාය කලාප අධ්‍යාපන කාර්යාලය</h2>
        <p style="margin:0;">ගුරු තොරතුරු කළමනාකරණ පද්ධතිය</p>
    </div>
    """,
    unsafe_allow_html=True,
)

enable_keyboard_nav()

df_teachers = st.session_state["df_teachers"]
df_schools = st.session_state["df_schools"]
lists_dict = st.session_state["lists_dict"]
draft = st.session_state["entry_draft"]

if nav == "📝 ඇතුළත් කිරීම":
    st.subheader("📝 ගුරු තොරතුරු ඇතුළත් කිරීමේ පෝරමය")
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

    p1, p2, p3 = st.columns([3, 1.5, 2])
    with p1:
        name = st.text_input("ගුරුභවතාගේ සම්පූර්ණ නම *", value=draft["name"])
        draft["name"] = name
    with p2:
        g_opts = ["ස්ත්‍රී", "පුරුෂ"]
        gender = st.selectbox("ස්ත්‍රී / පුරුෂ භාවය", g_opts, index=g_opts.index(draft["gender"]) if draft["gender"] in g_opts else 0)
        draft["gender"] = gender
    with p3:
        nic = st.text_input("ජාතික හැඳුනුම්පත් අංකය (NIC) *", value=draft["nic"])
        draft["nic"] = nic

    nic_dob = parse_dob_from_nic(nic)
    p4, p5, p6, p7 = st.columns([2, 2, 2, 3])
    with p4:
        dob_val = draft["dob"] if draft["dob"] is not None else nic_dob
        dob = st.date_input("උපන් දිනය", value=dob_val, min_value=date(1955, 1, 1), max_value=date.today())
        draft["dob"] = dob
    with p5:
        ret_date_str = calc_retirement_date(dob, nic)
        st.markdown(f'<div class="retirement-box">විශ්‍රාම යන දිනය (60): {ret_date_str or "---"}</div>', unsafe_allow_html=True)
    with p6:
        phone = st.text_input("දුරකථන අංකය", value=draft["phone"])
        draft["phone"] = phone
    with p7:
        address = st.text_input("පෞද්ගලික ලිපිනය", value=draft["address"])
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
        first_date = st.date_input("මුල් පත්වීම් දිනය", value=draft["first_date"], min_value=date(1975, 1, 1), max_value=date.today())
        draft["first_date"] = first_date
        total_dur = calc_duration(first_date)
        st.markdown(f'<div class="duration-box">කලාපයේ / මුළු සේවා කාලය: {total_dur or "---"}</div>', unsafe_allow_html=True)
    with d2:
        sch_date = st.date_input("පාසලට පැමිණි දිනය", value=draft["sch_date"], min_value=date(1975, 1, 1), max_value=date.today())
        draft["sch_date"] = sch_date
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
            app_sub_other = st.text_input("පත්වීම් විෂය 'වෙනත් ගුරුවරුන්' නම් හේතුව සඳහන් කරන්න *", value=draft["app_sub_other"])
            draft["app_sub_other"] = app_sub_other

    st.markdown("**ඉගැන්විය හැකි වෙනත් විෂයන් 3ක්:**")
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

    other_details = st.text_area("වෙනත් විස්තර (ගුරුභවතාට අදාළ අමතර සටහන්)", value=draft["other_details"], height=80)
    draft["other_details"] = other_details

    b1, b2 = st.columns([2, 1])
    with b1:
        if st.button("💾 Save & Clear All", type="primary", use_container_width=True):
            nic_clean = nic.strip()
            nic_norm = normalize_nic(nic_clean)
            if school == "-- පාසල තෝරන්න --" or not name.strip() or not nic_clean:
                st.error("⚠️ පාසල, නම සහ NIC අනිවාර්යයි.")
            elif app_sub in ("වෙනත් ගුරුවරුන්", "වෙනත්") and not app_sub_other.strip():
                st.error("⚠️ 'වෙනත් ගුරුවරුන්' සඳහා හේතුව ඇතුළත් කරන්න.")
            else:
                dup_rows = df_teachers[df_teachers["NIC"].apply(normalize_nic) == nic_norm]
                if not dup_rows.empty:
                    existing = dup_rows.iloc[0]
                    st.error(f"🚫 Duplicate NIC! `{nic_clean}` දැනටමත් sheet එකේ තියෙනවා — **{existing.get('Teacher_Name', '')}** ({existing.get('School', '')}).")
                else:
                    eff_dob = dob or nic_dob
                    row_dict = {
                        "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "Division": division,
                        "School": school,
                        "Census_No": census_no,
                        "Teacher_Name": name.strip(),
                        "Gender": gender,
                        "NIC": nic_clean,
                        "DOB": eff_dob.strftime("%Y-%m-%d") if eff_dob else "",
                        "Retirement_Date": calc_retirement_date(eff_dob, nic_clean),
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
                    append_teacher_row(row_dict)
                    st.session_state["entry_draft"] = {
                        "division": division, "school": "-- පාසල තෝරන්න --", "name": "", "gender": "ස්ත්‍රී",
                        "nic": "", "dob": None, "phone": "", "address": "", "qual": q_list[0],
                        "transfer": t_list[0], "first_date": None, "sch_date": None, "app_sub": master_subjects[0],
                        "app_sub_other": "", "os1": "නැත", "os2": "නැත", "os3": "නැත", "other_details": "",
                    }
                    st.success(f"✅ `{SHEET_NAME}` → `{TEACHERS_WS_NAME}` tab එකට Save විය.")
                    st.rerun()
    with b2:
        if st.button("🧹 Clear Form", use_container_width=True):
            st.session_state["entry_draft"] = {
                "division": divs[0], "school": "-- පාසල තෝරන්න --", "name": "", "gender": "ස්ත්‍රී",
                "nic": "", "dob": None, "phone": "", "address": "", "qual": lists_dict["Qualifications"][0],
                "transfer": lists_dict["Transfer_Types"][0], "first_date": None, "sch_date": None,
                "app_sub": master_subjects[0], "app_sub_other": "", "os1": "නැත", "os2": "නැත", "os3": "නැත",
                "other_details": "",
            }
            st.rerun()

elif nav == "🔍 සෙවීම (Search, Print & Download)":
    st.subheader("🔍 ගුරු තොරතුරු සෙවීම (Search, Edit, Print & Download)")
    if df_teachers.empty:
        st.info("දත්ත නැත.")
    else:
        clean_df, _ = deduplicate_teachers_df(df_teachers)
        parsed_rets = clean_df["Retirement_Date"].apply(parse_date_safe)
        in_2027_cnt = int(parsed_rets.apply(lambda d: d is not None and date(2027, 1, 1) <= d <= date(2027, 12, 31)).sum())
        st.caption(f"Debug: Valid Pension Dates={int(parsed_rets.notna().sum())} | In 2027={in_2027_cnt}")

        sf = st.session_state["search_filters"]
        school_opts = sorted({normalize_school_label(x) for x in clean_df["School"].unique()})
        raw_subs = [str(x).strip() for x in clean_df["Appointment_Subject"].unique() if str(x).strip()]
        subj_unique = sort_subjects_by_custom_order(list(dict.fromkeys(raw_subs + [canonical_subject_label(x) for x in raw_subs])))
        gender_unique = sorted([x for x in clean_df["Gender"].unique() if str(x).strip()])

        with st.form("search_filters_form"):
            s1, s2, s3 = st.columns(3)
            with s1:
                f_nic = st.text_input("🆔 ජා.හැ. අංකය (NIC)", value=sf["nic"]).strip()
            with s2:
                f_name = st.text_input("👤 ගුරුභවතාගේ නම", value=sf["name"]).strip()
            with s3:
                f_schools = st.multiselect("🏫 පාසල්", school_opts, default=[x for x in sf["schools"] if x in school_opts])

            s4, s5, s6 = st.columns([2.5, 1.25, 1.25])
            with s4:
                f_subjs = st.multiselect("📚 පත්වීම් විෂය", subj_unique, default=[x for x in sf["subjs"] if x in subj_unique])
            with s5:
                f_genders = st.multiselect("⚧ Gender", gender_unique, default=[x for x in sf["genders"] if x in gender_unique])
            with s6:
                f_divs = st.multiselect("📍 කොට්ඨාස", lists_dict["Divisions"], default=[x for x in sf["divs"] if x in lists_dict["Divisions"]])

            r1, r2, r3, r4, r5 = st.columns([1.2, 1.5, 1.5, 1.4, 1.4])
            with r1:
                f_ret_year = st.text_input("Pension Year (YYYY)", value=sf["ret_year"], placeholder="උදා: 2027").strip()
            with r2:
                f_ret_from = st.date_input("Pension Date සිට", value=sf["ret_from"], min_value=date(1990, 1, 1), max_value=date(2100, 12, 31))
            with r3:
                f_ret_to = st.date_input("Pension Date දක්වා", value=sf["ret_to"], min_value=date(1990, 1, 1), max_value=date(2100, 12, 31))
            with r4:
                f_sch_min = st.number_input("පාසල් සේවා Min (වසර)", min_value=0.0, max_value=50.0, value=float(sf["sch_min"]), step=0.5)
            with r5:
                f_sch_max = st.number_input("පාසල් සේවා Max (වසර)", min_value=0.0, max_value=50.0, value=float(sf["sch_max"]), step=0.5)

            fb_apply, fb_reset = st.columns([2, 1])
            with fb_apply:
                apply_search = st.form_submit_button("🔍 Search Apply", type="primary", use_container_width=True)
            with fb_reset:
                reset_search = st.form_submit_button("🧹 Reset Filters", use_container_width=True)

        if apply_search:
            st.session_state["search_filters"] = {
                "nic": f_nic, "name": f_name, "schools": f_schools, "subjs": f_subjs,
                "genders": f_genders, "divs": f_divs, "ret_year": f_ret_year,
                "ret_from": f_ret_from, "ret_to": f_ret_to, "sch_min": f_sch_min, "sch_max": f_sch_max,
            }
            sf = st.session_state["search_filters"]
        elif reset_search:
            st.session_state["search_filters"] = {
                "nic": "", "name": "", "schools": [], "subjs": [], "genders": [], "divs": [],
                "ret_year": "", "ret_from": None, "ret_to": None, "sch_min": 0.0, "sch_max": 0.0,
            }
            sf = st.session_state["search_filters"]

        res_df = clean_df.copy()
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
        if sf["ret_year"]:
            res_df = res_df[res_df["Retirement_Date"].apply(lambda x: str(parse_date_safe(x) or "").startswith(sf["ret_year"]))]

        ret_from_d = parse_date_safe(sf.get("ret_from"))
        ret_to_d = parse_date_safe(sf.get("ret_to"))
        if ret_from_d or ret_to_d:
            def _in_pension_range(row) -> bool:
                d_ret = parse_date_safe(row.get("Retirement_Date", ""))
                if d_ret is None:
                    d_ret = parse_date_safe(calc_retirement_date(row.get("DOB", ""), row.get("NIC", "")))
                if d_ret is None:
                    return False
                if ret_from_d and d_ret < ret_from_d:
                    return False
                if ret_to_d and d_ret > ret_to_d:
                    return False
                return True
            res_df = res_df[res_df.apply(_in_pension_range, axis=1)]

        if sf["sch_min"] > 0:
            res_df = res_df[res_df["Present_School_Date"].apply(lambda x: (calc_service_years_float(x) if calc_service_years_float(x) is not None else -1.0) >= sf["sch_min"])]
        if sf["sch_max"] > 0:
            res_df = res_df[res_df["Present_School_Date"].apply(lambda x: (calc_service_years_float(x) if calc_service_years_float(x) is not None else 9999.0) <= sf["sch_max"])]

        res_df = sort_df_by_school_and_subject(res_df)
        display_cols = [c for c in TEACHER_COLS if c != "Timestamp"]
        st.dataframe(res_df[display_cols].rename(columns=COL_LABELS_SI), use_container_width=True, hide_index=True, height=400)
        st.markdown(f'<div class="total-banner">📊 මුළු ගුරුවරු ගණන (Total Teachers): {len(res_df)}</div>', unsafe_allow_html=True)

        c_dl1, c_dl2 = st.columns(2)
        with c_dl1:
            st.download_button("📊 Excel (.xlsx) Download", data=build_excel_download(res_df[display_cols]), file_name="wellawaya_search_results.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
        with c_dl2:
            st.download_button("⬇️ CSV Download", data=res_df[display_cols].rename(columns=COL_LABELS_SI).to_csv(index=False).encode("utf-8-sig"), file_name="wellawaya_search_results.csv", mime="text/csv", use_container_width=True)

elif nav == "📋 නාමලේඛනය & Print":
    st.subheader("📋 ගුරු නාමලේඛනය (පාසල අනුව)")
    view_df, dup_count = deduplicate_teachers_df(df_teachers)
    if dup_count > 0:
        st.warning(f"⚠️ Duplicate NIC rows: {dup_count}")
    if view_df.empty:
        st.info("දත්ත නැත.")
    else:
        view_df = sort_df_by_school_and_subject(view_df)
        st.markdown(f"**මුළු ගුරුවරු:** {len(view_df)} | **පාසල්:** {view_df['_sch_grp'].nunique()}")
        for school_name, grp in view_df.groupby("_sch_grp", sort=False):
            counts_txt = " | ".join(f"**{k}**: {v}" for k, v in get_ordered_subject_counts(grp["Appointment_Subject"]))
            with st.expander(f"🏫 {school_name} ({len(grp)})", expanded=True):
                st.markdown(f"**විෂය Total:** {counts_txt}")
                show_cols = [c for c in TEACHER_COLS if c != "Timestamp"]
                st.dataframe(grp[show_cols].rename(columns=COL_LABELS_SI), use_container_width=True, hide_index=True)

elif nav == "🏫 පාසල් & සංගණන":
    st.subheader("🏫 පාසල් සහ සංගණන අංක")
    ed_s = st.data_editor(df_schools, num_rows="dynamic", use_container_width=True)
    if st.button("💾 Save Schools", type="primary"):
        save_schools(ed_s)
        st.success("✅ Save විය.")

elif nav == "⚙️ Master Dropdowns":
    st.subheader("⚙️ Master Dropdown Lists")
    c1, c2 = st.columns(2)
    with c1:
        div_t = st.text_area("කොට්ඨාස", "\n".join(lists_dict["Divisions"]), height=120)
        tr_t = st.text_area("මාරුවීම්", "\n".join(lists_dict["Transfer_Types"]), height=120)
    with c2:
        sub_t = st.text_area("විෂයයන්", "\n".join(lists_dict["Subjects"]), height=220)
        qual_t = st.text_area("සුදුසුකම්", "\n".join(lists_dict["Qualifications"]), height=130)
    if st.button("💾 Save Master Lists", type="primary"):
        save_lists({
            "Divisions": [x.strip() for x in div_t.splitlines() if x.strip()],
            "Transfer_Types": [x.strip() for x in tr_t.splitlines() if x.strip()],
            "Subjects": sort_subjects_by_custom_order([x.strip() for x in sub_t.splitlines() if x.strip()]),
            "Qualifications": [x.strip() for x in qual_t.splitlines() if x.strip()],
        })
        st.success("✅ Save විය.")

elif nav == "📤 Excel Upload":
    st.subheader("📤 Excel (.xlsx) Bulk Upload")
    up = st.file_uploader("Excel ගොනුව තෝරන්න", type=["xlsx"])
    if up:
        xl = pd.ExcelFile(up)
        sh_name = st.selectbox("Sheet", xl.sheet_names)
        df_xl = pd.read_excel(up, sheet_name=sh_name, dtype=str).fillna("")
        if st.button("🚀 Upload Excel Data", type="primary"):
            existing_nics = {normalize_nic(x) for x in df_teachers["NIC"].tolist() if normalize_nic(x)}
            recs = []
            for _, r in df_xl.iterrows():
                rec = {c: str(r.get(c, "")).strip() for c in TEACHER_COLS if c != "Timestamp"}
                rec["Timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                n_norm = normalize_nic(rec.get("NIC", ""))
                if n_norm and n_norm in existing_nics:
                    continue
                if n_norm:
                    existing_nics.add(n_norm)
                eff_dob = parse_date_safe(rec.get("DOB", "")) or parse_dob_from_nic(rec.get("NIC", ""))
                if eff_dob:
                    rec["DOB"] = eff_dob.strftime("%Y-%m-%d")
                rec["Retirement_Date"] = calc_retirement_date(eff_dob, rec.get("NIC", ""))
                recs.append(rec)
            if recs:
                save_teachers(pd.concat([df_teachers, pd.DataFrame(recs)], ignore_index=True))
            st.success(f"✅ {len(recs)} rows uploaded.")
