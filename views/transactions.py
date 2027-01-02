import streamlit as st
from components.layout import page_header, section_header, money


def render_transactions(service):
    page_header("Transactions", "Record, review, and maintain your financial activity.")
    wallets=[w["name"] for w in service.wallets()]
    if not wallets: st.warning("Create a wallet before recording transactions."); return
    section_header("New transaction", "Add income, expense, or a transfer between your wallets")
    with st.container(border=True):
        typ=st.radio("Transaction type",["expense","income","transfer"],horizontal=True,format_func=lambda x:{"expense":"Expense","income":"Income","transfer":"Transfer"}[x],key="new_tx_type")
        with st.form("add_transaction",clear_on_submit=True):
            a,b=st.columns(2)
            with a: wallet=st.selectbox("Wallet" if typ!="transfer" else "From wallet",wallets)
            with b:
                destinations=[w for w in wallets if w!=wallet]
                to_wallet=st.selectbox("To wallet",destinations) if typ=="transfer" and destinations else ""
                if typ!="transfer": to_wallet=""
            c,d=st.columns(2)
            with c: amount=st.number_input("Amount (IDR)",min_value=0,step=10000)
            with d:
                cats=[r["name"] for r in service.repo.records("Categories") if str(r.get("kind",""))==typ and str(r.get("is_active","TRUE")).upper() not in ("FALSE","0")]
                category=st.selectbox("Category",cats) if typ!="transfer" and cats else ("Transfer" if typ=="transfer" else "Uncategorized")
            description=st.text_input("Description / note",max_chars=180,placeholder="Add a short note (optional)")
            submitted=st.form_submit_button("Save transaction",use_container_width=True)
            if submitted:
                try: service.add_transaction(typ,wallet,amount,category,description,to_wallet,st.session_state.username); st.success("Transaction saved successfully."); st.rerun()
                except Exception as exc: st.error(str(exc))
    st.divider(); section_header("Transaction history", "Search and filter your ledger")
    df=service.dataframe()
    if df.empty: st.info("No transaction history yet."); return
    f1,f2,f3=st.columns([1,1.5,1])
    with f1: types=st.multiselect("Type",sorted(df.type.dropna().unique().tolist()))
    with f2: search=st.text_input("Search",placeholder="Description, category, wallet…")
    with f3: wallet_filter=st.selectbox("Wallet",["All wallets"]+wallets)
    date_col1,date_col2=st.columns(2)
    valid_dates=df.timestamp.dropna()
    with date_col1: date_from=st.date_input("From date", value=valid_dates.min().date() if not valid_dates.empty else __import__('datetime').date.today(), key="tx_from")
    with date_col2: date_to=st.date_input("To date", value=valid_dates.max().date() if not valid_dates.empty else __import__('datetime').date.today(), key="tx_to")
    filtered=df.copy()
    if types: filtered=filtered[filtered.type.isin(types)]
    if wallet_filter!="All wallets": filtered=filtered[(filtered.wallet==wallet_filter)|(filtered.to_wallet==wallet_filter)]
    if search: filtered=filtered[filtered.astype(str).apply(lambda col:col.str.contains(search,case=False,na=False)).any(axis=1)]
    if date_from > date_to:
        st.error("From date must not be after To date."); return
    filtered=filtered[filtered.timestamp.notna() & (filtered.timestamp.dt.date >= date_from) & (filtered.timestamp.dt.date <= date_to)]
    st.caption(f"Showing {len(filtered)} of {len(df)} active transactions")
    display=filtered.sort_values("timestamp",ascending=False).copy()
    page_size=25
    pages=max(1,(len(display)+page_size-1)//page_size)
    page_no=st.number_input("Page",min_value=1,max_value=pages,value=1,step=1,key="tx_page")
    display=display.iloc[(int(page_no)-1)*page_size:int(page_no)*page_size]
    display["timestamp"]=display.timestamp.dt.strftime("%d %b %Y · %H:%M")
    display["amount"]=display.amount.map(money)
    display=display.rename(columns={"timestamp":"Date","type":"Type","wallet":"Wallet","to_wallet":"To wallet","amount":"Amount","category":"Category","description":"Description","id":"Transaction ID"})
    st.dataframe(display[["Date","Type","Wallet","To wallet","Amount","Category","Description","Transaction ID"]],use_container_width=True,hide_index=True)

    active=filtered[filtered.status.astype(str).str.lower()!="void"] if "status" in filtered.columns else filtered
    st.divider(); section_header("Manage a transaction", "Edit a valid entry or review a void action")
    if active.empty: st.caption("No active transactions match the current filters."); return
    ids=active.id.astype(str).tolist()
    selected=st.selectbox("Select transaction",ids,format_func=lambda x:f"{x[:8]}…",key="manage_tx_select")
    item=active[active.id.astype(str)==selected].iloc[0]
    with st.expander("Edit selected transaction",expanded=False):
        with st.form("edit_transaction_form"):
            idx=["expense","income","transfer"].index(str(item.type)) if str(item.type) in ["expense","income","transfer"] else 0
            new_type=st.selectbox("Type",["expense","income","transfer"],index=idx)
            new_wallet=st.selectbox("Wallet / source",wallets,index=wallets.index(item.wallet) if item.wallet in wallets else 0)
            dest=[w for w in wallets if w!=new_wallet]
            new_to=st.selectbox("Destination wallet",dest) if new_type=="transfer" and dest else ""
            new_amount=st.number_input("Amount (IDR)",min_value=1,value=max(1,int(float(item.amount))),step=10000)
            new_category=st.text_input("Category",value=str(item.get("category","")))
            new_description=st.text_input("Description",value=str(item.get("description","")))
            if st.form_submit_button("Save changes",use_container_width=True):
                try: service.edit_transaction(selected,new_type,new_wallet,new_amount,new_category,new_description,new_to,st.session_state.username); st.success("Transaction updated."); st.rerun()
                except Exception as exc: st.error(str(exc))
    with st.expander("Void selected transaction",expanded=False):
        st.warning(f"You are reviewing {str(item.type).title()} · {money(item.amount)} · {item.wallet} · {item.get('description','') or 'No description'}. Voiding excludes it from calculated balances but preserves the original record.")
        confirm=st.checkbox("I have checked the transaction and want to void it.",key=f"confirm_void_{selected}")
        if st.button("Confirm void transaction",disabled=not confirm,type="primary",key="void_confirm_button"):
            try: service.void_transaction(selected,st.session_state.username); st.success("Transaction voided; its original record was preserved."); st.rerun()
            except Exception as exc: st.error(str(exc))
