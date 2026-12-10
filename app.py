"""Dashboard entry point:  streamlit run dashboard/app.py"""
import streamlit as st

import auth
import views

st.set_page_config(page_title="SL Incident News", page_icon="📰", layout="wide")

user = auth.require_login()          # shows the login form and stops if not signed in
pages = views.pages_for(user["role"])  # viewers never get the admin pages

with st.sidebar:
    st.markdown(f"**{user['name']}**  \n`{user['role']}`")
    choice = st.radio("Navigate", list(pages), label_visibility="collapsed")
    if st.button("Log out"):
        auth.logout()
        st.rerun()

pages[choice](user)
