import streamlit as st
from datetime import date, datetime
from zoneinfo import ZoneInfo
from components.layout import page_header, section_header, metric_card, money


def render_assets(service):
    page_header("Assets & liabilities", "Track your broader financial position separately from wallet cash.")
    net = service.net_worth()
    a, b, c, d = st.columns(4)
    with a: metric_card("CASH & WALLETS", money(net["cash"]), "Ledger-derived balances", "◈")
    with b: metric_card("ASSETS", money(net["assets"]), "Active recorded assets", "▣")
    with c: metric_card("LIABILITIES", money(net["liabilities"]), "Outstanding obligations", "↘")
    with d: metric_card("NET WORTH", money(net["net_worth"]), "Cash + assets − liabilities", "◇")
    left, right = st.columns(2, gap="large")
    with left:
        section_header("Add asset")
        with st.form("asset_form", clear_on_submit=True):
            name = st.text_input("Asset name", placeholder="Savings deposit, laptop, etc.")
            category = st.selectbox("Category", ["Cash equivalent", "Electronics", "Property", "Receivable", "Other"])
            value = st.number_input("Estimated current value (IDR)", min_value=0, step=100000)
            acquired = st.date_input("Acquired date", value=datetime.now(ZoneInfo("Asia/Jakarta")).date())
            notes = st.text_input("Notes")
            if st.form_submit_button("Add asset", use_container_width=True):
                try:
                    service.add_asset(name, category, value, acquired.isoformat(), notes, st.session_state.username)
                    st.success("Asset added."); st.rerun()
                except Exception as exc: st.error(str(exc))
    with right:
        section_header("Add liability")
        with st.form("liability_form", clear_on_submit=True):
            name = st.text_input("Liability name", placeholder="Amount owed, installment, etc.")
            category = st.selectbox("Liability category", ["Personal debt", "Installment", "Payable", "Other"])
            amount = st.number_input("Outstanding amount (IDR)", min_value=0, step=100000)
            due = st.date_input("Due date", value=datetime.now(ZoneInfo("Asia/Jakarta")).date(), key="liability_due")
            notes = st.text_input("Notes", key="liability_notes")
            if st.form_submit_button("Add liability", use_container_width=True):
                try:
                    service.add_liability(name, category, amount, due.isoformat(), notes, st.session_state.username)
                    st.success("Liability added."); st.rerun()
                except Exception as exc: st.error(str(exc))
    st.divider()
    l, r = st.columns(2, gap="large")
    with l:
        section_header("Asset register")
        rows = [x for x in service.repo.records("Assets") if str(x.get("is_active", "TRUE")).upper() not in ("FALSE", "0")]
        if rows:
            for item in rows:
                x, y = st.columns([3, 1]); x.markdown(f"**{item.get('name','')}**"); x.caption(item.get("category", "")); y.write(money(item.get("current_value", 0)))
                with st.expander("Edit asset"):
                    with st.form(f"edit_asset_{item.get('asset_id')}"):
                        new_name=st.text_input("Name", value=str(item.get("name", "")), key=f"asset_name_{item.get('asset_id')}")
                        new_category=st.text_input("Category", value=str(item.get("category", "")), key=f"asset_cat_{item.get('asset_id')}")
                        new_value=st.number_input("Current value", min_value=0, value=max(0, int(float(item.get("current_value") or 0))), step=100000, key=f"asset_val_{item.get('asset_id')}")
                        new_notes=st.text_input("Notes", value=str(item.get("notes", "")), key=f"asset_notes_{item.get('asset_id')}")
                        if st.form_submit_button("Save asset"):
                            service.edit_asset(item.get("asset_id"), new_name, new_category, new_value, item.get("acquired_date", ""), new_notes, st.session_state.username); st.rerun()
                if st.button("Archive", key=f"asset_archive_{item.get('asset_id')}", type="secondary"):
                    service.archive_record("Assets", "asset_id", item.get("asset_id"), st.session_state.username); st.rerun()
        else: st.info("No assets recorded.")
    with r:
        section_header("Liability register")
        rows = [x for x in service.repo.records("Liabilities") if str(x.get("is_active", "TRUE")).upper() not in ("FALSE", "0")]
        if rows:
            for item in rows:
                x, y = st.columns([3, 1]); x.markdown(f"**{item.get('name','')}**"); x.caption(f"{item.get('category','')} · Due {item.get('due_date','—')}"); y.write(money(item.get("outstanding_amount", 0)))
                with st.expander("Edit liability"):
                    with st.form(f"edit_liability_{item.get('liability_id')}"):
                        new_name=st.text_input("Name", value=str(item.get("name", "")), key=f"liab_name_{item.get('liability_id')}")
                        new_category=st.text_input("Category", value=str(item.get("category", "")), key=f"liab_cat_{item.get('liability_id')}")
                        new_value=st.number_input("Outstanding amount", min_value=0, value=max(0, int(float(item.get("outstanding_amount") or 0))), step=100000, key=f"liab_val_{item.get('liability_id')}")
                        new_notes=st.text_input("Notes", value=str(item.get("notes", "")), key=f"liab_notes_{item.get('liability_id')}")
                        if st.form_submit_button("Save liability"):
                            service.edit_liability(item.get("liability_id"), new_name, new_category, new_value, item.get("due_date", ""), new_notes, st.session_state.username); st.rerun()
                if st.button("Archive", key=f"liability_archive_{item.get('liability_id')}", type="secondary"):
                    service.archive_record("Liabilities", "liability_id", item.get("liability_id"), st.session_state.username); st.rerun()
        else: st.info("No liabilities recorded.")
    st.caption("Asset values are manually maintained estimates. Do not add a wallet balance again as an asset, or net worth will be double-counted.")
