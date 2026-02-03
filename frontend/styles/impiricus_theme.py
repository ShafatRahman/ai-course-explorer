"""
Impiricus theme for the Course Explorer frontend.

Exact design patterns from https://impiricus.com/:
- Dark background with hero image
- Cyan accent color rgba(13, 238, 253, 1)
- Button hover: text becomes cyan, bg becomes dark, border stays cyan
- Clean, modern typography
"""

# =============================================================================
# COLOR PALETTE (Exact Impiricus colors)
# =============================================================================

COLORS = {
    # Primary - Cyan accent (exact Impiricus color)
    "primary": "rgba(13, 238, 253, 1)",
    "primary_hex": "#0DEEFD",
    
    # Pink/Magenta accent (from "AI-Powered" text)
    "accent_pink": "#FF00FF",
    "accent_magenta": "#E91E8C",
    
    # Dark backgrounds
    "dark_bg": "#0a0a0a",
    "dark_surface": "#111111",
    "dark_card": "#1a1a1a",
    "dark_hover": "#1f1f1f",
    
    # Text colors
    "text_white": "#FFFFFF",
    "text_gray": "#9CA3AF",
    "text_muted": "#6B7280",
    
    # Borders
    "border_dark": "#2a2a2a",
    "border_cyan": "rgba(13, 238, 253, 1)",
    
    # Semantic
    "success": "#10B981",
    "warning": "#F59E0B",
    "error": "#EF4444",
    "info": "#0DEEFD",
}

# =============================================================================
# TYPOGRAPHY
# =============================================================================

FONTS = {
    "primary": "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
    "heading": "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
    "mono": "'JetBrains Mono', 'Fira Code', Consolas, monospace",
}

# =============================================================================
# BUTTON STYLES (Exact Impiricus style)
# =============================================================================

BUTTON_PRIMARY = f"""
    background: transparent;
    color: {COLORS['primary']};
    border: 2px solid {COLORS['primary']};
    border-radius: 50px;
    padding: 12px 28px;
    font-weight: 600;
    font-size: 14px;
    cursor: pointer;
    transition: all 0.3s ease;
"""

BUTTON_PRIMARY_HOVER = f"""
    background: {COLORS['dark_hover']};
    color: {COLORS['primary']};
    border: 2px solid {COLORS['primary']};
"""

BUTTON_SECONDARY = f"""
    background: {COLORS['primary']};
    color: {COLORS['dark_bg']};
    border: 2px solid {COLORS['primary']};
    border-radius: 50px;
    padding: 12px 28px;
    font-weight: 600;
    font-size: 14px;
    cursor: pointer;
    transition: all 0.3s ease;
"""

# =============================================================================
# CARD STYLES
# =============================================================================

CARD_STYLE = f"""
    background: {COLORS['dark_card']};
    border: 1px solid {COLORS['border_dark']};
    border-radius: 12px;
    padding: 20px;
"""

CARD_HOVER = f"""
    border-color: {COLORS['primary']};
"""

# =============================================================================
# FULL CSS STYLESHEET
# =============================================================================

CUSTOM_CSS = f"""
<style>
    /* Import Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
    
    /* Hide Streamlit branding, deploy button, and menu */
    #MainMenu {{visibility: hidden;}}
    footer {{visibility: hidden;}}
    
    /* Hide deploy button */
    .stDeployButton {{
        display: none !important;
    }}
    
    [data-testid="stToolbar"] {{
        display: none !important;
    }}
    
    /* Hide header but keep sidebar control visible */
    header[data-testid="stHeader"] {{
        background: transparent !important;
        backdrop-filter: none !important;
    }}
    
    /* Make the header area smaller but keep toggle accessible */
    header[data-testid="stHeader"] > div {{
        background: transparent !important;
    }}
    
    /* Global dark theme */
    .stApp {{
        font-family: {FONTS['primary']};
        background: url('https://impiricus.com/wp-content/uploads/2025/12/homeherofallback-scaled.webp') 50% 50%;
        background-size: cover;
        background-attachment: fixed;
        color: {COLORS['text_white']} !important;
    }}
    
    .stApp::before {{
        content: '';
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: rgba(10, 10, 10, 0.85);
        z-index: -1;
    }}
    
    /* Force all text to be white */
    .stApp, .stApp p, .stApp span, .stApp div, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6 {{
        color: {COLORS['text_white']} !important;
    }}
    
    /* Main content area */
    .main .block-container {{
        padding-top: 0.5rem;
        max-width: 1200px;
    }}
    
    /* Main Header Styles */
    .main-header {{
        font-size: 5.5rem;
        font-weight: 800;
        color: {COLORS['text_white']} !important;
        margin-bottom: 1.5rem;
        line-height: 1.1;
        max-width: 100%;
    }}
    
    .main-header .highlight {{
        color: {COLORS['primary']} !important;
    }}
    
    .sub-header {{
        font-size: 1.75rem;
        color: {COLORS['text_gray']} !important;
        margin-bottom: 2.5rem;
        font-weight: 400;
        max-width: 100%;
        line-height: 1.6;
    }}
    
    /* Section Labels */
    .section-label {{
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.15em;
        color: {COLORS['primary']} !important;
        margin-bottom: 0.5rem;
    }}
    
    .section-title {{
        font-size: 1.75rem;
        font-weight: 700;
        color: {COLORS['text_white']} !important;
        margin-bottom: 1rem;
    }}
    
    /* Answer Box */
    .answer-box {{
        background: {COLORS['dark_card']};
        border: 1px solid {COLORS['border_dark']};
        border-left: 4px solid {COLORS['primary']};
        border-radius: 12px;
        padding: 1.5rem;
        margin: 1rem 0;
        color: {COLORS['text_white']} !important;
    }}
    
    /* Course Card */
    .course-card {{
        background: {COLORS['dark_card']};
        border: 1px solid {COLORS['border_dark']};
        border-radius: 12px;
        padding: 1.25rem;
        margin: 0.75rem 0;
        transition: all 0.3s ease;
    }}
    
    .course-card:hover {{
        border-color: {COLORS['primary']};
        transform: translateY(-2px);
    }}
    
    .course-card * {{
        color: {COLORS['text_white']} !important;
    }}
    
    .course-title {{
        font-size: 1.1rem;
        font-weight: 600;
        color: {COLORS['text_white']} !important;
        margin-bottom: 0.5rem;
    }}
    
    .course-code {{
        display: inline-block;
        background: rgba(13, 238, 253, 0.1);
        color: {COLORS['primary']} !important;
        padding: 0.25rem 0.75rem;
        border-radius: 4px;
        font-size: 0.85rem;
        font-weight: 600;
        font-family: {FONTS['mono']};
        margin-bottom: 0.5rem;
    }}
    
    .course-meta {{
        font-size: 0.875rem;
        color: {COLORS['text_gray']} !important;
        margin-top: 0.5rem;
    }}
    
    /* Similarity Scores */
    .similarity-high {{
        color: {COLORS['success']} !important;
        font-weight: 600;
    }}
    
    .similarity-medium {{
        color: {COLORS['warning']} !important;
        font-weight: 600;
    }}
    
    .similarity-low {{
        color: {COLORS['error']} !important;
        font-weight: 600;
    }}
    
    /* Source Badge */
    .source-badge {{
        background: {COLORS['dark_surface']};
        color: {COLORS['text_gray']} !important;
        padding: 0.25rem 0.5rem;
        border-radius: 4px;
        font-size: 0.75rem;
        font-weight: 500;
        border: 1px solid {COLORS['border_dark']};
    }}
    
    /* Sidebar Styles */
    [data-testid="stSidebar"] {{
        background: {COLORS['dark_surface']} !important;
        border-right: 1px solid {COLORS['border_dark']};
    }}
    
    [data-testid="stSidebar"] > div:first-child {{
        background: {COLORS['dark_surface']} !important;
    }}
    
    [data-testid="stSidebar"] * {{
        color: {COLORS['text_white']} !important;
    }}
    
    [data-testid="stSidebar"] .sidebar-header {{
        font-size: 1rem;
        font-weight: 600;
        color: {COLORS['text_white']} !important;
        margin-bottom: 0.75rem;
    }}
    
    /* Logo in sidebar */
    .sidebar-logo {{
        padding: 0 0 0.75rem 0;
        border-bottom: 1px solid {COLORS['border_dark']};
        margin-bottom: 0.75rem;
        margin-top: -2rem;
    }}
    
    .sidebar-logo img {{
        width: 130px;
        height: auto;
    }}
    
    /* Reduce sidebar top padding */
    [data-testid="stSidebar"] > div:first-child {{
        padding-top: 0.5rem !important;
    }}
    
    /* Input Styles */
    .stTextInput > div > div > input {{
        background: {COLORS['dark_card']} !important;
        border: 2px solid {COLORS['border_dark']} !important;
        border-radius: 8px !important;
        padding: 0.75rem 1rem !important;
        font-size: 1rem !important;
        color: {COLORS['text_white']} !important;
        transition: all 0.2s ease;
    }}
    
    .stTextInput > div > div > input:focus {{
        border-color: {COLORS['primary']} !important;
        box-shadow: 0 0 0 3px rgba(13, 238, 253, 0.1) !important;
    }}
    
    .stTextInput > div > div > input::placeholder {{
        color: {COLORS['text_muted']} !important;
    }}
    
    .stTextInput label {{
        color: {COLORS['text_white']} !important;
    }}
    
    /* Button Styles - Impiricus exact style */
    .stButton > button {{
        background: transparent !important;
        color: {COLORS['primary']} !important;
        border: 2px solid {COLORS['primary']} !important;
        border-radius: 50px !important;
        padding: 0.75rem 2rem !important;
        font-weight: 600 !important;
        font-size: 1rem !important;
        transition: all 0.3s ease !important;
        width: auto !important;
    }}
    
    .stButton > button:hover {{
        background: {COLORS['dark_hover']} !important;
        color: {COLORS['primary']} !important;
        border: 2px solid {COLORS['primary']} !important;
    }}
    
    .stButton > button:active {{
        transform: scale(0.98);
    }}
    
    /* Primary button variant */
    .stButton > button[kind="primary"] {{
        background: {COLORS['primary']} !important;
        color: {COLORS['dark_bg']} !important;
        border: 2px solid {COLORS['primary']} !important;
    }}
    
    .stButton > button[kind="primary"]:hover {{
        background: transparent !important;
        color: {COLORS['primary']} !important;
    }}
    
    /* Select Box */
    .stSelectbox > div > div {{
        background: {COLORS['dark_card']} !important;
        border: 2px solid {COLORS['border_dark']} !important;
        border-radius: 8px !important;
        color: {COLORS['text_white']} !important;
    }}
    
    .stSelectbox > div > div:hover {{
        border-color: {COLORS['primary']} !important;
    }}
    
    .stSelectbox label {{
        color: {COLORS['text_white']} !important;
    }}
    
    .stSelectbox [data-baseweb="select"] {{
        background: {COLORS['dark_card']} !important;
    }}
    
    .stSelectbox [data-baseweb="select"] * {{
        color: {COLORS['text_white']} !important;
        background: {COLORS['dark_card']} !important;
    }}
    
    /* Slider */
    .stSlider > div > div > div > div {{
        background: {COLORS['primary']} !important;
    }}
    
    .stSlider label {{
        color: {COLORS['text_white']} !important;
    }}
    
    .stSlider [data-baseweb="slider"] div {{
        color: {COLORS['text_white']} !important;
    }}
    
    /* Slider thumb/knob - make it white */
    .stSlider [data-baseweb="slider"] [role="slider"] {{
        background: {COLORS['text_white']} !important;
        border-color: {COLORS['text_white']} !important;
    }}
    
    .stSlider [data-baseweb="slider"] [data-testid="stThumbValue"] {{
        color: {COLORS['text_white']} !important;
    }}
    
    /* Cursor color */
    * {{
        caret-color: {COLORS['text_white']} !important;
    }}
    
    /* Metrics */
    [data-testid="stMetric"] {{
        background: {COLORS['dark_card']} !important;
        border: 1px solid {COLORS['border_dark']} !important;
        border-radius: 12px !important;
        padding: 1rem !important;
    }}
    
    [data-testid="stMetricValue"] {{
        font-size: 2rem !important;
        font-weight: 700 !important;
        color: {COLORS['primary']} !important;
    }}
    
    [data-testid="stMetricLabel"] {{
        color: {COLORS['text_white']} !important;
    }}
    
    /* Expander - keep dark theme */
    .streamlit-expanderHeader {{
        background: {COLORS['dark_card']} !important;
        border: 1px solid {COLORS['border_dark']} !important;
        border-radius: 8px !important;
        color: {COLORS['text_white']} !important;
    }}
    
    .streamlit-expanderHeader:hover {{
        border-color: {COLORS['primary']} !important;
    }}
    
    .streamlit-expanderContent {{
        background: {COLORS['dark_card']} !important;
        border: 1px solid {COLORS['border_dark']} !important;
        border-top: none !important;
        border-radius: 0 0 8px 8px !important;
        color: {COLORS['text_white']} !important;
    }}
    
    .streamlit-expanderContent * {{
        color: {COLORS['text_white']} !important;
        background: transparent !important;
    }}
    
    .streamlit-expanderContent p {{
        color: {COLORS['text_gray']} !important;
        line-height: 1.6 !important;
    }}
    
    /* Fix expander interior */
    [data-testid="stExpander"] {{
        background: transparent !important;
    }}
    
    [data-testid="stExpander"] > div {{
        background: {COLORS['dark_card']} !important;
        border-radius: 8px !important;
    }}
    
    [data-testid="stExpander"] details {{
        background: {COLORS['dark_card']} !important;
        border: 1px solid {COLORS['border_dark']} !important;
        border-radius: 8px !important;
    }}
    
    [data-testid="stExpander"] details[open] {{
        border-color: {COLORS['primary']} !important;
    }}
    
    [data-testid="stExpander"] summary {{
        background: {COLORS['dark_card']} !important;
        color: {COLORS['text_white']} !important;
    }}
    
    [data-testid="stExpander"] summary:hover {{
        color: {COLORS['primary']} !important;
    }}
    
    /* Divider */
    hr {{
        border: none !important;
        height: 1px !important;
        background: {COLORS['border_dark']} !important;
        margin: 1.5rem 0 !important;
    }}
    
    
    /* Sidebar toggle button - make sure it's visible */
    [data-testid="collapsedControl"] {{
        color: {COLORS['primary']} !important;
        background: {COLORS['dark_surface']} !important;
        border: 1px solid {COLORS['border_dark']} !important;
    }}
    
    [data-testid="collapsedControl"]:hover {{
        background: {COLORS['dark_card']} !important;
        border-color: {COLORS['primary']} !important;
    }}
    
    /* Sidebar collapse button */
    button[kind="header"] {{
        color: {COLORS['text_white']} !important;
    }}
    
    /* Warning/Info/Error boxes */
    .stAlert {{
        background: {COLORS['dark_card']} !important;
        border: 1px solid {COLORS['border_dark']} !important;
        border-radius: 8px !important;
    }}
    
    .stAlert * {{
        color: {COLORS['text_white']} !important;
    }}
    
    /* Spinner */
    .stSpinner > div {{
        border-top-color: {COLORS['primary']} !important;
    }}
    
    /* Caption */
    .stCaption, [data-testid="stCaptionContainer"] {{
        color: {COLORS['text_muted']} !important;
    }}
    
    /* Links */
    a {{
        color: {COLORS['primary']} !important;
        text-decoration: none;
    }}
    
    a:hover {{
        text-decoration: underline;
    }}
    
    /* Markdown text */
    .stMarkdown, .stMarkdown p, .stMarkdown span {{
        color: {COLORS['text_white']} !important;
    }}
    
    /* Code blocks */
    code {{
        background: {COLORS['dark_card']} !important;
        color: {COLORS['primary']} !important;
        padding: 0.2rem 0.4rem !important;
        border-radius: 4px !important;
    }}
    
    /* Scrollbar */
    ::-webkit-scrollbar {{
        width: 8px;
        height: 8px;
    }}
    
    ::-webkit-scrollbar-track {{
        background: {COLORS['dark_bg']};
    }}
    
    ::-webkit-scrollbar-thumb {{
        background: {COLORS['border_dark']};
        border-radius: 4px;
    }}
    
    ::-webkit-scrollbar-thumb:hover {{
        background: {COLORS['text_muted']};
    }}
</style>
"""

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_similarity_color(score: float) -> str:
    """Get CSS class based on similarity score."""
    if score >= 0.7:
        return "similarity-high"
    elif score >= 0.4:
        return "similarity-medium"
    return "similarity-low"


def format_similarity_badge(score: float) -> str:
    """Format similarity score as a styled badge."""
    percentage = score * 100
    css_class = get_similarity_color(score)
    return f'<span class="{css_class}">{percentage:.1f}%</span>'


def create_course_card_html(course: dict) -> str:
    """Create HTML for a course card with all metadata."""
    similarity = course.get('similarity', 0)
    similarity_html = format_similarity_badge(similarity)
    
    # Build metadata rows
    meta_rows = []
    meta_rows.append(f"<span><strong style='color: #FFFFFF !important;'>Department:</strong> {course.get('department', 'N/A')}</span>")
    
    if course.get('instructor'):
        meta_rows.append(f"<span><strong style='color: #FFFFFF !important;'>Instructor:</strong> {course['instructor']}</span>")
    
    if course.get('meeting_times'):
        meta_rows.append(f"<span><strong style='color: #FFFFFF !important;'>Meets:</strong> {course['meeting_times']}</span>")
    
    if course.get('prerequisites'):
        meta_rows.append(f"<span><strong style='color: #FFFFFF !important;'>Prerequisites:</strong> {course['prerequisites']}</span>")
    
    meta_html = "&nbsp;&nbsp;•&nbsp;&nbsp;".join(meta_rows)
    
    return f"""
    <div class="course-card">
        <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 0.5rem;">
            <div>
                <span class="course-code">{course.get('course_code', 'N/A')}</span>
                <h3 class="course-title" style="margin: 0.5rem 0 0 0; color: #FFFFFF !important;">{course.get('title', 'Untitled')}</h3>
            </div>
            <div style="text-align: right;">
                {similarity_html}
                <span class="source-badge" style="margin-left: 0.5rem;">{course.get('source', 'Unknown')}</span>
            </div>
        </div>
        <div class="course-meta" style="color: #9CA3AF !important; margin-top: 0.75rem; font-size: 0.9rem; line-height: 1.8;">
            {meta_html}
        </div>
    </div>
    """


def create_answer_box_html(answer: str) -> str:
    """Create HTML for the answer box."""
    return f"""
    <div class="answer-box" style="color: #FFFFFF !important;">
        {answer}
    </div>
    """


def create_logo_html() -> str:
    """Create HTML for the logo in sidebar."""
    return """
    <div class="sidebar-logo">
        <a href="https://impiricus.com" target="_blank">
            <img src="https://impiricus.com/wp-content/uploads/2025/04/logo_white_final.svg" alt="Impiricus Logo" width="160" height="38">
        </a>
    </div>
    """
