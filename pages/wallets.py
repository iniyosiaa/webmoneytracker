import streamlit as st

def render_wallets(service):
    st.title("Wallets")
    st.caption("Manage your cash and digital payment accounts.")
    balances = service.balances()
    for name, balance in balances.items():
        st.metric(name, f"Rp{balance:,.0f}".replace(",", "."))
    with st.expander("Add wallet"):
        with st.form("new_wallet", clear_on_submit=True):
            name = st.text_input("Wallet name")
            opening = st.number_input("Opening balance (IDR)", min_value=0, step=1000)
            if st.form_submit_button("Create wallet"):
                try:
                    service.add_wallet(name, opening, st.session_state.username)
                    st.success("Wallet created.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
