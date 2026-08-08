"""
5_Interview_Questions.py
--------------------------
Streamlit page for the Interview Question Generator tool.
"""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

import streamlit as st
from core.interview_questions import generate_interview_questions
from core.llm_provider import LLMError

st.set_page_config(page_title="Interview Question Generator", page_icon="🎤", layout="wide")

st.title("🎤 Interview Question Generator")
st.caption("Generate realistic, role-specific interview questions to practice with.")

from core.llm_provider import get_available_providers
provider = st.sidebar.selectbox("AI Provider", get_available_providers(), index=0)

col1, col2 = st.columns(2)
with col1:
    role = st.text_input("Job title / role", placeholder="e.g. Backend Engineer, Data Analyst, Product Manager")
with col2:
    job_description = st.text_area("Paste a job description (optional, for tailored questions)", height=100)

col3, col4, col5 = st.columns(3)
with col3:
    question_type = st.selectbox(
        "Question type",
        ["Mixed (Technical + Behavioral)", "Technical", "Behavioral", "System Design", "Coding"],
    )
with col4:
    difficulty = st.selectbox("Difficulty", ["Entry-level", "Mid-level", "Senior"])
with col5:
    num_questions = st.slider("Number of questions", min_value=3, max_value=15, value=8)

if st.button("Generate Questions", type="primary"):
    if not role.strip():
        st.warning("Enter a job title / role first.")
    else:
        with st.spinner(f"Generating with {provider}..."):
            try:
                result = generate_interview_questions(
                    role,
                    job_description or None,
                    question_type=question_type,
                    difficulty=difficulty,
                    num_questions=num_questions,
                    provider=provider,
                )
            except LLMError as e:
                st.error(f"AI request failed: {e}")
                result = None
            except ValueError as e:
                st.error(f"Couldn't parse the AI's response: {e}")
                result = None

        if result and result.questions:
            st.divider()
            for i, q in enumerate(result.questions, start=1):
                with st.expander(f"**Q{i}.** {q.question}", expanded=(i == 1)):
                    if q.category:
                        st.caption(f"Category: {q.category}")
                    if q.why_asked:
                        st.markdown(f"**Why it's asked:** {q.why_asked}")
                    if q.tip:
                        st.markdown(f"**Tip:** {q.tip}")

            all_text = "\n\n".join(
                f"Q{i}. {q.question}\nCategory: {q.category}\nWhy asked: {q.why_asked}\nTip: {q.tip}"
                for i, q in enumerate(result.questions, start=1)
            )
            st.download_button(
                "Download all questions (.txt)",
                data=all_text,
                file_name="interview_questions.txt",
                mime="text/plain",
            )