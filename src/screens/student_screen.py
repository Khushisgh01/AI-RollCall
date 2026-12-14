import streamlit as st
import numpy as np

from src.ui.base_layout import style_background_dashboard, style_base_layout
from src.ui.theme import (
    open_image_rgb,
    fingerprint_file,
    escape_html,
    reset_user_session,
    show_success,
    show_error,
    show_warning,
    show_info,
)
from src.components.header import header_dashboard
from src.components.footer import footer_dashboard
from src.pipelines.face_pipeline import predict_attendance, get_face_embeddings, train_classifier
from src.pipelines.voice_pipeline import get_voice_embedding
from src.database.db import (
    get_all_students,
    create_student,
    get_student_subjects,
    get_student_attendance,
    unenroll_student_to_subject,
)
from src.components.dialog_enroll import enroll_dialog
from src.components.subject_card import subject_card

STUDENT_STYLES = """
<style>
@keyframes welcomeIn {
    from { opacity: 0; transform: scale(0.9); }
    to   { opacity: 1; transform: scale(1); }
}
.welcome-banner {
    background: linear-gradient(135deg, #5865F2 0%, #7c3aed 50%, #EB459E 100%);
    border-radius: 20px;
    padding: 20px 24px;
    color: white;
    display: flex;
    align-items: center;
    gap: 16px;
    margin-bottom: 1rem;
    box-shadow: 0 8px 30px rgba(88,101,242,0.25);
    animation: welcomeIn 0.5s cubic-bezier(0.34,1.56,0.64,1) both;
}
.welcome-avatar {
    width: 48px; height: 48px;
    background: rgba(255,255,255,0.2);
    border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 1.4rem;
    flex-shrink: 0;
}
.welcome-name {
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    font-size: 1.1rem;
    margin: 0;
}
.welcome-sub {
    font-family: 'DM Sans', sans-serif;
    font-size: 0.8rem;
    opacity: 0.75;
    margin: 2px 0 0;
}
.scan-hint {
    background: linear-gradient(135deg, rgba(88,101,242,0.06), rgba(235,69,158,0.04));
    border: 1px solid rgba(88,101,242,0.12);
    border-radius: 16px;
    padding: 16px 20px;
    text-align: center;
    margin: 1rem 0;
}
.scan-hint-icon { font-size: 2rem; margin-bottom: 6px; }
.scan-hint-text {
    font-family: 'DM Sans', sans-serif;
    font-size: 0.88rem;
    color: #5865F2;
    font-weight: 500;
}
.section-header {
    display: flex;
    align-items: center;
    gap: 10px;
    margin: 1.5rem 0 0.5rem;
}
.section-pill {
    background: linear-gradient(135deg, #5865F2, #EB459E);
    color: white;
    font-family: 'DM Sans', sans-serif;
    font-weight: 600;
    font-size: 0.75rem;
    padding: 3px 10px;
    border-radius: 20px;
    letter-spacing: 0.05em;
}
</style>
"""


def _scan_login_photo(photo_source):
    """
    Runs face recognition once per unique camera photo and stores the result.

    How it works: hashes the photo bytes. If they match the last scan, the cached
    result is reused so typing a name does not call the model again. A new photo
    replaces the cache.
    """
    token = fingerprint_file(photo_source)
    if st.session_state.get("face_login_token") == token:
        return st.session_state.face_login_result

    image = open_image_rgb(photo_source)
    image_np = np.array(image)
    with st.spinner("AI is scanning your face…"):
        detected, all_ids, num_faces = predict_attendance(image_np)

    result = {
        "image": image,
        "detected": detected,
        "all_ids": all_ids,
        "num_faces": num_faces,
        "face_emb": None,
    }
    st.session_state.face_login_token = token
    st.session_state.face_login_result = result
    return result


def student_dashboard():
    """
    Shows the logged-in student's subjects, stats, enroll, and unenroll.

    How it works: loads enrollments and attendance, draws cards, and requires a
    second confirm tap before unenroll actually deletes the row.
    """
    st.markdown(STUDENT_STYLES, unsafe_allow_html=True)

    student_data = st.session_state.student_data
    student_id = student_data["student_id"]
    safe_name = escape_html(student_data["name"])

    c1, c2 = st.columns(2, vertical_alignment="center", gap="xxlarge")
    with c1:
        header_dashboard()
    with c2:
        st.markdown(f"""
            <div class="welcome-banner">
                <div class="welcome-avatar">👋</div>
                <div>
                    <div class="welcome-name">{safe_name}</div>
                    <div class="welcome-sub">Student Dashboard</div>
                </div>
            </div>
        """, unsafe_allow_html=True)
        if st.button("Logout", type="secondary", key="loginbackbtn", shortcut="control+backspace"):
            reset_user_session(keep_login_type=True)
            st.rerun()

    st.space()

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(
            '<div class="section-header"><h3 style="margin:0">Your Subjects</h3>'
            '<span class="section-pill">enrolled</span></div>',
            unsafe_allow_html=True,
        )
    with c2:
        if st.button("+ Enroll in Subject", type="primary", width="stretch"):
            enroll_dialog()

    st.divider()

    with st.spinner("Loading your subjects…"):
        subjects = get_student_subjects(student_id)
        logs = get_student_attendance(student_id)

    stats_map = {}
    for log in logs:
        sid = log["subject_id"]
        if sid not in stats_map:
            stats_map[sid] = {"total": 0, "attended": 0}
        stats_map[sid]["total"] += 1
        if log.get("is_present"):
            stats_map[sid]["attended"] += 1

    if not subjects:
        st.markdown("""
            <div style="text-align:center; padding: 3rem; background: white; border-radius: 20px; border: 1px solid rgba(88,101,242,0.1)">
                <div style="font-size:3rem; margin-bottom:12px">📚</div>
                <div style="font-family:'Syne',sans-serif; font-weight:700; color:#1a1a2e; font-size:1.1rem">No subjects yet</div>
                <div style="font-family:'DM Sans',sans-serif; color:#6b7280; font-size:0.88rem; margin-top:4px">Enroll in a subject using the button above</div>
            </div>
        """, unsafe_allow_html=True)
    else:
        cols = st.columns(2)
        for i, sub_node in enumerate(subjects):
            sub = sub_node["subjects"]
            sid = sub["subject_id"]
            stats = stats_map.get(sid, {"total": 0, "attended": 0})
            with cols[i % 2]:
                subject_card(
                    name=sub["name"],
                    code=sub["subject_code"],
                    section=sub["section"],
                    stats=[
                        ("📅", "Total", stats["total"]),
                        ("✅", "Attended", stats["attended"]),
                    ],
                )
                _unenroll_controls(student_id, sid, sub["name"])

    footer_dashboard()


def _unenroll_controls(student_id, subject_id, subject_name):
    """
    Unenroll button plus a confirm step so a subject is not dropped by accident.

    How it works: first tap stores the subject id. Second tap (Confirm) calls the
    existing unenroll function. Cancel clears the stored id.
    """
    pending_id = st.session_state.get("unenroll_confirm_id")
    if pending_id == subject_id:
        show_warning(f"Unenroll from {subject_name}? This cannot be undone.")
        confirm_col, cancel_col = st.columns(2)
        with confirm_col:
            if st.button("Confirm unenroll", type="primary", width="stretch", key=f"confirm_unenroll_{subject_id}"):
                unenroll_student_to_subject(student_id, subject_id)
                st.session_state.unenroll_confirm_id = None
                show_success(f"Unenrolled from {subject_name}.")
                st.rerun()
        with cancel_col:
            if st.button("Cancel", type="tertiary", width="stretch", key=f"cancel_unenroll_{subject_id}"):
                st.session_state.unenroll_confirm_id = None
                st.rerun()
        return

    if st.button("🗑️ Unenroll", type="tertiary", width="stretch", key=f"unenroll_{subject_id}"):
        st.session_state.unenroll_confirm_id = subject_id
        st.rerun()


def student_screen():
    """
    Routes between student login (face) and the dashboard.

    How it works: if student_data is in session, the dashboard is shown.
    Otherwise the camera login and optional registration form are shown.
    """
    style_background_dashboard()
    style_base_layout()
    st.markdown(STUDENT_STYLES, unsafe_allow_html=True)

    if "student_data" in st.session_state:
        student_dashboard()
        return

    c1, c2 = st.columns(2, vertical_alignment="center", gap="xxlarge")
    with c1:
        header_dashboard()
    with c2:
        if st.button("← Back to Home", type="secondary", key="loginbackbtn", shortcut="control+backspace"):
            reset_user_session(keep_login_type=False)
            st.rerun()

    st.markdown("""
        <div style="text-align:center; margin: 1.5rem 0 0.5rem">
            <div style="font-family:'Syne',sans-serif; font-weight:800; font-size:1.6rem; color:#1a1a2e; margin-bottom:4px">
                Face ID Login
            </div>
            <div style="font-family:'DM Sans',sans-serif; font-size:0.9rem; color:#6b7280">
                Position your face in the center of the camera
            </div>
        </div>
    """, unsafe_allow_html=True)

    st.markdown("""
        <div class="scan-hint">
            <div class="scan-hint-icon">🎯</div>
            <div class="scan-hint-text">Look directly at the camera for best results</div>
        </div>
    """, unsafe_allow_html=True)

    show_registration = False
    photo_source = st.camera_input("Take a photo to login", label_visibility="collapsed")

    if photo_source:
        scan = _scan_login_photo(photo_source)
        num_faces = scan["num_faces"]
        detected = scan["detected"]

        if num_faces == 0:
            show_warning("No face detected — please try again in better lighting.")
        elif num_faces > 1:
            show_warning("Multiple faces found — please ensure only you are in frame.")
        elif detected:
            student_id = list(detected.keys())[0]
            all_students = get_all_students()
            student = next((s for s in all_students if s["student_id"] == student_id), None)
            if student:
                st.session_state.is_logged_in = True
                st.session_state.user_role = "student"
                st.session_state.student_data = student
                show_success(f"Welcome back, {student['name']}!")
                st.rerun()
            else:
                show_error(
                    "We recognized a face, but no student profile was found. "
                    "Please create an account below or ask your teacher for help."
                )
                show_registration = True
        else:
            show_info("Face not recognized — you might be new here. Create a profile below.")
            show_registration = True

    if show_registration:
        _registration_form(photo_source)

    footer_dashboard()


def _registration_form(photo_source):
    """
    Creates a student account using the already-scanned face (and optional voice).

    How it works: the face embedding comes from session_state, so typing a name
    does not scan again. Submit inserts the student and trains the classifier.
    """
    st.markdown("""
        <div style="margin-top:1.5rem">
            <div style="font-family:'Syne',sans-serif; font-weight:700; font-size:1.3rem; color:#1a1a2e; margin-bottom:4px">✨ Create your profile</div>
            <div style="font-family:'DM Sans',sans-serif; font-size:0.85rem; color:#6b7280; margin-bottom:1rem">Set up your AI RollCall account with face + optional voice</div>
        </div>
    """, unsafe_allow_html=True)

    with st.container(border=True):
        new_name = st.text_input("Your full name", placeholder="E.g. Priya Sharma")

        st.markdown("""
            <div style="margin:1rem 0 0.5rem">
                <span style="font-family:'Syne',sans-serif; font-weight:600; font-size:0.9rem; color:#5865F2">🎙️ Voice Enrollment</span>
                <span style="font-family:'DM Sans',sans-serif; font-size:0.78rem; color:#9ca3c4; margin-left:8px">optional</span>
            </div>
            <div style="font-family:'DM Sans',sans-serif; font-size:0.83rem; color:#6b7280; margin-bottom:8px">
                Record yourself saying "I am present" or your name for voice attendance
            </div>
        """, unsafe_allow_html=True)

        audio_data = None
        try:
            audio_data = st.audio_input("Record a short phrase")
        except Exception:
            show_error("Audio recording is unavailable on this device.")

        if st.button("🚀 Create My Account", type="primary", width="stretch"):
            if not new_name or not str(new_name).strip():
                show_warning("Please enter your name.")
                return

            scan = st.session_state.get("face_login_result") or {}
            face_emb = scan.get("face_emb")
            if not face_emb:
                stored_image = scan.get("image")
                if stored_image is None and photo_source:
                    stored_image = open_image_rgb(photo_source)
                if stored_image is not None:
                    encodings = get_face_embeddings(np.array(stored_image))
                    face_emb = encodings[0].tolist() if encodings else None
                    scan["face_emb"] = face_emb
                    st.session_state.face_login_result = scan

            if not face_emb:
                show_error("Could not capture facial features — please retake the photo.")
                return

            with st.spinner("Creating your profile…"):
                voice_emb = None
                if audio_data:
                    voice_emb = get_voice_embedding(audio_data.read())

                response_data = create_student(
                    str(new_name).strip(),
                    face_embedding=face_emb,
                    voice_embedding=voice_emb,
                )
                if response_data:
                    train_classifier()
                    st.session_state.is_logged_in = True
                    st.session_state.user_role = "student"
                    st.session_state.student_data = response_data[0]
                    show_success(f"Welcome to AI RollCall, {new_name.strip()}!")
                    st.rerun()
                else:
                    show_error("Could not create your account. Please try again.")
