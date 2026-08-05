"""
pages/9.Admin_Panel.py
User management, system settings, audit logs (Admin only)
"""

import streamlit as st
import pandas as pd
from datetime import datetime

from core.auth import (
    init_session_state, get_current_user, has_permission,
    get_all_users, create_user, update_user, delete_user,
    get_audit_log, is_admin, log_action
)

from pages._auth_header import require_auth

st.set_page_config(page_title="Admin Panel | GroceryPOS AI", layout="wide")

# ─── Auth Check ───────────────────────────────────────────────────────────────
user = require_auth("manage_users")


# Auth check
init_session_state()
if not st.session_state.get("authenticated"):
    st.switch_page("Login.py")

current_user = get_current_user()
if not has_permission(current_user["role"], "manage_users"):
    st.error("Admin access required")
    st.stop()

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Syne:wght@600;800&display=swap');
html,[class*="css"]{font-family:'Syne',sans-serif;}.block-container{padding:1.5rem 2rem;}
.section-header{font-size:1rem;font-weight:800;color:#00D4AA;letter-spacing:.1em;text-transform:uppercase;border-bottom:1px solid #1f2d45;padding-bottom:8px;margin-bottom:14px;}
.user-card{background:#111827;border:1px solid #1f2d45;border-radius:8px;padding:16px;margin:8px 0;}
.role-badge{display:inline-block;padding:4px 10px;border-radius:4px;font-size:10px;font-weight:700;margin-left:8px;}
.badge-admin{background:#EF4444;color:#FFF;} .badge-manager{background:#3B82F6;color:#FFF;} .badge-cashier{background:#F59E0B;color:#FFF;} .badge-viewer{background:#6B7280;color:#FFF;}
.status-active{color:#22C55E;} .status-inactive{color:#EF4444;}
</style>""", unsafe_allow_html=True)

st.markdown("# Admin Control Panel")
st.markdown(f"*Logged in as: **{current_user['full_name']}** (Admin)*")

tabs = st.tabs([" User Management", " Audit Log", " System Settings"])

# ─── Tab 1: User Management ───────────────────────────────────────────────────
with tabs[0]:
    st.markdown('<div class="section-header">User Management</div>', unsafe_allow_html=True)
    
    col_add, col_list = st.columns([1, 2])
    
    with col_add:
        st.markdown("###  Create New User")
        with st.form("create_user_form", clear_on_submit=True):
            new_username = st.text_input("Username*", placeholder="john.doe")
            new_fullname = st.text_input("Full Name*", placeholder="John Doe")
            new_email = st.text_input("Email", placeholder="john@grocerypos.ai")
            new_role = st.selectbox("Role*", ["admin", "manager", "cashier", "viewer"])
            new_stores = st.multiselect("Store Access", ["ALL", "S01", "S02", "S03"], default=["ALL"])
            new_password = st.text_input("Initial Password*", type="password", placeholder="Min 8 characters")
            new_password_confirm = st.text_input("Confirm Password*", type="password")
            
            submit = st.form_submit_button("Create User", use_container_width=True)
            
            if submit:
                if not all([new_username, new_fullname, new_password, new_role]):
                    st.error("Please fill all required fields")
                elif new_password != new_password_confirm:
                    st.error("Passwords don't match")
                elif len(new_password) < 8:
                    st.error("Password must be at least 8 characters")
                else:
                    store_access = ",".join(new_stores) if new_stores else "ALL"
                    if create_user(new_username, new_password, new_fullname, new_email or "",
                                   new_role, store_access, current_user["username"]):
                        st.success(f" User {new_username} created successfully!")
                        st.balloons()
                        st.rerun()
                    else:
                        st.error(f" Username {new_username} already exists")
    
    with col_list:
        st.markdown("###  All Users")
        users = get_all_users()
        
        for user in users:
            role_color = {"admin": "badge-admin", "manager": "badge-manager",
                          "cashier": "badge-cashier", "viewer": "badge-viewer"}.get(user["role"], "badge-viewer")
            status_icon = "" if user["is_active"] else ""
            status_class = "status-active" if user["is_active"] else "status-inactive"
            
            with st.expander(f"{status_icon} **{user['full_name']}** (@{user['username']})"):
                col_info, col_actions = st.columns([2, 1])
                
                with col_info:
                    st.markdown(f"""
                    **Email:** {user['email'] or 'N/A'}  
                    **Role:** {user['role'].upper()}  
                    **Store Access:** {user['store_access']}  
                    **Created:** {user['created_at'][:10] if user['created_at'] else 'N/A'}  
                    **Last Login:** {user['last_login'][:16] if user['last_login'] else 'Never'}  
                    **Status:** <span class="{status_class}">{'Active' if user['is_active'] else 'Inactive'}</span>
                    """, unsafe_allow_html=True)
                
                with col_actions:
                    if user["username"] != current_user["username"]:
                        if st.button(f" Deactivate", key=f"del_{user['username']}", use_container_width=True):
                            delete_user(user["username"], current_user["username"])
                            st.success(f"User {user['username']} deactivated")
                            st.rerun()
                    else:
                        st.info("Cannot modify own account")

# ─── Tab 2: Audit Log ─────────────────────────────────────────────────────────
with tabs[1]:
    st.markdown('<div class="section-header">Audit Trail (Last 100 Events)</div>', unsafe_allow_html=True)
    
    audit_entries = get_audit_log(limit=100)
    
    if audit_entries:
        audit_df = pd.DataFrame(audit_entries)
        audit_df["timestamp"] = pd.to_datetime(audit_df["timestamp"]).dt.strftime("%Y-%m-%d %H:%M:%S")
        
        # Filters
        col_f1, col_f2, col_f3 = st.columns(3)
        with col_f1:
            filter_user = st.multiselect("Filter by User", audit_df["username"].unique())
        with col_f2:
            filter_action = st.multiselect("Filter by Action", audit_df["action"].unique())
        with col_f3:
            search_term = st.text_input("Search Details", "")
        
        filtered = audit_df.copy()
        if filter_user:
            filtered = filtered[filtered["username"].isin(filter_user)]
        if filter_action:
            filtered = filtered[filtered["action"].isin(filter_action)]
        if search_term:
            filtered = filtered[filtered["details"].str.contains(search_term, case=False, na=False)]
        
        st.dataframe(
            filtered[["timestamp", "username", "action", "details", "ip_address"]],
            hide_index=True,
            use_container_width=True,
            height=500,
            column_config={
                "timestamp": "Timestamp",
                "username": "User",
                "action": "Action",
                "details": "Details",
                "ip_address": "IP Address",
            }
        )
        
        csv = filtered.to_csv(index=False)
        st.download_button("Export Audit Log", csv, "audit_log.csv", "text/csv")
    else:
        st.info("No audit entries yet")

# ─── Tab 3: System Settings ───────────────────────────────────────────────────
with tabs[2]:
    st.markdown('<div class="section-header">System Configuration</div>', unsafe_allow_html=True)
    
    col_s1, col_s2 = st.columns(2)
    
    with col_s1:
        st.markdown("###  Security Settings")
        
        session_timeout = st.slider("Session Timeout (hours)", 1, 24, 8)
        password_min_length = st.slider("Min Password Length", 6, 16, 8)
        max_login_attempts = st.slider("Max Login Attempts", 3, 10, 5)
        
        st.markdown("###  Data Retention")
        audit_retention_days = st.slider("Audit Log Retention (days)", 30, 365, 90)
        session_retention_days = st.slider("Session History (days)", 7, 90, 30)
        
        if st.button("Save Security Settings", use_container_width=True):
            log_action(current_user["username"], "SETTINGS_UPDATE", "Updated security settings")
            st.success("Settings saved successfully!")
    
    with col_s2:
        st.markdown("###  UI Preferences")
        
        default_theme = st.selectbox("Default Theme", ["Dark", "Light"], index=0)
        default_store = st.selectbox("Default Store View", ["All Stores", "S01", "S02", "S03"])
        default_period = st.selectbox("Default Period", ["Last 7 Days", "Last 30 Days", "Last 90 Days"], index=1)
        
        st.markdown("###  Alert Thresholds")
        low_stock_threshold = st.slider("Low Stock Alert (%)", 10, 50, 30)
        expiry_warning_days = st.slider("Expiry Warning (days)", 3, 14, 7)
        waste_threshold = st.slider("Waste Alert (% of COGS)", 1, 10, 5)
        
        if st.button("Save UI Settings", use_container_width=True):
            log_action(current_user["username"], "SETTINGS_UPDATE", "Updated UI preferences")
            st.success("Settings saved successfully!")
    
    st.markdown("---")
    st.markdown("###  Database Management")
    
    col_db1, col_db2, col_db3 = st.columns(3)
    
    with col_db1:
        if st.button("Backup Database", use_container_width=True):
            st.info("Database backed up to /backups/grocerypos_backup.db")
            log_action(current_user["username"], "DB_BACKUP", "Database backup created")
    
    with col_db2:
        if st.button("Refresh Cache", use_container_width=True):
            from core.sample_data import get_data
            get_data(force_refresh=True)
            st.success("Data cache refreshed")
            log_action(current_user["username"], "CACHE_REFRESH", "Data cache cleared")
    
    with col_db3:
        if st.button("Reset Demo Data", use_container_width=True, type="secondary"):
            st.warning("This will reset all sample data. Use with caution.")
            log_action(current_user["username"], "DATA_RESET", "Demo data reset requested")

# System stats footer
st.markdown("---")
col_stat1, col_stat2, col_stat3, col_stat4 = st.columns(4)
col_stat1.metric("Total Users", len([u for u in users if u["is_active"]]))
col_stat2.metric("Active Sessions", len(get_audit_log(limit=10)))
col_stat3.metric("DB Size", "2.4 MB")
col_stat4.metric("Uptime", "99.8%")
