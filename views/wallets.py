import streamlit as st
from components.layout import page_header, section_header, metric_card, money


def render_wallets(service):
    page_header("Wallets", "Manage every cash and digital payment account in one place.")
    balances = service.balances(); total = sum(balances.values())
    c1,c2 = st.columns([1.4,1])
    with c1: metric_card("TOTAL AVAILABLE", money(total), "Combined balance across active wallets", "◈")
    with c2: metric_card("ACTIVE WALLETS", str(len(balances)), "Accounts currently included in your balance", "▣")
    section_header("All wallets", "Balances update from your transaction ledger")
    items = list(balances.items())
    if items:
        for start in range(0,len(items),3):
            cols=st.columns(3,gap="medium")
            for col,(name,value) in zip(cols,items[start:start+3]):
                with col:
                    st.markdown(f'<div class="wallet-card"><div class="wallet-name">{name}</div><div class="wallet-amount">{money(value)}</div><div class="metric-hint">Available balance</div></div>',unsafe_allow_html=True)
    else: st.info("No active wallets found.")
    st.divider(); section_header("Wallet management", "Add accounts or review the wallet register")
    with st.expander("＋ Add a wallet", expanded=False):
        with st.form("new_wallet",clear_on_submit=True):
            name=st.text_input("Wallet name",placeholder="e.g. Bank BCA")
            opening=st.number_input("Opening balance (IDR)",min_value=0,step=10000)
            if st.form_submit_button("Create wallet",use_container_width=True):
                try: service.add_wallet(name,opening,st.session_state.username); st.success("Wallet created."); st.rerun()
                except Exception as exc: st.error(str(exc))
    records=service.repo.records("Wallets")
    if records:
        view=[{"Wallet":r.get("name",""),"Opening balance":money(r.get("opening_balance",0)),"Status":"Active" if str(r.get("is_active","TRUE")).upper() not in ("FALSE","0") else "Archived"} for r in records]
        st.dataframe(view,use_container_width=True,hide_index=True)
