"""
3_PDF_Chat.py
-------------
Streamlit page for PDF Chat (RAG).

Flow:
    1. User uploads a document -> text extracted -> chunked -> embedded -> FAISS index built
    2. Index is cached in session_state so it's built ONCE per document, not on every question
    3. User asks questions in a chat interface; each answer is grounded in retrieved chunks
    4. Retrieved "sources" are shown in an expander for transparency
"""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

import streamlit as st
from core.rag import chunk_text, DocumentIndex, answer_question
from core.llm_provider import LLMError
from utils.file_reader import extract_text

st.set_page_config(page_title="PDF Chat", page_icon="💬", layout="wide")

st.title("💬 PDF Chat")
st.caption("Upload a document and ask questions about it. Answers are grounded in the document's actual content via retrieval-augmented generation (RAG).")

from core.llm_provider import get_available_providers
provider = st.sidebar.selectbox("AI Provider", get_available_providers(), index=0)

if "pdf_chat_index" not in st.session_state:
    st.session_state.pdf_chat_index = None
if "pdf_chat_filename" not in st.session_state:
    st.session_state.pdf_chat_filename = None
if "pdf_chat_history" not in st.session_state:
    st.session_state.pdf_chat_history = []

uploaded_file = st.file_uploader("Upload a document", type=["pdf", "docx", "txt"])

if uploaded_file and uploaded_file.name != st.session_state.pdf_chat_filename:
    with st.spinner("Extracting text..."):
        try:
            text = extract_text(uploaded_file.read(), uploaded_file.name)
        except ValueError as e:
            st.error(str(e))
            st.stop()

    if not text.strip():
        st.error("Couldn't extract any text from that file.")
        st.stop()

    with st.spinner("Chunking and building search index (embedding locally, no API cost)..."):
        chunks = chunk_text(text)
        try:
            index = DocumentIndex(chunks)
        except ValueError as e:
            st.error(str(e))
            st.stop()

    st.session_state.pdf_chat_index = index
    st.session_state.pdf_chat_filename = uploaded_file.name
    st.session_state.pdf_chat_history = []
    st.success(f"Indexed {len(chunks)} chunks from {uploaded_file.name}. Ask away!")

if st.session_state.pdf_chat_index is not None:
    st.divider()
    st.caption(f"Chatting about: **{st.session_state.pdf_chat_filename}**")

    for role, content, sources in st.session_state.pdf_chat_history:
        with st.chat_message(role):
            st.write(content)
            if sources:
                with st.expander("Sources used"):
                    for i, s in enumerate(sources):
                        st.markdown(f"**Excerpt {i+1}** (similarity: {s.score:.2f})")
                        st.text(s.text[:300] + ("..." if len(s.text) > 300 else ""))

    question = st.chat_input("Ask a question about the document...")

    if question:
        st.session_state.pdf_chat_history.append(("user", question, None))
        with st.chat_message("user"):
            st.write(question)

        with st.chat_message("assistant"):
            with st.spinner(f"Searching document and answering with {provider}..."):
                try:
                    answer, sources = answer_question(
                        question,
                        st.session_state.pdf_chat_index,
                        provider=provider,
                    )
                except LLMError as e:
                    answer, sources = f"AI request failed: {e}", []

            st.write(answer)
            if sources:
                with st.expander("Sources used"):
                    for i, s in enumerate(sources):
                        st.markdown(f"**Excerpt {i+1}** (similarity: {s.score:.2f})")
                        st.text(s.text[:300] + ("..." if len(s.text) > 300 else ""))

        st.session_state.pdf_chat_history.append(("assistant", answer, sources))
else:
    st.info("Upload a document above to start chatting with it.")