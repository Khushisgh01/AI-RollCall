import streamlit as st
from src.database.db import enroll_student_to_subject
from src.database.config import supabase
from src.ui.theme import (
    normalize_join_code,
    ilike_exact_pattern,
    show_warning,
    show_success,
    show_error,
    queue_celebration,
)


def _close_enroll_dialog():
    st.session_state.show_enroll_dialog = False


def _find_subject_by_code(join_code):
    """
    Looks up a subject by join code, ignoring spaces and letter case.

    How it works: trims the typed code, escapes LIKE wildcards, then uses
    PostgREST ilike so "cs101" matches "CS101". Returns the first row or None.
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


@st.dialog("Enroll in Subject", on_dismiss=_close_enroll_dialog)
def enroll_dialog():
    """
    Asks a student for a subject code and enrolls them when the code exists.

    How it works: on submit, looks up the code case-insensitively. Missing codes
    show an error. Duplicate enrollments show a warning. A new enroll shows success.
    """
    st.write("Enter the subject code provided by your teacher to enroll")
    join_code = st.text_input("Subject Code", placeholder="Eg. CS101")

    if st.button("Enroll now", type="primary", width="stretch"):
        code = normalize_join_code(join_code)
        if not code:
            show_warning("Please enter a subject code")
            return

        subject = _find_subject_by_code(code)
        if not subject:
            show_error("No subject found with that code. Check the code and try again.")
            return

        student_id = st.session_state.student_data["student_id"]
        check = (
            supabase.table("subject_students")
            .select("*")
            .eq("subject_id", subject["subject_id"])
            .eq("student_id", student_id)
            .execute()
        )
        if check.data:
            show_warning("You are already enrolled in this subject")
            return

        enroll_student_to_subject(student_id, subject["subject_id"])
        queue_celebration()
        st.session_state.show_enroll_dialog = False
        show_success("Successfully enrolled!")
        st.rerun()
