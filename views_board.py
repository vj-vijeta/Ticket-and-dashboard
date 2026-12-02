"""
Ei Workspace — De-cluttered, Multi-Page Ajwine Views:
  1. Home Overview
  2. Sprint Board (Kanban + List View)
  3. Planning & Roadmap (Backlog Grooming + Epics)
  4. Insights & Standup (Analytics + Standup Generator + Workflow/SLA)
"""
import html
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


def _esc(val):
    return html.escape(str(val or ""))


# ============================================================
# PAGE 1: HOME OVERVIEW (CLEAN, CALM & ACTION-FIRST)
# ============================================================
def render_home_overview(tickets, users, directory, on_open_apps=None):
    """Welcoming, colorful, uncluttered Home Command Center."""
    u_auth = st.session_state.get("user_auth")
    if isinstance(u_auth, dict) and u_auth.get("name"):
        title = f"Welcome back, {u_auth['name']} 👋"
        subtitle = f"{u_auth.get('role', 'Team Member')} · {u_auth.get('team') or u_auth.get('department', 'Ei Workspace')}"
        badge = "● Signed In"
    else:
        title = "Ei Ajwine Workspace"
        subtitle = "Simple, colorful ticketing and agile delivery — raise requests, track progress, and ship together."
        badge = "✦ Live Operations Hub"

    render_page_header(title, subtitle, badge_text=badge, variant="ajwine")

    # --- 3 Clear, Colorful Primary Action Cards ---
    ac1, ac2, ac3 = st.columns(3)
    with ac1:
        st.markdown(
            """
            <div class="ei-action-tile" style="background:linear-gradient(135deg,#fff7ed 0%,#ffffff 100%); border-color:#fed7aa; border-left:5px solid #f97316;">
                <div style="font-size:1.3rem;">✨</div>
                <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.98rem; color:#9a3412; margin-top:4px;">Need Help or a Dashboard?</div>
                <div style="font-size:0.81rem; color:#64748b; margin-top:2px;">Submit a quick support request or pick a ready-made template.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("➕ New Request / Issue", type="primary", use_container_width=True, key="home_act_create"):
            st.session_state.active_page = "Create Request"
            st.rerun()

    with ac2:
        st.markdown(
            """
            <div class="ei-action-tile" style="background:linear-gradient(135deg,#f0fdfa 0%,#ffffff 100%); border-color:#99f6e4; border-left:5px solid #0d9488;">
                <div style="font-size:1.3rem;">📋</div>
                <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.98rem; color:#115e59; margin-top:4px;">Work on Active Sprint</div>
                <div style="font-size:0.81rem; color:#64748b; margin-top:2px;">Move tasks across stages, update checklists, and clear blockers.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("📋 Open Sprint Board", use_container_width=True, key="home_act_board"):
            st.session_state.active_page = "Sprint Board"
            st.rerun()

    with ac3:
        st.markdown(
            f"""
            <div class="ei-action-tile" style="background:linear-gradient(135deg,#eef2ff 0%,#ffffff 100%); border-color:#c7d2fe; border-left:5px solid #4f46e5;">
                <div style="font-size:1.3rem;">🚀</div>
                <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.98rem; color:#3730a3; margin-top:4px;">Ei Apps & Guides ({len(directory)})</div>
                <div style="font-size:0.81rem; color:#64748b; margin-top:2px;">Launch live dashboards, school portals, and step-by-step manuals.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("🚀 Open Apps & Guides ↗", use_container_width=True, key="home_act_apps"):
            if on_open_apps:
                on_open_apps()

    st.write("")

    # --- 4 Vibrant KPI Tiles ---
    active_tickets = [t for t in tickets if t.get("status") != "Done"]
    in_prog = [t for t in tickets if t.get("status") == "In Progress"]
    blocked = [t for t in tickets if t.get("status") == "Blocked" or t.get("blocked_by")]
    done_tickets = [t for t in tickets if t.get("status") == "Done"]
    total_pts = sum(int(t.get("story_points", 2)) for t in tickets)
    done_pts = sum(int(t.get("story_points", 2)) for t in done_tickets)
    pct_vel = int((done_pts / total_pts) * 100) if total_pts else 0

    render_kpi_row(
        [
            {"label": "Active Issues", "value": len(active_tickets), "sub": f"{len(tickets)} total tracked", "color": "#4f46e5", "icon": "📌"},
            {"label": "In Progress", "value": len(in_prog), "sub": "Currently moving", "color": "#0d9488", "icon": "⚡"},
            {"label": "Needs Attention", "value": len(blocked), "sub": "Blocked or waiting", "color": "#e11d48", "icon": "🚨"},
            {"label": "Sprint Velocity", "value": f"{pct_vel}%", "sub": f"{done_pts}/{total_pts} pts shipped", "color": "#10b981", "icon": "🏆"},
        ]
    )

    st.write("")

    # --- Focused 2-Column Workspace Pulse ---
    col_left, col_right = st.columns([1.25, 1])

    with col_left:
        with st.container(border=True):
            st.markdown("#### 🚨 Needs Attention Right Now")
            st.caption("Blocked items and Critical/High priorities — click any item to inspect.")
            attention_list = [
                t
                for t in active_tickets
                if t.get("status") == "Blocked"
                or t.get("blocked_by")
                or t.get("priority_str") in ("Critical", "High")
            ]
            attention_list.sort(key=lambda x: (0 if x.get("status") == "Blocked" else 1, int(x.get("priority", 3))))

            if not attention_list:
                st.success("All clear — zero blocked or critical issues right now!")
            else:
                for t in attention_list[:4]:
                    st_m = STATUS_META.get(t.get("status", "To Do"), STATUS_META["To Do"])
                    pri_m = AJWINE_PRIORITIES.get(t.get("priority_str", "Medium"), AJWINE_PRIORITIES["Medium"])
                    blk_txt = f" · 🚨 Blocked by {t['blocked_by']}" if t.get("blocked_by") else ""

                    r1, r2 = st.columns([4.2, 1.0])
                    with r1:
                        st.markdown(
                            f"""
                            <div style="background:#f8fafc; border:1px solid #e2e8f0; border-left:4px solid {pri_m['color']}; border-radius:10px; padding:10px 12px; margin-bottom:6px;">
                                <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.88rem; color:#18181b;">
                                    [{_esc(t['id'])}] {_esc(t.get('summary', ''))}
                                </div>
                                <div style="display:flex; flex-wrap:wrap; gap:6px; align-items:center; margin-top:5px;">
                                    <span class="ei-pill" style="background:{pri_m['bg']}; color:{pri_m['color']};">{pri_m.get('icon','')} {_esc(t.get('priority_str'))}</span>
                                    <span class="ei-pill" style="background:{st_m['bg']}; color:{st_m['color']};">{st_m.get('icon','')} {_esc(t.get('status'))}</span>
                                    <span style="font-size:0.78rem; color:#64748b;">Owner: <strong>{_esc(t.get('assigned_to', 'Unassigned'))}</strong>{_esc(blk_txt)}</span>
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    with r2:
                        st.write("")
                        if st.button("Open", key=f"home_open_att_{t['id']}", use_container_width=True):
                            st.session_state.open_ticket_id = t["id"]
                            st.rerun()

    with col_right:
        with st.container(border=True):
            u_name = u_auth.get("name") if isinstance(u_auth, dict) else None
            if u_name:
                st.markdown(f"#### ⚡ {u_name}'s Next Up")
                my_open = [t for t in active_tickets if t.get("assigned_to") == u_name]
                if not my_open:
                    st.info("Your queue is clear! Check the Sprint Board or raise a new request.")
                else:
                    for t in my_open[:4]:
                        st_m = STATUS_META.get(t.get("status", "To Do"), STATUS_META["To Do"])
                        c1, c2 = st.columns([3.8, 1.1])
                        with c1:
                            st.markdown(
                                f"""
                                <div style="padding:8px 10px; border-radius:10px; background:#f8fafc; border:1px solid #e2e8f0; margin-bottom:6px;">
                                    <div style="font-weight:700; font-size:0.86rem; color:#18181b;">[{_esc(t['id'])}] {_esc(t.get('summary', '')[:58])}</div>
                                    <div style="margin-top:4px; display:flex; gap:6px; align-items:center;">
                                        <span class="ei-pill" style="background:{st_m['bg']}; color:{st_m['color']};">{_esc(t.get('status'))}</span>
                                        <span class="ei-meta-chip">{t.get('story_points', 2)}p</span>
                                    </div>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )
                        with c2:
                            st.write("")
                            if st.button("Open", key=f"home_my_open_{t['id']}", use_container_width=True):
                                st.session_state.open_ticket_id = t["id"]
                                st.rerun()
            else:
                st.markdown("#### 🔍 Track or Sign In")
                st.caption("Sign in from the sidebar to see your personal tasks, or jump straight to tracking a ticket.")
                for t in active_tickets[:3]:
                    st_m = STATUS_META.get(t.get("status", "To Do"), STATUS_META["To Do"])
                    c1, c2 = st.columns([3.8, 1.1])
                    with c1:
                        st.markdown(
                            f"""
                            <div style="padding:8px 10px; border-radius:10px; background:#f8fafc; border:1px solid #e2e8f0; margin-bottom:6px;">
                                <div style="font-weight:700; font-size:0.85rem; color:#18181b;">[{_esc(t['id'])}] {_esc(t.get('summary', '')[:55])}</div>
                                <span class="ei-pill" style="background:{st_m['bg']}; color:{st_m['color']}; margin-top:4px;">{_esc(t.get('status'))}</span>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    with c2:
                        st.write("")
                        if st.button("Open", key=f"home_pub_open_{t['id']}", use_container_width=True):
                            st.session_state.open_ticket_id = t["id"]
                            st.rerun()

                if st.button("🔍 Go to Track Status", use_container_width=True, key="home_go_track"):
                    st.session_state.active_page = "Track Request"
                    st.rerun()


# ============================================================
# PAGE 2: SPRINT BOARD (BREATHABLE KANBAN + LIST VIEW)
# ============================================================
def render_sprint_board(tickets, users, user_names):
    """Focused, spacious Kanban & List Sprint Board with prominent Blocker Alert Bar."""
    render_page_header(
        "Sprint Board",
        "Visual delivery board with 1-click stage transitions, smart filters, and instant ticket details.",
        badge_text=f"📋 {len(tickets)} Issues",
        variant="ajwine",
    )

    # Clean, compact top bar
    tb1, tb2, tb3, tb4, tb5 = st.columns([2.4, 1.15, 1.25, 0.95, 1.1])
    with tb1:
        board_search = st.text_input(
            "Search",
            placeholder="🔍 Search key, summary, assignee, P1/Critical, tag...",
            key="kb_search",
            label_visibility="collapsed",
        ).strip()
    with tb2:
        view_style = st.selectbox(
            "View",
            ["Kanban Board", "Compact List"],
            key="kb_view_style",
            label_visibility="collapsed",
        )
    with tb3:
        col_mode = st.selectbox(
            "Columns",
            ["4 Active Columns", "All 6 Stages"],
            key="kb_col_mode",
            label_visibility="collapsed",
        )
    with tb4:
        with st.popover("🎛️ Filters", use_container_width=True):
            team_filter = st.selectbox("Team", ["All Teams"] + TEAMS_LIST, key="kb_team")
            focus_filter = st.selectbox(
                "Quick Focus",
                ["All Cards", "Critical / High", "Bugs Only", "In Progress", "Blocked Only", "My Assigned"],
                key="kb_focus",
            )
            sprint_filter = st.selectbox("Sprint", ["All Sprints"] + DEFAULT_SPRINTS, key="kb_sprint")
            type_filter = st.selectbox("Issue Type", ["All Types"] + list(AJWINE_ISSUE_TYPES.keys()), key="kb_type")
            priority_filter = st.selectbox("Priority", ["All Priorities"] + list(AJWINE_PRIORITIES.keys()), key="kb_pri")
            assignee_filter = st.selectbox("Assignee", ["All Assignees", "Unassigned"] + user_names, key="kb_ass")
            swimlane = st.selectbox("Group By", ["None", "By Team", "By Assignee", "By Priority", "By Component"], key="kb_swim")
    with tb5:
        if st.button("➕ Quick Add", type="primary", use_container_width=True, key="board_quick_add_btn"):
            st.session_state.show_quick_create = True
            st.rerun()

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

    # Lightweight Progress Strip
    tot_pts = sum(int(t.get("story_points", 2)) for t in filtered)
    done_pts = sum(int(t.get("story_points", 2)) for t in filtered if t.get("status") == "Done")
    in_prog_cnt = sum(1 for t in filtered if t.get("status") == "In Progress")
    backlog_cnt = sum(1 for t in filtered if t.get("status") == "Backlog")
    blocked_items = [t for t in filtered if t.get("status") == "Blocked"]
    pct = int((done_pts / tot_pts) * 100) if tot_pts else 0

    st.markdown(
        f"""
        <div style="background:#ffffff; border:1px solid #e2e8f0; border-radius:12px; padding:10px 16px; margin:6px 0 12px 0; display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:10px;">
            <div style="font-size:0.84rem; color:#475569; display:flex; flex-wrap:wrap; gap:12px; align-items:center;">
                <span><strong style="color:#18181b;">{len(filtered)}</strong> issues</span>
                <span><strong style="color:#0d9488;">⚡ {in_prog_cnt}</strong> in progress</span>
                <span><strong style="color:#4f46e5;">📥 {backlog_cnt}</strong> in backlog</span>
                <span><strong style="color:#e11d48;">🚨 {len(blocked_items)}</strong> blocked</span>
                <span><strong style="color:#059669;">🏆 {done_pts}/{tot_pts} pts</strong> ({pct}%)</span>
            </div>
            <div style="display:flex; align-items:center; gap:8px;">
                <div style="width:130px; height:8px; background:#e2e8f0; border-radius:9999px; overflow:hidden;">
                    <div style="width:{pct}%; height:100%; background:linear-gradient(90deg,#0d9488,#4f46e5); border-radius:9999px;"></div>
                </div>
                <span style="font-size:0.78rem; font-weight:800; color:#0f766e;">{pct}%</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not filtered:
        st.info("No issues match your current filters. Clear search or open Filters to broaden the view.")
        return

    # Compact List View
    if view_style == "Compact List":
        df_list = pd.DataFrame(
            [
                {
                    "Key": t["id"],
                    "Type": t.get("issue_type", "Task"),
                    "Summary": t.get("summary", ""),
                    "Status": t.get("status", "To Do"),
                    "Priority": t.get("priority_str", "Medium"),
                    "Assignee": t.get("assigned_to", "Unassigned"),
                    "Points": t.get("story_points", 2),
                    "Sprint": t.get("sprint", ""),
                }
                for t in filtered
            ]
        )
        st.dataframe(df_list, width="stretch", hide_index=True)

        op1, op2 = st.columns([3.2, 1])
        with op1:
            pick_open = st.selectbox(
                "Inspect an issue",
                [f"[{t['id']}] {t.get('summary', '')[:70]}" for t in filtered],
                key="kb_list_pick",
                label_visibility="collapsed",
            )
        with op2:
            if st.button("Open Issue Details", type="primary", use_container_width=True, key="kb_list_open_btn"):
                st.session_state.open_ticket_id = pick_open.split("]")[0].replace("[", "").strip()
                st.rerun()
        return

    # Prominent Blocker Banner when using spacious 4-column mode
    if col_mode == "4 Active Columns" and blocked_items:
        st.markdown(
            f"""
            <div class="ei-blocker-banner">
                <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.9rem; color:#be123c;">
                    🚨 {len(blocked_items)} Blocked Issue(s) Need Unblocking
                </div>
                <div style="font-size:0.8rem; color:#7f1d1d; margin-top:2px;">
                    Click below to resolve blockers or switch Columns to "All 6 Stages" to view Blocked &amp; Backlog columns side-by-side.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        b_cols = st.columns(min(3, len(blocked_items)))
        for idx, bt in enumerate(blocked_items[:3]):
            with b_cols[idx]:
                if st.button(f"🚨 [{bt['id']}] {bt.get('summary', '')[:28]}...", key=f"kb_blk_jump_{bt['id']}", use_container_width=True):
                    st.session_state.open_ticket_id = bt["id"]
                    st.rerun()
        st.write("")

    if col_mode == "4 Active Columns":
        board_cols = ["To Do", "In Progress", "In Review", "Done"]
    else:
        board_cols = list(AJWINE_STATUSES)

    def _draw_columns(subset, prefix):
        cols = st.columns(len(board_cols))
        for idx, stg in enumerate(board_cols):
            meta = STATUS_META[stg]
            items = [t for t in subset if t.get("status") == stg]
            c_pts = sum(int(t.get("story_points", 2)) for t in items)
            with cols[idx]:
                st.markdown(
                    f"""
                    <div class="ei-col-header" style="background:{meta['bg']}; color:{meta['color']}; border:1px solid {meta['border']}; border-top:3px solid {meta['accent']};">
                        <span style="display:inline-flex; align-items:center; gap:6px;">
                            <span>{meta.get('icon', '')}</span>
                            <span>{stg}</span>
                        </span>
                        <span style="background:#ffffff; color:{meta['color']}; border:1px solid {meta['border']}; padding:2px 8px; border-radius:9999px; font-family:'JetBrains Mono',monospace; font-size:0.72rem;">
                            {len(items)} · {c_pts}p
                        </span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if not items:
                    st.markdown(
                        '<div style="text-align:center; padding:18px 8px; color:#94a3b8; font-size:0.8rem; border:1px dashed #cbd5e1; border-radius:12px;">No cards here</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    for t in items:
                        render_ticket_card(t, tickets, key_prefix=f"{prefix}_{idx}")

    if swimlane == "None":
        _draw_columns(filtered, "std")
    elif swimlane == "By Team":
        for tm in sorted({t.get("team", "Unassigned") for t in filtered}):
            grp = [t for t in filtered if t.get("team") == tm]
            st.markdown(f'<div class="ei-swimlane">🏢 Team: {_esc(tm)} ({len(grp)} issues)</div>', unsafe_allow_html=True)
            _draw_columns(grp, f"tm_{abs(hash(tm)) % 10000}")
    elif swimlane == "By Assignee":
        for ass in sorted({t.get("assigned_to", "Unassigned") for t in filtered}):
            grp = [t for t in filtered if t.get("assigned_to") == ass]
            st.markdown(f'<div class="ei-swimlane">👤 Assignee: {_esc(ass)} ({len(grp)} issues)</div>', unsafe_allow_html=True)
            _draw_columns(grp, f"as_{abs(hash(ass)) % 10000}")
    elif swimlane == "By Priority":
        for pri in ["Critical", "High", "Medium", "Low"]:
            grp = [t for t in filtered if t.get("priority_str") == pri]
            if grp:
                st.markdown(f'<div class="ei-swimlane">🔥 Priority: {pri} ({len(grp)} issues)</div>', unsafe_allow_html=True)
                _draw_columns(grp, f"pr_{pri}")
    elif swimlane == "By Component":
        for comp in sorted({t.get("component", "General") for t in filtered}):
            grp = [t for t in filtered if t.get("component") == comp]
            st.markdown(f'<div class="ei-swimlane">🧩 Component: {_esc(comp)} ({len(grp)} issues)</div>', unsafe_allow_html=True)
            _draw_columns(grp, f"cp_{abs(hash(comp)) % 10000}")


# ============================================================
# PAGE 3: PLANNING & ROADMAP (DEDICATED CLEAN SPACE)
# ============================================================
def render_planning_and_roadmap(tickets, user_names):
    """Dedicated page for Backlog Grooming & Strategic Epics Roadmap."""
    render_page_header(
        "Planning & Roadmap",
        "Groom upcoming backlog items into sprints, estimate story points, and monitor strategic epic milestones.",
        badge_text="🗓️ Sprint & Epics",
        variant="violet",
    )

    tab_bl, tab_rm = st.tabs(["📥 Backlog & Sprint Planner", "🚀 Epics & Milestones"])

    with tab_bl:
        _render_backlog_subview(tickets, user_names)

    with tab_rm:
        _render_roadmap_subview(tickets)


# ============================================================
# PAGE 4: INSIGHTS, STANDUP & WORKFLOW (DEDICATED CLEAN SPACE)
# ============================================================
def render_insights_and_standup(tickets):
    """Dedicated page for Analytics, Standup Export & Workflow/SLA Standards."""
    render_page_header(
        "Insights, Standup & Standards",
        "Track cross-team velocity, generate copy-ready standup updates, and review Ei workflow SLAs.",
        badge_text="📊 Analytics & Reports",
        variant="ajwine",
    )

    tab_an, tab_st, tab_wf = st.tabs(["📊 Team Analytics", "📝 Standup Generator", "🔄 Workflow & SLA"])

    with tab_an:
        _render_analytics_subview(tickets)

    with tab_st:
        _render_standup_subview(tickets)

    with tab_wf:
        _render_workflow_subview()


# Keep backwards-compatible alias
def render_agile_board(tickets, users, user_names):
    render_sprint_board(tickets, users, user_names)


def _render_backlog_subview(tickets, user_names):
    backlog_items = [t for t in tickets if t.get("status") in ("Backlog", "To Do", "Blocked")]
    if not backlog_items:
        st.success("Backlog is clear — no unstarted or blocked items waiting!")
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
                "Status": t.get("status", "Backlog"),
            }
            for t in backlog_items
        ]
    )
    st.dataframe(df_bl, width="stretch", hide_index=True)

    st.write("")
    with st.container(border=True):
        st.markdown("#### 🎯 Quick Sprint Planner & Estimator")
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
    epic_colors = ["#0d9488", "#4f46e5", "#f97316", "#7c3aed", "#10b981"]

    for idx, ep in enumerate(DEFAULT_EPICS):
        ep_items = [t for t in tickets if t.get("epic") == ep]
        tot_p = sum(int(t.get("story_points", 2)) for t in ep_items)
        done_p = sum(int(t.get("story_points", 2)) for t in ep_items if t.get("status") == "Done")
        blk_cnt = sum(1 for t in ep_items if t.get("status") == "Blocked" or t.get("blocked_by"))
        pct = int((done_p / tot_p) * 100) if tot_p else 0
        accent = epic_colors[idx % len(epic_colors)]

        if tot_p > 0 and pct == 100:
            health, h_bg, h_fg = "✅ Completed", "#d1fae5", "#047857"
        elif blk_cnt > 0:
            health, h_bg, h_fg = f"🚨 At Risk ({blk_cnt} Blocked)", "#ffe4e6", "#be123c"
        elif done_p > 0 or any(t.get("status") == "In Progress" for t in ep_items):
            health, h_bg, h_fg = "⚡ In Flight", "#ccfbf1", "#0f766e"
        else:
            health, h_bg, h_fg = "🗓️ Planned", "#eef2ff", "#4338ca"

        with st.container(border=True):
            st.markdown(f'<div class="ei-card-stripe" style="background:{accent};"></div>', unsafe_allow_html=True)
            c1, c2 = st.columns([3.5, 1.3])
            with c1:
                st.markdown(f"#### {ep}")
                st.caption(f"Linked Issues: **{len(ep_items)}** · Story Points: **{done_p}/{tot_p} pts**")
            with c2:
                st.markdown(
                    f'<div style="text-align:right; margin-top:4px;">'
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
    if not tickets:
        st.info("No tickets available to analyze yet.")
        return

    f1, f2 = st.columns([2, 1])
    with f1:
        sel_team = st.selectbox("Filter Scope by Team", ["All Teams"] + TEAMS_LIST, key="an_team")
    with f2:
        st.write("")
        render_story_point_help_box("Story Points Guide", expanded=False)

    scoped = tickets if sel_team == "All Teams" else [t for t in tickets if t.get("team") == sel_team]

    tot_pts = sum(int(t.get("story_points", 2)) for t in scoped)
    done_pts = sum(int(t.get("story_points", 2)) for t in scoped if t.get("status") == "Done")
    wip_pts = sum(int(t.get("story_points", 2)) for t in scoped if t.get("status") == "In Progress")
    blk_cnt = sum(1 for t in scoped if t.get("status") == "Blocked" or t.get("blocked_by"))
    vel = int((done_pts / tot_pts) * 100) if tot_pts else 0

    render_kpi_row(
        [
            {"label": "Scoped Issues", "value": len(scoped), "sub": sel_team, "color": "#4f46e5", "icon": "📦"},
            {"label": "Delivered Points", "value": f"{done_pts}/{tot_pts}", "sub": f"{vel}% velocity", "color": "#10b981", "icon": "🏆"},
            {"label": "In-Flight Points", "value": f"{wip_pts} pts", "sub": "Currently moving", "color": "#0d9488", "icon": "⚡"},
            {"label": "Blockers", "value": blk_cnt, "sub": "Requires escalation", "color": "#e11d48", "icon": "🚨"},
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
            with st.container(border=True):
                st.markdown("##### Story Points by Status")
                st_df = df.groupby("Status")["Story Points"].sum().reset_index()
                st.bar_chart(st_df, x="Status", y="Story Points", color="#0d9488")
        with ch2:
            with st.container(border=True):
                st.markdown("##### Workload by Member (Points)")
                wl_df = df.groupby("Assignee")["Story Points"].sum().reset_index().sort_values("Story Points", ascending=False)
                st.bar_chart(wl_df, x="Assignee", y="Story Points", color="#4f46e5")

    st.write("")
    with st.container(border=True):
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
                    "⬇️ Download Team Velocity CSV",
                    data=df_matrix.to_csv(index=False).encode("utf-8"),
                    file_name=f"ei_team_velocity_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv",
                    use_container_width=True,
                )
        with d2:
            if scoped:
                st.download_button(
                    "⬇️ Download Scoped Issues CSV",
                    data=pd.DataFrame(scoped).to_csv(index=False).encode("utf-8"),
                    file_name=f"ei_issues_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv",
                    use_container_width=True,
                )


def _render_standup_subview(tickets):
    st.caption("Generate clean, copy-ready Markdown standup summaries for Slack, Zoho Cliq, or executive emails.")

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
            "⬇️ Download Markdown Summary (.md)",
            data=md_text.encode("utf-8"),
            file_name=f"standup_{sel_sp.replace(' ', '_')}.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with c2:
        if rep:
            st.download_button(
                "⬇️ Export Filtered Issues (.csv)",
                data=pd.DataFrame(rep).to_csv(index=False).encode("utf-8"),
                file_name=f"ajwine_{sel_sp.replace(' ', '_')}.csv",
                mime="text/csv",
                use_container_width=True,
            )


def _render_workflow_subview():
    st.caption("Standardized state-machine governing every ticket from intake through verified resolution.")

    render_workflow_diagram_svg()
    st.write("")

    c1, c2 = st.columns([1.3, 1])
    with c1:
        with st.container(border=True):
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
        with st.container(border=True):
            st.markdown("#### Priority SLA Targets")
            sla_df = pd.DataFrame(
                [
                    {
                        "Priority": f"{v.get('icon','')} P{v['level']} — {k}",
                        "First Response": v["sla_response"],
                        "Target Resolution": v["sla_resolve"],
                    }
                    for k, v in AJWINE_PRIORITIES.items()
                ]
            )
            st.dataframe(sla_df, width="stretch", hide_index=True)
