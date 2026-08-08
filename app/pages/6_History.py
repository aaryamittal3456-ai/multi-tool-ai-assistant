"""
6_History.py
------------
View and search past tool usage, saved per logged-in user.
"""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

import streamlit as st
from utils.auth import require_login
from utils.db import get_history, delete_history_entry

username = require_login()

st.set_page_config(page_title="History", page_icon="🕓", layout="wide")

st.title("🕓 History")
st.caption(f"Your past activity across all tools, {username}.")

col1, col2 = st.columns([1, 2])
with col1:
    tool_filter = st.selectbox(
        "Filter by tool",
        ["All", "Resume Analyzer", "Email Writer", "LinkedIn Post", "PDF Chat", "Voice", "Interview Questions"],
    )
with col2:
    search_term = st.text_input("Search history", placeholder="Search input/output text...")

entries = get_history(
    username,
    tool_name=None if tool_filter == "All" else tool_filter,
    search=search_term or None,
)

if not entries:
    st.info("No history yet -- use any tool and it'll show up here.")
else:
    for entry in entries:
        with st.expander(f"**{entry.tool_name}** -- {entry.created_at[:16].replace('T', ' ')}"):
            st.markdown(f"**Input:** {entry.input_summary}")
            st.markdown(f"**Output:** {entry.output_summary}")
            if st.button("Delete this entry", key=f"delete_{entry.id}"):
                delete_history_entry(entry.id, username)
                st.rerun()