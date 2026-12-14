import streamlit as st

from src.ui.theme import escape_html


def subject_card(name, code, section, stats=None, footer_callback=None):
    """
    Renders one subject as a rounded card with code, section, and optional stats.

    How it works: name, code, and section are HTML-escaped, then placed in a
    simple card layout. Optional stats become small chips. footer_callback runs
    after the card if the caller needs extra buttons.
    """
    safe_name = escape_html(name)
    safe_code = escape_html(code)
    safe_section = escape_html(section)

    html = f"""
        <div style="background:white; border-left: 8px solid #EB459E; padding:25px; border-radius: 20px; border: 1px solid #e5e7eb; margin-bottom:20px;">
        <h3 style="margin:0; color: #1e293b; font-size: 1.5rem">{safe_name}</h3>
        <p style="color:#64748b; margin:10px 0;">Code : <span style="background:#E0E3FF; color:#5865F2; padding:2px 8px; border-radius:5px;">{safe_code}</span> | Section : {safe_section}</p>
        """

    if stats:
        html += '<div style="display:flex; gap:8px; flex-wrap:wrap;">'
        for icon, label, value in stats:
            safe_label = escape_html(label)
            safe_value = escape_html(value)
            html += (
                f'<div style="background: #EB459E10; padding:5px 12px; border-radius:12px; font-size:0.9rem">'
                f"{icon} <b>{safe_value}</b> {safe_label}</div>"
            )
        html += "</div>"

    html += "</div>"
    st.markdown(html, unsafe_allow_html=True)

    if footer_callback:
        footer_callback()
