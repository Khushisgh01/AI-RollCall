import streamlit as st

from src.ui.theme import escape_html


def subject_card(name, code, section, stats=None, footer_callback=None):
    """
    Renders one subject as a glass card with code, section, and optional stats.

    How it works: name, code, and section are HTML-escaped, then placed in the
    shared .subject-card class from theme.py.
    """
    safe_name = escape_html(name)
    safe_code = escape_html(code)
    safe_section = escape_html(section)

    chips = ""
    if stats:
        for icon, label, value in stats:
            chips += (
                f'<span class="stat-chip">{icon} <b>{escape_html(value)}</b> '
                f"{escape_html(label)}</span>"
            )

    html = f"""
        <div class="subject-card">
            <h3 class="subject-title">{safe_name}</h3>
            <p class="subject-meta">Code : <span class="code-chip">{safe_code}</span> | Section : {safe_section}</p>
            <div>{chips}</div>
        </div>
    """
    st.markdown(html, unsafe_allow_html=True)

    if footer_callback:
        footer_callback()
