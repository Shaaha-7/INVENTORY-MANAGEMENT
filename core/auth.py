"""
core/auth.py
Enterprise-grade authentication & authorization system
"""

import sqlite3
import bcrypt
import secrets
import json
from datetime import datetime, timedelta
from pathlib import Path
import streamlit as st
from typing import Optional, Dict, List

DB_PATH = Path("data/grocerypos.db")
DB_PATH.parent.mkdir(exist_ok=True)


# ─── Password Hashing (Production-grade with salt) ───────────────────────────

def hash_password(password: str) -> str:
    """Hash password with bcrypt (per-hash salt, deliberately slow)."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    """Verify password against stored bcrypt hash."""
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except ValueError:
        return False


# ─── Database Initialization ──────────────────────────────────────────────────

def init_db():
    """Create tables if they don't exist."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        full_name TEXT NOT NULL,
        email TEXT,
        role TEXT NOT NULL,
        store_access TEXT,
        is_active INTEGER DEFAULT 1,
        created_at TEXT,
        created_by TEXT,
        last_login TEXT
    )''')
    
    # Sessions table
    c.execute('''CREATE TABLE IF NOT EXISTS sessions (
        session_id TEXT PRIMARY KEY,
        username TEXT NOT NULL,
        created_at TEXT,
        expires_at TEXT,
        ip_address TEXT,
        user_agent TEXT
    )''')
    
    # Audit log
    c.execute('''CREATE TABLE IF NOT EXISTS audit_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        username TEXT,
        action TEXT,
        details TEXT,
        ip_address TEXT
    )''')
    
    # Settings table
    c.execute('''CREATE TABLE IF NOT EXISTS system_settings (
        key TEXT PRIMARY KEY,
        value TEXT,
        updated_at TEXT,
        updated_by TEXT
    )''')
    
    # Create default admin if no users exist
    c.execute("SELECT COUNT(*) FROM users")
    if c.fetchone()[0] == 0:
        admin_pwd = hash_password("admin123")
        c.execute("""INSERT INTO users 
                     (username, password, full_name, email, role, store_access, created_at, created_by)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                  ("admin", admin_pwd, "System Administrator", "admin@grocerypos.ai",
                   "admin", "ALL", datetime.now().isoformat(), "SYSTEM"))
        
        # Create demo users
        manager_pwd = hash_password("manager123")
        c.execute("""INSERT INTO users 
                     (username, password, full_name, email, role, store_access, created_at, created_by)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                  ("manager", manager_pwd, "Store Manager", "manager@grocerypos.ai",
                   "manager", "S01,S02,S03", datetime.now().isoformat(), "SYSTEM"))
        
        cashier_pwd = hash_password("cashier123")
        c.execute("""INSERT INTO users 
                     (username, password, full_name, email, role, store_access, created_at, created_by)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                  ("cashier", cashier_pwd, "John Smith", "cashier@grocerypos.ai",
                   "cashier", "S01", datetime.now().isoformat(), "SYSTEM"))
    
    conn.commit()
    conn.close()


# ─── User Management ──────────────────────────────────────────────────────────

def create_user(username: str, password: str, full_name: str, email: str,
                role: str, store_access: str, created_by: str) -> bool:
    """Create a new user."""
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        pwd_hash = hash_password(password)
        c.execute("""INSERT INTO users 
                     (username, password, full_name, email, role, store_access, created_at, created_by)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                  (username, pwd_hash, full_name, email, role, store_access,
                   datetime.now().isoformat(), created_by))
        conn.commit()
        conn.close()
        log_action(created_by, "USER_CREATE", f"Created user: {username} (role: {role})")
        return True
    except sqlite3.IntegrityError:
        return False


def get_user(username: str) -> Optional[Dict]:
    """Get user by username."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username = ?", (username,))
    row = c.fetchone()
    conn.close()
    
    if row:
        return {
            "id": row[0], "username": row[1], "password": row[2],
            "full_name": row[3], "email": row[4], "role": row[5],
            "store_access": row[6], "is_active": row[7],
            "created_at": row[8], "created_by": row[9], "last_login": row[10]
        }
    return None


def get_all_users() -> List[Dict]:
    """Get all users."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, username, full_name, email, role, store_access, is_active, created_at, last_login FROM users")
    rows = c.fetchall()
    conn.close()
    
    return [{
        "id": r[0], "username": r[1], "full_name": r[2], "email": r[3],
        "role": r[4], "store_access": r[5], "is_active": r[6],
        "created_at": r[7], "last_login": r[8]
    } for r in rows]


def update_user(username: str, **kwargs) -> bool:
    """Update user fields."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    updates = []
    values = []
    for key, val in kwargs.items():
        if key == "password":
            val = hash_password(val)
        updates.append(f"{key} = ?")
        values.append(val)
    
    values.append(username)
    sql = f"UPDATE users SET {', '.join(updates)} WHERE username = ?"
    c.execute(sql, values)
    conn.commit()
    conn.close()
    return True


def delete_user(username: str, deleted_by: str) -> bool:
    """Delete user (soft delete by setting is_active=0)."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE users SET is_active = 0 WHERE username = ?", (username,))
    conn.commit()
    conn.close()
    log_action(deleted_by, "USER_DELETE", f"Deactivated user: {username}")
    return True


# ─── Authentication ───────────────────────────────────────────────────────────

def authenticate(username: str, password: str) -> Optional[Dict]:
    """Authenticate user and return user dict if successful."""
    user = get_user(username)
    if user and user["is_active"] and verify_password(password, user["password"]):
        # Update last login
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("UPDATE users SET last_login = ? WHERE username = ?",
                  (datetime.now().isoformat(), username))
        conn.commit()
        conn.close()
        log_action(username, "LOGIN", "Successful login")
        return user
    return None


def create_session(username: str, ip: str = "", user_agent: str = "") -> str:
    """Create a new session and return session ID."""
    session_id = secrets.token_urlsafe(32)
    expires = datetime.now() + timedelta(hours=8)
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""INSERT INTO sessions (session_id, username, created_at, expires_at, ip_address, user_agent)
                 VALUES (?, ?, ?, ?, ?, ?)""",
              (session_id, username, datetime.now().isoformat(), expires.isoformat(), ip, user_agent))
    conn.commit()
    conn.close()
    return session_id


def validate_session(session_id: str) -> Optional[str]:
    """Validate session and return username if valid."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT username, expires_at FROM sessions WHERE session_id = ?", (session_id,))
    row = c.fetchone()
    conn.close()
    
    if row and datetime.fromisoformat(row[1]) > datetime.now():
        return row[0]
    return None


def delete_session(session_id: str):
    """Delete session (logout)."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
    conn.commit()
    conn.close()


# ─── Authorization (RBAC) ─────────────────────────────────────────────────────

PERMISSIONS = {
    "admin": {
        "view_dashboard": True,
        "view_inventory": True,
        "edit_inventory": True,
        "view_sales": True,
        "create_sales": True,
        "view_purchases": True,
        "create_purchases": True,
        "view_forecast": True,
        "view_pricing": True,
        "edit_pricing": True,
        "view_waste": True,
        "view_promotions": True,
        "edit_promotions": True,
        "view_suppliers": True,
        "view_analytics": True,
        "manage_users": True,
        "view_settings": True,
        "edit_settings": True,
        "view_audit": True,
        "export_data": True,
    },
    "manager": {
        "view_dashboard": True,
        "view_inventory": True,
        "edit_inventory": True,
        "view_sales": True,
        "create_sales": True,
        "view_purchases": True,
        "create_purchases": True,
        "view_forecast": True,
        "view_pricing": True,
        "edit_pricing": False,
        "view_waste": True,
        "view_promotions": True,
        "edit_promotions": True,
        "view_suppliers": True,
        "view_analytics": True,
        "manage_users": False,
        "view_settings": True,
        "edit_settings": False,
        "view_audit": False,
        "export_data": True,
    },
    "cashier": {
        "view_dashboard": True,
        "view_inventory": True,
        "edit_inventory": False,
        "view_sales": True,
        "create_sales": True,
        "view_purchases": False,
        "create_purchases": False,
        "view_forecast": False,
        "view_pricing": False,
        "edit_pricing": False,
        "view_waste": False,
        "view_promotions": False,
        "edit_promotions": False,
        "view_suppliers": False,
        "view_analytics": False,
        "manage_users": False,
        "view_settings": False,
        "edit_settings": False,
        "view_audit": False,
        "export_data": False,
    },
    "viewer": {
        "view_dashboard": True,
        "view_inventory": True,
        "edit_inventory": False,
        "view_sales": True,
        "create_sales": False,
        "view_purchases": True,
        "create_purchases": False,
        "view_forecast": True,
        "view_pricing": True,
        "edit_pricing": False,
        "view_waste": True,
        "view_promotions": True,
        "edit_promotions": False,
        "view_suppliers": True,
        "view_analytics": True,
        "manage_users": False,
        "view_settings": False,
        "edit_settings": False,
        "view_audit": False,
        "export_data": False,
    }
}


def has_permission(role: str, permission: str) -> bool:
    """Check if role has permission."""
    return PERMISSIONS.get(role, {}).get(permission, False)


def require_permission(permission: str):
    """Decorator to require permission for a function."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            if "user" not in st.session_state:
                st.error("Please login to access this page")
                st.stop()
            
            if not has_permission(st.session_state.user["role"], permission):
                st.error("You don't have permission to access this feature")
                st.stop()
            
            return func(*args, **kwargs)
        return wrapper
    return decorator


# ─── Audit Logging ────────────────────────────────────────────────────────────

def log_action(username: str, action: str, details: str, ip: str = ""):
    """Log user action to audit trail."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""INSERT INTO audit_log (timestamp, username, action, details, ip_address)
                 VALUES (?, ?, ?, ?, ?)""",
              (datetime.now().isoformat(), username, action, details, ip))
    conn.commit()
    conn.close()


def get_audit_log(limit: int = 100) -> List[Dict]:
    """Get recent audit log entries."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM audit_log ORDER BY timestamp DESC LIMIT ?", (limit,))
    rows = c.fetchall()
    conn.close()
    
    return [{
        "id": r[0], "timestamp": r[1], "username": r[2],
        "action": r[3], "details": r[4], "ip_address": r[5]
    } for r in rows]


# ─── Session State Helpers ────────────────────────────────────────────────────

def init_session_state():
    """Initialize session state."""
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False
    if "user" not in st.session_state:
        st.session_state.user = None
    if "session_id" not in st.session_state:
        st.session_state.session_id = None


def login_user(user: Dict):
    """Set user as logged in."""
    st.session_state.authenticated = True
    st.session_state.user = user
    st.session_state.session_id = create_session(user["username"])


def logout_user():
    """Log user out."""
    if st.session_state.get("session_id"):
        delete_session(st.session_state.session_id)
        log_action(st.session_state.user["username"], "LOGOUT", "User logged out")
    
    st.session_state.authenticated = False
    st.session_state.user = None
    st.session_state.session_id = None


def get_current_user() -> Optional[Dict]:
    """Get currently logged in user."""
    return st.session_state.get("user")


def is_admin() -> bool:
    """Check if current user is admin."""
    user = get_current_user()
    return user and user["role"] == "admin"


# Initialize DB on import
init_db()
