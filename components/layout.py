import streamlit as st
from auth.login import logout

NAV_GROUPS = {
    "WORKSPACE": ["Overview", "Transactions", "Wallets", "Analytics", "Financial intelligence"],
    "PLANNING": ["Budgets", "Savings goals", "Recurring"],
    "BALANCE SHEET": ["Assets & liabilities", "Reconciliation"],
    "SYSTEM": ["Settings"],
}


def inject_styles():
    try:
        with open("assets/styles.css", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except OSError:
        pass


def render_sidebar():
    current = st.session_state.get("workspace_page", "Overview")
    with st.sidebar:
        st.markdown('<div class="side-brand">VIREMONT <span>◈</span></div><div class="side-status">PERSONAL FINANCE WORKSPACE</div>', unsafe_allow_html=True)
        st.markdown('<div class="side-divider"></div>', unsafe_allow_html=True)
        for group, pages in NAV_GROUPS.items():
            st.markdown(f'<div class="nav-group-label">{group}</div>', unsafe_allow_html=True)
            for page in pages:
                icon = {"Overview":"◫", "Transactions":"↔", "Wallets":"▣", "Analytics":"▥", "Budgets":"◎", "Savings goals":"◇", "Settings":"⚙", "Financial intelligence":"✧", "Recurring":"↻", "Assets & liabilities":"▤", "Reconciliation":"✓"}.get(page, "·")
                if st.button(f"{icon}   {page}", key=f"nav_{page}", use_container_width=True, type="primary" if current == page else "secondary"):
                    st.session_state.workspace_page = page
                    st.rerun()
        st.markdown('<div class="sidebar-spacer"></div><div class="side-divider"></div>', unsafe_allow_html=True)
        st.markdown(f'<div class="account-label">SIGNED IN AS</div><div class="account-name">{st.session_state.get("username", "owner")}</div>', unsafe_allow_html=True)
        if st.button("↪   Sign out", key="sidebar_signout", use_container_width=True, type="secondary"):
            logout()
    return st.session_state.get("workspace_page", "Overview")


def page_header(title, subtitle, eyebrow="YOUR FINANCES"):
    st.markdown(f'<div class="page-kicker">{eyebrow}</div><div class="page-title">{title}</div><div class="page-subtitle">{subtitle}</div>', unsafe_allow_html=True)


def section_header(title, subtitle=None):
    st.markdown(f'<div class="section-heading">{title}</div>' + (f'<div class="section-caption">{subtitle}</div>' if subtitle else ''), unsafe_allow_html=True)


def money(value):
    try:
        return f"Rp{float(value or 0):,.0f}".replace(",", ".")
    except (TypeError, ValueError):
        return "Rp0"


def metric_card(label, value, hint="", icon="◈"):
    st.markdown(f'<div class="metric-card"><div class="metric-top"><span>{label}</span><span class="metric-icon">{icon}</span></div><div class="metric-value">{value}</div><div class="metric-hint">{hint}</div></div>', unsafe_allow_html=True)


def chart_layout(fig, height=320):
    fig.update_layout(
        template="plotly_dark", height=height, paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", font=dict(family="DM Sans", color="#dbe3ed", size=12),
        margin=dict(l=8, r=8, t=24, b=8), legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        xaxis=dict(showgrid=False, zeroline=False), yaxis=dict(gridcolor="rgba(148,163,184,.12)", zeroline=False),
    )
    return fig
