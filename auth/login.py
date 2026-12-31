import time
import streamlit as st
import pyotp
from argon2 import PasswordHasher

_PH = PasswordHasher()
MAX_ATTEMPTS = 5
LOCK_SECONDS = 300


def _auth_config():
    return st.secrets.get("auth", {})


def _verify_password(password: str, encoded_hash: str) -> bool:
    try:
        return bool(_PH.verify(encoded_hash, password))
    except Exception:
        return False


def _attempt_state():
    st.session_state.setdefault("auth_attempts", 0)
    st.session_state.setdefault("auth_locked_until", 0.0)


def logout():
    for key in (
        "authenticated", "auth_stage", "pending_auth_user",
        "login_username", "username", "session_expires"
    ):
        st.session_state.pop(key, None)
    st.rerun()


def render_login() -> bool:
    if st.session_state.get("authenticated"):
        if time.time() < st.session_state.get("session_expires", 0):
            return True
        logout()

    # Sidebar is intentionally hidden on the login screen.
    st.markdown(
        """
        <style>
        [data-testid="stSidebar"] {display:none !important;}
        [data-testid="collapsedControl"] {display:none !important;}
        [data-testid="stHeader"] {display:none !important;}\n        [data-testid="stToolbar"] {display:none !important;}\n        [data-testid="stDecoration"] {display:none !important;}\n        .stAppViewContainer > .main {padding-top:0 !important;}
        .block-container {
            max-width: 1040px !important;
            padding-top: 1.5rem !important;
            padding-bottom: 2rem !important;
        }
        .login-panel {
            max-width: 470px;
            margin: 1.5rem auto 0 auto;
            padding: 2rem 2.1rem 1.55rem;
            background: #17253a;
            border: 1px solid rgba(200,173,115,.24);
            border-radius: 20px;
            box-shadow: 0 18px 55px rgba(0,0,0,.22);
        }
        .login-brand {
            text-align:center;
            color:#f2f0e9;
            font-family:Manrope,sans-serif;
            font-size:1.15rem;
            font-weight:800;
            letter-spacing:.17em;
            margin-bottom:.35rem;
        }
        .login-brand span {color:#c8ad73;}
        .login-subtitle {
            text-align:center;
            color:#9ba8b8;
            font-size:.88rem;
            margin-bottom:1.25rem;
        }
        .login-secure {
            color:#91a29b;
            font-size:.72rem;
            text-align:center;
            margin-top:1.1rem;
        }
        div[data-testid="stForm"] {border:0;padding:0;background:transparent;}
        </style>
        """,
        unsafe_allow_html=True,
    )

    _attempt_state()
    cfg = _auth_config()
    if not cfg:
        st.error("Konfigurasi [auth] belum tersedia di Streamlit Secrets.")
        return False

    if time.time() < st.session_state.auth_locked_until:
        remaining = int(st.session_state.auth_locked_until - time.time())
        st.warning(f"Terlalu banyak percobaan login. Coba lagi dalam {remaining} detik.")
        return False

    stage = st.session_state.get("auth_stage", "credentials")
    st.markdown('<div class="login-panel">', unsafe_allow_html=True)
    st.markdown('<div class="login-brand">VIREMONT <span>◈</span></div>', unsafe_allow_html=True)

    if stage == "credentials":
        st.markdown('<div class="login-subtitle">Sign in to your private finance workspace.</div>', unsafe_allow_html=True)
        st.markdown("#### Welcome back")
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
        st.markdown('<div class="login-subtitle">One more step to secure your account.</div>', unsafe_allow_html=True)
        st.markdown("#### Verify it’s you")
        st.caption("Masukkan kode 6 digit dari Google Authenticator.")
        with st.form("totp_form", clear_on_submit=True):
            code = st.text_input("Authentication code", max_chars=6, placeholder="000000")
            submitted = st.form_submit_button("Verify & sign in", use_container_width=True)
        if submitted:
            secret = str(cfg.get("totp_secret", "")).replace(" ", "").upper()
            valid = (
                code.isdigit() and len(code) == 6 and bool(secret)
                and pyotp.TOTP(secret).verify(code, valid_window=1)
            )
            if valid:
                ttl = int(cfg.get("session_ttl_minutes", 30))
                st.session_state.authenticated = True
                st.session_state.username = st.session_state.get("pending_auth_user", str(cfg.get("username", "owner")))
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
        if st.button("← Back to password", type="tertiary", use_container_width=True):
            st.session_state.auth_stage = "credentials"
            st.session_state.pop("pending_auth_user", None)
            st.rerun()

    st.markdown('<div class="login-secure">◈ &nbsp; Protected with two-step verification</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)
    return False


