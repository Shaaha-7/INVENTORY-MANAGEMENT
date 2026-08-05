"""
_auth_header.py
Reusable auth header for all pages
"""

import streamlit as st
from core.auth import init_session_state, get_current_user, has_permission

def require_auth(required_permission: str = None):
    """
    Add this to the top of every page.
    Redirects to login if not authenticated.
    Shows error if user lacks required permission.
    """
    init_session_state()
    
    if not st.session_state.get("authenticated"):
        st.error("Please login to access this page")
        if st.button("Go to Login"):
            st.switch_page("Login.py")
        st.stop()
    
    user = get_current_user()
    
    if required_permission and not has_permission(user["role"], required_permission):
        st.error(f" You don't have permission to access this page")
        st.info(f"Required permission: **{required_permission}**")
        st.info(f"Your role: **{user['role']}**")
        
        if st.button("Back to Dashboard"):
            st.switch_page("app.py")
        st.stop()
    
    return user
