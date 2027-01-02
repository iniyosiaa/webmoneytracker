from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from components.layout import page_header, metric_card, section_header, money, chart_layout


PERIODS = {
    "Daily": "Daily activity",
    "Monthly": "Monthly performance",
    "Yearly": "Annual performance",
    "Overall": "All-time overview",
}


def _period_filter(df: pd.DataFrame, period: str, selected_date: date, selected_month: str, selected_year: int) -> pd.DataFrame:
    if df.empty or "timestamp" not in df.columns:
        return df.copy()
    valid = df[df["timestamp"].notna()].copy()
    if period == "Daily":
        return valid[valid["timestamp"].dt.date == selected_date].copy()
    if period == "Monthly":
        return valid[valid["timestamp"].dt.strftime("%Y-%m") == selected_month].copy()
    if period == "Yearly":
        return valid[valid["timestamp"].dt.year == selected_year].copy()
    return valid


def _cashflow_chart(frame: pd.DataFrame, period: str):
    flow = frame[frame["type"].isin(["income", "expense"])].copy()
    if flow.empty:
        st.info("Cashflow activity for this period will appear here once transactions are recorded.")
        return

    if period == "Daily":
        flow["bucket"] = flow["timestamp"].dt.floor("h").dt.strftime("%H:00")
        flow["sort"] = flow["timestamp"].dt.floor("h")
        axis_title = "Hour"
    elif period == "Monthly":
        flow["bucket"] = flow["timestamp"].dt.strftime("%d %b")
        flow["sort"] = flow["timestamp"].dt.strftime("%Y-%m-%d")
        axis_title = "Day"
    elif period == "Yearly":
        flow["bucket"] = flow["timestamp"].dt.strftime("%b")
        flow["sort"] = flow["timestamp"].dt.month
        axis_title = "Month"
    else:
        span_years = max(1, flow["timestamp"].dt.year.max() - flow["timestamp"].dt.year.min() + 1)
        if span_years > 2:
            flow["bucket"] = flow["timestamp"].dt.strftime("%Y")
            flow["sort"] = flow["timestamp"].dt.year
            axis_title = "Year"
        else:
            flow["bucket"] = flow["timestamp"].dt.strftime("%b %Y")
            flow["sort"] = flow["timestamp"].dt.to_period("M").astype(str)
            axis_title = "Month"

    grouped = flow.groupby(["sort", "bucket", "type"], as_index=False)["amount"].sum()
    grouped = grouped.sort_values("sort")
    fig = px.bar(
        grouped,
        x="bucket",
        y="amount",
        color="type",
        barmode="group",
        color_discrete_map={"income": "#83c6a5", "expense": "#d98d8d"},
        labels={"bucket": axis_title, "amount": "Amount (IDR)", "type": ""},
    )
    st.plotly_chart(chart_layout(fig, 330), use_container_width=True, config={"displayModeBar": False})


def render_dashboard(service):
    page_header("Overview", "Your financial position, activity, and progress in one place.")
    try:
        balances = service.balances()
        all_df = service.dataframe()
        net_worth = service.net_worth()
    except Exception as exc:
        st.error("Unable to load your finance data.")
        with st.expander("Technical details"):
            st.code(f"{type(exc).__name__}: {exc}")
        return

    # The selected period controls activity metrics, charts, and recent activity.
    period = st.radio(
        "Overview period",
        options=list(PERIODS),
        format_func=lambda value: f"{value} · {PERIODS[value]}",
        horizontal=True,
        label_visibility="collapsed",
        key="overview_period_v6",
    )

    today = date.today()
    selected_date = today
    selected_month = today.strftime("%Y-%m")
    selected_year = today.year
    if period == "Daily":
        selected_date = st.date_input("Select day", value=today, key="overview_daily_date")
        st.caption(selected_date.strftime("%A, %d %B %Y"))
    elif period == "Monthly":
        month_options = pd.period_range(end=pd.Period(today, freq="M"), periods=36, freq="M").astype(str).tolist()
        selected_month = st.selectbox("Select month", month_options, index=len(month_options) - 1, key="overview_month")
        st.caption(pd.Period(selected_month, freq="M").strftime("%B %Y"))
    elif period == "Yearly":
        first_year = today.year
        if not all_df.empty and all_df["timestamp"].notna().any():
            first_year = min(first_year, int(all_df["timestamp"].dropna().dt.year.min()))
        year_options = list(range(first_year, today.year + 1))
        selected_year = st.selectbox("Select year", year_options, index=len(year_options) - 1, key="overview_year")

    scoped = _period_filter(all_df, period, selected_date, selected_month, selected_year)
    income = float(scoped.loc[scoped.type == "income", "amount"].sum()) if not scoped.empty else 0.0
    expense = float(scoped.loc[scoped.type == "expense", "amount"].sum()) if not scoped.empty else 0.0
    net_flow = income - expense
    total_balance = sum(balances.values())

    cols = st.columns(4, gap="medium")
    cards = [
        ("TOTAL BALANCE", total_balance, "Current balance across active wallets", "◈"),
        (f"INCOME · {period.upper()}", income, "Recorded income in selected period", "↗"),
        (f"EXPENSE · {period.upper()}", expense, "Recorded expenses in selected period", "↘"),
        ("NET CASHFLOW", net_flow, "Income minus expense in selected period", "◇"),
    ]
    for col, (label, value, hint, icon) in zip(cols, cards):
        with col:
            metric_card(label, money(value), hint, icon)

    st.caption(f"Showing {period.lower()} activity. Wallet balance and net worth always represent the latest recorded position.")

    left, right = st.columns([1.45, 1], gap="large")
    with left:
        section_header("Cashflow", f"Income and expenses · {period.lower()} view")
        _cashflow_chart(scoped, period)
    with right:
        section_header("Wallet distribution", "Where your available balance is held")
        nonzero = {key: value for key, value in balances.items() if value > 0}
        if nonzero:
            fig = px.pie(
                names=list(nonzero),
                values=list(nonzero.values()),
                hole=.68,
                color_discrete_sequence=["#c9ad70", "#7897b8", "#83b99d", "#a28abf", "#d18e83", "#718da5"],
            )
            fig.update_traces(textposition="inside", textinfo="percent")
            st.plotly_chart(chart_layout(fig, 330), use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Wallet distribution will appear when a wallet has a positive balance.")

    section_header("Financial position", "Current all-time position, independent of the selected activity period")
    position_cols = st.columns(3, gap="medium")
    for col, label, value, hint in zip(
        position_cols,
        ["CASH & WALLETS", "ASSETS MINUS LIABILITIES", "NET WORTH"],
        [net_worth["cash"], net_worth["assets"] - net_worth["liabilities"], net_worth["net_worth"]],
        ["Current ledger balances", "Recorded assets less outstanding liabilities", "Cash + assets − liabilities"],
    ):
        with col:
            metric_card(label, money(value), hint, "◇")

    section_header("Financial pulse", "Insights from your recorded financial history")
    insights, scenario = service.financial_insights()
    if insights:
        st.info(insights[0])
    st.caption(f"Illustrative 30-day cash scenario: {money(scenario.get('forecast_30d', total_balance))}. Historical estimate, not a guarantee.")

    section_header("Your wallets", "Latest balances across active accounts")
    wallet_items = list(balances.items())
    if wallet_items:
        wallet_cols = st.columns(3, gap="medium")
        for index, (name, value) in enumerate(wallet_items):
            with wallet_cols[index % 3]:
                st.markdown(
                    f'<div class="wallet-card"><div class="wallet-name">{name}</div><div class="wallet-amount">{money(value)}</div><div class="metric-hint">Available balance</div></div>',
                    unsafe_allow_html=True,
                )
    else:
        st.info("Create a wallet to get started.")

    section_header("Recent activity", f"Latest transactions · {period.lower()} view")
    if scoped.empty:
        st.info("No transactions were recorded in this period.")
    else:
        show = scoped.sort_values("timestamp", ascending=False).head(10).copy()
        show["timestamp"] = show.timestamp.dt.strftime("%d %b %Y · %H:%M")
        show["amount"] = show.amount.map(money)
        show = show.rename(columns={"timestamp": "Date", "type": "Type", "wallet": "Wallet", "to_wallet": "To wallet", "amount": "Amount", "category": "Category", "description": "Description"})
        columns = [column for column in ["Date", "Type", "Wallet", "To wallet", "Amount", "Category", "Description"] if column in show.columns]
        st.dataframe(show[columns], use_container_width=True, hide_index=True)
