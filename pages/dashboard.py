import streamlit as st
import pandas as pd
import plotly.express as px

def money(value):
    return f"Rp{float(value or 0):,.0f}".replace(",", ".")

def render_dashboard(service):
    st.title("Overview")
    st.caption("Your personal financial command center.")
    try:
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
    c4.metric("Net flow", money(income - expense))

    left, right = st.columns([1.35, 1])
    with left:
        st.subheader("Cash flow")
        if not df.empty:
            flow = df[df["type"].isin(["income", "expense"])].copy()
            if not flow.empty:
                flow["month"] = flow["timestamp"].dt.to_period("M").astype(str)
                monthly = flow.pivot_table(index="month", columns="type", values="amount",
                                           aggfunc="sum", fill_value=0).reset_index()
                fig = px.bar(monthly, x="month", y=[c for c in ["income", "expense"] if c in monthly],
                             barmode="group", labels={"value": "Amount (IDR)", "month": "Month", "variable": "Type"})
                fig.update_layout(legend_title_text="", margin=dict(l=10, r=10, t=25, b=10))
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Cash-flow chart will appear after income or expense transactions.")
        else:
            st.info("Add transactions to see your cash-flow chart.")

    with right:
        st.subheader("Wallet distribution")
        nonzero = {k: v for k, v in balances.items() if v > 0}
        if nonzero:
            fig = px.pie(names=list(nonzero.keys()), values=list(nonzero.values()), hole=0.62)
            fig.update_layout(showlegend=True, margin=dict(l=5, r=5, t=20, b=5))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Wallet distribution will appear when balances are available.")

    st.subheader("Wallet overview")
    cols = st.columns(3)
    for i, (name, value) in enumerate(balances.items()):
        cols[i % 3].metric(name, money(value))

    st.subheader("Recent transactions")
    if df.empty:
        st.info("No transactions yet. Add your first transaction from the Transactions page.")
    else:
        show = df.sort_values("timestamp", ascending=False).head(8)
        st.dataframe(show[["timestamp", "type", "wallet", "to_wallet", "amount",
                           "category", "description"]], use_container_width=True, hide_index=True)
