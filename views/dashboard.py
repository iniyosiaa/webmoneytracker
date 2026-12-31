import streamlit as st
import pandas as pd
import plotly.express as px
from components.layout import page_header, metric_card, section_header, money, chart_layout


def render_dashboard(service):
    page_header("Overview", "A clear view of your money, accounts, and recent activity.")
    try:
        balances = service.balances(); df = service.dataframe()
    except Exception as exc:
        st.error("Unable to load your finance data.")
        with st.expander("Technical details"): st.code(f"{type(exc).__name__}: {exc}")
        return
    total = sum(balances.values())
    income = float(df.loc[df.type == "income", "amount"].sum()) if not df.empty else 0
    expense = float(df.loc[df.type == "expense", "amount"].sum()) if not df.empty else 0
    cols = st.columns(4, gap="medium")
    for col, label, value, hint, icon in zip(cols,
        ["TOTAL BALANCE", "TOTAL INCOME", "TOTAL EXPENSE", "NET CASH FLOW"],
        [total, income, expense, income-expense],
        ["Across all active wallets", "Recorded income", "Recorded expenses", "Income minus expense"], ["◈","↗","↘","⇄"]):
        with col: metric_card(label, money(value), hint, icon)

    left, right = st.columns([1.45, 1], gap="large")
    with left:
        section_header("Cash flow", "Income and expense over time")
        if not df.empty:
            flow = df[df.type.isin(["income", "expense"])].copy()
            if not flow.empty:
                flow["month"] = flow.timestamp.dt.strftime("%b %Y")
                flow["month_sort"] = flow.timestamp.dt.to_period("M").astype(str)
                monthly = flow.groupby(["month_sort", "type"], as_index=False).amount.sum()
                fig = px.bar(monthly, x="month_sort", y="amount", color="type", barmode="group", color_discrete_map={"income":"#83c6a5","expense":"#d98d8d"}, labels={"month_sort":"Month","amount":"Amount (IDR)","type":""})
                st.plotly_chart(chart_layout(fig, 330), use_container_width=True, config={"displayModeBar":False})
            else: st.info("Record income or expenses to build your cash-flow chart.")
        else: st.info("Your cash-flow chart will appear after your first transaction.")
    with right:
        section_header("Wallet distribution", "Where your available balance is held")
        nonzero = {k:v for k,v in balances.items() if v > 0}
        if nonzero:
            fig = px.pie(names=list(nonzero), values=list(nonzero.values()), hole=.68, color_discrete_sequence=["#c9ad70","#7897b8","#83b99d","#a28abf","#d18e83","#718da5"])
            fig.update_traces(textposition="inside", textinfo="percent")
            st.plotly_chart(chart_layout(fig, 330), use_container_width=True, config={"displayModeBar":False})
        else: st.info("Wallet distribution will appear when a wallet has a positive balance.")

    section_header("Your wallets", "Live balances across active accounts")
    items = list(balances.items())
    if items:
        cols = st.columns(3, gap="medium")
        for i,(name,value) in enumerate(items):
            with cols[i%3]: st.markdown(f'<div class="wallet-card"><div class="wallet-name">{name}</div><div class="wallet-amount">{money(value)}</div><div class="metric-hint">Available balance</div></div>', unsafe_allow_html=True)
    else: st.info("Create a wallet to get started.")

    section_header("Recent activity", "Your latest recorded transactions")
    if df.empty: st.info("No transactions yet. Open Transactions to record your first activity.")
    else:
        show = df.sort_values("timestamp", ascending=False).head(7).copy()
        show["timestamp"] = show.timestamp.dt.strftime("%d %b %Y · %H:%M")
        show["amount"] = show.amount.map(money)
        show = show.rename(columns={"timestamp":"Date","type":"Type","wallet":"Wallet","to_wallet":"To wallet","amount":"Amount","category":"Category","description":"Description"})
        st.dataframe(show[["Date","Type","Wallet","To wallet","Amount","Category","Description"]], use_container_width=True, hide_index=True)
