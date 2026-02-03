"""
Theme and styling configuration for the Streamlit frontend.

Centralizes all CSS and styling to maintain consistency
and allow easy theme customization.
"""

# Color palette
COLORS = {
    "primary": "#1f77b4",
    "secondary": "#6c757d",
    "success": "#28a745",
    "warning": "#ffc107",
    "danger": "#dc3545",
    "info": "#17a2b8",
    "light": "#f8f9fa",
    "dark": "#343a40",
    "background": "#ffffff",
    "text": "#212529",
    "muted": "#6c757d",
    "border": "#dee2e6",
}

# Component-specific styles
ANSWER_BOX_STYLE = f"""
    background-color: #f0f7ff;
    border-left: 4px solid {COLORS['primary']};
    padding: 1rem;
    margin: 1rem 0;
    border-radius: 0 8px 8px 0;
"""

COURSE_CARD_STYLE = """
    background-color: #ffffff;
    border: 1px solid #e0e0e0;
    border-radius: 8px;
    padding: 1rem;
    margin: 0.5rem 0;
"""

# Full CSS stylesheet
CUSTOM_CSS = f"""
<style>
    /* Typography */
    .main-header {{
        font-size: 2.5rem;
        font-weight: bold;
        margin-bottom: 0.5rem;
        color: {COLORS['dark']};
    }}
    
    .sub-header {{
        font-size: 1.2rem;
        color: {COLORS['muted']};
        margin-bottom: 2rem;
    }}
    
    /* Answer box */
    .answer-box {{
        {ANSWER_BOX_STYLE}
    }}
    
    /* Course card */
    .course-card {{
        {COURSE_CARD_STYLE}
    }}
    
    /* Badges */
    .similarity-badge {{
        background-color: {COLORS['success']};
        color: white;
        padding: 0.25rem 0.5rem;
        border-radius: 4px;
        font-size: 0.8rem;
    }}
    
    .source-badge {{
        background-color: {COLORS['secondary']};
        color: white;
        padding: 0.25rem 0.5rem;
        border-radius: 4px;
        font-size: 0.8rem;
        margin-left: 0.5rem;
    }}
    
    /* Sidebar */
    .sidebar-header {{
        font-size: 1.1rem;
        font-weight: 600;
        margin-bottom: 0.5rem;
    }}
    
    /* Footer */
    .footer {{
        text-align: center;
        color: {COLORS['muted']};
        font-size: 0.85rem;
        margin-top: 2rem;
        padding-top: 1rem;
        border-top: 1px solid {COLORS['border']};
    }}
</style>
"""


def get_similarity_color(score: float) -> str:
    """Get color based on similarity score."""
    if score >= 0.7:
        return "green"
    elif score >= 0.4:
        return "orange"
    return "red"


def format_similarity_badge(score: float) -> str:
    """Format similarity score as a colored badge."""
    percentage = score * 100
    color = get_similarity_color(score)
    return f":{color}[Score: {percentage:.1f}%]"
