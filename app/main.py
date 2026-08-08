"""
main.py
-------
Entry point for the AI Productivity Hub Streamlit app.

Run with:
    streamlit run app/main.py
"""

import streamlit as st
from dotenv import load_dotenv

load_dotenv()  # reads .env in the project root so GEMINI_API_KEY etc. are available

st.set_page_config(
    page_title="AI Productivity Hub",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent))
from utils.auth import require_login, logout
from utils.theme import apply_theme, render_tool_card

username = require_login()  # blocks here until logged in
apply_theme()

# --------------------------------------------------------------------------
# Sidebar: branding, theme toggle, navigation
# --------------------------------------------------------------------------
with st.sidebar:
    st.title("🧠 AI Productivity Hub")
    st.caption(f"Logged in as **{username}**")
    if st.button("Log out"):
        logout()

    st.divider()
    theme_choice = st.radio("Theme", ["light", "dark"], index=0 if st.session_state.theme == "light" else 1)
    if theme_choice != st.session_state.theme:
        st.session_state.theme = theme_choice
        st.rerun()

    st.divider()
    st.markdown("**Tools**")
    st.page_link("main.py", label="🏠 Home")
    st.page_link("pages/1_Resume_Analyzer.py", label="📄 Resume Analyzer")
    st.page_link("pages/2_Email_and_LinkedIn.py", label="✉️ Email & LinkedIn Writer")
    st.page_link("pages/3_PDF_Chat.py", label="💬 PDF Chat")
    st.page_link("pages/4_Voice.py", label="🎙️ Voice I/O")
    st.page_link("pages/5_Interview_Questions.py", label="🎤 Interview Questions")
    st.page_link("pages/6_History.py", label="🕓 History")
    # More tools get added here as we build them:
    # ...

# --------------------------------------------------------------------------
# Home page content
# --------------------------------------------------------------------------
st.title("Welcome to your AI Productivity Hub")
st.write(
    "Pick a tool from the sidebar to get started. Everything runs through "
    "a shared, provider-agnostic AI layer (Gemini / OpenAI)."
)
st.write("")

col1, col2, col3, col4 = st.columns(4)
with col1:
    render_tool_card("📄", "Resume Analyzer", "Get structured, ATS-aware feedback on your resume.")
with col2:
    render_tool_card("✉️", "Email & LinkedIn Writer", "Draft emails and LinkedIn posts in any tone.")
with col3:
    render_tool_card("💬", "PDF Chat", "Ask questions about any uploaded document, answered via local vector search + LLM (RAG).")
with col4:
    render_tool_card("🎤", "Interview Questions", "Generate realistic, role-specific practice questions.")