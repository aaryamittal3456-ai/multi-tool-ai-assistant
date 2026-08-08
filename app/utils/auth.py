"""
auth.py
-------
Shared authentication: login/signup UI and a require_login() gate.

Every page calls require_login() as its first real action. Streamlit lets
users navigate directly to any page's URL, bypassing main.py entirely, so
the gate has to live in a shared module every page imports -- not just in
main.py's own script body.
"""

import streamlit as st
from utils.db import create_user, verify_user, init_db

init_db()  # safe to call repeatedly; only creates tables if missing


def _render_login_form():
    st.title("🧠 AI Productivity Hub")
    st.caption("Log in or create an account to continue.")

    login_tab, signup_tab = st.tabs(["Log In", "Sign Up"])

    with login_tab:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Log In", type="primary")

        if submitted:
            user = verify_user(username, password)
            if user:
                st.session_state.user = user.username
                st.rerun()
            else:
                st.error("Incorrect username or password.")

    with signup_tab:
        with st.form("signup_form"):
            new_username = st.text_input("Choose a username")
            new_password = st.text_input("Choose a password (min 6 characters)", type="password")
            confirm_password = st.text_input("Confirm password", type="password")
            submitted = st.form_submit_button("Create Account", type="primary")

        if submitted:
            if new_password != confirm_password:
                st.error("Passwords don't match.")
            else:
                try:
                    user = create_user(new_username, new_password)
                    st.session_state.user = user.username
                    st.success("Account created!")
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))


def require_login() -> str:
    """
    Call this at the top of every page. Blocks the rest of the page from
    rendering until the user is logged in.

    Returns:
        The logged-in username (only reached if login succeeded).
    """
    if "user" not in st.session_state:
        _render_login_form()
        st.stop()  # halts execution of the rest of the page entirely

    return st.session_state.user


def logout():
    if "user" in st.session_state:
        del st.session_state["user"]
    st.rerun()