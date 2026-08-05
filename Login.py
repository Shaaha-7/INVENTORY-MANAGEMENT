"""
Login.py — Main Entry Point
"""

import streamlit as st
from core.auth import authenticate, login_user, init_session_state, get_current_user

st.set_page_config(
    page_title="Login | GroceryPOS AI",
    layout="centered",
    initial_sidebar_state="collapsed",
)

init_session_state()

# If already logged in, redirect to dashboard
if st.session_state.get("authenticated"):
    st.switch_page("pages/app.py")

# Custom CSS
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@600;800&family=JetBrains+Mono:wght@400;600&display=swap');

html, body, [class*="css"] { font-family: 'Syne', sans-serif; background: #0A0E1A; }

.login-container {
    max-width: 420px;
    margin: 0 auto;
    padding: 2.5rem 2rem;
    background: linear-gradient(135deg, #111827 0%, #1a2235 100%);
    border-radius: 16px;
    border: 1px solid #1f2d45;
    box-shadow: 0 10px 40px rgba(0,0,0,0.4);
}

.login-header {
    text-align: center;
    margin-bottom: 2rem;
}

.login-logo {
    width: 64px;
    height: 64px;
    background: linear-gradient(135deg, #00D4AA 0%, #009E7E 100%);
    border-radius: 16px;
    margin: 0 auto 1rem;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 32px;
}

.login-title {
    font-size: 28px;
    font-weight: 800;
    color: #E8EDF5;
    margin-bottom: 0.5rem;
}

.login-subtitle {
    font-size: 14px;
    color: #6B7280;
    font-weight: 400;
}

.stTextInput input {
    background: #0A0E1A !important;
    border: 1px solid #1f2d45 !important;
    border-radius: 8px !important;
    padding: 12px 16px !important;
    color: #E8EDF5 !important;
    font-family: 'JetBrains Mono', monospace !important;
}

.stTextInput input:focus {
    border-color: #00D4AA !important;
    box-shadow: 0 0 0 1px #00D4AA !important;
}

.stButton button {
    width: 100%;
    background: linear-gradient(135deg, #00D4AA 0%, #009E7E 100%) !important;
    color: #0A0E1A !important;
    font-weight: 700 !important;
    padding: 12px 24px !important;
    border-radius: 8px !important;
    border: none !important;
    font-size: 16px !important;
    transition: all 0.2s !important;
}

.stButton button:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 24px rgba(0,212,170,0.3) !important;
}

.demo-creds {
    background: #0A0E1A;
    border: 1px solid #1f2d45;
    border-radius: 8px;
    padding: 16px;
    margin-top: 24px;
}

.demo-creds-title {
    font-size: 11px;
    font-weight: 700;
    color: #00D4AA;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin-bottom: 12px;
}

.demo-cred {
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    color: #9CA3AF;
    margin: 6px 0;
    padding: 6px 10px;
    background: #111827;
    border-radius: 4px;
    border-left: 2px solid #3B82F6;
}

.role-badge {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 9px;
    font-weight: 700;
    margin-left: 8px;
}

.badge-admin { background: #EF4444; color: #FFF; }
.badge-manager { background: #3B82F6; color: #FFF; }
.badge-cashier { background: #F59E0B; color: #FFF; }

.footer {
    text-align: center;
    margin-top: 2rem;
    font-size: 11px;
    color: #6B7280;
}

.block-container { padding-top: 3rem !important; }
</style>
""", unsafe_allow_html=True)

# Login container
st.markdown('<div class="login-container">', unsafe_allow_html=True)

st.markdown('''
<div class="login-header">
    <div class="login-logo"></div>
    <div class="login-title">GroceryPOS AI</div>
    <div class="login-subtitle">Profit Intelligence Platform</div>
</div>
''', unsafe_allow_html=True)

# Login form
with st.form("login_form", clear_on_submit=False):
    username = st.text_input("Username", placeholder="Enter your username", key="username_input")
    password = st.text_input("Password", type="password", placeholder="Enter your password", key="password_input")
    submit = st.form_submit_button("Sign In")
    
    if submit:
        if not username or not password:
            st.error("Please enter both username and password")
        else:
            user = authenticate(username, password)
            if user:
                login_user(user)
                st.success(f" Welcome back, {user['full_name']}!")
                st.balloons()
                st.rerun()
            else:
                st.error("Invalid username or password")

# Demo credentials
st.markdown('''
<div class="demo-creds">
    <div class="demo-creds-title"> Demo Credentials</div>
    <div class="demo-cred">
        <strong>admin</strong> / admin123
        <span class="role-badge badge-admin">ADMIN</span>
        <div style="font-size:9px; color:#6B7280; margin-top:4px;">Full system access + user management</div>
    </div>
    <div class="demo-cred">
        <strong>manager</strong> / manager123
        <span class="role-badge badge-manager">MANAGER</span>
        <div style="font-size:9px; color:#6B7280; margin-top:4px;">All stores, no user management</div>
    </div>
    <div class="demo-cred">
        <strong>cashier</strong> / cashier123
        <span class="role-badge badge-cashier">CASHIER</span>
        <div style="font-size:9px; color:#6B7280; margin-top:4px;">POS + inventory view only (Store S01)</div>
    </div>
</div>
''', unsafe_allow_html=True)

st.markdown('</div>', unsafe_allow_html=True)

# Footer
st.markdown('''
<div class="footer">
    <div style="margin-bottom:8px;"> Powered by Temporal Fusion Transformer</div>
    <div>© 2026 GroceryPOS AI • Enterprise Edition v2.0</div>
</div>
''', unsafe_allow_html=True)
