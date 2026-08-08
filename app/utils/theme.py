"""
theme.py
--------
Shared visual theme: explicit light/dark CSS (both modes fully defined, so
switching actually takes effect regardless of the browser/Streamlit's own
dark-mode setting) and a reusable styled card component for tool listings.

Every page calls apply_theme() early so the chosen theme is consistent
across the whole app, not just the home page.
"""

import streamlit as st

PRIMARY = "#6C5CE7"       # indigo -- single accent color used throughout
PRIMARY_DARK = "#5A4BD1"

# Hides Streamlit's default "Made with Streamlit" footer badge -- not part
# of our app, it's injected by the framework itself. Shared across both themes.
_HIDE_STREAMLIT_BRANDING = """
footer { visibility: hidden; }
a[href*="streamlit.io"] { display: none !important; }
"""

LIGHT_CSS = f"""
<style>
.stApp {{
    background-color: #FFFFFF;
    color: #1E1E2E;
}}
header[data-testid="stHeader"] {{
    background-color: #FFFFFF;
}}
section[data-testid="stSidebar"] {{
    background-color: #F5F5FA;
}}
section[data-testid="stSidebar"] * {{
    color: #1E1E2E !important;
}}
.tool-card {{
    background-color: #F8F8FC;
    border: 1px solid #E4E1F5;
    border-left: 4px solid {PRIMARY};
    border-radius: 10px;
    padding: 1.1rem 1.2rem;
    height: 100%;
}}
.tool-card h4 {{ margin: 0 0 0.4rem 0; color: #1E1E2E; }}
.tool-card p {{ margin: 0; color: #4B4B5A; font-size: 0.92rem; }}
{_HIDE_STREAMLIT_BRANDING}
</style>
"""

DARK_CSS = f"""
<style>
.stApp {{
    background-color: #0E1117;
    color: #FAFAFA;
}}
header[data-testid="stHeader"] {{
    background-color: #0E1117;
}}
section[data-testid="stSidebar"] {{
    background-color: #161A23;
}}
section[data-testid="stSidebar"] * {{
    color: #FAFAFA !important;
}}
.tool-card {{
    background-color: #1A1E29;
    border: 1px solid #2A2F3D;
    border-left: 4px solid {PRIMARY};
    border-radius: 10px;
    padding: 1.1rem 1.2rem;
    height: 100%;
}}
.tool-card h4 {{ margin: 0 0 0.4rem 0; color: #FAFAFA; }}
.tool-card p {{ margin: 0; color: #B8BAC4; font-size: 0.92rem; }}
{_HIDE_STREAMLIT_BRANDING}
</style>
"""


def apply_theme():
    """Call at the top of every page (after require_login()) to apply the current theme."""
    if "theme" not in st.session_state:
        st.session_state.theme = "light"

    st.markdown(DARK_CSS if st.session_state.theme == "dark" else LIGHT_CSS, unsafe_allow_html=True)


def render_tool_card(icon: str, title: str, description: str):
    """Render one styled card for the home page tool grid."""
    st.markdown(
        f"""
        <div class="tool-card">
            <h4>{icon} {title}</h4>
            <p>{description}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )