"""
1_Resume_Analyzer.py
---------------------
Streamlit page for the Resume Analyzer tool.

This file only handles UI (upload, buttons, rendering results).
All logic lives in core/resume_analyzer.py and utils/file_reader.py.
"""

import sys
from pathlib import Path

# Allow imports from app/core and app/utils when Streamlit runs this page directly
sys.path.append(str(Path(__file__).resolve().parent.parent))

import streamlit as st
from core.resume_analyzer import analyze_resume
from core.llm_provider import LLMError
from utils.file_reader import extract_text
from utils.auth import require_login
from utils.db import save_history_entry

username = require_login()

st.set_page_config(page_title="Resume Analyzer", page_icon="📄", layout="wide")

st.title("📄 Resume Analyzer")
st.caption("Upload your resume and (optionally) a job description for tailored, ATS-aware feedback.")

from core.llm_provider import get_available_providers
provider = st.sidebar.selectbox("AI Provider", get_available_providers(), index=0)

col1, col2 = st.columns(2)

with col1:
    resume_file = st.file_uploader("Upload your resume", type=["pdf", "docx", "txt"])
with col2:
    job_description = st.text_area("Paste a job description (optional)", height=150)

if resume_file and st.button("Analyze Resume", type="primary"):
    with st.spinner("Extracting text..."):
        try:
            resume_text = extract_text(resume_file.read(), resume_file.name)
        except ValueError as e:
            st.error(str(e))
            st.stop()

    if not resume_text.strip():
        st.error("Couldn't extract any text from that file. Try a different format.")
        st.stop()

    with st.spinner(f"Analyzing with {provider}..."):
        try:
            result = analyze_resume(resume_text, job_description or None, provider=provider)
        except LLMError as e:
            st.error(f"AI request failed: {e}")
            st.stop()
        except ValueError as e:
            st.error(f"Couldn't parse the AI's response: {e}")
            st.stop()

    st.divider()

    save_history_entry(
        username,
        tool_name="Resume Analyzer",
        input_summary=f"Resume: {resume_file.name}" + (f" | Job: {job_description[:100]}" if job_description else ""),
        output_summary=f"Score: {result.overall_score}/100. {result.summary}",
    )

    score_col, summary_col = st.columns([1, 3])
    with score_col:
        st.metric("Overall Score", f"{result.overall_score}/100")
    with summary_col:
        st.write(result.summary)

    strengths_col, weaknesses_col = st.columns(2)
    with strengths_col:
        st.subheader("✅ Strengths")
        for s in result.strengths:
            st.markdown(f"- {s}")
    with weaknesses_col:
        st.subheader("⚠️ Weaknesses")
        for w in result.weaknesses:
            st.markdown(f"- {w}")

    if result.line_edits:
        st.subheader("✏️ Suggested Line Edits")
        for edit in result.line_edits:
            with st.expander(edit.get("original", "")[:80] + "..."):
                st.markdown(f"**Original:** {edit.get('original', '')}")
                st.markdown(f"**Suggested:** {edit.get('suggested', '')}")
                st.markdown(f"**Why:** {edit.get('reason', '')}")

    if result.missing_keywords:
        st.subheader("🔑 Missing Keywords")
        st.write(", ".join(result.missing_keywords))

    if result.ats_notes:
        st.subheader("🤖 ATS Compatibility Notes")
        st.write(result.ats_notes)