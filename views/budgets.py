import streamlit as st
from datetime import date, datetime
import calendar
from zoneinfo import ZoneInfo
from components.layout import page_header, section_header, money


def render_budgets(service):
    page_header("Budgets", "Set category limits and keep spending within plan.")
    month=datetime.now(ZoneInfo("Asia/Jakarta")).date().strftime("%Y-%m")
    categories=[r["name"] for r in service.repo.records("Categories") if str(r.get("kind",""))=="expense" and str(r.get("is_active","TRUE")).upper() not in ("FALSE","0")]
    with st.expander("＋ Create a budget",expanded=False):
        with st.form("budget_form",clear_on_submit=True):
            selected_month=st.text_input("Month (YYYY-MM)",value=month)
            category=st.selectbox("Category",categories) if categories else st.text_input("Category")
            limit=st.number_input("Budget limit (IDR)",min_value=1,step=10000)
            if st.form_submit_button("Save budget",use_container_width=True):
                try: service.add_budget(selected_month.strip(),category,limit,st.session_state.username); st.success("Budget saved."); st.rerun()
                except Exception as exc: st.error(str(exc))
    rows=service.repo.records("Budgets"); df=service.dataframe()
    active=[r for r in rows if str(r.get("is_active","TRUE")).upper() not in ("FALSE","0")]
    if not active: st.info("No active budgets configured. Create one to start tracking spending."); return
    section_header("Budget overview", "Actual expenses compared with your planned limits")
    for i,b in enumerate(active):
        category=str(b.get("category","")); period=str(b.get("month","")); limit=float(b.get("limit_amount") or 0); spent=0
        if not df.empty:
            mask=(df.type=="expense")&(df.category==category)&(df.timestamp.dt.strftime("%Y-%m")==period)
            spent=float(df.loc[mask,"amount"].sum())
        ratio=spent/limit if limit else 0; remaining=limit-spent
        today_local=datetime.now(ZoneInfo("Asia/Jakarta")).date()
        if period == today_local.strftime("%Y-%m"):
            days_elapsed=max(1,today_local.day)
            days_total=calendar.monthrange(today_local.year,today_local.month)[1]
            projected=spent/days_elapsed*days_total
        else:
            projected=spent
        with st.container(border=True):
            left,right=st.columns([3,1])
            with left: st.markdown(f"### {category}"); st.caption(f"{period} · {money(remaining)} remaining" if remaining>=0 else f"{period} · {money(abs(remaining))} over budget")
            with right: st.metric("Used",f"{ratio*100:.1f}%")
            st.progress(min(ratio,1.0))
            st.caption(f"Spent {money(spent)} of {money(limit)}")
            if period == today_local.strftime("%Y-%m"):
                st.caption(f"Simple month-end pace estimate: {money(projected)}")
                if projected > limit and ratio < 1:
                    st.warning("At the current pace, this budget may be exceeded by month-end.")
            if ratio>=1: st.error("Budget exceeded.")
            elif ratio>=.85: st.warning("You have used at least 85% of this budget.")
            elif ratio>=.7: st.info("You have used at least 70% of this budget.")
            with st.expander("Manage budget"):
                with st.form(f"edit_budget_{i}"):
                    new_limit=st.number_input("New limit (IDR)",min_value=1,value=max(1,int(limit)),step=10000,key=f"budget_limit_{i}")
                    if st.form_submit_button("Update limit"):
                        try: service.edit_budget(str(b.get("budget_id","")),new_limit,st.session_state.username); st.success("Budget updated."); st.rerun()
                        except Exception as exc: st.error(str(exc))
                if st.button("Archive budget",key=f"archive_budget_{i}",type="secondary"):
                    st.session_state[f"confirm_budget_{i}"]=True
                if st.session_state.get(f"confirm_budget_{i}"):
                    st.warning("Archive this budget? Historical spending is not affected.")
                    x,y=st.columns(2)
                    if x.button("Confirm archive",key=f"confirm_budget_yes_{i}"):
                        try: service.archive_budget(str(b.get("budget_id","")),st.session_state.username); st.rerun()
                        except Exception as exc: st.error(str(exc))
                    if y.button("Cancel",key=f"confirm_budget_no_{i}",type="secondary"):
                        st.session_state.pop(f"confirm_budget_{i}",None); st.rerun()
