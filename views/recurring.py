import streamlit as st
from datetime import date, datetime
from zoneinfo import ZoneInfo
from components.layout import page_header, section_header, money


def render_recurring(service):
    page_header("Recurring transactions", "Automate predictable entries without losing control of your ledger.")
    wallets = [w["name"] for w in service.wallets()]
    if not wallets:
        st.warning("Create a wallet before adding a recurring schedule.")
        return
    with st.expander("＋ Create recurring schedule", expanded=False):
        typ = st.selectbox("Type", ["expense", "income", "transfer"], format_func=str.title, key="rec_type")
        with st.form("recurring_create", clear_on_submit=True):
            a, b = st.columns(2)
            with a:
                wallet = st.selectbox("Wallet / source", wallets)
                frequency = st.selectbox("Frequency", ["monthly", "weekly"], format_func=str.title)
            with b:
                to_wallet = st.selectbox("Destination", [w for w in wallets if w != wallet]) if typ == "transfer" and len(wallets) > 1 else ""
                amount = st.number_input("Amount (IDR)", min_value=1, step=10000)
            category = st.text_input("Category", value="Transfer" if typ == "transfer" else "")
            description = st.text_input("Description", max_chars=180)
            next_run = st.date_input("Next run date", value=datetime.now(ZoneInfo("Asia/Jakarta")).date())
            if st.form_submit_button("Save schedule", use_container_width=True):
                try:
                    service.add_recurring(typ, wallet, amount, category, description, frequency, next_run.isoformat(), to_wallet, st.session_state.username)
                    st.success("Recurring schedule saved.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
    st.divider()
    section_header("Due schedules", "Processing creates a normal ledger transaction with an idempotency reference.")
    if st.button("Process due schedules", type="primary"):
        try:
            created = service.process_due_recurring(st.session_state.username)
            st.success(f"Processed. {len(created)} transaction(s) created.")
            st.rerun()
        except Exception as exc:
            st.error(str(exc))
    records = service.repo.records("RecurringTransactions")
    active = [r for r in records if str(r.get("status", "active")).lower() == "active"]
    if not active:
        st.info("No active recurring schedules yet.")
        return
    for r in active:
        with st.container(border=True):
            c1, c2, c3 = st.columns([2, 1, 1])
            c1.markdown(f"**{str(r.get('description') or r.get('category') or 'Recurring entry')}**")
            c1.caption(f"{str(r.get('type','')).title()} · {r.get('wallet','')} → {r.get('to_wallet','') or '—'}")
            c2.metric("Amount", money(r.get("amount", 0)))
            c3.caption(f"{str(r.get('frequency','')).title()} · Next {r.get('next_run','—')}")
            if st.button("Archive schedule", key=f"archive_rec_{r.get('recurring_id')}", type="secondary"):
                st.session_state[f"confirm_rec_{r.get('recurring_id')}"] = True
            if st.session_state.get(f"confirm_rec_{r.get('recurring_id')}"):
                st.warning("Archive this schedule? Previously created transactions will remain unchanged.")
                x, y = st.columns(2)
                if x.button("Confirm archive", key=f"yes_rec_{r.get('recurring_id')}"):
                    service.archive_recurring(r.get("recurring_id"), st.session_state.username)
                    st.session_state.pop(f"confirm_rec_{r.get('recurring_id')}", None)
                    st.rerun()
                if y.button("Cancel", key=f"no_rec_{r.get('recurring_id')}"):
                    st.session_state.pop(f"confirm_rec_{r.get('recurring_id')}", None)
                    st.rerun()
