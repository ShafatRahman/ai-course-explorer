"""
AI Course Explorer - Streamlit Frontend

A modern frontend with Impiricus-inspired styling, built with
reusable components following separation of concerns principles.

Structure:
- components/  - Reusable UI components
- utils/       - API client and helpers
- styles/      - CSS and theming (Impiricus-inspired)
- assets/      - Static assets (favicon, logo)
"""

import sys
from pathlib import Path

# Add frontend directory to path for imports
FRONTEND_DIR = Path(__file__).parent
if str(FRONTEND_DIR) not in sys.path:
    sys.path.insert(0, str(FRONTEND_DIR))

import streamlit as st

from components import (
    render_header,
    render_sidebar,
    render_search_box,
    render_answer,
    render_course_list,
    render_footer,
)
from styles import CUSTOM_CSS
from utils import get_api_client


def configure_page():
    """Configure Streamlit page settings with custom favicon."""
    st.set_page_config(
        page_title="AI Course Explorer",
        page_icon="https://impiricus.com/wp-content/uploads/2025/04/favicon3.png",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    # Inject custom CSS
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def check_api_connection() -> bool:
    """Check API connection and show error if not available."""
    client = get_api_client()
    
    if not client.health_check():
        st.error("""
        **API Server Not Running**

        Please start the backend server:
        ```bash
        uvicorn app:app --reload
        ```
        """)
        return False
    return True


def handle_search(query: str, sidebar_state):
    """
    Handle search submission.
    
    Args:
        query: Search query text
        sidebar_state: Sidebar filter state
    """
    if not query:
        st.warning("Please enter a search query.")
        return
    
    client = get_api_client()
    
    with st.spinner("Searching courses and generating answer..."):
        response = client.search_courses(
            query=query,
            department=sidebar_state.department,
            source=sidebar_state.source,
            top_k=sidebar_state.top_k
        )
    
    if not response.success:
        st.error(response.error)
        return
    
    result = response.data
    
    # Display latency in a subtle way
    st.caption(f"Query completed in {result['latency_ms']:.2f}ms")
    
    # Display results with new styling
    render_answer(result['answer'])
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    render_course_list(result['courses'])


def main():
    """Main application entry point."""
    # Configure page with Impiricus theme
    configure_page()
    
    # Render header
    render_header()
    
    # Check API connection
    if not check_api_connection():
        st.stop()
    
    # Render sidebar and get filter state
    sidebar_state = render_sidebar()
    
    # Main content area
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Render search box
    query, search_clicked = render_search_box()
    
    # Check if we should run search (from example button or search button)
    should_search = search_clicked or st.session_state.get("run_search", False)
    
    # Clear the run_search flag
    if st.session_state.get("run_search"):
        st.session_state.run_search = False
    
    # Handle search
    if should_search and query:
        handle_search(query, sidebar_state)


if __name__ == "__main__":
    main()
