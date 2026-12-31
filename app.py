import streamlit as st
from auth.login import render_login, logout
from database.sheets_repository import SheetsRepository
from services.finance import FinanceService
from components.layout import inject_styles, render_sidebar
from views.dashboard import render_dashboard
from views.transactions import render_transactions
from views.wallets import render_wallets
from views.analytics import render_analytics
from views.budgets import render_budgets
from views.goals import render_goals
from views.settings import render_settings

st.set_page_config(
    page_title="VIREMONT | Finance",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="collapsed",
)
inject_styles()

if not render_login():
    st.stop()

@st.cache_resource
def get_service():
    # Workbook schema setup runs once per Streamlit process, not on every rerun.
    repo = SheetsRepository.from_streamlit_secrets()
    service = FinanceService(repo)
    service.initialize()
    return service

try:
    service = get_service()
except Exception as exc:
    st.error("Koneksi Google Sheets belum berhasil.")
    st.markdown(
        "Periksa `spreadsheet_id`, akses **Editor** untuk email service account, "
        "serta konfigurasi Google Sheets API di Streamlit Secrets."
    )
    with st.expander("Detail error teknis"):
        st.code(f"{type(exc).__name__}: {exc}")
    st.stop()

page = render_sidebar()
routes = {
    "Overview": render_dashboard,
    "Transactions": render_transactions,
    "Wallets": render_wallets,
    "Analytics": render_analytics,
    "Budgets": render_budgets,
    "Savings goals": render_goals,
    "Settings": render_settings,
}
routes.get(page, render_dashboard)(service)
