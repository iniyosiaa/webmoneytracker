import streamlit as st
from datetime import date


def money(value):
    return f"Rp{float(value or 0):,.0f}".replace(",", ".")


def render_goals(service):
    st.title("Savings goals")
    st.caption("Plan, track, and maintain your savings targets.")

    with st.expander("＋ Create saving goal", expanded=False):
        with st.form("goal_create_form", clear_on_submit=True):
            name = st.text_input("Goal name", max_chars=100)
            target = st.number_input("Target amount (IDR)", min_value=1, step=10000)
            deadline = st.date_input("Target date", value=date.today())
            if st.form_submit_button("Create goal", use_container_width=True):
                try:
                    service.add_goal(name, target, deadline.isoformat(), st.session_state.username)
                    st.success("Goal created.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

    goals = service.repo.records("Goals")
    active_goals = [g for g in goals if str(g.get("status", "active")).lower() not in ("deleted", "archived")]
    if not active_goals:
        st.info("No active savings goals yet.")
        return

    for goal in active_goals:
        gid = str(goal.get("goal_id", ""))
        target = float(goal.get("target_amount") or 0)
        saved = float(goal.get("saved_amount") or 0)
        status = str(goal.get("status", "active")).lower()
        with st.container(border=True):
            head_l, head_r = st.columns([4, 1])
            with head_l:
                st.subheader(str(goal.get("name", "Untitled goal")))
                st.caption(f"{status.title()} · Deadline: {goal.get('deadline') or '—'}")
            with head_r:
                st.metric("Progress", f"{(saved / target * 100):.1f}%" if target else "—")
            st.progress(min(saved / target, 1.0) if target else 0.0)
            st.write(f"**{money(saved)}** saved of **{money(target)}**")
            if status != "completed":
                with st.form(f"contribute_{gid}"):
                    contribution = st.number_input("Add contribution (IDR)", min_value=1, step=10000, key=f"amount_{gid}")
                    if st.form_submit_button("Add contribution"):
                        try:
                            service.contribute_to_goal(gid, contribution, st.session_state.username)
                            st.success("Contribution recorded.")
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc))

            with st.expander("Manage goal"):
                with st.form(f"edit_goal_{gid}"):
                    new_name = st.text_input("Goal name", value=str(goal.get("name", "")), max_chars=100)
                    new_target = st.number_input("Target amount (IDR)", min_value=1, value=max(1, int(target)), step=10000)
                    try:
                        default_date = date.fromisoformat(str(goal.get("deadline", "")))
                    except ValueError:
                        default_date = date.today()
                    new_deadline = st.date_input("Target date", value=default_date, key=f"deadline_{gid}")
                    if st.form_submit_button("Save changes"):
                        try:
                            service.edit_goal(gid, new_name, new_target, new_deadline.isoformat(), st.session_state.username)
                            st.success("Goal updated.")
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc))
                st.warning("Deleting a goal archives it. Its history remains available in Google Sheets and can be audited.")
                if st.button("Archive goal", key=f"archive_{gid}", type="secondary"):
                    st.session_state[f"confirm_archive_{gid}"] = True
                if st.session_state.get(f"confirm_archive_{gid}"):
                    st.error(f"Archive “{goal.get('name', 'this goal')}”? This removes it from active goals but preserves its record.")
                    c1, c2 = st.columns(2)
                    if c1.button("Yes, archive", key=f"yes_archive_{gid}", type="primary"):
                        try:
                            service.delete_goal(gid, st.session_state.username)
                            st.session_state.pop(f"confirm_archive_{gid}", None)
                            st.success("Goal archived.")
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc))
                    if c2.button("Cancel", key=f"no_archive_{gid}"):
                        st.session_state.pop(f"confirm_archive_{gid}", None)
                        st.rerun()
