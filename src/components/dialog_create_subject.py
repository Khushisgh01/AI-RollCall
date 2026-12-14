import streamlit as st

from src.database.db import create_subject
from src.ui.theme import normalize_join_code, show_success, show_error, show_warning


def _close_create_subject_dialog():
    st.session_state.show_create_subject_dialog = False


@st.dialog("Create New Subject", on_dismiss=_close_create_subject_dialog)
def create_subject_dialog(teacher_id):
    """
    Collects subject code, name, and section, then creates the subject.

    How it works: trims spaces on each field. Empty values warn. Duplicate or
    database errors show a single error banner.
    """
    st.write("Enter the details of the new subject")
    sub_id = st.text_input("Subject Code", placeholder="CS101")
    sub_name = st.text_input("Subject Name", placeholder="Introduction to Computer Science")
    sub_section = st.text_input("Section", placeholder="A")

    if st.button("Create Subject Now", type="primary", width="stretch"):
        code = normalize_join_code(sub_id)
        name = normalize_join_code(sub_name)
        section = normalize_join_code(sub_section)
        if code and name and section:
            try:
                create_subject(code, name, section, teacher_id)
                st.session_state.show_create_subject_dialog = False
                show_success("Subject created successfully.")
                st.rerun()
            except Exception:
                show_error("Could not create this subject. The code may already exist.")
        else:
            show_warning("Please fill in all the fields.")
