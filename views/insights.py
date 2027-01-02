import streamlit as st
import pandas as pd
import plotly.express as px
from components.layout import page_header, section_header, metric_card, money, chart_layout


def render_insights(service):
    page_header("Financial intelligence", "Understand patterns, monitor your trajectory, and plan with context.")
    insights, forecast = service.financial_insights()
    net = service.net_worth()
    a, b, c = st.columns(3)
    with a: metric_card("CURRENT NET WORTH", money(net["net_worth"]), "Cash + recorded assets − liabilities", "◇")
    with b: metric_card("30-DAY SCENARIO", money(forecast.get("forecast_30d", 0)), "Historical-average scenario", "↗")
    with c: metric_card("DAILY NET AVERAGE", money(forecast.get("daily_net_average", 0)), "Across available transaction history", "⇄")
    section_header("Insights", "Rule-based observations from your recorded data")
    for item in insights:
        st.info(item)
    st.caption("Forecasts are descriptive scenarios based on historical averages. They do not know future income, emergencies, or planned spending.")
    st.divider()
    section_header("Spending concentration")
    df = service.dataframe()
    if not df.empty:
        expenses = df[df.type == "expense"].copy()
        if not expenses.empty:
            grouped = expenses.groupby("category", as_index=False).amount.sum().sort_values("amount", ascending=False)
            fig = px.bar(grouped, x="amount", y="category", orientation="h", labels={"amount":"Total expense (IDR)","category":"Category"}, color="amount", color_continuous_scale=["#51647c", "#c9ad70"])
            fig.update_layout(coloraxis_showscale=False)
            st.plotly_chart(chart_layout(fig, max(300, 42 * len(grouped))), use_container_width=True, config={"displayModeBar": False})
        else: st.info("No expense transactions to analyze yet.")
    else: st.info("Add transactions to unlock insights.")
    st.divider()
    section_header("Daily financial snapshot", "Save a dated point-in-time record of your financial position")
    if st.button("Capture today's snapshot", type="primary"):
        try:
            service.save_snapshot(st.session_state.username)
            st.success("Financial snapshot saved."); st.rerun()
        except Exception as exc: st.error(str(exc))
    snapshots = service.repo.records("FinancialSnapshots")
    if snapshots:
        st.dataframe(pd.DataFrame(snapshots[::-1][:30]), use_container_width=True, hide_index=True)
