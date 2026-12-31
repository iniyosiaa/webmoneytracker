import streamlit as st
import pandas as pd
import plotly.express as px
from components.layout import page_header, section_header, metric_card, money, chart_layout


def render_analytics(service):
    page_header("Analytics", "Understand your spending patterns and financial movement.")
    df=service.dataframe()
    if df.empty: st.info("Analytics will become available after you record transactions."); return
    df=df[df.type.isin(["income","expense"])].copy()
    if df.empty: st.info("Record income or expense transactions to generate analytics."); return
    valid=df.timestamp.dropna()
    if valid.empty: st.info("No valid transaction dates are available."); return
    start,end=st.columns(2)
    with start: from_date=st.date_input("From",value=valid.min().date(),key="analytics_from")
    with end: to_date=st.date_input("To",value=valid.max().date(),key="analytics_to")
    if from_date>to_date: st.error("The start date must be before the end date."); return
    df=df[(df.timestamp.dt.date>=from_date)&(df.timestamp.dt.date<=to_date)]
    income=float(df.loc[df.type=="income","amount"].sum()); expense=float(df.loc[df.type=="expense","amount"].sum())
    a,b,c=st.columns(3)
    with a: metric_card("INCOME",money(income),"Selected period","↗")
    with b: metric_card("EXPENSE",money(expense),"Selected period","↘")
    with c: metric_card("NET FLOW",money(income-expense),"Income minus expense","⇄")
    section_header("Monthly cash flow")
    if not df.empty:
        df["month"]=df.timestamp.dt.to_period("M").astype(str)
        monthly=df.groupby(["month","type"],as_index=False).amount.sum()
        fig=px.bar(monthly,x="month",y="amount",color="type",barmode="group",color_discrete_map={"income":"#83c6a5","expense":"#d98d8d"},labels={"amount":"Amount (IDR)","month":"Month","type":""})
        st.plotly_chart(chart_layout(fig,350),use_container_width=True,config={"displayModeBar":False})
        left,right=st.columns(2,gap="large")
        with left:
            section_header("Expense by category")
            expenses=df[df.type=="expense"].groupby("category",as_index=False).amount.sum()
            if not expenses.empty:
                fig=px.pie(expenses,names="category",values="amount",hole=.58,color_discrete_sequence=["#c9ad70","#7897b8","#83b99d","#a28abf","#d18e83"])
                st.plotly_chart(chart_layout(fig,310),use_container_width=True,config={"displayModeBar":False})
            else: st.caption("No expenses in this period.")
        with right:
            section_header("Spending by wallet")
            spent=df[df.type=="expense"].groupby("wallet",as_index=False).amount.sum()
            if not spent.empty:
                fig=px.bar(spent,x="amount",y="wallet",orientation="h",labels={"amount":"Amount (IDR)","wallet":"Wallet"},color_discrete_sequence=["#c9ad70"])
                st.plotly_chart(chart_layout(fig,310),use_container_width=True,config={"displayModeBar":False})
            else: st.caption("No expenses in this period.")
    else: st.info("No transactions match this date range.")
