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
    image = ImageOps.exif_transpose(image)
    if image is None:
        image = Image.open(source)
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
