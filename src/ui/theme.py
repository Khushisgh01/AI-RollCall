"""
Shared UI helpers used by screens and dialogs.

CSS, colors, and animations are added in a later phase. This file holds the
helpers that keep messages, images, times, and session state consistent.
"""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from io import BytesIO
import hashlib
import html

from PIL import Image, ImageOps
import streamlit as st


# ===== SECTION: Time =====

# Indian Standard Time. Attendance clocks are shown in this zone for local users.
IST = ZoneInfo("Asia/Kolkata")


def now_utc_iso():
    """
    Builds a UTC timestamp string with an offset.

    How it works: uses the current UTC clock and formats it so later parsing
    knows the value is UTC, not a naive local time.
    """
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")


def parse_timestamp(value):
    """
    Turns a stored attendance timestamp into a timezone-aware datetime.

    How it works: empty values return None. Strings without a timezone are
    treated as UTC (Streamlit Cloud server time). Aware values are left as-is.
    """
    if not value:
        return None
    text = str(value).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        try:
            parsed = datetime.fromisoformat(text.split(".")[0])
        except ValueError:
            return None
    # Naive values (no timezone) are treated as UTC, which is server time on Streamlit Cloud.
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def format_timestamp_ist(value):
    """
    Formats a stored timestamp for display in IST.

    How it works: parses the value, converts it to Asia/Kolkata, then prints
    a 12-hour clock with the date. Returns "N/A" when parsing fails.
    """
    parsed = parse_timestamp(value)
    if parsed is None:
        return "N/A"
    local = parsed.astimezone(IST)
    return local.strftime("%Y-%m-%d %I:%M %p IST")


def ist_today():
    """
    Returns today's date in IST.

    How it works: reads the current time in Asia/Kolkata and keeps only the date
    so "already took attendance today" uses Indian midnight, not UTC midnight.
    """
    return datetime.now(IST).date()


def is_same_ist_day(value, day=None):
    """
    Checks whether a stored timestamp falls on a given IST calendar day.

    How it works: converts the timestamp to IST and compares .date() with `day`
    (defaults to today in IST).
    """
    parsed = parse_timestamp(value)
    if parsed is None:
        return False
    target = day if day is not None else ist_today()
    return parsed.astimezone(IST).date() == target


# ===== SECTION: Images =====

def open_image_rgb(source):
    """
    Opens an image, fixes phone rotation, and converts it to RGB.

    How it works: PIL reads the file, ImageOps.exif_transpose applies the EXIF
    orientation tag (common on phone photos), then convert('RGB') drops alpha
    and palette modes so face recognition always gets a 3-channel image.
    """
    image = source if isinstance(source, Image.Image) else Image.open(source)
    transposed = ImageOps.exif_transpose(image)
    if transposed is not None:
        image = transposed
    return image.convert("RGB")


def fingerprint_file(uploaded_file):
    """
    Builds a short hash of an uploaded or camera file.

    How it works: reads the raw bytes, hashes them with MD5 (fast identity check,
    not security), then seeks back to 0 so PIL can read the same file again.
    """
    data = uploaded_file.getvalue()
    try:
        uploaded_file.seek(0)
    except Exception:
        pass
    return hashlib.md5(data).hexdigest()


def fingerprint_image(image):
    """
    Builds a short hash of a PIL image so duplicate photos can be skipped.

    How it works: writes the pixels to a PNG in memory and hashes those bytes.
    """
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return hashlib.md5(buffer.getvalue()).hexdigest()


# ===== SECTION: Text =====

def escape_html(value):
    """
    Escapes special characters so a name cannot inject HTML into the page.

    How it works: html.escape turns <, >, and & into entities before the string
    is placed inside unsafe_allow_html markup.
    """
    if value is None:
        return ""
    return html.escape(str(value), quote=True)


def normalize_join_code(value):
    """
    Cleans a subject join code typed by a student.

    How it works: strips leading and trailing spaces. Case is not changed here
    because matching is done case-insensitively at lookup time.
    """
    if value is None:
        return ""
    return str(value).strip()


def ilike_exact_pattern(value):
    """
    Escapes %, _, and \\ so an ilike lookup is case-insensitive but not a wildcard search.

    How it works: PostgREST ilike uses SQL LIKE wildcards. Backslash-escaping
    those characters makes the filter behave like a case-insensitive exact match.
    """
    return (
        value.replace("\\", "\\\\")
        .replace("%", "\\%")
        .replace("_", "\\_")
    )


# ===== SECTION: Messages =====

def show_success(message):
    """
    Shows a success message in the one style used across the app.

    How it works: Streamlit's success alert is the shared success look
    (green banner). Screens should call this instead of mixing toast and success.
    """
    st.success(message)


def show_error(message):
    """
    Shows an error message in the one style used across the app.

    How it works: Streamlit's error alert is the shared error look (red banner).
    """
    st.error(message)


def show_warning(message):
    """
    Shows a warning message in the one style used across the app.

    How it works: Streamlit's warning alert is the shared warning look
    (yellow banner).
    """
    st.warning(message)


def show_info(message):
    """
    Shows an info message in the one style used across the app.

    How it works: Streamlit's info alert is the shared info look (blue banner).
    """
    st.info(message)


# ===== SECTION: Session =====

# Keys that belong to a logged-in session and must not leak to the next user.
_SESSION_KEYS_TO_CLEAR = (
    "is_logged_in",
    "user_role",
    "student_data",
    "teacher_data",
    "current_teacher_tab",
    "attendance_images",
    "attendance_photo_fingerprints",
    "voice_attendance_results",
    "voice_results_subject_id",
    "photo_tab",
    "teacher_login_type",
    "face_login_token",
    "face_login_result",
    "pending_face_emb",
    "pending_face_image",
    "show_add_photos_dialog",
    "pending_face_analysis",
    "pending_voice_analysis",
    "attendance_repeat_ok",
    "unenroll_confirm_id",
    "cam_snapshot_key",
    "last_cam_fingerprint",
    "last_upload_batch_sig",
    "show_enroll_dialog",
    "show_create_subject_dialog",
    "show_share_dialog",
    "share_subject_name",
    "share_subject_code",
    "show_voice_dialog",
    "voice_dialog_subject_id",
    "show_attendance_review",
    "attendance_review_df",
    "attendance_review_logs",
)


def reset_user_session(keep_login_type=True):
    """
    Clears login leftovers so the next person starts with a blank session.

    How it works: deletes known session keys. When keep_login_type is True,
    the Student/Teacher portal choice stays so logout returns to that login
    screen instead of the home page.
    """
    for key in _SESSION_KEYS_TO_CLEAR:
        if key in st.session_state:
            del st.session_state[key]
    if not keep_login_type and "login_type" in st.session_state:
        st.session_state["login_type"] = None
    st.session_state["is_logged_in"] = False


# ===== SECTION: Celebration =====

def queue_celebration():
    """
    Remembers that the next page load should show balloons.

    How it works: Streamlit reruns after enroll/login/save, so balloons have to
    wait until the following run. A session flag stores that request.
    """
    st.session_state["celebrate_success"] = True


def consume_celebration():
    """
    Plays balloons once if a success action asked for them.

    How it works: pops the flag so a later widget rerun does not launch balloons
    again.
    """
    if st.session_state.pop("celebrate_success", None):
        st.balloons()


# ===== SECTION: Shared CSS =====

def _shared_css():
    """
    Returns colors, fonts, widgets, cards, buttons, and motion used on every page.

    How it works: CSS variables live on :root so the rest of the file can reuse
    them. Streamlit widgets are targeted with .stButton > button and similar
    selectors. Entrance motion is short so a rerun does not feel like a long flash.
    """
    return """
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800;900&family=DM+Sans:wght@300;400;500;600;700&display=swap');

/* Color tokens: one palette reused by backgrounds, buttons, chips, and text. */
:root {
    --pink: #ff3c78;
    --purple: #a855f7;
    --sky: #1ab8ff;
    --mint: #00e0a0;
    --sun: #ffd34e;
    --ink: #1a1a2e;
    --muted: #5b5b76;
    --card: #ffffff;
    --glass: rgba(255,255,255,0.72);
    --shadow: 0 12px 32px rgba(168, 85, 247, 0.16);
    --radius-card: 24px;
    --radius-pill: 50px;
}

/* Hide Streamlit's default menu, footer, and header chrome. */
#MainMenu, footer, header { visibility: hidden; }

.block-container {
    padding-top: 1.4rem !important;
    position: relative;
    z-index: 1;
}

/* Page content fades in a short distance so the screen change feels smooth. */
@keyframes pageIn {
    from { opacity: 0; transform: translateY(10px); }
    to   { opacity: 1; transform: translateY(0); }
}
.block-container {
    animation: pageIn 0.4s ease both;
}

h1, h2, h3, h4 {
    font-family: 'Syne', sans-serif !important;
}
p, label, span, div, input, textarea {
    font-family: 'DM Sans', sans-serif !important;
}
h2, h3, h4 { color: var(--ink) !important; }

/* Widget labels stay dark so they remain readable on light cards. */
.stTextInput label,
.stSelectbox label,
.stFileUploader label,
.stCameraInput label,
.stAudioInput label,
.stRadio label,
.stCheckbox label,
div[data-testid="stWidgetLabel"] p,
div[data-testid="stWidgetLabel"] label {
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
    font-weight: 600 !important;
}

input, textarea {
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
    border-radius: 16px !important;
    border: 2px solid rgba(168, 85, 247, 0.2) !important;
    background: #ffffff !important;
}
input:focus, textarea:focus {
    border-color: var(--purple) !important;
    box-shadow: 0 0 0 3px rgba(168, 85, 247, 0.14) !important;
}

.stSelectbox > div > div {
    border-radius: 16px !important;
    border: 2px solid rgba(168, 85, 247, 0.2) !important;
    background: #ffffff !important;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--card) !important;
    border-radius: var(--radius-card) !important;
    border: 1px solid rgba(168, 85, 247, 0.12) !important;
    box-shadow: var(--shadow) !important;
}

/* Pill buttons: lift on hover, squish on click. */
.stButton > button {
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 700 !important;
    border-radius: var(--radius-pill) !important;
    min-height: 44px !important;
    background: linear-gradient(135deg, var(--pink), var(--purple)) !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    border: none !important;
    box-shadow: 0 8px 18px rgba(255, 60, 120, 0.28) !important;
    transition: transform 0.3s cubic-bezier(0.34, 1.56, 0.64, 1), box-shadow 0.3s ease !important;
}
.stButton > button:hover {
    transform: translateY(-3px) scale(1.03) !important;
    box-shadow: 0 12px 28px rgba(168, 85, 247, 0.38) !important;
}
.stButton > button:active {
    transform: translateY(1px) scale(0.97) !important;
}
.stButton > button[kind="secondary"] {
    background: linear-gradient(135deg, var(--sky), var(--mint)) !important;
    box-shadow: 0 8px 18px rgba(26, 184, 255, 0.28) !important;
}
.stButton > button[kind="tertiary"] {
    background: rgba(255,255,255,0.85) !important;
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
    border: 1px solid rgba(168, 85, 247, 0.22) !important;
    box-shadow: none !important;
}

hr {
    border: none !important;
    height: 1px !important;
    background: linear-gradient(90deg, transparent, rgba(168,85,247,0.25), transparent) !important;
}

.stDataFrame {
    border-radius: 16px !important;
    overflow: hidden !important;
}

div[role="dialog"] {
    border-radius: 24px !important;
    border: 1px solid rgba(168, 85, 247, 0.14) !important;
    box-shadow: 0 30px 60px rgba(26, 16, 48, 0.22) !important;
    background: #ffffff !important;
}

.stCameraInput > div,
.stFileUploader > div {
    border-radius: 20px !important;
}

/* Slow up-and-down bob for logos and emoji. */
@keyframes bob {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-8px); }
}
.bob {
    animation: bob 0.8s ease-in-out infinite;
}

/* Checkmark pops up and settles. */
@keyframes checkPop {
    0% { transform: scale(0.6); opacity: 0; }
    70% { transform: scale(1.12); opacity: 1; }
    100% { transform: scale(1); opacity: 1; }
}
.bounce-check {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    color: var(--ink);
    animation: checkPop 0.5s cubic-bezier(0.34, 1.56, 0.64, 1) both;
}

/* Cards pop in one after another using animation-delay on child index classes. */
@keyframes cardPop {
    from { opacity: 0; transform: translateY(14px) scale(0.96); }
    to   { opacity: 1; transform: translateY(0) scale(1); }
}
.glass-card, .subject-card, .stat-card, .empty-state, .welcome-banner, .welcome-teacher, .auth-card {
    animation: cardPop 0.45s ease both;
}
.delay-1 { animation-delay: 0.08s; }
.delay-2 { animation-delay: 0.16s; }
.delay-3 { animation-delay: 0.24s; }

.glass-card, .subject-card {
    background: var(--glass);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border-radius: var(--radius-card);
    border: 1px solid rgba(255,255,255,0.55);
    box-shadow: var(--shadow);
    padding: 22px 22px 18px;
    margin-bottom: 16px;
}
.subject-card {
    border-left: 8px solid var(--pink);
}
.subject-title {
    margin: 0;
    color: var(--ink);
    font-size: 1.35rem;
    font-family: 'Syne', sans-serif;
    font-weight: 800;
}
.subject-meta { color: var(--muted); margin: 10px 0; }
.code-chip {
    background: #f3e8ff;
    color: #6d28d9;
    padding: 2px 8px;
    border-radius: 999px;
    font-weight: 700;
}
.stat-chip {
    background: rgba(255, 60, 120, 0.08);
    padding: 6px 12px;
    border-radius: 14px;
    font-size: 0.9rem;
    display: inline-block;
    margin: 4px 6px 0 0;
}

.welcome-banner, .welcome-teacher {
    background: linear-gradient(135deg, var(--pink) 0%, var(--purple) 55%, var(--sky) 100%);
    border-radius: 22px;
    padding: 18px 22px;
    color: white;
    display: flex;
    align-items: center;
    gap: 14px;
    box-shadow: 0 10px 28px rgba(168, 85, 247, 0.28);
}
.welcome-avatar, .wt-icon {
    width: 48px; height: 48px;
    background: rgba(255,255,255,0.2);
    border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 1.4rem;
    flex-shrink: 0;
}
.welcome-name, .wt-name {
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    font-size: 1.08rem;
}
.welcome-sub, .wt-role {
    font-family: 'DM Sans', sans-serif;
    font-size: 0.8rem;
    opacity: 0.85;
}

.empty-state {
    text-align: center;
    padding: 2.6rem 1.6rem;
    background: var(--card);
    border-radius: var(--radius-card);
    border: 1px dashed rgba(168, 85, 247, 0.25);
}
.empty-icon { font-size: 2.6rem; margin-bottom: 8px; }
.empty-title {
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    color: var(--ink);
}
.empty-desc { color: var(--muted); font-size: 0.88rem; }

.stats-row { display: flex; gap: 12px; flex-wrap: wrap; margin: 1rem 0; }
.stat-card {
    flex: 1;
    min-width: 110px;
    background: var(--card);
    border-radius: 18px;
    padding: 16px;
    text-align: center;
    box-shadow: var(--shadow);
}
.stat-value {
    font-family: 'Syne', sans-serif;
    font-weight: 800;
    font-size: 1.7rem;
    background: linear-gradient(135deg, var(--pink), var(--purple));
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}
.stat-label { font-size: 0.78rem; color: var(--muted); }

.auth-card {
    background: var(--card);
    border-radius: 28px;
    padding: 28px 26px 12px;
    box-shadow: var(--shadow);
    margin: 1.2rem 0 0.6rem;
}
.auth-title {
    font-family: 'Syne', sans-serif;
    font-weight: 800;
    font-size: 1.45rem;
    color: var(--ink);
}
.auth-sub { color: var(--muted); margin: 4px 0 0; }

.scan-hint {
    background: linear-gradient(135deg, rgba(168,85,247,0.08), rgba(26,184,255,0.08));
    border: 1px solid rgba(168,85,247,0.14);
    border-radius: 18px;
    padding: 16px;
    text-align: center;
    margin: 1rem 0;
}
.scan-hint-icon { font-size: 2rem; }
.scan-hint-text { color: #6d28d9; font-weight: 600; }

.section-header { display: flex; align-items: center; gap: 10px; margin: 1.2rem 0 0.4rem; }
.section-pill {
    background: linear-gradient(135deg, var(--pink), var(--purple));
    color: white;
    font-size: 0.75rem;
    font-weight: 700;
    padding: 3px 10px;
    border-radius: 20px;
}

.photos-grid-header {
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    font-size: 1rem;
    color: var(--ink);
    margin: 1.2rem 0 0.6rem;
}
.photo-count-badge {
    background: linear-gradient(135deg, var(--pink), var(--purple));
    color: white;
    font-size: 0.75rem;
    font-weight: 700;
    padding: 2px 9px;
    border-radius: 20px;
}

.loading-fun {
    font-family: 'DM Sans', sans-serif;
    font-weight: 600;
    color: var(--purple);
    animation: bob 0.8s ease-in-out infinite;
}

.portals-row {
    display: flex;
    gap: 14px;
    margin: 1.4rem 0 0.5rem;
    width: 100%;
}
.portal-card {
    flex: 1;
    border-radius: 26px;
    padding: 26px 20px 22px;
    text-align: center;
    position: relative;
    overflow: hidden;
    animation: cardPop 0.5s cubic-bezier(0.34,1.56,0.64,1) both;
}
.student-card {
    background: linear-gradient(145deg, rgba(255, 45, 110, 0.24), rgba(160, 60, 255, 0.2));
    border: 1px solid rgba(255, 80, 140, 0.32);
    animation-delay: 0.12s;
}
.teacher-card {
    background: linear-gradient(145deg, rgba(26, 184, 255, 0.24), rgba(0, 224, 160, 0.18));
    border: 1px solid rgba(50, 200, 255, 0.32);
    animation-delay: 0.22s;
}
.card-emoji { font-size: 2.8rem; display: block; animation: bob 0.8s ease-in-out infinite; }
.card-role-label {
    font-size: 0.66rem;
    font-weight: 700;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: rgba(255,255,255,0.72);
    -webkit-text-fill-color: rgba(255,255,255,0.72);
}
.card-title {
    font-family: 'Syne', sans-serif;
    font-weight: 800;
    font-size: 1.4rem;
    color: #ffffff;
    -webkit-text-fill-color: #ffffff;
}
.card-desc {
    font-size: 0.8rem;
    line-height: 1.5;
    color: rgba(255,255,255,0.78);
    -webkit-text-fill-color: rgba(255,255,255,0.78);
}

.hero-wrapper {
    display: flex; flex-direction: column; align-items: center;
    padding: 2.2rem 1rem 0.6rem; text-align: center;
}
.logo-ring-wrap {
    position: relative; width: 120px; height: 120px; margin: 0 auto 1.1rem;
    animation: bob 0.8s ease-in-out infinite;
}
.logo-ring-svg {
    position: absolute; inset: 0; width: 120px; height: 120px;
    animation: spinRing 7s linear infinite;
}
@keyframes spinRing {
    from { transform: rotate(0deg); }
    to { transform: rotate(360deg); }
}
.logo-img-wrap {
    position: absolute; inset: 13px; border-radius: 50%;
    background: #ffffff;
    display: flex; align-items: center; justify-content: center;
    box-shadow: 0 6px 28px rgba(0,0,0,0.35);
    overflow: hidden;
}
.logo-img { width: 100%; height: 100%; object-fit: contain; padding: 5px; }
.hero-title-new {
    font-family: 'Syne', sans-serif; font-weight: 900;
    font-size: 3.4rem; line-height: 0.93;
    background: linear-gradient(135deg, #ffffff 0%, #ffb3d1 35%, #c4a0ff 60%, #80efcc 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text;
}
.hero-tagline-new {
    font-size: 0.84rem;
    color: rgba(255,255,255,0.72);
    -webkit-text-fill-color: rgba(255,255,255,0.72);
    letter-spacing: 0.12em; text-transform: uppercase;
}
.creator-badge {
    display: inline-flex; align-items: center; gap: 6px;
    background: rgba(255,255,255,0.08);
    border: 1px solid rgba(255,255,255,0.14);
    padding: 5px 16px; border-radius: 50px;
    font-size: 0.78rem;
    color: rgba(255,255,255,0.72);
    -webkit-text-fill-color: rgba(255,255,255,0.72);
    margin-top: 0.55rem;
}

.dash-header { display: flex; align-items: center; gap: 14px; padding: 0.4rem 0; }
.dash-logo {
    height: 64px; width: 64px; object-fit: contain;
    border-radius: 16px; background: #ffffff; padding: 4px;
    box-shadow: var(--shadow);
    animation: bob 0.8s ease-in-out infinite;
}
.dash-app-name {
    font-family: 'Syne', sans-serif; font-weight: 900;
    font-size: 1.6rem; line-height: 0.92;
    background: linear-gradient(135deg, var(--pink), var(--purple), var(--sky));
    -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text;
}
.dash-sub {
    font-size: 0.7rem;
    color: var(--muted);
    -webkit-text-fill-color: var(--muted);
    letter-spacing: 0.1em; text-transform: uppercase;
}

.footer-home, .footer-dash {
    margin-top: 2.4rem;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    flex-wrap: wrap;
}
.footer-home .footer-line, .footer-dash .fd-text {
    font-size: 0.82rem;
    color: var(--muted);
}
.footer-home .footer-line {
    color: rgba(255,255,255,0.7);
    -webkit-text-fill-color: rgba(255,255,255,0.7);
}
.fd-name, .footer-khushi {
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    background: linear-gradient(135deg, var(--pink), var(--sun));
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}

/* Translucent circles that drift. Pure CSS, no image files. */
.bubble-layer {
    pointer-events: none;
    position: fixed;
    inset: 0;
    z-index: 0;
    overflow: hidden;
}
.bubble {
    position: absolute;
    border-radius: 50%;
    filter: blur(2px);
    animation: drift 0.8s ease-in-out infinite alternate;
    opacity: 0.45;
}
.b1 { width: 160px; height: 160px; left: 6%; top: 12%; background: rgba(255, 60, 120, 0.28); animation-delay: 0s; }
.b2 { width: 110px; height: 110px; right: 8%; top: 22%; background: rgba(26, 184, 255, 0.28); animation-delay: 0.2s; }
.b3 { width: 180px; height: 180px; left: 18%; bottom: 8%; background: rgba(0, 224, 160, 0.2); animation-delay: 0.35s; }
.b4 { width: 90px; height: 90px; right: 18%; bottom: 18%; background: rgba(255, 211, 78, 0.28); animation-delay: 0.5s; }
@keyframes drift {
    from { transform: translateY(0) scale(1); }
    to { transform: translateY(-14px) scale(1.05); }
}

/* Phone layout: stack Streamlit columns and keep tap targets large. */
@media (max-width: 768px) {
    div[data-testid="stHorizontalBlock"] {
        flex-direction: column !important;
        gap: 0.6rem !important;
    }
    .portals-row { flex-direction: column; }
    .stButton > button { min-height: 48px !important; width: 100% !important; }
    .hero-title-new { font-size: 2.6rem; }
    .stats-row { flex-direction: column; }
}

/* Turn motion off when the user asked the OS to reduce animation. */
@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation: none !important;
        transition: none !important;
    }
}
</style>
"""


def _home_background_css():
    """
    Dark neon wash plus a slow gradient pulse for the landing page.

    How it works: .stApp is almost black, then overlapping radial glows sit in
    ::before and gently change opacity. Bubbles are drawn as HTML, not here.
    """
    return """
<style>
.stApp {
    background: #0b0714 !important;
    min-height: 100vh;
}
.stApp::before {
    content: '';
    position: fixed;
    inset: 0;
    background:
        radial-gradient(ellipse 55% 50% at 8% 12%,  rgba(255, 60, 120, 0.34) 0%, transparent 55%),
        radial-gradient(ellipse 50% 45% at 92% 10%,  rgba(26, 184, 255, 0.28) 0%, transparent 55%),
        radial-gradient(ellipse 40% 40% at 50% 92%,  rgba(0, 224, 160, 0.18) 0%, transparent 55%),
        radial-gradient(ellipse 30% 30% at 20% 75%,  rgba(168, 85, 247, 0.2) 0%, transparent 55%);
    pointer-events: none;
    z-index: 0;
    animation: ambientPulse 0.8s ease-in-out infinite alternate;
}
@keyframes ambientPulse {
    from { opacity: 0.85; transform: scale(1); }
    to   { opacity: 1; transform: scale(1.03); }
}
/* Home primary buttons get a tiny attention bounce. */
.stButton > button[kind="primary"] {
    animation: ctaJump 0.8s ease-in-out infinite;
}
@keyframes ctaJump {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-4px); }
}
@media (prefers-reduced-motion: reduce) {
    .stApp::before, .stButton > button[kind="primary"] { animation: none !important; }
}
</style>
"""


def _dashboard_background_css():
    """
    Softer pastel background for student and teacher dashboards.

    How it works: a light lavender-to-mint gradient stays put so live attendance
    is easier to read. Bubbles still drift, but the page is calmer than home.
    """
    return """
<style>
.stApp {
    background: linear-gradient(160deg, #f4f1ff 0%, #eef9ff 45%, #fff5fb 100%) !important;
    min-height: 100vh;
}
.stApp::before {
    content: '';
    position: fixed;
    inset: 0;
    background:
        radial-gradient(ellipse at 12% 8%, rgba(255, 60, 120, 0.08) 0%, transparent 50%),
        radial-gradient(ellipse at 88% 90%, rgba(26, 184, 255, 0.08) 0%, transparent 50%);
    pointer-events: none;
    z-index: 0;
}
h1 {
    font-family: 'Syne', sans-serif !important;
    font-weight: 800 !important;
    color: var(--ink) !important;
    -webkit-text-fill-color: var(--ink) !important;
}
</style>
"""


def bubble_layer_html():
    """
    Draws four translucent circles that sit behind the page content.

    How it works: the layer is position:fixed and pointer-events:none so clicks
    still reach Streamlit widgets. CSS animation moves each bubble up and down.
    """
    return """
<div class="bubble-layer" aria-hidden="true">
    <span class="bubble b1"></span>
    <span class="bubble b2"></span>
    <span class="bubble b3"></span>
    <span class="bubble b4"></span>
</div>
"""


def inject_theme(mode="dashboard"):
    """
    Injects shared CSS once per screen function and shows queued balloons.

    How it works: mode chooses the home (dark neon) or dashboard (pastel) wash.
    Screens should call this at the top. Header/footer/dialogs do not inject again.
    """
    consume_celebration()
    background = _home_background_css() if mode == "home" else _dashboard_background_css()
    # One markdown call per run so Streamlit does not stack duplicate style tags from helpers.
    st.markdown(_shared_css() + background + bubble_layer_html(), unsafe_allow_html=True)


def empty_state(icon, title, desc):
    """
    Renders a friendly empty placeholder with escaped text.

    How it works: icon, title, and description go into the shared empty-state card.
    """
    st.markdown(
        f"""
        <div class="empty-state">
            <div class="empty-icon">{icon}</div>
            <div class="empty-title">{escape_html(title)}</div>
            <div class="empty-desc">{escape_html(desc)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def bouncing_check(message):
    """
    Shows a short bouncing checkmark next to a success sentence.
    """
    st.markdown(
        f'<div class="bounce-check">✅ {escape_html(message)}</div>',
        unsafe_allow_html=True,
    )

