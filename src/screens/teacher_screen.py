import streamlit as st
import pandas as pd
import numpy as np

from src.ui.base_layout import style_background_dashboard, style_base_layout
from src.ui.theme import (
    open_image_rgb,
    escape_html,
    reset_user_session,
    now_utc_iso,
    format_timestamp_ist,
    is_same_ist_day,
    show_success,
    show_error,
    show_warning,
)
from src.components.header import header_dashboard
from src.components.footer import footer_dashboard
from src.components.subject_card import subject_card
from src.database.db import (
    check_teacher_exists,
    create_teacher,
    teacher_login,
    get_teacher_subjects,
    get_attendance_for_teacher,
    get_all_students,
)
from src.components.dialog_create_subject import create_subject_dialog
from src.components.dialog_share_subject import share_subject_dialog
from src.components.dialog_add_photo import add_photos_dialog
from src.pipelines.face_pipeline import predict_attendance
from src.components.dialog_attendance_results import attendance_result_dialog
from src.database.config import supabase
from src.components.dialog_voice_attendance import voice_attendance_dialog

TEACHER_STYLES = """
<style>
@keyframes dashIn {
    from { opacity: 0; transform: translateY(16px); }
    to   { opacity: 1; transform: translateY(0); }
}

.welcome-teacher {
    background: linear-gradient(135deg, #5865F2 0%, #7c3aed 60%, #EB459E 100%);
    border-radius: 20px;
    padding: 20px 24px;
    color: white;
    display: flex;
    align-items: center;
    gap: 16px;
    box-shadow: 0 8px 30px rgba(88,101,242,0.25);
    animation: dashIn 0.5s cubic-bezier(0.34,1.56,0.64,1) both;
}
.welcome-teacher .wt-icon {
    width: 48px; height: 48px;
    background: rgba(255,255,255,0.2);
    border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 1.4rem;
    flex-shrink: 0;
}
.wt-name {
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    font-size: 1.05rem;
}
.wt-role {
    font-family: 'DM Sans', sans-serif;
    font-size: 0.78rem;
    opacity: 0.7;
    margin-top: 2px;
}

.tab-section {
    background: white;
    border-radius: 20px;
    padding: 6px;
    display: flex;
    gap: 4px;
    box-shadow: 0 2px 12px rgba(88,101,242,0.08);
    border: 1px solid rgba(88,101,242,0.08);
    margin: 1rem 0;
}

.attendance-action-card {
    background: white;
    border-radius: 20px;
    padding: 24px;
    border: 1px solid rgba(88,101,242,0.1);
    box-shadow: 0 4px 20px rgba(88,101,242,0.07);
    margin-bottom: 1rem;
    animation: dashIn 0.4s ease both;
}

.photos-grid-header {
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    font-size: 1rem;
    color: #1a1a2e;
    margin: 1.5rem 0 0.75rem;
    display: flex;
    align-items: center;
    gap: 8px;
}
.photo-count-badge {
    background: linear-gradient(135deg, #5865F2, #EB459E);
    color: white;
    font-family: 'DM Sans', sans-serif;
    font-size: 0.75rem;
    font-weight: 700;
    padding: 2px 9px;
    border-radius: 20px;
}

.stats-row {
    display: flex;
    gap: 12px;
    flex-wrap: wrap;
    margin: 1rem 0;
}
.stat-card {
    flex: 1;
    min-width: 120px;
    background: white;
    border-radius: 16px;
    padding: 16px 20px;
    border: 1px solid rgba(88,101,242,0.1);
    box-shadow: 0 2px 12px rgba(88,101,242,0.06);
    text-align: center;
}
.stat-value {
    font-family: 'Syne', sans-serif;
    font-weight: 800;
    font-size: 1.8rem;
    background: linear-gradient(135deg, #5865F2, #EB459E);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    line-height: 1;
    margin-bottom: 4px;
}
.stat-label {
    font-family: 'DM Sans', sans-serif;
    font-size: 0.78rem;
    color: #9ca3c4;
    font-weight: 500;
}

.auth-card {
    background: white;
    border-radius: 28px;
    padding: 36px 32px;
    border: 1px solid rgba(88,101,242,0.1);
    box-shadow: 0 8px 40px rgba(88,101,242,0.08);
    margin: 1.5rem 0;
    animation: dashIn 0.5s ease both;
}
.auth-title {
    font-family: 'Syne', sans-serif;
    font-weight: 800;
    font-size: 1.5rem;
    color: #1a1a2e;
    margin: 0 0 4px;
}
.auth-sub {
    font-family: 'DM Sans', sans-serif;
    font-size: 0.88rem;
    color: #9ca3c4;
    margin: 0 0 1.5rem;
}

.empty-state {
    text-align: center;
    padding: 3rem 2rem;
    background: white;
    border-radius: 20px;
    border: 1px solid rgba(88,101,242,0.08);
    margin-top: 1rem;
}
.empty-icon { font-size: 3rem; margin-bottom: 12px; }
.empty-title {
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    color: #1a1a2e;
    font-size: 1.05rem;
}
.empty-desc {
    font-family: 'DM Sans', sans-serif;
    font-size: 0.85rem;
    color: #6b7280;
    margin-top: 4px;
}
</style>
"""


def teacher_screen():
    """
    Routes between teacher login, register, and the logged-in dashboard.
    """
    style_background_dashboard()
    style_base_layout()
    st.markdown(TEACHER_STYLES, unsafe_allow_html=True)

    if "teacher_data" in st.session_state:
        teacher_dashboard()
    elif "teacher_login_type" not in st.session_state or st.session_state.teacher_login_type == "login":
        teacher_screen_login()
    elif st.session_state.teacher_login_type == "register":
        teacher_screen_register()


def teacher_dashboard():
    """
    Teacher home: tab buttons plus the selected attendance, subjects, or records view.
    """
    teacher_data = st.session_state.teacher_data
    safe_name = escape_html(teacher_data["name"])

    c1, c2 = st.columns(2, vertical_alignment="center", gap="xxlarge")
    with c1:
        header_dashboard()
    with c2:
        st.markdown(f"""
            <div class="welcome-teacher">
                <div class="wt-icon">🎓</div>
                <div>
                    <div class="wt-name">{safe_name}</div>
                    <div class="wt-role">Teacher Dashboard</div>
                </div>
            </div>
        """, unsafe_allow_html=True)
        if st.button("Logout", type="secondary", key="loginbackbtn", shortcut="control+backspace"):
            reset_user_session(keep_login_type=True)
            st.rerun()

    st.space()

    if "current_teacher_tab" not in st.session_state:
        st.session_state.current_teacher_tab = "take_attendance"

    tab1, tab2, tab3 = st.columns(3)
    with tab1:
        t1 = "primary" if st.session_state.current_teacher_tab == "take_attendance" else "tertiary"
        if st.button("📸 Take Attendance", type=t1, width="stretch"):
            st.session_state.current_teacher_tab = "take_attendance"
            st.rerun()
    with tab2:
        t2 = "primary" if st.session_state.current_teacher_tab == "manage_subjects" else "tertiary"
        if st.button("📚 Subjects", type=t2, width="stretch"):
            st.session_state.current_teacher_tab = "manage_subjects"
            st.rerun()
    with tab3:
        t3 = "primary" if st.session_state.current_teacher_tab == "attendance_records" else "tertiary"
        if st.button("📊 Records", type=t3, width="stretch"):
            st.session_state.current_teacher_tab = "attendance_records"
            st.rerun()

    st.divider()

    if st.session_state.current_teacher_tab == "take_attendance":
        teacher_tab_take_attendance()
    if st.session_state.current_teacher_tab == "manage_subjects":
        teacher_tab_manage_subjects()
    if st.session_state.current_teacher_tab == "attendance_records":
        teacher_tab_attendance_records()

    footer_dashboard()


def _subject_id_from_record(record):
    """
    Reads subject_id from an attendance log row.

    How it works: prefers the column on the log, then falls back to the nested
    subjects object returned by the existing teacher query.
    """
    if record.get("subject_id") is not None:
        return record.get("subject_id")
    subjects = record.get("subjects") or {}
    return subjects.get("subject_id")


def subject_already_marked_today(teacher_id, subject_id):
    """
    Returns True if this subject already has an attendance session today (IST).

    How it works: loads the teacher's logs with the existing helper, then checks
    each timestamp after converting it to Asia/Kolkata.
    """
    records = get_attendance_for_teacher(teacher_id)
    for record in records or []:
        if _subject_id_from_record(record) != subject_id:
            continue
        if is_same_ist_day(record.get("timestamp")):
            return True
    return False


def _repeat_allowed(subject_id):
    """
    True when the teacher already confirmed taking attendance again today.
    """
    allowed = st.session_state.get("attendance_repeat_ok") or {}
    return bool(allowed.get(subject_id))


def _mark_repeat_allowed(subject_id):
    """
    Stores that the teacher chose to take attendance again for this subject today.
    """
    allowed = st.session_state.get("attendance_repeat_ok") or {}
    allowed[subject_id] = True
    st.session_state.attendance_repeat_ok = allowed


def _confirm_repeat_today(subject_id, pending_key):
    """
    Shows the 'already took attendance today' prompt.

    How it works: Take it again stores a flag, clears the pending key, and
    returns True so the caller can start analysis in the same run. Not now
    only clears the pending key.
    """
    show_warning("You already took attendance for this subject today. Take it again?")
    yes_col, no_col = st.columns(2)
    with yes_col:
        if st.button("Take it again", type="primary", width="stretch", key=f"repeat_yes_{pending_key}"):
            _mark_repeat_allowed(subject_id)
            st.session_state[pending_key] = None
            return True
    with no_col:
        if st.button("Not now", type="tertiary", width="stretch", key=f"repeat_no_{pending_key}"):
            st.session_state[pending_key] = None
            st.rerun()
    return False


def teacher_tab_take_attendance():
    """
    Lets a teacher pick a subject, add photos, and run face or voice attendance.
    """
    teacher_id = st.session_state.teacher_data["teacher_id"]

    if "attendance_images" not in st.session_state:
        st.session_state.attendance_images = []
    if "attendance_photo_fingerprints" not in st.session_state:
        st.session_state.attendance_photo_fingerprints = []

    subjects = get_teacher_subjects(teacher_id)

    if not subjects:
        st.markdown("""
            <div class="empty-state">
                <div class="empty-icon">📚</div>
                <div class="empty-title">No subjects created yet</div>
                <div class="empty-desc">Go to the Subjects tab to create your first subject</div>
            </div>
        """, unsafe_allow_html=True)
        return

    st.markdown("""
        <div style="font-family:'Syne',sans-serif; font-weight:700; font-size:1.3rem; color:#1a1a2e; margin-bottom:0.75rem">
            📸 Take AI Attendance
        </div>
    """, unsafe_allow_html=True)

    subject_options = {f"{s['name']} — {s['subject_code']}": s["subject_id"] for s in subjects}

    col1, col2 = st.columns([3, 1], vertical_alignment="bottom")
    with col1:
        selected_subject_label = st.selectbox(
            "Select Subject",
            options=list(subject_options.keys()),
            label_visibility="collapsed",
        )
    with col2:
        if st.button("+ Photos", type="primary", width="stretch"):
            st.session_state.show_add_photos_dialog = True

    if st.session_state.get("show_add_photos_dialog"):
        add_photos_dialog()

    selected_subject_id = subject_options[selected_subject_label]

    st.divider()

    if st.session_state.attendance_images:
        count = len(st.session_state.attendance_images)
        st.markdown(f"""
            <div class="photos-grid-header">
                Added Photos <span class="photo-count-badge">{count}</span>
            </div>
        """, unsafe_allow_html=True)
        gallery_cols = st.columns(4)
        for idx, img in enumerate(st.session_state.attendance_images):
            with gallery_cols[idx % 4]:
                st.image(img, width="stretch", caption=f"Photo {idx + 1}")

    has_photos = bool(st.session_state.attendance_images)
    c1, c2, c3 = st.columns(3)

    with c1:
        if st.button("🗑️ Clear Photos", width="stretch", type="tertiary", disabled=not has_photos):
            st.session_state.attendance_images = []
            st.session_state.attendance_photo_fingerprints = []
            st.session_state.last_upload_batch_sig = None
            st.rerun()

    with c2:
        if st.button("🤖 Run Face Analysis", width="stretch", type="secondary", disabled=not has_photos):
            if (
                subject_already_marked_today(teacher_id, selected_subject_id)
                and not _repeat_allowed(selected_subject_id)
            ):
                st.session_state.pending_face_analysis = selected_subject_id
            else:
                _run_face_analysis(selected_subject_id)

    with c3:
        if st.button("🎙️ Voice Attendance", type="primary", width="stretch"):
            if (
                subject_already_marked_today(teacher_id, selected_subject_id)
                and not _repeat_allowed(selected_subject_id)
            ):
                st.session_state.pending_voice_analysis = selected_subject_id
            else:
                voice_attendance_dialog(selected_subject_id)

    if st.session_state.get("pending_face_analysis") == selected_subject_id:
        if _confirm_repeat_today(selected_subject_id, "pending_face_analysis"):
            _run_face_analysis(selected_subject_id)

    if st.session_state.get("pending_voice_analysis") == selected_subject_id:
        if _confirm_repeat_today(selected_subject_id, "pending_voice_analysis"):
            voice_attendance_dialog(selected_subject_id)


def _run_face_analysis(selected_subject_id):
    """
    Scans added photos with the existing face pipeline and opens the review dialog.

    How it works: each image is forced to RGB, predict_attendance is called, then
    enrolled students are marked present if they appeared in any photo.
    """
    with st.spinner("Scanning classroom photos… this can take a few seconds"):
        all_detected_ids = {}
        for idx, img in enumerate(st.session_state.attendance_images):
            rgb_img = open_image_rgb(img)
            img_np = np.array(rgb_img)
            detected, _, _ = predict_attendance(img_np)
            if detected:
                for sid in detected.keys():
                    student_id = int(sid)
                    all_detected_ids.setdefault(student_id, []).append(f"Photo {idx + 1}")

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

        results, attendance_to_log = [], []
        current_timestamp = now_utc_iso()

        for node in enrolled_students:
            student = node["students"]
            sources = all_detected_ids.get(int(student["student_id"]), [])
            is_present = len(sources) > 0
            results.append({
                "Name": student["name"],
                "ID": student["student_id"],
                "Source": ", ".join(sources) if is_present else "-",
                "Status": "✅ Present" if is_present else "❌ Absent",
            })
            attendance_to_log.append({
                "student_id": student["student_id"],
                "subject_id": selected_subject_id,
                "timestamp": current_timestamp,
                "is_present": bool(is_present),
            })

        attendance_result_dialog(pd.DataFrame(results), attendance_to_log)


def teacher_tab_manage_subjects():
    """
    Lists the teacher's subjects and opens create/share dialogs.
    """
    teacher_id = st.session_state.teacher_data["teacher_id"]

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("""
            <div style="font-family:'Syne',sans-serif; font-weight:700; font-size:1.3rem; color:#1a1a2e">
                📚 Manage Subjects
            </div>
        """, unsafe_allow_html=True)
    with col2:
        if st.button("+ Create New Subject", width="stretch", type="primary"):
            create_subject_dialog(teacher_id)

    subjects = get_teacher_subjects(teacher_id)

    if subjects:
        total_students = sum(s.get("total_students", 0) for s in subjects)
        total_classes = sum(s.get("total_classes", 0) for s in subjects)
        st.markdown(f"""
            <div class="stats-row">
                <div class="stat-card">
                    <div class="stat-value">{len(subjects)}</div>
                    <div class="stat-label">Subjects</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">{total_students}</div>
                    <div class="stat-label">Total Students</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">{total_classes}</div>
                    <div class="stat-label">Classes Held</div>
                </div>
            </div>
        """, unsafe_allow_html=True)

        for sub in subjects:
            stats = [
                ("🫂", "Students", sub["total_students"]),
                ("🕰️", "Classes", sub["total_classes"]),
            ]
            subject_card(
                name=sub["name"],
                code=sub["subject_code"],
                section=sub["section"],
                stats=stats,
            )
            if st.button("🔗 Share Code", key=f"share_{sub['subject_code']}", type="secondary"):
                share_subject_dialog(sub["name"], sub["subject_code"])
            st.space()
    else:
        st.markdown("""
            <div class="empty-state">
                <div class="empty-icon">📝</div>
                <div class="empty-title">No subjects yet</div>
                <div class="empty-desc">Click "Create New Subject" to get started</div>
            </div>
        """, unsafe_allow_html=True)


def teacher_tab_attendance_records():
    """
    Shows each attendance session with who was present or absent, plus a CSV download.
    """
    st.markdown("""
        <div style="font-family:'Syne',sans-serif; font-weight:700; font-size:1.3rem; color:#1a1a2e; margin-bottom:1rem">
            📊 Attendance Records
        </div>
    """, unsafe_allow_html=True)

    teacher_id = st.session_state.teacher_data["teacher_id"]
    records = get_attendance_for_teacher(teacher_id)

    if not records:
        st.markdown("""
            <div class="empty-state">
                <div class="empty-icon">📋</div>
                <div class="empty-title">No records yet</div>
                <div class="empty-desc">Take attendance first to see records here</div>
            </div>
        """, unsafe_allow_html=True)
        return

    students = get_all_students() or []
    name_by_id = {s["student_id"]: s["name"] for s in students}

    rows = []
    sessions = {}
    for record in records:
        ts = record.get("timestamp")
        ts_group = str(ts).split(".")[0] if ts else "unknown"
        subject = (record.get("subjects") or {})
        subject_name = subject.get("name", "Unknown")
        subject_code = subject.get("subject_code", "")
        student_id = record.get("student_id")
        is_present = bool(record.get("is_present", False))
        student_name = name_by_id.get(student_id, f"Student {student_id}")
        time_label = format_timestamp_ist(ts)
        row = {
            "Time (IST)": time_label,
            "Subject": subject_name,
            "Subject Code": subject_code,
            "Student": student_name,
            "Student ID": student_id,
            "Status": "Present" if is_present else "Absent",
            "_ts_group": ts_group,
            "_present": is_present,
        }
        rows.append(row)
        session_key = (ts_group, subject_name, subject_code, time_label)
        sessions.setdefault(session_key, []).append(row)

    csv_df = pd.DataFrame(rows).drop(columns=["_ts_group", "_present"])
    csv_bytes = csv_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download CSV",
        data=csv_bytes,
        file_name="attendance_records.csv",
        mime="text/csv",
        type="primary",
    )

    # Newest sessions first: sort by the raw timestamp group string descending.
    for session_key in sorted(sessions.keys(), reverse=True):
        ts_group, subject_name, subject_code, time_label = session_key
        session_rows = sessions[session_key]
        present_count = sum(1 for item in session_rows if item["_present"])
        total_count = len(session_rows)
        title = f"{time_label} — {subject_name} ({subject_code}) — {present_count}/{total_count} present"
        with st.expander(title):
            present_names = [item["Student"] for item in session_rows if item["_present"]]
            absent_names = [item["Student"] for item in session_rows if not item["_present"]]
            st.write("**Present**")
            st.write(", ".join(present_names) if present_names else "Nobody present")
            st.write("**Absent**")
            st.write(", ".join(absent_names) if absent_names else "Nobody absent")
            display = pd.DataFrame(session_rows)[["Student", "Student ID", "Status"]]
            st.dataframe(display, width="stretch", hide_index=True)


def login_teacher(username, password):
    """
    Checks teacher credentials with the existing database helper.
    """
    if not username or not password:
        return False
    teacher = teacher_login(username, password)
    if teacher:
        st.session_state.user_role = "teacher"
        st.session_state.teacher_data = teacher
        st.session_state.is_logged_in = True
        return True
    return False


def teacher_screen_login():
    """
    Username/password form for teachers.
    """
    c1, c2 = st.columns(2, vertical_alignment="center", gap="xxlarge")
    with c1:
        header_dashboard()
    with c2:
        if st.button("← Back to Home", type="secondary", key="loginbackbtn", shortcut="control+backspace"):
            reset_user_session(keep_login_type=False)
            st.rerun()

    st.markdown("""
        <div class="auth-card">
            <div class="auth-title">🎓 Teacher Login</div>
            <div class="auth-sub">Sign in to manage your classes</div>
        </div>
    """, unsafe_allow_html=True)

    with st.container(border=True):
        teacher_username = st.text_input("Username", placeholder="e.g. ananya_roy")
        teacher_pass = st.text_input("Password", type="password", placeholder="Enter your password")

        st.divider()

        btnc1, btnc2 = st.columns(2)
        with btnc1:
            if st.button("🔐 Login", shortcut="control+enter", width="stretch", type="primary"):
                if not teacher_username or not teacher_pass:
                    show_warning("Please enter both username and password.")
                elif login_teacher(teacher_username, teacher_pass):
                    show_success("Welcome back!")
                    st.rerun()
                else:
                    show_error("Invalid username or password.")
        with btnc2:
            if st.button("New here? Register →", type="secondary", width="stretch"):
                st.session_state.teacher_login_type = "register"
                st.rerun()

    footer_dashboard()


def register_teacher(teacher_username, teacher_name, teacher_pass, teacher_pass_confirm):
    """
    Validates the register form and creates a teacher with the existing helper.
    """
    if not teacher_username or not teacher_name or not teacher_pass:
        return False, "All fields are required."
    if check_teacher_exists(teacher_username):
        return False, "That username is already taken."
    if teacher_pass != teacher_pass_confirm:
        return False, "Passwords do not match."
    try:
        create_teacher(teacher_username, teacher_pass, teacher_name)
        return True, "Account created. Please log in."
    except Exception:
        return False, "Unexpected error — please try again."


def teacher_screen_register():
    """
    New teacher account form.
    """
    c1, c2 = st.columns(2, vertical_alignment="center", gap="xxlarge")
    with c1:
        header_dashboard()
    with c2:
        if st.button("← Back to Home", type="secondary", key="loginbackbtn", shortcut="control+backspace"):
            reset_user_session(keep_login_type=False)
            st.rerun()

    st.markdown("""
        <div class="auth-card">
            <div class="auth-title">✨ Create Account</div>
            <div class="auth-sub">Set up your teacher profile on AI RollCall</div>
        </div>
    """, unsafe_allow_html=True)

    with st.container(border=True):
        teacher_username = st.text_input("Username", placeholder="e.g. ananya_roy")
        teacher_name = st.text_input("Full Name", placeholder="e.g. Ananya Roy")
        teacher_pass = st.text_input("Password", type="password", placeholder="Choose a strong password")
        teacher_pass_confirm = st.text_input("Confirm Password", type="password", placeholder="Repeat password")

        st.divider()

        btnc1, btnc2 = st.columns(2)
        with btnc1:
            if st.button("🚀 Register Now", shortcut="control+enter", width="stretch", type="primary"):
                success, message = register_teacher(
                    teacher_username, teacher_name, teacher_pass, teacher_pass_confirm
                )
                if success:
                    show_success(message)
                    st.session_state.teacher_login_type = "login"
                    st.rerun()
                else:
                    show_error(message)
        with btnc2:
            if st.button("Already have account? Login →", type="secondary", width="stretch"):
                st.session_state.teacher_login_type = "login"
                st.rerun()

    footer_dashboard()
