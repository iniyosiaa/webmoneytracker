import time
from datetime import datetime, timedelta
import streamlit as st
import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError

_PH = PasswordHasher()
MAX_ATTEMPTS = 5
LOCK_SECONDS = 300

def _auth_config():
    return st.secrets.get("auth", {})

def _verify_password(password: str, encoded_hash: str) -> bool:
    try:
        return _PH.verify(encoded_hash, password)
    except Exception:
        return False

def _attempt_state():
    if "auth_attempts" not in st.session_state:
        st.session_state.auth_attempts = 0
    if "auth_locked_until" not in st.session_state:
        st.session_state.auth_locked_until = 0.0

def logout():
    for key in ("authenticated", "auth_stage", "pending_auth_user", "login_username", "username", "session_expires"):
        st.session_state.pop(key, None)
    st.rerun()

def render_login() -> bool:
    if st.session_state.get("authenticated"):
        expires = st.session_state.get("session_expires", 0)
        if time.time() < expires:
            return True
        logout()

    _attempt_state()
    cfg = _auth_config()
    if not cfg:
        st.error("Konfigurasi [auth] belum tersedia di Streamlit Secrets.")
        return False

    if time.time() < st.session_state.auth_locked_until:
        remaining = int(st.session_state.auth_locked_until - time.time())
        st.warning(f"Terlalu banyak percobaan login. Coba lagi dalam {remaining} detik.")
        return False

    st.markdown('<div class="login-shell">', unsafe_allow_html=True)
    left, right = st.columns([1.1, 0.9], gap="large")
    with left:
        st.markdown('<div class="login-brand">VIREMONT <span>◈</span></div>', unsafe_allow_html=True)
        st.markdown('<div class="login-headline">Your money.<br>Clearly in control.</div>', unsafe_allow_html=True)
        st.markdown('<p class="login-copy">A private space to understand, organize, and track your finances.</p>', unsafe_allow_html=True)
        st.markdown('<div class="login-foot">PRIVATE FINANCE WORKSPACE · SECURE ACCESS</div>', unsafe_allow_html=True)
    with right:
        st.markdown('<div class="login-card">', unsafe_allow_html=True)
        stage = st.session_state.get("auth_stage", "credentials")
        if stage == "credentials":
            st.markdown("#### Welcome back")
            st.caption("Sign in to your VIREMONT workspace.")
            with st.form("credentials_form", clear_on_submit=False):
                username = st.text_input("Username", key="login_username_input")
                password = st.text_input("Password", type="password", key="login_password_input")
                submitted = st.form_submit_button("Continue", use_container_width=True)
            if submitted:
                expected_user = str(cfg.get("username", ""))
                password_hash = str(cfg.get("password_hash", ""))
                if username == expected_user and _verify_password(password, password_hash):
                    st.session_state.auth_stage = "totp"
                    st.session_state.pending_auth_user = username
                    st.session_state.auth_attempts = 0
                    st.rerun()
                else:
                    st.session_state.auth_attempts += 1
                    st.error("Username atau password tidak valid.")
                    if st.session_state.auth_attempts >= MAX_ATTEMPTS:
                        st.session_state.auth_locked_until = time.time() + LOCK_SECONDS
                        st.session_state.auth_attempts = 0
                        st.rerun()
        else:
            st.markdown("#### Verify it’s you")
            st.caption("Masukkan kode 6 digit dari Google Authenticator.")
            with st.form("totp_form", clear_on_submit=True):
                code = st.text_input("Authentication code", max_chars=6, placeholder="000000")
                submitted = st.form_submit_button("Verify & sign in", use_container_width=True)
            if submitted:
                secret = str(cfg.get("totp_secret", "")).replace(" ", "").upper()
                valid = code.isdigit() and len(code) == 6 and bool(secret) and pyotp.TOTP(secret).verify(code, valid_window=1)
                if valid:
                    ttl = int(cfg.get("session_ttl_minutes", 30))
                    st.session_state.authenticated = True
                    st.session_state.session_expires = time.time() + ttl * 60
                    st.session_state.auth_stage = "credentials"
                    st.session_state.auth_attempts = 0
                    st.rerun()
                else:
                    st.session_state.auth_attempts += 1
                    st.error("Kode autentikasi salah atau sudah kedaluwarsa.")
                    if st.session_state.auth_attempts >= MAX_ATTEMPTS:
                        st.session_state.auth_stage = "credentials"
                        st.session_state.auth_locked_until = time.time() + LOCK_SECONDS
                        st.session_state.auth_attempts = 0
                        st.rerun()
            if st.button("← Back to password", type="tertiary"):
                st.session_state.auth_stage = "credentials"
                st.session_state.pop("pending_auth_user", None)
                st.rerun()
        st.markdown('<div class="login-secure">◈ &nbsp; Protected with two-step verification</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)
    return False
