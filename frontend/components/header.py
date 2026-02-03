"""
Header component for the Course Explorer app.
Impiricus-style dark theme.
"""

import streamlit as st


def render_header():
    """Render the application header."""
    # Main header with cyan highlight - inline styles for guaranteed sizing
    st.markdown(
        '''<h1 style="font-size: 5.5rem; font-weight: 800; color: #FFFFFF; margin-bottom: 1.5rem; line-height: 1.1;">The <span style="color: #0DEEFD;">AI-Powered</span> Course Search Engine</h1>''',
        unsafe_allow_html=True
    )
    st.markdown(
        '<p style="font-size: 1.75rem; color: #9CA3AF; margin-bottom: 2.5rem; font-weight: 400; line-height: 1.6;">'
        'AI with purpose: helping students discover courses. Search Brown University courses '
        'using natural language, powered by RAG and hybrid search.'
        '</p>',
        unsafe_allow_html=True
    )
