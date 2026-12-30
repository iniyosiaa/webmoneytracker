import streamlit as st
import pandas as pd

def render_analytics(service):
    st.title("Analytics")
    df = service.dataframe()
    if df.empty:
        st.info("Analytics will appear after transactions are recorded.")
        return
    df = df[df["type"].isin(["income", "expense"])].copy()
    df["month"] = df["timestamp"].dt.to_period("M").astype(str)
    st.subheader("Monthly cash flow")
    pivot = df.pivot_table(index="month", columns="type", values="amount", aggfunc="sum", fill_value=0)
    st.bar_chart(pivot)
    st.subheader("Expense by category")
    expenses = df[df["type"] == "expense"].groupby("category")["amount"].sum().sort_values(ascending=False)
    if not expenses.empty:
        st.bar_chart(expenses)
    st.subheader("Transaction data")
    st.dataframe(df.sort_values("timestamp", ascending=False), use_container_width=True, hide_index=True)
