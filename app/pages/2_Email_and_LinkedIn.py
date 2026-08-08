"""
2_Email_and_LinkedIn.py
------------------------
Streamlit page combining Email Writer and LinkedIn Post Generator.

Both tools share the same shape (request -> tone/length -> generated text),
so they live on one page as tabs rather than two separate files.
"""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

import streamlit as st
from core.content_writer import write_email, write_linkedin_post
from core.llm_provider import LLMError
from utils.auth import require_login
from utils.db import save_history_entry

username = require_login()

st.set_page_config(page_title="Email & LinkedIn Writer", page_icon="✉️", layout="wide")

st.title("✉️ Email & LinkedIn Post Writer")

from core.llm_provider import get_available_providers
provider = st.sidebar.selectbox("AI Provider", get_available_providers(), index=0)

email_tab, linkedin_tab = st.tabs(["✉️ Email Writer", "💼 LinkedIn Post"])

# --------------------------------------------------------------------------
# Email Writer
# --------------------------------------------------------------------------
with email_tab:
    st.caption("Describe what you need to say -- I'll write the email.")

    email_request = st.text_area(
        "What should this email say?",
        placeholder="e.g. Ask my manager for two days off next week for a family event",
        height=120,
        key="email_request",
    )

    col1, col2 = st.columns(2)
    with col1:
        email_tone = st.selectbox(
            "Tone",
            ["Professional", "Friendly", "Formal", "Direct/Brief", "Apologetic", "Persuasive"],
            key="email_tone",
        )
    with col2:
        email_length = st.selectbox("Length", ["Short", "Medium", "Long"], key="email_length")

    if st.button("Write Email", type="primary", key="email_button"):
        if not email_request.strip():
            st.warning("Describe what the email should say first.")
        else:
            with st.spinner(f"Writing with {provider}..."):
                try:
                    result = write_email(email_request, email_tone, email_length, provider=provider)
                except LLMError as e:
                    st.error(f"AI request failed: {e}")
                    result = None

            if result:
                st.divider()
                save_history_entry(username, "Email Writer", email_request, result)
                st.text_area("Generated Email", value=result, height=300, key="email_output")
                st.download_button(
                    "Copy / Download as .txt",
                    data=result,
                    file_name="email.txt",
                    mime="text/plain",
                )

# --------------------------------------------------------------------------
# LinkedIn Post Generator
# --------------------------------------------------------------------------
with linkedin_tab:
    st.caption("Describe what you want to post about -- I'll write it in a scroll-stopping format.")

    li_request = st.text_area(
        "What should this post be about?",
        placeholder="e.g. I just finished a certification in machine learning after 3 months of studying",
        height=120,
        key="li_request",
    )

    col1, col2 = st.columns(2)
    with col1:
        li_tone = st.selectbox(
            "Tone",
            ["Professional", "Casual", "Inspirational", "Thought Leadership", "Celebratory"],
            key="li_tone",
        )
    with col2:
        li_length = st.selectbox("Length", ["Short", "Medium", "Long"], key="li_length")

    if st.button("Write LinkedIn Post", type="primary", key="li_button"):
        if not li_request.strip():
            st.warning("Describe what the post should be about first.")
        else:
            with st.spinner(f"Writing with {provider}..."):
                try:
                    result = write_linkedin_post(li_request, li_tone, li_length, provider=provider)
                except LLMError as e:
                    st.error(f"AI request failed: {e}")
                    result = None

            if result:
                st.divider()
                save_history_entry(username, "LinkedIn Post", li_request, result)
                st.text_area("Generated Post", value=result, height=300, key="li_output")
                st.download_button(
                    "Copy / Download as .txt",
                    data=result,
                    file_name="linkedin_post.txt",
                    mime="text/plain",
                )