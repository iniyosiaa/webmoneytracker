import streamlit as st
from datetime import date

def render_budgets(service):
    st.title("Budgets")
    month = date.today().strftime("%Y-%m")
    categories = [r["name"] for r in service.repo.records("Categories") if str(r.get("kind","")) == "expense"]
    with st.expander("＋ Create budget"):
        with st.form("budget_form", clear_on_submit=True):
            selected_month = st.text_input("Month (YYYY-MM)", value=month)
            category = st.selectbox("Category", categories) if categories else st.text_input("Category")
            limit_amount = st.number_input("Budget limit (IDR)", min_value=0, step=10000)
            if st.form_submit_button("Save budget"):
                try:
                    service.add_budget(selected_month, category, limit_amount, st.session_state.username)
                    st.success("Budget saved.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
    rows = service.repo.records("Budgets")
    if not rows:
        st.info("No budgets configured.")
        return
    df = service.dataframe()
    for budget in rows:
        if str(budget.get("is_active", "TRUE")).upper() == "FALSE":
            continue
        spent = 0
        if not df.empty:
            mask = (df["type"] == "expense") & (df["category"] == budget["category"]) & (df["timestamp"].dt.strftime("%Y-%m") == str(budget["month"]))
            spent = float(df.loc[mask, "amount"].sum())
        limit = float(budget["limit_amount"] or 0)
        st.write(f"**{budget['category']} · {budget['month']}**")
        st.progress(min(spent / limit, 1.0) if limit else 0)
        st.caption(f"Spent Rp{spent:,.0f} of Rp{limit:,.0f}".replace(",", "."))
