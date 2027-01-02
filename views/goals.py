import streamlit as st
from datetime import date, datetime
from zoneinfo import ZoneInfo
from components.layout import page_header, section_header, money


def render_goals(service):
    page_header("Savings goals", "Turn savings plans into measurable progress.")
    with st.expander("＋ Create a savings goal",expanded=False):
        with st.form("goal_create_form",clear_on_submit=True):
            name=st.text_input("Goal name",max_chars=100,placeholder="e.g. New laptop")
            target=st.number_input("Target amount (IDR)",min_value=1,step=100000)
            deadline=st.date_input("Target date",value=datetime.now(ZoneInfo("Asia/Jakarta")).date())
            if st.form_submit_button("Create goal",use_container_width=True):
                try: service.add_goal(name,target,deadline.isoformat(),st.session_state.username); st.success("Goal created."); st.rerun()
                except Exception as exc: st.error(str(exc))
    goals=service.repo.records("Goals")
    active=[g for g in goals if str(g.get("status","active")).lower() not in ("deleted","archived")]
    completed=sum(1 for g in active if str(g.get("status","")).lower()=="completed")
    total_saved=sum(float(g.get("saved_amount") or 0) for g in active)
    a,b=st.columns(2)
    with a: st.metric("Active goals",len(active))
    with b: st.metric("Total saved toward goals",money(total_saved))
    section_header("Your goals", "Progress and management for each active target")
    if not active: st.info("No active savings goals yet. Create your first goal above."); return
    for goal in active:
        gid=str(goal.get("goal_id","")); target=float(goal.get("target_amount") or 0); saved=float(goal.get("saved_amount") or 0); pct=min(saved/target,1) if target else 0
        with st.container(border=True):
            h1,h2=st.columns([3,1])
            with h1: st.markdown(f"### {goal.get('name','Untitled goal')}"); st.caption(f"Deadline · {goal.get('deadline') or 'Not set'} · {str(goal.get('status','active')).title()}")
            with h2: st.metric("Progress",f"{pct*100:.1f}%")
            st.progress(pct); st.caption(f"{money(saved)} saved of {money(target)}")
            st.caption("Goal contributions track progress only; they do not move money between wallets. Record a separate expense/transfer if funds actually move.")
            contributions = [x for x in service.repo.records("GoalContributions") if str(x.get("goal_id")) == gid]
            if contributions:
                with st.expander(f"Contribution history · {len(contributions)} entries"):
                    import pandas as pd
                    history = pd.DataFrame(contributions[::-1])
                    if "amount" in history: history["amount"] = history["amount"].map(money)
                    st.dataframe(history, use_container_width=True, hide_index=True)
            if str(goal.get("status","active")).lower()!="completed":
                with st.form(f"contribute_{gid}"):
                    amount=st.number_input("Add contribution (IDR)",min_value=1,step=10000,key=f"contribution_{gid}")
                    if st.form_submit_button("Record contribution"):
                        try: service.contribute_to_goal(gid,amount,st.session_state.username); st.success("Contribution recorded."); st.rerun()
                        except Exception as exc: st.error(str(exc))
            with st.expander("Edit or archive goal"):
                with st.form(f"edit_goal_{gid}"):
                    new_name=st.text_input("Goal name",value=str(goal.get("name","")),key=f"goal_name_{gid}")
                    new_target=st.number_input("Target amount",min_value=1,value=max(1,int(target)),step=10000,key=f"goal_target_{gid}")
                    try: default_date=date.fromisoformat(str(goal.get("deadline","")))
                    except ValueError: default_date=datetime.now(ZoneInfo("Asia/Jakarta")).date()
                    new_deadline=st.date_input("Deadline",value=default_date,key=f"goal_deadline_{gid}")
                    if st.form_submit_button("Save goal changes"):
                        try: service.edit_goal(gid,new_name,new_target,new_deadline.isoformat(),st.session_state.username); st.success("Goal updated."); st.rerun()
                        except Exception as exc: st.error(str(exc))
                if st.button("Archive goal",key=f"archive_goal_{gid}",type="secondary"):
                    st.session_state[f"confirm_archive_{gid}"]=True
                if st.session_state.get(f"confirm_archive_{gid}"):
                    st.warning(f"Archive '{goal.get('name','this goal')}'? Its record and history will remain in the workbook.")
                    x,y=st.columns(2)
                    if x.button("Confirm archive",key=f"yes_archive_{gid}"):
                        try: service.delete_goal(gid,st.session_state.username); st.session_state.pop(f"confirm_archive_{gid}",None); st.rerun()
                        except Exception as exc: st.error(str(exc))
                    if y.button("Cancel",key=f"no_archive_{gid}",type="secondary"):
                        st.session_state.pop(f"confirm_archive_{gid}",None); st.rerun()
