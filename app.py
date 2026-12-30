import streamlit as st
from auth.login import require_login, logout
from database.sheets_repository import SheetsRepository
from services.finance import FinanceService
from pages.dashboard import render_dashboard
from pages.transactions import render_transactions
from pages.wallets import render_wallets
from pages.analytics import render_analytics
from pages.budgets import render_budgets
from pages.goals import render_goals
from pages.settings import render_settings

st.set_page_config(page_title="VIREMONT | Finance", page_icon="💠", layout="wide", initial_sidebar_state="expanded")

def load_css():
    css_path = "assets/styles.css"
    try:
        with open(css_path, "r", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except OSError:
        pass

load_css()
require_login()

@st.cache_resource
def get_repository():
    return SheetsRepository.from_streamlit_secrets()

repo = get_repository()
service = FinanceService(repo)

with st.sidebar:
    st.markdown("# 💠 VIREMONT")
    st.caption("PERSONAL FINANCE MANAGEMENT")
    st.divider()
    page = st.radio(
        "NAVIGATION",
        ["Dashboard", "Transactions", "Wallets", "Analytics", "Budgets", "Saving Goals", "Settings"],
        label_visibility="collapsed",
    )
    st.divider()
    st.caption(f"Signed in as **{st.session_state.get('username', 'Owner')}**")
    if st.button("Log out", use_container_width=True):
        logout()
        st.rerun()

routes = {
    "Dashboard": render_dashboard,
    "Transactions": render_transactions,
    "Wallets": render_wallets,
    "Analytics": render_analytics,
    "Budgets": render_budgets,
    "Saving Goals": render_goals,
    "Settings": render_settings,
}
routes[page](service)
