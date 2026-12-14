import streamlit as st
import io
import segno

from src.ui.theme import escape_html, show_info

# Public site used on QR codes and copy-link text. Keep https:// so scanners open a browser.
APP_DOMAIN = "https://ai-rollcall-bykhushi-main.streamlit.app"


def _close_share_dialog():
    st.session_state.show_share_dialog = False


@st.dialog("Share Class Link", on_dismiss=_close_share_dialog)
def share_subject_dialog(subject_name, subject_code):
    """
    Shows a join URL and QR code students can scan to enroll.

    How it works: builds https://domain/?join-code=CODE from APP_DOMAIN, draws a
    QR with segno, and displays the code as copyable text.
    """
    join_url = f"{APP_DOMAIN}/?join-code={subject_code}"
    safe_name = escape_html(subject_name)

    st.header("Scan to Join")
    st.caption(safe_name)

    qr = segno.make(join_url)
    out = io.BytesIO()
    qr.save(out, kind="png", scale=10, border=1)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### Copy Link")
        st.code(join_url, language="text")
        st.code(subject_code, language="text")
        show_info("Copy this link to share on WhatsApp or email.")
    with col2:
        st.markdown("### Scan to Join")
        st.image(out.getvalue(), caption="QR code for class joining")
