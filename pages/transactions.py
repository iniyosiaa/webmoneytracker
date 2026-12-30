import streamlit as st
import pandas as pd
from datetime import date

def money(v):
    return f"Rp{v:,.0f}".replace(",", ".")

def render_transactions(service):
    st.title("Transactions")
    st.caption("Record income, expenses, and wallet transfers.")
    wallets = [w["name"] for w in service.wallets()]
    if not wallets:
        st.warning("No wallets found.")
        return
    with st.expander("＋ Add transaction", expanded=True):
        typ = st.selectbox("Transaction type", ["expense", "income", "transfer"], format_func=lambda x: {"expense":"Expense","income":"Income","transfer":"Transfer"}[x])
        with st.form("add_transaction", clear_on_submit=True):
            wallet = st.selectbox("Wallet" if typ != "transfer" else "From wallet", wallets)
            to_wallet = st.selectbox("To wallet", [w for w in wallets if w != wallet]) if typ == "transfer" and len(wallets) > 1 else ""
            amount = st.number_input("Amount (IDR)", min_value=0, step=1000)
            categories = [r["name"] for r in service.repo.records("Categories") if str(r.get("kind","")) == typ]
            category = st.selectbox("Category", categories) if typ != "transfer" and categories else ("Transfer" if typ == "transfer" else "")
            description = st.text_input("Description", max_chars=180)
            submitted = st.form_submit_button("Save transaction", use_container_width=True)
            if submitted:
                try:
                    service.add_transaction(typ, wallet, amount, category, description, to_wallet, st.session_state.username)
                    st.success("Transaction saved.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
    st.subheader("Transaction history")
    df = service.dataframe()
    if df.empty:
        st.info("No transaction history.")
        return
    f1, f2 = st.columns(2)
    types = f1.multiselect("Filter type", sorted(df["type"].dropna().unique().tolist()))
    search = f2.text_input("Search description/category")
    if types:
        df = df[df["type"].isin(types)]
    if search:
        df = df[df.astype(str).apply(lambda col: col.str.contains(search, case=False, na=False)).any(axis=1)]
    st.dataframe(df.sort_values("timestamp", ascending=False), use_container_width=True, hide_index=True)
    st.divider()
    st.subheader("Edit transaction")
    active = df[df["status"].astype(str).str.lower() != "void"] if "status" in df.columns else df
    if not active.empty:
        edit_id = st.selectbox("Transaction to edit", active["id"].astype(str).tolist(), key="edit_tx", format_func=lambda x: f"{x[:8]}…")
        current = active[active["id"].astype(str) == edit_id].iloc[0]
        with st.form("edit_transaction_form"):
            new_type = st.selectbox("Type", ["expense", "income", "transfer"], index=["expense", "income", "transfer"].index(str(current["type"])))
            new_wallet = st.selectbox("Wallet / source", wallets, index=wallets.index(current["wallet"]) if current["wallet"] in wallets else 0)
            destinations = [w for w in wallets if w != new_wallet]
            new_to = st.selectbox("Destination wallet", destinations) if new_type == "transfer" and destinations else ""
            new_amount = st.number_input("Amount", min_value=1, value=max(1, int(float(current["amount"]))), step=1000)
            new_category = st.text_input("Category", value=str(current.get("category", "")))
            new_description = st.text_input("Description", value=str(current.get("description", "")))
            if st.form_submit_button("Update transaction"):
                try:
                    service.edit_transaction(edit_id, new_type, new_wallet, new_amount, new_category, new_description, new_to, st.session_state.username)
                    st.success("Transaction updated.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
    st.divider()
    st.subheader("Void transaction")
    txids = df["id"].astype(str).tolist()
    if txids:
        selected = st.selectbox("Select transaction ID", txids, format_func=lambda x: f"{x[:8]}…")
        if st.button("Void selected transaction", type="secondary"):
            try:
                service.void_transaction(selected, st.session_state.username)
                st.success("Transaction voided.")
                st.rerun()
            except Exception as exc:
                st.error(str(exc))
