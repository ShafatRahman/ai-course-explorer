"""
Search box component.
"""

import streamlit as st


def render_search_box() -> tuple[str, bool]:
    """
    Render the search input and button.
    
    Returns:
        Tuple of (query_text, search_clicked)
    """
    query = st.text_input(
        "Ask a question about courses",
        value=st.session_state.get("query", ""),
        placeholder="e.g., 'What courses cover machine learning?' or 'Who teaches CSCI0320?'",
        key="search_input"
    )
    
    search_clicked = st.button(
        "Search",
        type="primary",
        use_container_width=True
    )
    
    return query, search_clicked
