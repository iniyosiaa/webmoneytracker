import time
import threading
import streamlit as st
import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError

_PH = PasswordHasher()
_LOCK = threading.Lock()
_FAILURES = {}  # Per-process limiter; reset on app restart.

def _auth_config():
    try:
        return st.secrets["auth"]
    except Exception:
        st.error("Authentication settings are missing. Configure [auth] in Streamlit Secrets.")
        st.stop()

def _is_locked(username):
    now = time.time()
    with _LOCK:
        state = _FAILURES.get(username, {"count": 0, "until": 0})
        if state["until"] > now:
            return True, int(state["until"] - now) + 1
        if state["until"] and state["until"] <= now:
            _FAILURES.pop(username, None)
    return False, 0

def _record_failure(username):
    now = time.time()
    with _LOCK:
        state = _FAILURES.setdefault(username, {"count": 0, "until": 0})
        state["count"] += 1
        if state["count"] >= 5:
            state["until"] = now + 300
            state["count"] = 0

def _clear_failures(username):
    with _LOCK:
        _FAILURES.pop(username, None)

def logout():
    for key in ("authenticated", "username", "auth_time", "last_activity"):
        st.session_state.pop(key, None)

def require_login():
    cfg = _auth_config()
    username = str(cfg.get("username", "owner"))
    ttl = int(cfg.get("session_ttl_minutes", 30))
    if st.session_state.get("authenticated"):
        now = time.time()
        last = st.session_state.get("last_activity", now)
        if now - last > ttl * 60:
            logout()
            st.warning("Session expired. Please sign in again.")
        else:
            st.session_state.last_activity = now
            return

    st.markdown("<div class='login-wrap'><div class='brand'>💠 VIREMONT</div><div class='sub'>PERSONAL FINANCE MANAGEMENT</div></div>", unsafe_allow_html=True)
    st.title("Secure sign in")
    st.caption("Your financial workspace is protected by two-step verification.")
    with st.form("login_form", clear_on_submit=False):
        entered_user = st.text_input("Username", autocomplete="username")
        password = st.text_input("Password", type="password", autocomplete="current-password")
        otp = st.text_input("Authenticator code", max_chars=6, placeholder="6-digit code")
        submitted = st.form_submit_button("Sign in", use_container_width=True)
    if submitted:
        locked, seconds = _is_locked(username)
        if locked:
            st.error(f"Too many attempts. Try again in {seconds} seconds.")
            st.stop()
        valid = entered_user == username
        try:
            if valid:
                _PH.verify(str(cfg["password_hash"]), password)
            else:
                valid = False
        except (VerifyMismatchError, VerificationError, Exception):
            valid = False
        try:
            totp = pyotp.TOTP(str(cfg["totp_secret"]))
            valid = valid and totp.verify(otp.strip(), valid_window=1)
        except Exception:
            valid = False
        if valid:
            _clear_failures(username)
            st.session_state.authenticated = True
            st.session_state.username = username
            st.session_state.auth_time = time.time()
            st.session_state.last_activity = time.time()
            st.rerun()
        else:
            _record_failure(username)
            st.error("Invalid credentials or authenticator code.")
    st.info("Use your authenticator app to generate the six-digit verification code.")
    st.stop()
