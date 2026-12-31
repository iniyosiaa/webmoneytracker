import streamlit as st
import pandas as pd
import plotly.express as px

def render_analytics(service):
    st.title("Analytics")
    df = service.dataframe()
    if df.empty:
        st.info("Analytics will appear after transactions are recorded.")
        return

    df = df[df["type"].isin(["income", "expense"])].copy()
    if df.empty:
        st.info("Record income or expense transactions to generate analytics.")
        return

    df["month"] = df["timestamp"].dt.to_period("M").astype(str)
    st.subheader("Monthly cash flow")
    pivot = df.pivot_table(index="month", columns="type", values="amount",
                           aggfunc="sum", fill_value=0).reset_index()
    value_cols = [c for c in ["income", "expense"] if c in pivot.columns]
    if value_cols:
        fig = px.bar(pivot, x="month", y=value_cols, barmode="group",
                     labels={"value": "Amount (IDR)", "month": "Month", "variable": "Type"})
        fig.update_layout(legend_title_text="", margin=dict(l=10, r=10, t=25, b=10))
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Expense by category")
    expenses = df[df["type"] == "expense"].groupby("category", as_index=False)["amount"].sum()
    if not expenses.empty:
        fig = px.pie(expenses, names="category", values="amount", hole=0.48)
        fig.update_layout(margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig, use_container_width=True)
    st.subheader("Transaction data")
    st.dataframe(df.sort_values("timestamp", ascending=False),
                 use_container_width=True, hide_index=True)
