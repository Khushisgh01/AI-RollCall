import streamlit as st

from src.database.db import create_attendance
from src.ui.theme import show_info, show_success, show_error, queue_celebration


def _toggle_key(student_id, index):
    """
    Builds a stable widget key for one student's Present/Absent toggle.

    How it works: the key includes student id and row index so Streamlit can
    remember the teacher's correction across reruns inside the dialog.
    """
    return f"att_present_toggle_{student_id}_{index}"


def show_attendance_result(df, logs):
    """
    Lets a teacher review AI attendance and flip Present/Absent before saving.

    How it works: each log row gets a toggle. Confirm reads those toggle values
    back into the log list, then inserts the rows. Discard clears cached results.
    """
    show_info("Review each student and correct any mistakes before saving.")

    if df is None or logs is None:
        show_error("No attendance results to review.")
        return

    name_by_id = {}
    if "ID" in df.columns and "Name" in df.columns:
        for _, row in df.iterrows():
            name_by_id[row["ID"]] = row["Name"]

    updated_rows = []
    for index, log in enumerate(logs):
        student_id = log["student_id"]
        name = name_by_id.get(student_id, f"Student {student_id}")
        default_present = bool(log.get("is_present"))
        key = _toggle_key(student_id, index)

        col_name, col_toggle = st.columns([3, 1], vertical_alignment="center")
        with col_name:
            st.write(f"**{name}**")
        with col_toggle:
            is_present = st.toggle(
                "Present",
                value=default_present,
                key=key,
            )
        updated_rows.append({
            "Name": name,
            "ID": student_id,
            "Status": "✅ Present" if is_present else "❌ Absent",
        })

    st.dataframe(updated_rows, hide_index=True, width="stretch")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Discard", width="stretch"):
            _clear_attendance_review()
            st.rerun()
    with col2:
        if st.button("Confirm & Save", width="stretch", type="primary"):
            _save_attendance_review(logs)


def _save_attendance_review(logs):
    """
    Writes the (possibly corrected) present/absent flags to the database.

    How it works: reads each toggle from session_state, copies that boolean onto
    the matching log dict, then calls the existing create_attendance function.
    """
    for index, log in enumerate(logs):
        key = _toggle_key(log["student_id"], index)
        if key in st.session_state:
            log["is_present"] = bool(st.session_state[key])
    try:
        create_attendance(logs)
        queue_celebration()
        show_success("Attendance saved.")
        _clear_attendance_review()
        st.rerun()
    except Exception:
        show_error("Could not save attendance. Please try again.")


def _clear_attendance_review():
    """
    Removes leftover attendance photos and voice results after save or discard.

    How it works: resets the lists used by the take-attendance tab so a later
    session does not reuse the previous class photos or voice table.
    """
    st.session_state.voice_attendance_results = None
    st.session_state.voice_results_subject_id = None
    st.session_state.attendance_images = []
    st.session_state.attendance_photo_fingerprints = []
    st.session_state.show_attendance_review = False
    st.session_state.attendance_review_df = None
    st.session_state.attendance_review_logs = None
    st.session_state.show_voice_dialog = False


def _dismiss_attendance_review():
    """
    Closes the review modal without saving. Photos stay so the teacher can run analysis again.
    """
    st.session_state.show_attendance_review = False


@st.dialog("Attendance Reports", on_dismiss=_dismiss_attendance_review)
def attendance_result_dialog(df, logs):
    """
    Opens the review UI in a modal after face analysis finishes.

    How it works: the same review helper is reused for face and voice so teachers
    always correct mistakes the same way.
    """
    show_attendance_result(df, logs)
