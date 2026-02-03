"""
Results display components for answers and course listings.
"""

import streamlit as st

from styles import (
    format_similarity_badge,
    create_course_card_html,
    create_answer_box_html,
    COLORS,
)


def render_answer(answer: str):
    """
    Render the generated answer in a styled box.
    
    Args:
        answer: The generated answer text
    """
    st.markdown(
        '<p class="section-label">AI-Generated Answer</p>',
        unsafe_allow_html=True
    )
    st.markdown(create_answer_box_html(answer), unsafe_allow_html=True)


def render_course_list(courses: list[dict]):
    """
    Render the list of retrieved courses.
    
    Args:
        courses: List of course dictionaries
    """
    st.markdown(
        f'<p class="section-label">Retrieved Courses</p>'
        f'<p class="section-title">{len(courses)} Results Found</p>',
        unsafe_allow_html=True
    )
    
    if not courses:
        st.info("No courses found matching your query.")
        return
    
    for course in courses:
        render_course_card(course)


def render_course_card(course: dict):
    """
    Render a single course as a styled card.
    
    Args:
        course: Course dictionary
    """
    st.markdown(create_course_card_html(course), unsafe_allow_html=True)
    
    # Expandable details
    with st.expander("View Full Details"):
        _render_course_details(course)


def _render_course_details(course: dict):
    """Render detailed course information - description only."""
    import re
    
    if course.get('description'):
        # Strip HTML tags from description
        description = course['description']
        description = re.sub(r'<[^>]+>', '', description)  # Remove HTML tags
        description = description.strip()
        
        if description:
            st.markdown(description)
        else:
            st.markdown("*No description available.*")
    else:
        st.markdown("*No description available.*")
