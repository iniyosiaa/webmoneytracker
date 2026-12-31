import streamlit as st
from components.layout import page_header, money


def render_wallets(service):
    page_header("Wallets", "Manage your cash and digital payment accounts.")
    wallet_items = list(service.balances().items())
    if not wallet_items:
        st.info("No wallets yet. Add your first wallet below.")
    else:
        # Three-column grid mirrors the Overview wallet layout.
        for offset in range(0, len(wallet_items), 3):
            columns = st.columns(3, gap="medium")
            for column, (name, balance) in zip(columns, wallet_items[offset:offset + 3]):
                with column:
                    st.markdown(
                        f"""<div class="wallet-card wallet-card-grid">
                        <div class="wallet-name">{name}</div>
                        <div class="wallet-amount">{money(balance)}</div>
                        <div class="metric-hint">Available balance</div>
                        </div>""",
                        unsafe_allow_html=True,
                    )
    st.markdown("### Wallet management")
    with st.expander("＋ Add wallet", expanded=False):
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
