import streamlit as st


def footer_home():
    """
    Home-page credit line. Colors come from the home theme (light text on dark).
    """
    st.markdown("""
        <div class="footer-home">
            <div class="footer-line">
                built with ❤️
                <span class="footer-khushi">✦ Khushi</span>
                · AI RollCall © 2026
            </div>
        </div>
    """, unsafe_allow_html=True)


def footer_dashboard():
    """
    Dashboard credit line with darker muted text for the pastel pages.
    """
    st.markdown("""
        <div class="footer-dash">
            <span class="fd-text">crafted with ❤️ by</span>
            <span class="fd-name">Khushi</span>
            <span class="fd-text">· AI-RollCall 2026</span>
        </div>
    """, unsafe_allow_html=True)
