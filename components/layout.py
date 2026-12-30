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
    with st.sidebar:
        st.markdown('<div class="side-brand">VIREMONT <span>◈</span></div>', unsafe_allow_html=True)
        st.caption("PERSONAL FINANCE")
        st.divider()
        page = st.radio("WORKSPACE", ["Overview", "Transactions", "Wallets", "Analytics", "Budgets", "Savings goals", "Settings"], label_visibility="collapsed")
        st.divider()
        st.markdown('<div class="side-status">● &nbsp; PRIVATE WORKSPACE</div>', unsafe_allow_html=True)
        st.caption("Your financial data, organized.")
        if st.button("↗  Sign out", use_container_width=True):
            logout()
    return page

def page_header(title, subtitle):
    st.markdown(f'<div class="page-kicker">VIREMONT / WORKSPACE</div><div class="page-title">{title}</div><div class="page-subtitle">{subtitle}</div>', unsafe_allow_html=True)

def money(value):
    return f"Rp{float(value or 0):,.0f}".replace(",", ".")
