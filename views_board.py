"""
Ei Workspace — Executive Ajwine Views (100% Flat Vector Icons, Zero Emojis):
  1. Home Overview
  2. Sprint Board (Kanban + Compact List View)
  3. Planning & Roadmap (Backlog Grooming + Strategic Epics)
  4. Insights & Standup (Analytics + Standup Generator + Workflow/SLA)
"""
import html
from datetime import datetime

import pandas as pd
import streamlit as st

from components import (
    render_action_receipt,
    render_kpi_row,
    render_page_header,
    render_story_point_help_box,
    render_ticket_card,
    render_workflow_diagram_svg,
    set_action_receipt,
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
from icons import icon_tile, svg_icon
from storage import get_actor_name, load_org_structure, save_data, search_tickets_engine
from views_guide import render_section_help


def _esc(val):
    return html.escape(str(val or ""))


# ============================================================
# PAGE 1: HOME OVERVIEW (EXECUTIVE COMMAND CENTER)
# ============================================================
def render_home_overview(tickets, users, directory, on_open_apps=None):
    """Refined, action-first Executive Home Overview."""
    active_tickets = [t for t in tickets if t.get("status") != "Done"]
    in_prog = [t for t in tickets if t.get("status") == "In Progress"]
    blocked = [t for t in tickets if t.get("status") == "Blocked" or t.get("blocked_by")]
    done_tickets = [t for t in tickets if t.get("status") == "Done"]
    total_pts = sum(int(t.get("story_points", 2)) for t in tickets)
    done_pts = sum(int(t.get("story_points", 2)) for t in done_tickets)
    pct_vel = int((done_pts / total_pts) * 100) if total_pts else 0

    u_auth = st.session_state.get("user_auth")
    if isinstance(u_auth, dict) and u_auth.get("name"):
        title = f"Welcome back, {u_auth['name']}"
        subtitle = f"{u_auth.get('role', 'Team Member')} · {u_auth.get('team') or u_auth.get('department', 'Ei Workspace')}"
        badge = "Signed In"
        badge_ic = "user"
    else:
        title = "Ei Ajwine Workspace"
        subtitle = "Raise support requests, track live progress, manage team work, and open all Ei platforms in one place."
        badge = "Ei Workspace"
        badge_ic = "kanban"

    done_rate = int((len(done_tickets) / len(tickets)) * 100) if tickets else 0

    render_page_header(
        title,
        subtitle,
        badge_text=badge,
        badge_icon=badge_ic,
        variant="ajwine",
        stats=[
            (len(active_tickets), "Open"),
            (f"{done_rate}%", "Completed"),
            (len(directory), "Ei Tools"),
        ],
    )

    # --- Quick Ticket Lookup Bar (1-click jump for non-technical users) ---
    with st.container(border=True):
        ql1, ql2, ql3 = st.columns([3.8, 1.1, 1.1])
        with ql1:
            home_q = st.text_input(
                "Quick Find",
                placeholder="Quickly find a request by Ticket ID (e.g., EI-1001), your email, or name...",
                label_visibility="collapsed",
                key="home_quick_find_input",
            ).strip()
        with ql2:
            if st.button("Track Status", type="primary", icon=":material/search:", use_container_width=True, key="home_quick_find_btn"):
                st.session_state.track_query_prefill = home_q
                st.session_state.active_page = "Track Request"
                st.rerun()
        with ql3:
            if st.button("Take a Tour", icon=":material/tour:", use_container_width=True, key="home_quick_tour_btn"):
                st.session_state.tour_step = 0
                st.session_state.show_guided_tour = True
                st.rerun()

    # --- 4 Clear Intent Launch Cards with Flat Vector Icons ---
    ac1, ac2, ac3, ac4 = st.columns(4)
    with ac1:
        t1 = icon_tile("plus", color="#ea580c", bg="rgba(234,88,12,0.14)", border="rgba(234,88,12,0.30)", size=36, icon_size=18, radius=10)
        st.markdown(
            f"""
            <div class="ei-action-tile" style="border-left:4px solid #ea580c;">
                <div style="display:flex; align-items:center; gap:10px;">
                    {t1}
                    <div>
                        <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.92rem; color:var(--ei-ink);">Submit Request</div>
                        <div style="font-size:0.76rem; color:var(--ei-ink-light); margin-top:2px;">Ask a team for help or use a starter template.</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("New Request", type="primary", icon=":material/add_circle:", use_container_width=True, key="home_act_create"):
            st.session_state.active_page = "Create Request"
            st.rerun()

    with ac2:
        t_trk = icon_tile("search", color="#7c3aed", bg="rgba(124,58,237,0.14)", border="rgba(124,58,237,0.30)", size=36, icon_size=18, radius=10)
        st.markdown(
            f"""
            <div class="ei-action-tile" style="border-left:4px solid #7c3aed;">
                <div style="display:flex; align-items:center; gap:10px;">
                    {t_trk}
                    <div>
                        <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.92rem; color:var(--ei-ink);">Track My Request</div>
                        <div style="font-size:0.76rem; color:var(--ei-ink-light); margin-top:2px;">Check live progress using your Ticket ID or email.</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Track Status", icon=":material/track_changes:", use_container_width=True, key="home_act_track"):
            st.session_state.active_page = "Track Request"
            st.rerun()

    with ac3:
        t2 = icon_tile("kanban", color="#0d9488", bg="rgba(13,148,136,0.14)", border="rgba(13,148,136,0.30)", size=36, icon_size=18, radius=10)
        st.markdown(
            f"""
            <div class="ei-action-tile" style="border-left:4px solid #0d9488;">
                <div style="display:flex; align-items:center; gap:10px;">
                    {t2}
                    <div>
                        <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.92rem; color:var(--ei-ink);">Team Work Board</div>
                        <div style="font-size:0.76rem; color:var(--ei-ink-light); margin-top:2px;">See active tasks and update stage progress.</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Open Sprint Board", icon=":material/view_kanban:", use_container_width=True, key="home_act_board"):
            st.session_state.active_page = "Sprint Board"
            st.rerun()

    with ac4:
        t3 = icon_tile("grid", color="#4f46e5", bg="rgba(79,70,229,0.14)", border="rgba(79,70,229,0.30)", size=36, icon_size=18, radius=10)
        st.markdown(
            f"""
            <div class="ei-action-tile" style="border-left:4px solid #4f46e5;">
                <div style="display:flex; align-items:center; gap:10px;">
                    {t3}
                    <div>
                        <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.92rem; color:var(--ei-ink);">Ei Apps ({len(directory)})</div>
                        <div style="font-size:0.76rem; color:var(--ei-ink-light); margin-top:2px;">Launch company dashboards &amp; how-to guides.</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Open Apps & Guides", icon=":material/open_in_new:", use_container_width=True, key="home_act_apps"):
            if on_open_apps:
                on_open_apps()

    render_section_help("Home")
    render_action_receipt(key_prefix="home")

    st.write("")

    # --- 4 Clear KPI Cards with Duotone Flat SVG Icons ---
    render_kpi_row(
        [
            {"label": "Open Requests", "value": len(active_tickets), "sub": f"{len(tickets)} total logged", "color": "#4f46e5", "svg": "layers"},
            {"label": "In Progress", "value": len(in_prog), "sub": "Being worked on now", "color": "#0d9488", "svg": "bolt"},
            {"label": "Needs Attention", "value": len(blocked), "sub": "Blocked or waiting", "color": "#e11d48", "svg": "alert_triangle"},
            {"label": "Completion Rate", "value": f"{done_rate}%", "sub": f"{len(done_tickets)} of {len(tickets)} finished", "color": "#059669", "svg": "trending_up"},
        ]
    )

    st.write("")

    # --- Focused 2-Column Workspace Pulse ---
    col_left, col_right = st.columns([1.28, 1])

    with col_left:
        with st.container(border=True):
            att_ic = svg_icon("alert_circle", size=18, color="#e11d48", stroke_width=2.1)
            st.markdown(
                f'<div style="display:flex; align-items:center; gap:8px; margin-bottom:2px;">{att_ic}'
                f'<span style="font-family:\'Lexend\',sans-serif; font-weight:700; font-size:1.05rem; color:var(--ei-ink);">Priority &amp; Blocker Queue</span></div>',
                unsafe_allow_html=True,
            )
            st.caption("Blocked items and Critical/High priorities requiring immediate visibility.")

            attention_list = [
                t
                for t in active_tickets
                if t.get("status") == "Blocked"
                or t.get("blocked_by")
                or t.get("priority_str") in ("Critical", "High")
            ]
            attention_list.sort(key=lambda x: (0 if x.get("status") == "Blocked" else 1, int(x.get("priority", 3))))

            if not attention_list:
                st.success("All clear - no blocked or critical open issues right now.")
            else:
                for t in attention_list[:4]:
                    st_m = STATUS_META.get(t.get("status", "To Do"), STATUS_META["To Do"])
                    pri_m = AJWINE_PRIORITIES.get(t.get("priority_str", "Medium"), AJWINE_PRIORITIES["Medium"])
                    blk_txt = f" · Blocked by {t['blocked_by']}" if t.get("blocked_by") else ""

                    r1, r2 = st.columns([4.2, 1.0])
                    with r1:
                        st.markdown(
                            f"""
                            <div class="ei-surface-soft" style="border-left:4px solid {pri_m['color']}; padding:10px 13px; margin-bottom:6px;">
                                <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.87rem; color:var(--ei-ink);">
                                    [{_esc(t['id'])}] {_esc(t.get('summary', ''))}
                                </div>
                                <div style="display:flex; flex-wrap:wrap; gap:6px; align-items:center; margin-top:6px;">
                                    <span class="ei-pill" style="background:{pri_m['bg']}; color:{pri_m['color']};">{_esc(t.get('priority_str'))}</span>
                                    <span class="ei-pill" style="background:{st_m['bg']}; color:{st_m['color']};">{_esc(t.get('status'))}</span>
                                    <span style="font-size:0.78rem; color:var(--ei-ink-light);">Owner: <strong style="color:var(--ei-ink);">{_esc(t.get('assigned_to', 'Unassigned'))}</strong>{_esc(blk_txt)}</span>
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
                nxt_ic = svg_icon("bolt", size=18, color="#0d9488", stroke_width=2.1)
                st.markdown(
                    f'<div style="display:flex; align-items:center; gap:8px; margin-bottom:2px;">{nxt_ic}'
                    f'<span style="font-family:\'Lexend\',sans-serif; font-weight:700; font-size:1.05rem; color:var(--ei-ink);">{_esc(u_name)}\'s Next Up</span></div>',
                    unsafe_allow_html=True,
                )
                my_open = [t for t in active_tickets if t.get("assigned_to") == u_name]
                if not my_open:
                    st.info("Your queue is clear. Pick up work from the Sprint Board or raise a new request.")
                else:
                    for t in my_open[:4]:
                        st_m = STATUS_META.get(t.get("status", "To Do"), STATUS_META["To Do"])
                        c1, c2 = st.columns([3.8, 1.1])
                        with c1:
                            st.markdown(
                                f"""
                                <div class="ei-surface-soft" style="padding:9px 11px; margin-bottom:6px;">
                                    <div style="font-weight:700; font-size:0.85rem; color:var(--ei-ink);">[{_esc(t['id'])}] {_esc(t.get('summary', '')[:56])}</div>
                                    <div style="margin-top:5px; display:flex; gap:6px; align-items:center;">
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
                trk_ic = svg_icon("search", size=18, color="#4f46e5", stroke_width=2.1)
                st.markdown(
                    f'<div style="display:flex; align-items:center; gap:8px; margin-bottom:2px;">{trk_ic}'
                    f'<span style="font-family:\'Lexend\',sans-serif; font-weight:700; font-size:1.05rem; color:var(--ei-ink);">Recent Active Tickets</span></div>',
                    unsafe_allow_html=True,
                )
                st.caption("Sign in from the sidebar to see your personal queue, or track any request live.")
                for t in active_tickets[:3]:
                    st_m = STATUS_META.get(t.get("status", "To Do"), STATUS_META["To Do"])
                    c1, c2 = st.columns([3.8, 1.1])
                    with c1:
                        st.markdown(
                            f"""
                            <div class="ei-surface-soft" style="padding:9px 11px; margin-bottom:6px;">
                                <div style="font-weight:700; font-size:0.84rem; color:var(--ei-ink);">[{_esc(t['id'])}] {_esc(t.get('summary', '')[:54])}</div>
                                <span class="ei-pill" style="background:{st_m['bg']}; color:{st_m['color']}; margin-top:5px;">{_esc(t.get('status'))}</span>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    with c2:
                        st.write("")
                        if st.button("Open", key=f"home_pub_open_{t['id']}", use_container_width=True):
                            st.session_state.open_ticket_id = t["id"]
                            st.rerun()

                if st.button("Track Request Status", icon=":material/track_changes:", use_container_width=True, key="home_go_track"):
                    st.session_state.active_page = "Track Request"
                    st.rerun()


# ============================================================
# PAGE 2: SPRINT BOARD (BREATHABLE KANBAN + LIST VIEW)
# ============================================================
def render_sprint_board(tickets, users, user_names):
    """Focused, spacious Kanban & List Sprint Board with prominent Blocker Alert Bar."""
    render_page_header(
        "Sprint Board",
        "Visual delivery board with 1-click stage transitions, smart filtering, and instant ticket inspection.",
        badge_text=f"{len(tickets)} Tracked Issues",
        badge_icon="kanban",
        variant="ajwine",
    )

    _, _, dyn_teams = load_org_structure()
    render_section_help("Sprint Board")
    render_action_receipt(key_prefix="board")

    tb1, tb2, tb3, tb4, tb5 = st.columns([2.4, 1.15, 1.25, 0.95, 1.1])
    with tb1:
        board_search = st.text_input(
            "Search",
            placeholder="Search key, summary, assignee, priority (P1/Critical), or tag...",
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
        with st.popover("Filters", icon=":material/tune:", use_container_width=True):
            team_filter = st.selectbox("Team", ["All Teams"] + dyn_teams, key="kb_team")
            sprint_filter = st.selectbox("Sprint", ["All Sprints"] + DEFAULT_SPRINTS, key="kb_sprint")
            type_filter = st.selectbox("Issue Type", ["All Types"] + list(AJWINE_ISSUE_TYPES.keys()), key="kb_type")
            priority_filter = st.selectbox("Priority", ["All Priorities"] + list(AJWINE_PRIORITIES.keys()), key="kb_pri")
            assignee_filter = st.selectbox("Assignee", ["All Assignees", "Unassigned"] + user_names, key="kb_ass")
            swimlane = st.selectbox("Group By", ["None", "By Team", "By Assignee", "By Priority", "By Component"], key="kb_swim")
    with tb5:
        if st.button("Quick Add", type="primary", icon=":material/add:", use_container_width=True, key="board_quick_add_btn"):
            st.session_state.show_quick_create = True
            st.rerun()

    # Instant 1-Click Focus Pills
    focus_map = {
        ":material/apps: All Cards": "All Cards",
        ":material/priority_high: Critical / High": "Critical / High",
        ":material/bug_report: Bugs": "Bugs Only",
        ":material/bolt: In Progress": "In Progress",
        ":material/block: Blocked": "Blocked Only",
        ":material/person: My Assigned": "My Assigned",
    }
    focus_opts = list(focus_map.keys())
    picked_focus = st.pills(
        "Quick Focus",
        focus_opts,
        default=focus_opts[0],
        selection_mode="single",
        label_visibility="collapsed",
        key="kb_focus_pills",
    )
    focus_filter = focus_map.get(picked_focus or focus_opts[0], "All Cards")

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

    tot_pts = sum(int(t.get("story_points", 2)) for t in filtered)
    done_pts = sum(int(t.get("story_points", 2)) for t in filtered if t.get("status") == "Done")
    in_prog_cnt = sum(1 for t in filtered if t.get("status") == "In Progress")
    backlog_cnt = sum(1 for t in filtered if t.get("status") == "Backlog")
    blocked_items = [t for t in filtered if t.get("status") == "Blocked"]
    pct = int((done_pts / tot_pts) * 100) if tot_pts else 0

    st.markdown(
        f"""
        <div class="ei-surface" style="padding:10px 16px; margin:6px 0 12px 0; display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:10px;">
            <div style="font-size:0.83rem; color:var(--ei-ink-mid); display:flex; flex-wrap:wrap; gap:14px; align-items:center;">
                <span><strong style="color:var(--ei-ink);">{len(filtered)}</strong> Issues</span>
                <span><strong style="color:var(--ei-teal);">{in_prog_cnt}</strong> In Progress</span>
                <span><strong style="color:var(--ei-indigo);">{backlog_cnt}</strong> Backlog</span>
                <span><strong style="color:var(--ei-rose);">{len(blocked_items)}</strong> Blocked</span>
                <span><strong style="color:var(--ei-emerald);">{done_pts}/{tot_pts} pts</strong> ({pct}%)</span>
            </div>
            <div style="display:flex; align-items:center; gap:8px;">
                <div style="width:130px; height:7px; background:var(--ei-subtle); border-radius:9999px; overflow:hidden;">
                    <div style="width:{pct}%; height:100%; background:linear-gradient(90deg,#0d9488,#4f46e5); border-radius:9999px;"></div>
                </div>
                <span style="font-size:0.78rem; font-weight:800; color:var(--ei-teal);">{pct}%</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not filtered:
        st.info("No issues match your current filters. Clear search or open Filters to broaden the view.")
        return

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
            if st.button("Open Details", type="primary", icon=":material/open_in_full:", use_container_width=True, key="kb_list_open_btn"):
                st.session_state.open_ticket_id = pick_open.split("]")[0].replace("[", "").strip()
                st.rerun()
        return

    # Prominent Blocker Banner in 4-column mode
    if col_mode == "4 Active Columns" and blocked_items:
        blk_tile = icon_tile("alert_triangle", color="#e11d48", bg="#ffe4e6", border="#fda4af", size=36, icon_size=18, radius=10)
        st.markdown(
            f"""
            <div class="ei-blocker-banner">
                {blk_tile}
                <div>
                    <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.89rem; color:var(--ei-blocker-title);">
                        {len(blocked_items)} Blocked Issue(s) Requiring Resolution
                    </div>
                    <div style="font-size:0.79rem; color:var(--ei-blocker-sub); margin-top:2px;">
                        Click any item below to inspect or switch Columns to "All 6 Stages" to view Blocked &amp; Backlog side-by-side.
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        b_cols = st.columns(min(3, len(blocked_items)))
        for idx, bt in enumerate(blocked_items[:3]):
            with b_cols[idx]:
                if st.button(f"[{bt['id']}] {bt.get('summary', '')[:26]}...", icon=":material/warning:", key=f"kb_blk_jump_{bt['id']}", use_container_width=True):
                    st.session_state.open_ticket_id = bt["id"]
                    st.rerun()
        st.write("")

    board_cols = ["To Do", "In Progress", "In Review", "Done"] if col_mode == "4 Active Columns" else list(AJWINE_STATUSES)

    def _draw_columns(subset, prefix):
        cols = st.columns(len(board_cols))
        for idx, stg in enumerate(board_cols):
            meta = STATUS_META[stg]
            items = [t for t in subset if t.get("status") == stg]
            c_pts = sum(int(t.get("story_points", 2)) for t in items)
            stg_ic = svg_icon(meta.get("svg", "layers"), size=14, color=meta["color"], stroke_width=2.2)
            with cols[idx]:
                st.markdown(
                    f"""
                    <div class="ei-col-header" style="background:{meta['bg']}; color:{meta['color']}; border:1px solid {meta['border']}; border-top:3px solid {meta['accent']};">
                        <span style="display:inline-flex; align-items:center; gap:7px;">
                            {stg_ic}
                            <span>{stg}</span>
                        </span>
                        <span style="background:#ffffff; color:{meta['color']}; border:1px solid {meta['border']}; padding:2px 8px; border-radius:9999px; font-family:'JetBrains Mono',monospace; font-size:0.71rem;">
                            {len(items)} · {c_pts}p
                        </span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if not items:
                    st.markdown(
                        '<div style="text-align:center; padding:18px 8px; color:#94a3b8; font-size:0.79rem; border:1px dashed #cbd5e1; border-radius:12px;">No cards in stage</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    for t in items:
                        render_ticket_card(t, tickets, key_prefix=f"{prefix}_{idx}")

    if swimlane == "None":
        _draw_columns(filtered, "std")
    elif swimlane == "By Team":
        ic = svg_icon("building", size=15, color="#4f46e5")
        for tm in sorted({t.get("team", "Unassigned") for t in filtered}):
            grp = [t for t in filtered if t.get("team") == tm]
            st.markdown(f'<div class="ei-swimlane">{ic}<span>Team: {_esc(tm)} ({len(grp)} issues)</span></div>', unsafe_allow_html=True)
            _draw_columns(grp, f"tm_{abs(hash(tm)) % 10000}")
    elif swimlane == "By Assignee":
        ic = svg_icon("user", size=15, color="#4f46e5")
        for ass in sorted({t.get("assigned_to", "Unassigned") for t in filtered}):
            grp = [t for t in filtered if t.get("assigned_to") == ass]
            st.markdown(f'<div class="ei-swimlane">{ic}<span>Assignee: {_esc(ass)} ({len(grp)} issues)</span></div>', unsafe_allow_html=True)
            _draw_columns(grp, f"as_{abs(hash(ass)) % 10000}")
    elif swimlane == "By Priority":
        ic = svg_icon("flag", size=15, color="#4f46e5")
        for pri in ["Critical", "High", "Medium", "Low"]:
            grp = [t for t in filtered if t.get("priority_str") == pri]
            if grp:
                st.markdown(f'<div class="ei-swimlane">{ic}<span>Priority: {pri} ({len(grp)} issues)</span></div>', unsafe_allow_html=True)
                _draw_columns(grp, f"pr_{pri}")
    elif swimlane == "By Component":
        ic = svg_icon("grid", size=15, color="#4f46e5")
        for comp in sorted({t.get("component", "General") for t in filtered}):
            grp = [t for t in filtered if t.get("component") == comp]
            st.markdown(f'<div class="ei-swimlane">{ic}<span>Component: {_esc(comp)} ({len(grp)} issues)</span></div>', unsafe_allow_html=True)
            _draw_columns(grp, f"cp_{abs(hash(comp)) % 10000}")


# ============================================================
# PAGE 3: PLANNING & ROADMAP
# ============================================================
def render_planning_and_roadmap(tickets, user_names):
    """Dedicated executive page for Backlog Grooming & Strategic Epics Roadmap."""
    render_page_header(
        "Planning & Roadmap",
        "Prioritize incoming backlog work into active sprints, calibrate story points, and monitor strategic epic progress.",
        badge_text="Sprint & Epics",
        badge_icon="calendar",
        variant="violet",
    )
    render_section_help("Planning & Roadmap")
    render_action_receipt(key_prefix="plan")

    tab_bl, tab_rm = st.tabs([":material/inbox: Backlog & Sprint Planner", ":material/rocket_launch: Epics & Milestones"])

    with tab_bl:
        _render_backlog_subview(tickets, user_names)

    with tab_rm:
        _render_roadmap_subview(tickets)


# ============================================================
# PAGE 4: INSIGHTS, STANDUP & STANDARDS
# ============================================================
def render_insights_and_standup(tickets):
    """Dedicated page for Team Velocity Analytics, Standup Export & Workflow/SLA Standards."""
    render_page_header(
        "Insights, Standup & Standards",
        "Monitor cross-team delivery velocity, export Markdown standup summaries, and review Ei workflow SLAs.",
        badge_text="Analytics & Reports",
        badge_icon="chart_bar",
        variant="ajwine",
    )
    render_section_help("Insights & Standup")

    tab_an, tab_st, tab_wf = st.tabs(
        [
            ":material/bar_chart: Team Analytics",
            ":material/description: Standup Generator",
            ":material/account_tree: Workflow & SLA",
        ]
    )

    with tab_an:
        _render_analytics_subview(tickets)

    with tab_st:
        _render_standup_subview(tickets)

    with tab_wf:
        _render_workflow_subview()


def render_agile_board(tickets, users, user_names):
    render_sprint_board(tickets, users, user_names)


def _render_backlog_subview(tickets, user_names):
    backlog_items = [t for t in tickets if t.get("status") in ("Backlog", "To Do", "Blocked")]
    if not backlog_items:
        st.success("Backlog is clear - no unstarted or blocked items waiting.")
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
            if st.button("Save Sprint Plan Changes", type="primary", icon=":material/save:", use_container_width=True, key="bl_save_btn"):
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
                set_action_receipt(
                    title="Sprint Plan Saved",
                    ticket_id=b_id,
                    subtitle=f"{target_t.get('summary', '')} · {new_sp} · {new_pts} pts · Owner: {new_ass} · Status: {new_st}",
                )
                st.toast(f"Saved sprint plan for {b_id}")
                st.rerun()
        with b2:
            if st.button("Open Issue Details", icon=":material/open_in_full:", use_container_width=True, key="bl_open_btn"):
                st.session_state.open_ticket_id = b_id
                st.rerun()


def _render_roadmap_subview(tickets):
    epic_colors = ["#0d9488", "#4f46e5", "#ea580c", "#7c3aed", "#059669"]

    for idx, ep in enumerate(DEFAULT_EPICS):
        ep_items = [t for t in tickets if t.get("epic") == ep]
        tot_p = sum(int(t.get("story_points", 2)) for t in ep_items)
        done_p = sum(int(t.get("story_points", 2)) for t in ep_items if t.get("status") == "Done")
        blk_cnt = sum(1 for t in ep_items if t.get("status") == "Blocked" or t.get("blocked_by"))
        pct = int((done_p / tot_p) * 100) if tot_p else 0
        accent = epic_colors[idx % len(epic_colors)]

        if tot_p > 0 and pct == 100:
            health, h_bg, h_fg = "Completed", "#d1fae5", "#047857"
        elif blk_cnt > 0:
            health, h_bg, h_fg = f"At Risk ({blk_cnt} Blocked)", "#ffe4e6", "#be123c"
        elif done_p > 0 or any(t.get("status") == "In Progress" for t in ep_items):
            health, h_bg, h_fg = "In Flight", "#ccfbf1", "#0f766e"
        else:
            health, h_bg, h_fg = "Planned", "#eef2ff", "#3730a3"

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
                with st.expander(f"View {len(ep_items)} linked issues", icon=":material/list:"):
                    for et in ep_items:
                        r1, r2 = st.columns([4.5, 1])
                        with r1:
                            st.markdown(
                                f"**[{et['id']}]** `{et.get('status')}` - {et.get('summary')} "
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

    _, _, dyn_teams_an = load_org_structure()
    f1, f2 = st.columns([2, 1])
    with f1:
        sel_team = st.selectbox("Filter Scope by Team", ["All Teams"] + dyn_teams_an, key="an_team")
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
            {"label": "Scoped Issues", "value": len(scoped), "sub": sel_team, "color": "#4f46e5", "svg": "layers"},
            {"label": "Delivered Points", "value": f"{done_pts}/{tot_pts}", "sub": f"{vel}% velocity", "color": "#059669", "svg": "trending_up"},
            {"label": "In-Flight Points", "value": f"{wip_pts} pts", "sub": "Currently moving", "color": "#0d9488", "svg": "bolt"},
            {"label": "Blockers", "value": blk_cnt, "sub": "Requires escalation", "color": "#e11d48", "svg": "alert_triangle"},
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
        for tm in dyn_teams_an:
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
                    icon=":material/download:",
                    use_container_width=True,
                )
        with d2:
            if scoped:
                st.download_button(
                    "Download Scoped Issues CSV",
                    data=pd.DataFrame(scoped).to_csv(index=False).encode("utf-8"),
                    file_name=f"ei_issues_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv",
                    icon=":material/download:",
                    use_container_width=True,
                )


def _render_standup_subview(tickets):
    st.caption("Generate copy-ready Markdown standup summaries for Slack, Zoho Cliq, or executive emails.")

    sel_sp = st.selectbox("Sprint Scope", ["All Sprints"] + DEFAULT_SPRINTS, index=0, key="st_sprint")
    rep = tickets if sel_sp == "All Sprints" else [t for t in tickets if t.get("sprint") == sel_sp]

    done_r = [t for t in rep if t.get("status") == "Done"]
    prog_r = [t for t in rep if t.get("status") == "In Progress"]
    rev_r = [t for t in rep if t.get("status") == "In Review"]
    blk_r = [t for t in rep if t.get("status") == "Blocked" or t.get("blocked_by")]
    todo_r = [t for t in rep if t.get("status") == "To Do"]

    lines = [
        f"### Ei Workspace Standup & Release Summary - {sel_sp}",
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
        [f"- **[{t['id']}]** {t.get('summary')} - Blocked by: `{t.get('blocked_by') or 'Dependency pending'}`" for t in blk_r]
        or ["- *No active blockers - all clear.*"]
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
            icon=":material/download:",
            use_container_width=True,
        )
    with c2:
        if rep:
            st.download_button(
                "Export Filtered Issues (.csv)",
                data=pd.DataFrame(rep).to_csv(index=False).encode("utf-8"),
                file_name=f"ajwine_{sel_sp.replace(' ', '_')}.csv",
                mime="text/csv",
                icon=":material/download:",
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
                        "Priority": f"P{v['level']} - {k}",
                        "First Response": v["sla_response"],
                        "Target Resolution": v["sla_resolve"],
                    }
                    for k, v in AJWINE_PRIORITIES.items()
                ]
            )
            st.dataframe(sla_df, width="stretch", hide_index=True)
