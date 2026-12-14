import streamlit as st
import base64
from pathlib import Path


def _logo_base64():
    """
    Reads logo.png and returns a data-URL so the header can show it without a static server.

    How it works: the file bytes are base64-encoded. If the file is missing, an
    empty string is returned and the caller draws a text fallback.
    """
    logo_path = Path("logo.png")
    if logo_path.exists():
        data = logo_path.read_bytes()
        b64 = base64.b64encode(data).decode()
        return f"data:image/png;base64,{b64}"
    return ""


def header_home():
    """
    Hero block for the landing page: spinning ring, bobbing logo, and title.

    How it works: CSS for these classes lives in theme.py. This function only
    outputs HTML so the stylesheet is not injected a second time.
    """
    logo_src = _logo_base64()
    logo_html = (
        f'<img src="{logo_src}" class="logo-img" />'
        if logo_src
        else '<div style="width:62px;height:62px;background:#fff;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:900;font-size:13px;color:#1B2A4A;font-family:Arial">AI</div>'
    )

    st.markdown(f"""
        <div class="hero-wrapper">
            <div class="logo-ring-wrap">
                <svg class="logo-ring-svg" viewBox="0 0 120 120" fill="none">
                    <defs>
                        <linearGradient id="rg2" x1="0%" y1="0%" x2="100%" y2="100%">
                            <stop offset="0%"   stop-color="#ff3c78"/>
                            <stop offset="33%"  stop-color="#a855f7"/>
                            <stop offset="66%"  stop-color="#1ab8ff"/>
                            <stop offset="100%" stop-color="#00e0a0" stop-opacity="0.25"/>
                        </linearGradient>
                    </defs>
                    <circle cx="60" cy="60" r="54" stroke="url(#rg2)"
                        stroke-width="3.5" stroke-linecap="round"
                        stroke-dasharray="220 128" fill="none"/>
                </svg>
                <div class="logo-img-wrap">
                    {logo_html}
                </div>
            </div>
            <div class="hero-title-new">AI<br/>RollCall</div>
            <div class="hero-tagline-new">✦ AI-Powered Attendance ✦</div>
            <div class="creator-badge">crafted by <span>Khushi</span></div>
        </div>
    """, unsafe_allow_html=True)


def header_dashboard():
    """
    Compact logo + title used on student and teacher screens.
    """
    logo_src = _logo_base64()
    logo_html = (
        f'<img src="{logo_src}" class="dash-logo" />'
        if logo_src
        else '<div class="dash-logo" style="display:flex;align-items:center;justify-content:center;font-weight:900;color:#a855f7">AI</div>'
    )

    st.markdown(f"""
        <div class='dash-header'>
            {logo_html}
            <div class='dash-title-wrap'>
                <div class='dash-app-name'>AI<br/>RollCall</div>
                <div class='dash-sub'>by Khushi</div>
            </div>
        </div>
    """, unsafe_allow_html=True)
