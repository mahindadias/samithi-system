ENTRY_WIDGET_PREFIXES = (
    "div_",
    "sch_",
    "name_",
    "gen_",
    "nic_",
    "bday_",
    "phone_",
    "addr_",
    "qual_",
    "tr_",
    "fdate_",
    "sdate_",
    "sub_",
    "subo_",
    "os1_",
    "os2_",
    "os3_",
    "odet_",
)


def reset_entry_form_completely():
    """Save කළාට පස්සේ entry form එකට අදාළ සියලුම session_state keys ඉවත් කර nonce වැඩි කරයි."""
    for k in list(st.session_state.keys()):
        if k.startswith(ENTRY_WIDGET_PREFIXES) or k.startswith("teacher_entry_form_"):
            del st.session_state[k]
    st.session_state.pop("entry_draft", None)
    st.session_state["entry_nonce"] = st.session_state.get("entry_nonce", 0) + 1


def _clean_options_without_defaults(items: list[str]) -> list[str]:
    blocked = {"", "නැත", "-- පාසල තෝරන්න --", "— තෝරා නැත —", "ඉල්ලුම් කර නැත"}
    out = []
    for x in items:
        s = str(x).strip()
        if s and s not in blocked and s not in out:
            out.append(s)
    return out


@st.fragment
def render_entry_form():
    st.subheader("📝 ගුරු තොරතුරු ඇතුළත් කිරීමේ පෝරමය")
    nonce = st.session_state.get("entry_nonce", 0)
    lists_dict = st.session_state["lists_dict"]
    df_schools = st.session_state["df_schools"]
    df_teachers = st.session_state["df_teachers"]

    sch_from_sheet = (
        [normalize_school_label(x) for x in df_schools["School"].tolist() if str(x).strip()]
        if not df_schools.empty
        else []
    )
    sch_from_teachers = (
        [normalize_school_label(x) for x in df_teachers["School"].tolist() if str(x).strip()]
        if not df_teachers.empty
        else []
    )

    school_opts = _clean_options_without_defaults(sorted(set(sch_from_sheet + sch_from_teachers)))
    div_opts = _clean_options_without_defaults(lists_dict.get("Divisions", []))
    gender_opts = ["ස්ත්‍රී", "පුරුෂ"]
    qual_opts = _clean_options_without_defaults(lists_dict.get("Qualifications", []))
    transfer_opts = _clean_options_without_defaults(lists_dict.get("Transfer_Types", []))
    subject_opts = _clean_options_without_defaults(lists_dict.get("Subjects", []))
    other_sub_opts = ["නැත"] + subject_opts

    with st.form(f"teacher_entry_form_{nonce}", clear_on_submit=False):
        c_div, c_sch = st.columns([1, 2])
        with c_div:
            division = st.selectbox(
                "කොට්ඨාසය *",
                options=div_opts,
                index=None,
                placeholder="නැත",
                key=f"div_{nonce}",
            )
        with c_sch:
            school = st.selectbox(
                "පාසලේ නම *",
                options=school_opts,
                index=None,
                placeholder="නැත",
                key=f"sch_{nonce}",
            )

        c1, c2, c3 = st.columns(3)
        with c1:
            teacher_name = st.text_input("ගුරුභවතාගේ සම්පූර්ණ නම *", value="", placeholder="නැත", key=f"name_{nonce}")
            gender = st.selectbox(
                "ස්ත්‍රී / පුරුෂ භාවය",
                options=gender_opts,
                index=None,
                placeholder="නැත",
                key=f"gen_{nonce}",
            )
            nic = st.text_input("ජාතික හැඳුනුම්පත් අංකය (NIC) *", value="", placeholder="නැත", key=f"nic_{nonce}")
            birth_date_txt = st.text_input("උපන් දිනය (YYYY-MM-DD) *", value="", placeholder="නැත", key=f"bday_{nonce}")
            auto_pension = calc_pension_date_from_birth_date(birth_date_txt)
            st.markdown(
                f'<div class="pension-box">🗓️ විශ්‍රාම යන දිනය (60): {auto_pension or "නැත"}</div>',
                unsafe_allow_html=True,
            )

        with c2:
            phone = st.text_input("දුරකථන අංකය", value="", placeholder="නැත", key=f"phone_{nonce}")
            address = st.text_input("පෞද්ගලික ලිපිනය", value="", placeholder="නැත", key=f"addr_{nonce}")
            qualification = st.selectbox(
                "සුදුසුකම",
                options=qual_opts,
                index=None,
                placeholder="නැත",
                key=f"qual_{nonce}",
            )
            transfer_req = st.selectbox(
                "මාරුවීම් ඉල්ලුම්",
                options=transfer_opts,
                index=None,
                placeholder="නැත",
                key=f"tr_{nonce}",
            )

        with c3:
            first_date_txt = st.text_input("මුල් පත්වීම් දිනය (YYYY-MM-DD)", value="", placeholder="නැත", key=f"fdate_{nonce}")
            st.markdown(
                f'<div class="duration-box">⏳ කලාපයේ / මුළු සේවා කාලය: {calc_duration(first_date_txt) or "නැත"}</div>',
                unsafe_allow_html=True,
            )
            sch_date_txt = st.text_input("පාසලට පැමිණි දිනය (YYYY-MM-DD)", value="", placeholder="නැත", key=f"sdate_{nonce}")
            st.markdown(
                f'<div class="duration-box">⏳ පාසලේ සේවා කාලය: {calc_duration(sch_date_txt) or "නැත"}</div>',
                unsafe_allow_html=True,
            )

        c4, c5 = st.columns(2)
        with c4:
            app_subject = st.selectbox(
                "පත්වීම් විෂය *",
                options=subject_opts,
                index=None,
                placeholder="නැත",
                key=f"sub_{nonce}",
            )
            app_sub_other = st.text_input("වෙනත් ගුරුවරුන් හේතුව", value="", placeholder="නැත", key=f"subo_{nonce}")
        with c5:
            os1 = st.selectbox("වෙනත් විෂය 1", options=other_sub_opts, index=0, key=f"os1_{nonce}")
            os2 = st.selectbox("වෙනත් විෂය 2", options=other_sub_opts, index=0, key=f"os2_{nonce}")
            os3 = st.selectbox("වෙනත් විෂය 3", options=other_sub_opts, index=0, key=f"os3_{nonce}")
            other_details = st.text_input("වෙනත් විස්තර", value="", placeholder="නැත", key=f"odet_{nonce}")

        col_save, col_clear = st.columns([3, 1])
        with col_save:
            submitted = st.form_submit_button("💾 Save Teacher Record", type="primary", use_container_width=True)
        with col_clear:
            manual_clear = st.form_submit_button("🧹 Form Empty", use_container_width=True)

    if manual_clear:
        reset_entry_form_completely()
        st.rerun(scope="fragment")

    if submitted:
        b_parsed = parse_date_safe(birth_date_txt)
        if not teacher_name.strip() or not school or not division or not app_subject or not b_parsed:
            st.warning("⚠️ කරුණාකර කොට්ඨාසය, පාසල, ගුරුභවතාගේ නම, පත්වීම් විෂය සහ වලංගු උපන් දිනය (YYYY-MM-DD) ඇතුළත් කරන්න.")
        else:
            b_str = b_parsed.strftime("%Y-%m-%d")
            pension_str = calc_pension_date_from_birth_date(b_parsed)
            row_dict = {
                "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "Division": division or "නැත",
                "School": school or "නැත",
                "Census_No": "නැත",
                "Teacher_Name": teacher_name.strip() or "නැත",
                "Gender": gender or "නැත",
                "NIC": normalize_nic(nic) or "නැත",
                "Birth_Date": b_str,
                "DOB": pension_str or "නැත",
                "Phone": phone.strip() or "නැත",
                "Address": address.strip() or "නැත",
                "Qualification": qualification or "නැත",
                "First_Appointment_Date": format_date_input_text(first_date_txt),
                "Total_Service_Duration": calc_duration(first_date_txt) or "නැත",
                "Present_School_Date": format_date_input_text(sch_date_txt),
                "School_Service_Duration": calc_duration(sch_date_txt) or "නැත",
                "Appointment_Subject": app_subject or "නැත",
                "Appointment_Subject_Other": app_sub_other.strip() or "නැත",
                "Other_Subject_1": os1 or "නැත",
                "Other_Subject_2": os2 or "නැත",
                "Other_Subject_3": os3 or "නැත",
                "Transfer_Request": transfer_req or "නැත",
                "Other_Details": other_details.strip() or "නැත",
            }
            append_teacher_row(row_dict)
            reset_entry_form_completely()
            st.toast(f"✅ Save වුණා! Form එක empty කළා (Pension: {pension_str})")
            st.rerun(scope="fragment")
