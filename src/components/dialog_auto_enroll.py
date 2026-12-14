import streamlit as st
from src.database.db import enroll_student_to_subject
from src.database.config import supabase
from src.ui.theme import (
    normalize_join_code,
    ilike_exact_pattern,
    escape_html,
    show_error,
    show_info,
    show_success,
    queue_celebration,
)


def _find_subject_by_code(join_code):
    """
    Looks up a subject by join code, ignoring spaces and letter case.

    How it works: trims the code from the URL, escapes LIKE wildcards, then
    uses ilike so the QR/link still works if the stored code uses different case.
    """
    code = normalize_join_code(join_code)
    if not code or supabase is None:
        return None
    pattern = ilike_exact_pattern(code)
    res = (
        supabase.table("subjects")
        .select("subject_id, name, subject_code")
        .ilike("subject_code", pattern)
        .execute()
    )
    if res.data:
        return res.data[0]
    return None


def _dismiss_auto_enroll():
    """
    Drops the join-code from the URL when the quick-enroll dialog is closed with X.

    How it works: if the query param stayed, the dialog would open again on every rerun.
    """
    st.query_params.clear()


@st.dialog("Quick Enrollment", on_dismiss=_dismiss_auto_enroll)
def auto_enroll_dialog(subject_code):
    """
    Offers one-tap enroll when a student opens a share link with a join code.

    How it works: finds the subject, skips if already enrolled, and asks for
    confirmation before inserting the enrollment row.
    """
    student_id = st.session_state.student_data["student_id"]
    subject = _find_subject_by_code(subject_code)

    if not subject:
        show_error("Subject code not found.")
        if st.button("Close"):
            st.query_params.clear()
            st.rerun()
        return

    check = (
        supabase.table("subject_students")
        .select("*")
        .eq("subject_id", subject["subject_id"])
        .eq("student_id", student_id)
        .execute()
    )
    if check.data:
        show_info("You are already enrolled in this subject.")
        if st.button("Got it!"):
            st.query_params.clear()
            st.rerun()
        return

    safe_name = escape_html(subject["name"])
    st.markdown(f"Would you like to enroll in **{safe_name}**?")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("No thanks"):
            st.query_params.clear()
            st.rerun()
    with col2:
        if st.button("Yes, enroll now!", type="primary", width="stretch"):
            enroll_student_to_subject(student_id, subject["subject_id"])
            queue_celebration()
            show_success("Joined successfully!")
            st.query_params.clear()
            st.rerun()
