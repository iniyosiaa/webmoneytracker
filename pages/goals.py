import streamlit as st
from datetime import date

def render_goals(service):
    st.title("Saving goals")
    with st.expander("＋ Create saving goal"):
        with st.form("goal_form", clear_on_submit=True):
            name = st.text_input("Goal name")
            target = st.number_input("Target amount (IDR)", min_value=0, step=10000)
            deadline = st.date_input("Target date", value=date.today())
            if st.form_submit_button("Create goal"):
                try:
                    service.add_goal(name, target, deadline.isoformat(), st.session_state.username)
                    st.success("Goal created.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
    goals = service.repo.records("Goals")
    if not goals:
        st.info("No saving goals yet.")
        return
    for goal in goals:
        target = float(goal.get("target_amount") or 0)
        saved = float(goal.get("saved_amount") or 0)
        st.write(f"**{goal['name']}**")
        st.progress(min(saved / target, 1.0) if target else 0)
        st.caption(f"Rp{saved:,.0f} / Rp{target:,.0f} · Deadline: {goal.get('deadline','—')}".replace(",", "."))
        with st.form(f"contribute_{goal['goal_id']}"):
            contribution = st.number_input("Add contribution (IDR)", min_value=0, step=10000, key=f"amount_{goal['goal_id']}")
            if st.form_submit_button("Add contribution"):
                try:
                    service.contribute_to_goal(str(goal["goal_id"]), contribution, st.session_state.username)
                    st.success("Goal contribution recorded.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
