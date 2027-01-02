import streamlit as st
from auth.login import render_login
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
from views.insights import render_insights
from views.recurring import render_recurring
from views.assets import render_assets
from views.reconciliation import render_reconciliation

st.set_page_config(page_title="VIREMONT V6 | Personal Finance OS",page_icon="◈",layout="wide",initial_sidebar_state="expanded",menu_items={"About":"VIREMONT V6 — Personal Finance Operating System"})
inject_styles()
if not render_login(): st.stop()

@st.cache_resource
def get_service():
    repository=SheetsRepository.from_streamlit_secrets()
    service=FinanceService(repository)
    service.initialize()
    return service

try: service=get_service()
except Exception as exc:
    st.error("VIREMONT could not connect to the finance workbook.")
    st.markdown("Check the spreadsheet ID, service-account Editor access, and Google Sheets API configuration in Streamlit Secrets.")
    with st.expander("Technical details"): st.code(f"{type(exc).__name__}: {exc}")
    st.stop()

page=render_sidebar()
routes={"Overview":render_dashboard,"Transactions":render_transactions,"Wallets":render_wallets,"Analytics":render_analytics,"Financial intelligence":render_insights,"Budgets":render_budgets,"Savings goals":render_goals,"Recurring":render_recurring,"Assets & liabilities":render_assets,"Reconciliation":render_reconciliation,"Settings":render_settings}
routes.get(page,render_dashboard)(service)
