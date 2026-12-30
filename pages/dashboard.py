import streamlit as st
import pandas as pd

def money(v):
    return f"Rp{v:,.0f}".replace(",", ".")

def render_dashboard(service):
    st.title("Overview")
    st.caption("Your personal financial command center.")
    try:
        service.initialize()
        balances = service.balances()
        df = service.dataframe()
    except Exception as exc:
        st.error(f"Unable to load Google Sheets: {exc}")
        st.info("Check the spreadsheet ID, service-account access, and worksheet setup.")
        return
    total = sum(balances.values())
    income = df.loc[df["type"] == "income", "amount"].sum() if not df.empty else 0
    expense = df.loc[df["type"] == "expense", "amount"].sum() if not df.empty else 0
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total balance", money(total))
    c2.metric("Total income", money(income))
    c3.metric("Total expense", money(expense))
    c4.metric("Net flow", money(income-expense))
    st.subheader("Wallet overview")
    cols = st.columns(3)
    for i, (name, value) in enumerate(balances.items()):
        cols[i % 3].metric(name, money(value))
    st.subheader("Recent transactions")
    if df.empty:
        st.info("No transactions yet. Add your first transaction from the Transactions page.")
    else:
        show = df.sort_values("timestamp", ascending=False).head(8)
        st.dataframe(show[["timestamp", "type", "wallet", "to_wallet", "amount", "category", "description"]], use_container_width=True, hide_index=True)
