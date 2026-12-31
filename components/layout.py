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
    """Render the app navigation as a top bar instead of a sidebar."""
    pages = [
        "Overview", "Transactions", "Wallets",
        "Analytics", "Budgets", "Savings goals", "Settings"
    ]
    left, right = st.columns([5.8, 1.0], vertical_alignment="center")
    with left:
        st.markdown(
            '<div class="top-brand">VIREMONT <span>◈</span>'
            '<small>PERSONAL FINANCE</small></div>',
            unsafe_allow_html=True,
        )
        page = st.radio(
            "Workspace navigation",
            pages,
            horizontal=True,
            label_visibility="collapsed",
            key="workspace_page",
        )
    with right:
        st.markdown("<div style='height: .55rem'></div>", unsafe_allow_html=True)
        if st.button("Sign out", use_container_width=True):
            logout()
    st.divider()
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
