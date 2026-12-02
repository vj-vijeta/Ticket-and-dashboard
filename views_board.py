"""
Ei Workspace — Home Command Center & Ajwine Agile Board Suite.
"""
from datetime import datetime

import pandas as pd
import streamlit as st

from components import (
    render_kpi_row,
    render_page_header,
    render_story_point_help_box,
    render_ticket_card,
    render_workflow_diagram_svg,
)
from config import (
    AJWINE_ISSUE_TYPES,
    AJWINE_PRIORITIES,
    AJWINE_STATUSES,
    DEFAULT_EPICS,
    DEFAULT_SPRINTS,
    STATUS_META,
    STORY_POINT_HELP_TEXT,
    TEAMS_LIST,
    TICKET_JSON,
)
from storage import get_actor_name, save_data, search_tickets_engine


def render_home_overview(tickets, users, directory, on_open_apps=None):
    """Clean Executive & Personal Workspace Overview (Landing Screen)."""
    u_auth = st.session_state.get("user_auth")
    if isinstance(u_auth, dict) and u_auth.get("name"):
        title = f"Welcome back, {u_auth['name']}"
        subtitle = f"{u_auth.get('role', 'Team Member')} · {u_auth.get('department', 'Ei Workspace')} · {u_auth.get('team', '')}"
        badge = "Signed In"
    else:
        title = "Ei Ajwine Workspace"
        subtitle = "Unified ticketing, agile delivery, request tracking, and team operations."
        badge = "Live Workspace"

    render_page_header(title, subtitle, badge_text=badge)

    # Top Quick Action Strip
    qa1, qa2, qa3, qa4 = st.columns(4)
    with qa1:
        if st.button("+ New Request / Issue", type="primary", use_container_width=True, key="home_act_create"):
            st.session_state.active_page = "Create Request"
            st.rerun()
    with qa2:
        if st.button("Open Agile Board", use_container_width=True, key="home_act_board"):
            st.session_state.active_page = "Agile Board"
            st.rerun()
    with qa3:
        if st.button("Track a Request", use_container_width=True, key="home_act_track"):
            st.session_state.active_page = "Track Request"
            st.rerun()
    with qa4:
        if st.button(f"Ei Apps & Guides ({len(directory)}) ↗", use_container_width=True, key="home_act_apps"):
            if on_open_apps:
                on_open_apps()

    st.write("")

    # Workspace KPIs
    active_tickets = [t for t in tickets if t.get("status") != "Done"]
    in_prog = [t for t in tickets if t.get("status") == "In Progress"]
    blocked = [t for t in tickets if t.get("status") == "Blocked" or t.get("blocked_by")]
    done_tickets = [t for t in tickets if t.get("status") == "Done"]
    total_pts = sum(int(t.get("story_points", 2)) for t in tickets)
    done_pts = sum(int(t.get("story_points", 2)) for t in done_tickets)
    pct_vel = int((done_pts / total_pts) * 100) if total_pts > 0 else 0

    render_kpi_row(
        [
            {"label": "Active Issues", "value": len(active_tickets), "sub": f"{len(tickets)} total tracked", "color": "#0e9289"},
            {"label": "In Progress", "value": len(in_prog), "sub": "Currently in active delivery", "color": "#0284c7"},
            {"label": "Blocked / Attention", "value": len(blocked), "sub": "Dependencies or escalations", "color": "#dc2626"},
            {"label": "Sprint Velocity", "value": f"{pct_vel}%", "sub": f"{done_pts} / {total_pts} pts delivered", "color": "#16a34a"},
        ]
    )

    st.write("")

    col_left, col_right = st.columns([1.35, 1])

    with col_left:
        with st.container(border=True):
            st.markdown("#### Priority & Blocker Attention Queue")
            st.caption("Blocked issues and Critical/High active items requiring immediate visibility.")
            attention_list = [
                t
                for t in active_tickets
                if t.get("status") == "Blocked"
                or t.get("blocked_by")
                or t.get("priority_str") in ("Critical", "High")
            ]
            attention_list.sort(key=lambda x: (0 if x.get("status") == "Blocked" else 1, int(x.get("priority", 3))))

            if not attention_list:
                st.success("All clear — no blocked or critical open issues right now.")
            else:
                for t in attention_list[:6]:
                    st_m = STATUS_META.get(t.get("status", "To Do"), STATUS_META["To Do"])
                    pri_m = AJWINE_PRIORITIES.get(t.get("priority_str", "Medium"), AJWINE_PRIORITIES["Medium"])
                    r1, r2 = st.columns([4.2, 1])
                    with r1:
                        blk_txt = f" · Blocked by `{t['blocked_by']}`" if t.get("blocked_by") else ""
                        st.markdown(
                            f"**[{t['id']}]** {t.get('summary', '')}  \n"
                            f"<span style='font-size:0.78rem; color:{pri_m['color']}; font-weight:700;'>{t.get('priority_str')}</span> · "
                            f"<span style='font-size:0.78rem; color:{st_m['color']}; font-weight:700;'>{t.get('status')}</span> · "
                            f"<span style='font-size:0.78rem; color:#64748b;'>Assignee: {t.get('assigned_to', 'Unassigned')}{blk_txt}</span>",
                            unsafe_allow_html=True,
                        )
                    with r2:
                        if st.button("Open", key=f"home_open_att_{t['id']}", use_container_width=True):
                            st.session_state.open_ticket_id = t["id"]
                            st.rerun()
                    st.divider()

        st.write("")

        with st.container(border=True):
            st.markdown("#### Strategic Epics Progress")
            for ep in DEFAULT_EPICS:
                ep_items = [t for t in tickets if t.get("epic") == ep]
                if not ep_items:
                    continue
                ep_tot = sum(int(t.get("story_points", 2)) for t in ep_items)
                ep_done = sum(int(t.get("story_points", 2)) for t in ep_items if t.get("status") == "Done")
                pct = int((ep_done / ep_tot) * 100) if ep_tot else 0
                st.markdown(f"**{ep}** — `{ep_done}/{ep_tot} pts` ({len(ep_items)} issues)")
                st.progress(pct / 100.0)

    with col_right:
        with st.container(border=True):
            u_name = u_auth.get("name") if isinstance(u_auth, dict) else None
            if u_name:
                st.markdown(f"#### {u_name}'s Active Queue")
                my_open = [t for t in active_tickets if t.get("assigned_to") == u_name]
                if not my_open:
                    st.info("No active tasks assigned to you. Pick one from the board or create a new request.")
                else:
                    for t in my_open[:5]:
                        render_ticket_card(t, tickets, key_prefix="home_my")
            else:
                st.markdown("#### Recent Active Tickets")
                st.caption("Sign in from the sidebar to see your personalized queue and submit updates.")
                for t in active_tickets[:4]:
                    render_ticket_card(t, tickets, key_prefix="home_pub", show_stage_btn=False)

        st.write("")

        with st.container(border=True):
            st.markdown("#### Quick-Launch Enterprise Tools")
            st.caption("Top production dashboards & utilities from Ei Directory.")
            for idx, item in enumerate(directory[:4]):
                tc1, tc2 = st.columns([3, 1.3])
                with tc1:
                    st.markdown(f"**{item.get('title')}**  \n<span style='font-size:0.78rem; color:#64748b;'>{item.get('type')}</span>", unsafe_allow_html=True)
                with tc2:
                    if item.get("url"):
                        st.link_button("Launch ↗", item["url"], use_container_width=True)
            if st.button("Open Ei Apps & Guides Portal ↗", use_container_width=True, key="home_see_all_tools"):
                if on_open_apps:
                    on_open_apps()


def render_agile_board(tickets, users, user_names):
    """Unified Ajwine Agile Suite: Kanban, Backlog, Roadmap, Analytics, Standup, Workflow."""
    h1, h2 = st.columns([4.2, 1.1])
    with h1:
        render_page_header(
            "Agile Board & Delivery Suite",
            "Track issues across all 6 workflow stages, groom sprints, monitor epics, and generate reports.",
            badge_text=f"{len(tickets)} Issues",
        )
    with h2:
        st.write("")
        if st.button("+ Quick Add Card", type="primary", use_container_width=True, key="board_quick_add_btn"):
            st.session_state.show_quick_create = True
            st.rerun()

    SUB_VIEWS = [
        "Kanban Board",
        "Backlog & Planning",
        "Epics & Roadmap",
        "Analytics & Reports",
        "Standup & Exports",
        "Workflow & SLA",
    ]
    if st.session_state.get("board_subview") not in SUB_VIEWS:
        st.session_state.board_subview = SUB_VIEWS[0]

    # Clean, state-synced sub-navigation bar
    nav_cols = st.columns(len(SUB_VIEWS))
    for i, label in enumerate(SUB_VIEWS):
        is_active = st.session_state.board_subview == label
        with nav_cols[i]:
            if st.button(
                label,
                key=f"bsub_{i}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                if not is_active:
                    st.session_state.board_subview = label
                    st.rerun()

    st.write("")
    active_sub = st.session_state.board_subview

    if active_sub == "Kanban Board":
        _render_kanban_subview(tickets, users, user_names)
    elif active_sub == "Backlog & Planning":
        _render_backlog_subview(tickets, user_names)
    elif active_sub == "Epics & Roadmap":
        _render_roadmap_subview(tickets)
    elif active_sub == "Analytics & Reports":
        _render_analytics_subview(tickets)
    elif active_sub == "Standup & Exports":
        _render_standup_subview(tickets)
    elif active_sub == "Workflow & SLA":
        _render_workflow_subview()


def _render_kanban_subview(tickets, users, user_names):
    # Single clean filter toolbar
    f1, f2, f3, f4, f5 = st.columns([2.4, 1.3, 1.2, 1.1, 1.0])
    with f1:
        board_search = st.text_input(
            "Search",
            placeholder="Search key, summary, assignee, priority (P1/Critical), tag...",
            key="kb_search",
            label_visibility="collapsed",
        ).strip()
    with f2:
        team_filter = st.selectbox("Team", ["All Teams"] + TEAMS_LIST, key="kb_team", label_visibility="collapsed")
    with f3:
        focus_filter = st.selectbox(
            "Quick Focus",
            ["All Cards", "Critical / High", "Bugs Only", "In Progress", "Blocked Only", "My Assigned"],
            key="kb_focus",
            label_visibility="collapsed",
        )
    with f4:
        col_mode = st.selectbox(
            "Columns",
            ["All 6 Stages", "Active Sprint (Hide Done)"],
            key="kb_col_mode",
            label_visibility="collapsed",
        )
    with f5:
        with st.popover("Filters", use_container_width=True):
            sprint_filter = st.selectbox("Sprint", ["All Sprints"] + DEFAULT_SPRINTS, key="kb_sprint")
            type_filter = st.selectbox("Issue Type", ["All Types"] + list(AJWINE_ISSUE_TYPES.keys()), key="kb_type")
            priority_filter = st.selectbox("Priority", ["All Priorities"] + list(AJWINE_PRIORITIES.keys()), key="kb_pri")
            assignee_filter = st.selectbox("Assignee", ["All Assignees", "Unassigned"] + user_names, key="kb_ass")
            swimlane = st.selectbox("Group By", ["None", "By Team", "By Assignee", "By Priority", "By Component"], key="kb_swim")

    u_auth = st.session_state.get("user_auth")
    current_logged = u_auth.get("name", "") if isinstance(u_auth, dict) else ""

    filtered = search_tickets_engine(
        tickets,
        query=board_search,
        sprint_filter=sprint_filter,
        type_filter=type_filter,
        priority_filter=priority_filter,
        assignee_filter=assignee_filter,
        team_filter=team_filter,
        my_issues_only=(focus_filter == "My Assigned"),
        current_user_name=current_logged,
    )

    if focus_filter == "Critical / High":
        filtered = [t for t in filtered if t.get("priority_str") in ("Critical", "High")]
    elif focus_filter == "Bugs Only":
        filtered = [t for t in filtered if t.get("issue_type") == "Bug"]
    elif focus_filter == "In Progress":
        filtered = [t for t in filtered if t.get("status") == "In Progress"]
    elif focus_filter == "Blocked Only":
        filtered = [t for t in filtered if t.get("status") == "Blocked" or t.get("blocked_by")]

    # Compact status strip
    tot_pts = sum(int(t.get("story_points", 2)) for t in filtered)
    done_pts = sum(int(t.get("story_points", 2)) for t in filtered if t.get("status") == "Done")
    in_prog_cnt = sum(1 for t in filtered if t.get("status") == "In Progress")
    blk_cnt = sum(1 for t in filtered if t.get("status") == "Blocked" or t.get("blocked_by"))
    pct = int((done_pts / tot_pts) * 100) if tot_pts else 0
    logged_h = sum(float(t.get("logged_hours", 0.0)) for t in filtered)
    est_h = sum(float(t.get("estimated_hours", 4.0)) for t in filtered)

    st.markdown(
        f"""
        <div style="background:#ffffff; border:1px solid #e2e8f0; border-radius:10px; padding:8px 14px; margin:6px 0 12px 0; display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:10px;">
            <div style="font-size:0.84rem; color:#475569;">
                <strong style="color:#18181c;">{len(filtered)} Cards</strong> &nbsp;·&nbsp;
                <strong style="color:#0e9289;">{in_prog_cnt} In Progress</strong> &nbsp;·&nbsp;
                <strong style="color:#dc2626;">{blk_cnt} Blocked</strong> &nbsp;·&nbsp;
                <strong style="color:#18181c;">Velocity:</strong> {done_pts}/{tot_pts} pts ({pct}%) &nbsp;·&nbsp;
                <strong style="color:#18181c;">Time:</strong> {logged_h:.1f}h / {est_h:.1f}h
            </div>
            <div style="display:flex; align-items:center; gap:8px;">
                <div style="width:120px; height:6px; background:#e2e8f0; border-radius:9999px; overflow:hidden;">
                    <div style="width:{pct}%; height:100%; background:#0e9289;"></div>
                </div>
                <span style="font-size:0.74rem; font-weight:700; color:#0f766e;">{pct}%</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if col_mode == "Active Sprint (Hide Done)":
        board_cols = ["Backlog", "To Do", "In Progress", "In Review", "Blocked"]
    else:
        board_cols = list(AJWINE_STATUSES)  # All 6 stages including Blocked!

    def _draw_columns(subset, prefix):
        cols = st.columns(len(board_cols))
        for idx, stg in enumerate(board_cols):
            meta = STATUS_META[stg]
            items = [t for t in subset if t.get("status") == stg]
            c_pts = sum(int(t.get("story_points", 2)) for t in items)
            with cols[idx]:
                st.markdown(
                    f"""
                    <div class="ei-col-header" style="background:{meta['bg']}; color:{meta['color']}; border:1px solid {meta['border']};">
                        <span style="display:inline-flex; align-items:center; gap:6px;">
                            <span style="width:7px; height:7px; border-radius:50%; background:{meta['dot']}; display:inline-block;"></span>
                            {stg}
                        </span>
                        <span style="background:#ffffff; color:{meta['color']}; border:1px solid {meta['border']}; padding:1px 7px; border-radius:9999px; font-family:'JetBrains Mono',monospace; font-size:0.72rem;">
                            {len(items)} · {c_pts}p
                        </span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if not items:
                    st.caption("No cards")
                else:
                    for t in items:
                        render_ticket_card(t, tickets, key_prefix=f"{prefix}_{idx}")

    if not filtered:
        st.info("No issues match your current filters. Clear search or switch focus view to see all cards.")
        return

    if swimlane == "None":
        _draw_columns(filtered, "std")
    elif swimlane == "By Team":
        for tm in sorted({t.get("team", "Unassigned") for t in filtered}):
            grp = [t for t in filtered if t.get("team") == tm]
            st.markdown(f'<div class="ei-swimlane">Team: {tm} ({len(grp)} issues)</div>', unsafe_allow_html=True)
            _draw_columns(grp, f"tm_{abs(hash(tm)) % 10000}")
    elif swimlane == "By Assignee":
        for ass in sorted({t.get("assigned_to", "Unassigned") for t in filtered}):
            grp = [t for t in filtered if t.get("assigned_to") == ass]
            st.markdown(f'<div class="ei-swimlane">Assignee: {ass} ({len(grp)} issues)</div>', unsafe_allow_html=True)
            _draw_columns(grp, f"as_{abs(hash(ass)) % 10000}")
    elif swimlane == "By Priority":
        for pri in ["Critical", "High", "Medium", "Low"]:
            grp = [t for t in filtered if t.get("priority_str") == pri]
            if grp:
                st.markdown(f'<div class="ei-swimlane">Priority: {pri} ({len(grp)} issues)</div>', unsafe_allow_html=True)
                _draw_columns(grp, f"pr_{pri}")
    elif swimlane == "By Component":
        for comp in sorted({t.get("component", "General") for t in filtered}):
            grp = [t for t in filtered if t.get("component") == comp]
            st.markdown(f'<div class="ei-swimlane">Component: {comp} ({len(grp)} issues)</div>', unsafe_allow_html=True)
            _draw_columns(grp, f"cp_{abs(hash(comp)) % 10000}")


def _render_backlog_subview(tickets, user_names):
    st.subheader("Product Backlog & Sprint Planning")
    st.caption("Prioritize incoming requests, estimate story points, and commit work into active sprints.")

    backlog_items = [t for t in tickets if t.get("status") in ("Backlog", "To Do", "Blocked")]
    if not backlog_items:
        st.success("Backlog is clear — no unstarted or blocked items waiting.")
        return

    df_bl = pd.DataFrame(
        [
            {
                "Key": t["id"],
                "Type": t.get("issue_type", "Task"),
                "Summary": t.get("summary", ""),
                "Priority": t.get("priority_str", "Medium"),
                "Team": t.get("team", ""),
                "Assignee": t.get("assigned_to", "Unassigned"),
                "Sprint": t.get("sprint", "Backlog"),
                "Points": t.get("story_points", 2),
                "Est. Hrs": t.get("estimated_hours", 4.0),
                "Status": t.get("status", "Backlog"),
            }
            for t in backlog_items
        ]
    )
    st.dataframe(df_bl, width="stretch", hide_index=True)

    st.divider()
    st.markdown("#### Quick Sprint Planner & Estimator")
    render_story_point_help_box(expanded=False)

    sel_opts = [f"[{t['id']}] {t.get('summary', '')[:65]}" for t in backlog_items]
    picked = st.selectbox("Select Issue to Plan", sel_opts, key="bl_plan_sel")
    b_id = picked.split("]")[0].replace("[", "").strip()
    target_t = next(t for t in tickets if t["id"] == b_id)

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        new_sp = st.selectbox("Sprint", DEFAULT_SPRINTS, index=DEFAULT_SPRINTS.index(target_t["sprint"]) if target_t.get("sprint") in DEFAULT_SPRINTS else 0, key="bl_sp")
    with c2:
        pts_opts = [1, 2, 3, 5, 8, 13]
        cur_pts = int(target_t.get("story_points", 2))
        new_pts = st.selectbox("Story Points", pts_opts, index=pts_opts.index(cur_pts) if cur_pts in pts_opts else 1, help=STORY_POINT_HELP_TEXT, key="bl_pts")
    with c3:
        new_eh = st.number_input("Est. Hours", min_value=0.5, max_value=200.0, value=float(target_t.get("estimated_hours", new_pts * 2)), step=0.5, key="bl_eh")
    with c4:
        ass_opts = ["Unassigned"] + user_names
        new_ass = st.selectbox("Assignee", ass_opts, index=ass_opts.index(target_t["assigned_to"]) if target_t.get("assigned_to") in ass_opts else 0, key="bl_ass")
    with c5:
        st_opts = ["Backlog", "To Do", "In Progress", "Blocked"]
        new_st = st.selectbox("Status", st_opts, index=st_opts.index(target_t["status"]) if target_t.get("status") in st_opts else 0, key="bl_st")

    b1, b2 = st.columns([2, 1])
    with b1:
        if st.button("Save Sprint Plan Changes", type="primary", use_container_width=True, key="bl_save_btn"):
            old_st = target_t.get("status")
            target_t["sprint"] = new_sp
            target_t["story_points"] = new_pts
            target_t["estimated_hours"] = float(new_eh)
            target_t["assigned_to"] = new_ass
            target_t["status"] = new_st
            target_t.setdefault("assigned_history", []).append(
                {
                    "from_status": old_st,
                    "to_status": new_st,
                    "assigned_to": new_ass,
                    "by": get_actor_name(),
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "note": f"Planned into {new_sp} ({new_pts} pts, {new_eh}h)",
                }
            )
            save_data(tickets, TICKET_JSON)
            st.toast(f"Saved sprint plan for {b_id}")
            st.rerun()
    with b2:
        if st.button("Open Full Issue Details", use_container_width=True, key="bl_open_btn"):
            st.session_state.open_ticket_id = b_id
            st.rerun()


def _render_roadmap_subview(tickets):
    st.subheader("Epics & Strategic Milestone Roadmap")
    st.caption("High-level initiative completion across all teams and sprints.")

    for ep in DEFAULT_EPICS:
        ep_items = [t for t in tickets if t.get("epic") == ep]
        tot_p = sum(int(t.get("story_points", 2)) for t in ep_items)
        done_p = sum(int(t.get("story_points", 2)) for t in ep_items if t.get("status") == "Done")
        blk_cnt = sum(1 for t in ep_items if t.get("status") == "Blocked" or t.get("blocked_by"))
        pct = int((done_p / tot_p) * 100) if tot_p else 0

        if tot_p > 0 and pct == 100:
            health, h_bg, h_fg = "Completed", "#f0fdf4", "#15803d"
        elif blk_cnt > 0:
            health, h_bg, h_fg = f"At Risk ({blk_cnt} Blocked)", "#fef2f2", "#b91c1c"
        elif done_p > 0 or any(t.get("status") == "In Progress" for t in ep_items):
            health, h_bg, h_fg = "In Flight", "#e6f6f4", "#0f766e"
        else:
            health, h_bg, h_fg = "Planned", "#f1f5f9", "#475569"

        with st.container(border=True):
            c1, c2 = st.columns([3.5, 1.2])
            with c1:
                st.markdown(f"#### {ep}")
                st.caption(f"Linked Issues: **{len(ep_items)}** · Story Points: **{done_p}/{tot_p} pts**")
            with c2:
                st.markdown(
                    f'<div style="text-align:right; margin-top:6px;">'
                    f'<span class="ei-pill" style="background:{h_bg}; color:{h_fg};">{health}</span></div>',
                    unsafe_allow_html=True,
                )
            st.progress(pct / 100.0, text=f"{pct}% complete")

            if ep_items:
                with st.expander(f"View {len(ep_items)} linked issues"):
                    for et in ep_items:
                        r1, r2 = st.columns([4.5, 1])
                        with r1:
                            st.markdown(
                                f"**[{et['id']}]** `{et.get('status')}` — {et.get('summary')} "
                                f"*(Assignee: {et.get('assigned_to')} · {et.get('story_points')} pts)*"
                            )
                        with r2:
                            if st.button("Open", key=f"rm_open_{ep}_{et['id']}", use_container_width=True):
                                st.session_state.open_ticket_id = et["id"]
                                st.rerun()


def _render_analytics_subview(tickets):
    st.subheader("Team Performance, Velocity & Workload Analytics")
    st.caption("Cross-team delivery metrics, story point distribution, hours logged, and stakeholder exports.")
    render_story_point_help_box("How Story Points Drive Velocity & Capacity", expanded=False)

    if not tickets:
        st.info("No tickets available to analyze yet.")
        return

    sel_team = st.selectbox("Filter Scope by Team", ["All Teams"] + TEAMS_LIST, key="an_team")
    scoped = tickets if sel_team == "All Teams" else [t for t in tickets if t.get("team") == sel_team]

    tot_pts = sum(int(t.get("story_points", 2)) for t in scoped)
    done_pts = sum(int(t.get("story_points", 2)) for t in scoped if t.get("status") == "Done")
    wip_pts = sum(int(t.get("story_points", 2)) for t in scoped if t.get("status") == "In Progress")
    blk_cnt = sum(1 for t in scoped if t.get("status") == "Blocked" or t.get("blocked_by"))
    vel = int((done_pts / tot_pts) * 100) if tot_pts else 0

    render_kpi_row(
        [
            {"label": "Scoped Issues", "value": len(scoped), "sub": sel_team, "color": "#0e9289"},
            {"label": "Delivered Points", "value": f"{done_pts}/{tot_pts}", "sub": f"{vel}% velocity", "color": "#16a34a"},
            {"label": "Active In-Flight", "value": f"{wip_pts} pts", "sub": "Currently in progress", "color": "#0284c7"},
            {"label": "Blockers", "value": blk_cnt, "sub": "Requires escalation", "color": "#dc2626"},
        ]
    )

    st.write("")
    df = pd.DataFrame(
        [
            {
                "Key": t["id"],
                "Issue Type": t.get("issue_type", "Task"),
                "Status": t.get("status", "To Do"),
                "Priority": t.get("priority_str", "Medium"),
                "Story Points": int(t.get("story_points", 2)),
                "Logged Hours": float(t.get("logged_hours", 0.0)),
                "Assignee": t.get("assigned_to", "Unassigned"),
                "Team": t.get("team", "Core Engineering & Platform Team"),
            }
            for t in scoped
        ]
    )

    if not df.empty:
        ch1, ch2 = st.columns(2)
        with ch1:
            st.markdown("##### Story Points by Workflow Status")
            st_df = df.groupby("Status")["Story Points"].sum().reset_index()
            st.bar_chart(st_df, x="Status", y="Story Points", color="#0e9289")
        with ch2:
            st.markdown("##### Assigned Story Points by Member")
            wl_df = df.groupby("Assignee")["Story Points"].sum().reset_index().sort_values("Story Points", ascending=False)
            st.bar_chart(wl_df, x="Assignee", y="Story Points", color="#0284c7")

    st.divider()
    st.markdown("#### Cross-Team Delivery Matrix")
    matrix_rows = []
    for tm in TEAMS_LIST:
        tm_items = [t for t in tickets if t.get("team") == tm]
        if not tm_items:
            continue
        tm_tot = sum(int(t.get("story_points", 2)) for t in tm_items)
        tm_done = sum(int(t.get("story_points", 2)) for t in tm_items if t.get("status") == "Done")
        tm_wip = sum(int(t.get("story_points", 2)) for t in tm_items if t.get("status") == "In Progress")
        tm_blk = sum(1 for t in tm_items if t.get("status") == "Blocked" or t.get("blocked_by"))
        tm_hrs = sum(float(t.get("logged_hours", 0.0)) for t in tm_items)
        matrix_rows.append(
            {
                "Team": tm,
                "Issues": len(tm_items),
                "Total Pts": tm_tot,
                "Delivered Pts": tm_done,
                "In Flight Pts": tm_wip,
                "Blocked": tm_blk,
                "Logged Hrs": round(tm_hrs, 1),
                "Completion": f"{int((tm_done / tm_tot) * 100) if tm_tot else 0}%",
            }
        )
    df_matrix = pd.DataFrame(matrix_rows)
    if not df_matrix.empty:
        st.dataframe(df_matrix, width="stretch", hide_index=True)

    d1, d2 = st.columns(2)
    with d1:
        if not df_matrix.empty:
            st.download_button(
                "Download Team Velocity CSV",
                data=df_matrix.to_csv(index=False).encode("utf-8"),
                file_name=f"ei_team_velocity_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
                use_container_width=True,
            )
    with d2:
        if scoped:
            st.download_button(
                "Download Scoped Issues CSV",
                data=pd.DataFrame(scoped).to_csv(index=False).encode("utf-8"),
                file_name=f"ei_issues_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
                use_container_width=True,
            )


def _render_standup_subview(tickets):
    st.subheader("Standup & Release Notes Generator")
    st.caption("Generate copy-ready Markdown standup summaries for Slack, Zoho Cliq, or executive emails.")

    sel_sp = st.selectbox("Sprint Scope", ["All Sprints"] + DEFAULT_SPRINTS, index=0, key="st_sprint")
    rep = tickets if sel_sp == "All Sprints" else [t for t in tickets if t.get("sprint") == sel_sp]

    done_r = [t for t in rep if t.get("status") == "Done"]
    prog_r = [t for t in rep if t.get("status") == "In Progress"]
    rev_r = [t for t in rep if t.get("status") == "In Review"]
    blk_r = [t for t in rep if t.get("status") == "Blocked" or t.get("blocked_by")]
    todo_r = [t for t in rep if t.get("status") == "To Do"]

    lines = [
        f"### Ei Workspace Standup & Release Summary — {sel_sp}",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"**Completed Velocity:** {sum(int(t.get('story_points', 2)) for t in done_r)} pts across {len(done_r)} resolved issues",
        "",
        "#### Delivered / Done",
    ]
    lines += (
        [f"- **[{t['id']}]** {t.get('summary')} *(Assignee: {t.get('assigned_to')} · {t.get('story_points')} pts)*" for t in done_r]
        or ["- *No issues marked Done in this scope.*"]
    )
    lines += ["", "#### In Review / QA"]
    lines += (
        [f"- **[{t['id']}]** {t.get('summary')} *(Assignee: {t.get('assigned_to')})*" for t in rev_r]
        or ["- *None currently awaiting review.*"]
    )
    lines += ["", "#### In Progress"]
    lines += (
        [f"- **[{t['id']}]** {t.get('summary')} *(Assignee: {t.get('assigned_to')} · {t.get('logged_hours', 0):.1f}h logged)*" for t in prog_r]
        or ["- *No issues currently In Progress.*"]
    )
    lines += ["", "#### Blockers Needing Attention"]
    lines += (
        [f"- **[{t['id']}]** {t.get('summary')} — Blocked by: `{t.get('blocked_by') or 'Dependency pending'}`" for t in blk_r]
        or ["- *No active blockers — all clear.*"]
    )
    lines += ["", "#### Up Next (To Do)"]
    lines += (
        [f"- **[{t['id']}]** {t.get('summary')} *(Assignee: {t.get('assigned_to')})*" for t in todo_r[:6]]
        or ["- *To Do queue is empty.*"]
    )

    md_text = "\n".join(lines)
    st.code(md_text, language="markdown")

    c1, c2 = st.columns(2)
    with c1:
        st.download_button(
            "Download Markdown Summary (.md)",
            data=md_text.encode("utf-8"),
            file_name=f"standup_{sel_sp.replace(' ', '_')}.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with c2:
        if rep:
            st.download_button(
                "Export Filtered Issues (.csv)",
                data=pd.DataFrame(rep).to_csv(index=False).encode("utf-8"),
                file_name=f"ajwine_{sel_sp.replace(' ', '_')}.csv",
                mime="text/csv",
                use_container_width=True,
            )


def _render_workflow_subview():
    st.subheader("Workflow Lifecycle & Priority SLA Standards")
    st.caption("Standardized state-machine governing every ticket from intake through verified resolution.")

    render_workflow_diagram_svg()
    st.write("")

    c1, c2 = st.columns([1.3, 1])
    with c1:
        st.markdown("#### Workflow Transition Rules")
        wf_df = pd.DataFrame(
            [
                {"Stage": "Backlog", "Next Allowed": "To Do, Blocked", "Gate Requirement": "Triaged & estimated with story points"},
                {"Stage": "To Do", "Next Allowed": "In Progress, Blocked", "Gate Requirement": "Assigned to an owner and sprint"},
                {"Stage": "In Progress", "Next Allowed": "In Review, Blocked, Done", "Gate Requirement": "Active work & checklist progress logged"},
                {"Stage": "In Review", "Next Allowed": "Done, In Progress", "Gate Requirement": "Stakeholder UAT / QA sign-off"},
                {"Stage": "Blocked", "Next Allowed": "In Progress, To Do", "Gate Requirement": "Blocker issue key or dependency reason noted"},
                {"Stage": "Done", "Next Allowed": "To Do (Reopen)", "Gate Requirement": "Resolution recorded (Completed / Fixed / Won't Do)"},
            ]
        )
        st.dataframe(wf_df, width="stretch", hide_index=True)

    with c2:
        st.markdown("#### Priority SLA Targets")
        sla_df = pd.DataFrame(
            [
                {
                    "Priority": f"P{v['level']} — {k}",
                    "First Response": v["sla_response"],
                    "Target Resolution": v["sla_resolve"],
                }
                for k, v in AJWINE_PRIORITIES.items()
            ]
        )
        st.dataframe(sla_df, width="stretch", hide_index=True)
