import streamlit as st
import pandas as pd

from src.pipelines.voice_pipeline import process_bulk_audio
from src.database.config import supabase
from src.components.dialog_attendance_results import show_attendance_result
from src.ui.theme import now_utc_iso, show_warning, show_error


def _clear_voice_attendance_results():
    """
    Drops cached voice results when the dialog is closed with the X.

    How it works: deleting these session keys prevents a previous subject's
    table from reappearing (and being saved) the next time Voice Attendance opens.
    """
    st.session_state.voice_attendance_results = None
    st.session_state.voice_results_subject_id = None
    st.session_state.show_voice_dialog = False


@st.dialog("Voice Attendance", on_dismiss=_clear_voice_attendance_results)
def voice_attendance_dialog(selected_subject_id):
    """
    Records classroom audio and builds a present/absent list for one subject.

    How it works: if there is no recording, a warning is shown instead of calling
    .read() on None. Results are stored on session_state keyed to this subject.
    """
    # Drop stale results that belong to a different subject.
    if st.session_state.get("voice_results_subject_id") != selected_subject_id:
        st.session_state.voice_attendance_results = None
        st.session_state.voice_results_subject_id = selected_subject_id

    st.write('Record audio of students saying "I am present". Then AI will recognize the students.')

    audio_data = st.audio_input("Record classroom audio")

    if st.button("Analyze Audio", width="stretch", type="primary"):
        if audio_data is None:
            show_warning("Please record classroom audio first, then click Analyze Audio.")
        else:
            _run_voice_analysis(selected_subject_id, audio_data)

    if st.session_state.get("voice_attendance_results"):
        st.divider()
        df_results, logs = st.session_state.voice_attendance_results
        show_attendance_result(df_results, logs)


def _run_voice_analysis(selected_subject_id, audio_data):
    """
    Sends the recording through the existing voice pipeline and stores a review table.

    How it works: loads enrolled students who have a voice profile, reads the
    audio bytes, and maps each student to present/absent. Pipeline scoring is unchanged.
    """
    with st.spinner("Processing audio… this can take a few seconds"):
        enrolled_res = (
            supabase.table("subject_students")
            .select("*, students(*)")
            .eq("subject_id", selected_subject_id)
            .execute()
        )
        enrolled_students = enrolled_res.data

        if not enrolled_students:
            show_warning("No students enrolled in this course.")
            return

        candidates_dict = {
            s["students"]["student_id"]: s["students"]["voice_embedding"]
            for s in enrolled_students
            if s.get("students") and s["students"].get("voice_embedding")
        }

        if not candidates_dict:
            show_error("No enrolled students have voice profiles registered.")
            return

        audio_bytes = audio_data.read()
        detected_scores = process_bulk_audio(audio_bytes, candidates_dict)

        results, attendance_to_log = [], []
        current_timestamp = now_utc_iso()

        for node in enrolled_students:
            student = node.get("students")
            if not student:
                continue
            score = detected_scores.get(student["student_id"], 0.0)
            is_present = bool(score > 0)

            results.append({
                "Name": student["name"],
                "ID": student["student_id"],
                "Source": score if is_present else "-",
                "Status": "✅ Present" if is_present else "❌ Absent",
            })
            attendance_to_log.append({
                "student_id": student["student_id"],
                "subject_id": selected_subject_id,
                "timestamp": current_timestamp,
                "is_present": bool(is_present),
            })

        st.session_state.voice_attendance_results = (pd.DataFrame(results), attendance_to_log)
        st.session_state.voice_results_subject_id = selected_subject_id
