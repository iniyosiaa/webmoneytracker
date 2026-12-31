import streamlit as st
from auth.login import logout


def inject_styles():
    css_path = "assets/styles.css"
    try:
        with open(css_path, encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except OSError:
        pass


def render_sidebar():
    """Render the single, persistent VIREMONT navigation in Streamlit's sidebar."""
    pages = [
        "Overview", "Transactions", "Wallets",
        "Analytics", "Budgets", "Savings goals", "Settings"
    ]
    with st.sidebar:
        st.markdown(
            '<div class="side-brand">VIREMONT <span>◈</span></div>'
            '<div class="side-status">PERSONAL FINANCE</div>',
            unsafe_allow_html=True,
        )
        st.divider()
        page = st.radio(
            "Workspace navigation",
            pages,
            index=0,
            key="workspace_page",
            label_visibility="collapsed",
        )
        st.divider()
        st.caption(f"Signed in as **{st.session_state.get('username', 'owner')}**")
        if st.button("Sign out", use_container_width=True, type="secondary"):
            logout()
    return page


def page_header(title, subtitle):
    st.markdown(
        f'<div class="page-kicker">VIREMONT / WORKSPACE</div>'
        f'<div class="page-title">{title}</div>'
        f'<div class="page-subtitle">{subtitle}</div>',
        unsafe_allow_html=True,
    )


def money(value):
    return f"Rp{float(value or 0):,.0f}".replace(",", ".")
