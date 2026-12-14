"""
Thin wrappers so older screens can still call style_background_* / style_base_layout.

How it works: all real CSS lives in theme.py. These functions just choose home
or dashboard mode and inject that theme once.
"""

from src.ui.theme import inject_theme


def style_background_home():
    """Applies the dark neon home theme (colors, bubbles, and motion)."""
    inject_theme("home")


def style_background_dashboard():
    """Applies the calmer pastel dashboard theme."""
    inject_theme("dashboard")


def style_base_layout():
    """
    Kept so existing screens that call style_base_layout() still run.

    How it works: widget CSS is already included inside inject_theme(), so this
    function does not inject a second copy.
    """
    return
