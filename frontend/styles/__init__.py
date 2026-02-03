# Frontend styles
"""
Styling modules for the Course Explorer frontend.

Available themes:
- theme.py: Original simple theme
- impiricus_theme.py: Impiricus-inspired modern theme (default)
"""

# Use Impiricus theme as default
from styles.impiricus_theme import (
    COLORS,
    CUSTOM_CSS,
    FONTS,
    BUTTON_PRIMARY,
    BUTTON_SECONDARY,
    CARD_STYLE,
    get_similarity_color,
    format_similarity_badge,
    create_course_card_html,
    create_answer_box_html,
    create_logo_html,
)

# Also expose original theme
from styles import theme as original_theme

__all__ = [
    "COLORS",
    "CUSTOM_CSS",
    "FONTS",
    "BUTTON_PRIMARY",
    "BUTTON_SECONDARY",
    "CARD_STYLE",
    "get_similarity_color",
    "format_similarity_badge",
    "create_course_card_html",
    "create_answer_box_html",
    "create_logo_html",
    "original_theme",
]
