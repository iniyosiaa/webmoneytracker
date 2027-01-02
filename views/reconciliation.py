import streamlit as st
import pandas as pd
from components.layout import page_header, section_header, money


def render_reconciliation(service):
    page_header("Reconciliation", "Compare your recorded wallet balances with real-world statements.")
    balances = service.balances()
    section_header("Wallet balance check", "Enter the balance shown by your bank or e-wallet app.")
    if not balances:
        st.info("No active wallets found."); return
    with st.form("reconcile_form"):
        wallet = st.selectbox("Wallet", list(balances))
        st.metric("VIREMONT ledger balance", money(balances[wallet]))
        actual = st.number_input("Actual statement balance (IDR)", min_value=0, step=10000)
        note = st.text_input("Note", placeholder="Optional reference or explanation")
        if st.form_submit_button("Save reconciliation", use_container_width=True):
            try:
                difference = service.reconcile_wallet(wallet, actual, note, st.session_state.username)
                if abs(difference) < 0.01: st.success("Balances match. Reconciliation saved.")
                else: st.warning(f"Reconciliation saved. Difference: {money(difference)}. Review missing or duplicated entries before adjusting the ledger.")
                st.rerun()
            except Exception as exc: st.error(str(exc))
    st.divider()
    section_header("Reconciliation history")
    rows = service.repo.records("Reconciliation")
    if rows: st.dataframe(pd.DataFrame(rows[::-1][:100]), use_container_width=True, hide_index=True)
    else: st.info("No reconciliation checks yet.")
    st.caption("A difference is recorded for review only. VIREMONT will not silently create an adjustment transaction.")
    st.divider()
    section_header("Data integrity scan", "Check transaction IDs, references, wallet links, amounts, and negative balances.")
    if st.button("Run integrity scan", type="primary"):
        issues = service.integrity_report()
        if issues:
            st.warning(f"Found {len(issues)} item(s) that need review.")
            for issue in issues: st.write(f"• {issue}")
        else:
            st.success("No structural ledger issues were detected.")
