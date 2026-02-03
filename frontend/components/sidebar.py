"""
Sidebar component with filters and statistics.
"""

from dataclasses import dataclass
from typing import Optional

import streamlit as st

from utils.api import get_api_client
from styles import create_logo_html


@dataclass
class SidebarState:
    """State returned from the sidebar."""
    department: Optional[str]
    source: Optional[str]
    top_k: int


def render_sidebar() -> SidebarState:
    """
    Render the sidebar with filters and stats.
    
    Returns:
        SidebarState with selected filter values
    """
    client = get_api_client()
    
    with st.sidebar:
        # Logo at top
        st.markdown(create_logo_html(), unsafe_allow_html=True)
        
        st.header("Filters")
        
        # Department filter
        departments = client.get_departments()
        dept_options = ["All"] + departments
        selected_dept = st.selectbox(
            "Department",
            dept_options,
            help="Filter results by department"
        )
        
        # Source filter
        source_options = ["All", "CAB", "Bulletin", "Both"]
        selected_source = st.selectbox(
            "Data Source",
            source_options,
            help="Filter by data source"
        )
        
        # Number of results
        top_k = st.slider(
            "Number of Results",
            min_value=1,
            max_value=15,
            value=5,
            help="Maximum number of courses to retrieve"
        )
        
        st.divider()
        
        # Statistics
        _render_stats(client)
        
        st.divider()
        
        # Example queries
        _render_example_queries()
    
    return SidebarState(
        department=selected_dept,
        source=selected_source,
        top_k=top_k
    )


def _render_stats(client):
    """Render index statistics in sidebar."""
    st.header("Index Statistics")
    stats = client.get_stats()
    
    if stats:
        st.metric("Total Courses", stats.get("total_courses", 0))
        st.metric("Departments", stats.get("departments", 0))
        
        sources = stats.get("sources", {})
        if sources:
            st.write("**By Source:**")
            for source, count in sources.items():
                st.write(f"- {source}: {count}")
    else:
        st.warning("Could not load statistics")


def _render_example_queries():
    """Render example query buttons."""
    st.header("Example Queries")
    
    examples = [
        "Who teaches APMA2680?",
        "Philosophy courses about metaphysics",
        "Machine learning courses on Fridays",
        "Introductory computer science courses",
        "Courses about data science"
    ]
    
    for example in examples:
        if st.button(example, key=f"example_{example}"):
            st.session_state.search_input = example
            st.session_state.run_search = True
            st.rerun()
