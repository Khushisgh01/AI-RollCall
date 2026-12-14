import streamlit as st

from src.components.footer import footer_home
from src.components.header import header_home
from src.ui.theme import inject_theme


def home_screen():
    """
    Landing page with student and teacher portals.

    How it works: injects the home theme once, draws the hero, then two portal
    cards with large tap targets underneath.
    """
    inject_theme("home")
    header_home()

    st.markdown("""
        <div class="portals-row">
            <div class="portal-card student-card">
                <span class="card-emoji">🎓</span>
                <div class="card-role-label">For Learners</div>
                <div class="card-title">Student<br/>Portal</div>
                <div class="card-desc">Log attendance via face recognition or voice ID</div>
            </div>
            <div class="portal-card teacher-card">
                <span class="card-emoji">📋</span>
                <div class="card-role-label">For Educators</div>
                <div class="card-title">Teacher<br/>Portal</div>
                <div class="card-desc">Take AI-powered classroom attendance in seconds</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2, gap="small")
    with col1:
        if st.button("🎓 Enter Student Portal", type="primary", key="student_btn", width="stretch"):
            st.session_state["login_type"] = "student"
            st.rerun()
    with col2:
        if st.button("📋 Enter Teacher Portal", type="primary", key="teacher_btn", width="stretch"):
            st.session_state["login_type"] = "teacher"
            st.rerun()

    footer_home()
