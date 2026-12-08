"""
Ei Workspace — Executive Personal Workspace & Dedicated Team Capacity Monitor.
100% Flat Vector Icons (Zero Emojis), De-cluttered Multi-Page Structure.
"""
import html
from datetime import datetime

import pandas as pd
import streamlit as st

from components import (
    render_action_receipt,
    render_kpi_row,
    render_page_header,
    render_ticket_card,
    render_unified_login,
    set_action_receipt,
)
from config import (
    AJWINE_PRIORITIES,
    AJWINE_STATUSES,
    DEPARTMENTS_LIST,
    STATUS_META,
    TEAMS_LIST,
    TICKET_JSON,
    USERS_JSON,
)
from icons import svg_icon
from storage import (
    SENDER_EMAIL,
    SENDER_PWD,
    extract_sent_from_address,
    get_user_by_name,
    load_org_structure,
    resolve_sender_credentials,
    save_data,
    search_tickets_engine,
    send_mail,
)
from views_guide import render_section_help


def _esc(v):
    return html.escape(str(v or ""))


# ============================================================
# DEDICATED PAGE: TEAM CAPACITY & WORKLOAD REBALANCER
# ============================================================
def render_team_capacity_page(tickets, users):
    """Dedicated Executive Team Capacity & Smart Workload Rebalancer page."""
    u_auth = st.session_state.get("user_auth")
    user_role = u_auth.get("role", "Guest") if isinstance(u_auth, dict) else "Guest"
    user_name = u_auth.get("name", "Guest") if isinstance(u_auth, dict) else "Guest"
    is_leader = (
        isinstance(u_auth, dict)
        and (
            any(r in user_role.lower() for r in ["head", "manager", "lead", "admin"])
            or bool(st.session_state.get("admin_auth"))
        )
    )

    render_page_header(
        "Team Capacity & Workload",
        "Monitor active story-point load across departments, identify bottlenecks early, and balance assignments fairly.",
        badge_text="Leadership Monitor" if is_leader else "Capacity Overview",
        badge_icon="users",
        variant="violet",
    )
    render_section_help("Team Capacity")
    render_action_receipt(key_prefix="capacity")

    departments_list, _, teams_list = load_org_structure()

    lc1, lc2 = st.columns(2)
    with lc1:
        scope_dept = st.selectbox("Filter Department", ["All Departments"] + departments_list, key="ld_dept")
    with lc2:
        scope_team = st.selectbox("Filter Team", ["All Teams"] + teams_list, key="ld_team")

    scoped_users = [u for u in users if u.get("status", "Active") == "Active"]
    if scope_dept != "All Departments":
        scoped_users = [u for u in scoped_users if u.get("department") == scope_dept]
    if scope_team != "All Teams":
        scoped_users = [u for u in scoped_users if u.get("team") == scope_team]

    scoped_names = {u["name"] for u in scoped_users}
    scoped_tickets = (
        tickets
        if (scope_dept == "All Departments" and scope_team == "All Teams")
        else [t for t in tickets if t.get("assigned_to") in scoped_names or t.get("team") == scope_team]
    )

    cap_rows = []
    OVERLOAD_THRESHOLD = 10
    AVAILABLE_THRESHOLD = 5

    for u in scoped_users:
        uname = u["name"]
        u_tix = [t for t in tickets if t.get("assigned_to") == uname]
        u_open = [t for t in u_tix if t.get("status") != "Done"]
        u_pts = sum(int(t.get("story_points", 2)) for t in u_open)
        u_blk = sum(1 for t in u_open if t.get("status") == "Blocked" or t.get("blocked_by"))
        u_hrs = sum(float(t.get("logged_hours", 0.0)) for t in u_tix)
        u_est = sum(float(t.get("estimated_hours", 4.0)) for t in u_open)

        if u_pts > OVERLOAD_THRESHOLD:
            cap_state = "Overloaded"
        elif u_pts <= AVAILABLE_THRESHOLD:
            cap_state = "Available"
        else:
            cap_state = "Balanced"

        cap_rows.append(
            {
                "Member": uname,
                "Role": u.get("role", "Member"),
                "Team": u.get("team", ""),
                "Active Issues": len(u_open),
                "Active Points": u_pts,
                "Est. Open Hrs": round(u_est, 1),
                "Logged Hrs": round(u_hrs, 1),
                "Blocked": u_blk,
                "Capacity Health": cap_state,
            }
        )

    unassigned_open = [t for t in scoped_tickets if t.get("assigned_to") == "Unassigned" and t.get("status") != "Done"]
    overloaded_members = [r for r in cap_rows if r["Capacity Health"] == "Overloaded"]
    available_members = sorted([r for r in cap_rows if r["Capacity Health"] == "Available"], key=lambda x: x["Active Points"])

    render_kpi_row(
        [
            {"label": "Monitored Members", "value": len(scoped_users), "sub": "Active team members", "color": "#4f46e5", "svg": "users"},
            {"label": "Overloaded (>10p)", "value": len(overloaded_members), "sub": "Needs rebalancing", "color": "#e11d48", "svg": "alert_triangle"},
            {"label": "Available Capacity", "value": len(available_members), "sub": "<= 5 active story pts", "color": "#059669", "svg": "check_circle"},
            {"label": "Unassigned Queue", "value": len(unassigned_open), "sub": "Ready for assignment", "color": "#ea580c", "svg": "inbox"},
        ]
    )

    st.write("")

    if cap_rows:
        # Executive Visual Capacity Cards (3-column grid)
        st.markdown("#### Member Capacity Overview")
        c_cols = st.columns(3)
        for idx, row in enumerate(sorted(cap_rows, key=lambda x: x["Active Points"], reverse=True)):
            state = row["Capacity Health"]
            if state == "Overloaded":
                bg, fg, bar = "#ffe4e6", "#be123c", "#e11d48"
            elif state == "Available":
                bg, fg, bar = "#d1fae5", "#047857", "#059669"
            else:
                bg, fg, bar = "#eef2ff", "#3730a3", "#4f46e5"
            load_pct = min(100, int((row["Active Points"] / 12.0) * 100))

            with c_cols[idx % 3]:
                with st.container(border=True):
                    st.markdown(
                        f"""
                        <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:8px;">
                            <div>
                                <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.95rem; color:var(--ei-ink);">{_esc(row['Member'])}</div>
                                <div style="font-size:0.76rem; color:var(--ei-ink-light);">{_esc(row['Role'])}</div>
                            </div>
                            <span class="ei-pill" style="background:{bg}; color:{fg};">{state}</span>
                        </div>
                        <div style="margin:10px 0 6px 0; display:flex; justify-content:space-between; font-size:0.78rem; color:var(--ei-ink-mid);">
                            <span><strong style="color:var(--ei-ink);">{row['Active Issues']}</strong> active issues</span>
                            <span><strong style="color:var(--ei-ink);">{row['Active Points']} pts</strong> · {row['Logged Hrs']}h logged</span>
                        </div>
                        <div style="width:100%; height:7px; background:var(--ei-subtle); border-radius:9999px; overflow:hidden;">
                            <div style="width:{load_pct}%; height:100%; background:{bar}; border-radius:9999px;"></div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

        st.write("")
        with st.expander("View Full Capacity Matrix Table", icon=":material/table_chart:"):
            st.dataframe(pd.DataFrame(cap_rows).sort_values("Active Points", ascending=False), width="stretch", hide_index=True)

    # Smart Workload Rebalancer
    st.write("")
    with st.container(border=True):
        st.markdown("#### Smart Workload Rebalancer")
        if not is_leader:
            st.info(
                f"Viewing capacity in read-only mode ({user_role}). Sign in as a Team Lead, Manager, Department Head, or Administrator to execute automated rebalancing."
            )
        else:
            st.caption(
                "Automatically assigns unassigned Backlog/To Do items or shifts excess To Do story points from overloaded members (>10 pts) to teammates with available capacity."
            )
            movable = []
            for ut in unassigned_open:
                if ut.get("status") in ("Backlog", "To Do"):
                    movable.append(("Unassigned", ut))
            for om in overloaded_members:
                om_movable = [
                    t
                    for t in tickets
                    if t.get("assigned_to") == om["Member"] and t.get("status") in ("Backlog", "To Do")
                ]
                om_movable.sort(key=lambda x: int(x.get("story_points", 2)))
                pts_now = om["Active Points"]
                for cand in om_movable:
                    if pts_now <= OVERLOAD_THRESHOLD:
                        break
                    movable.append((om["Member"], cand))
                    pts_now -= int(cand.get("story_points", 2))

            if not movable or not available_members:
                st.success("Team workload is balanced - no automated reassignments needed right now.")
            else:
                # Build transparent preview before applying rebalance
                sim_load = {r["Member"]: r["Active Points"] for r in cap_rows}
                preview_moves = []
                for src_name, tk in movable:
                    target_member = min(sim_load.keys(), key=lambda m: sim_load[m])
                    if target_member == src_name:
                        continue
                    preview_moves.append((tk, src_name, target_member))
                    sim_load[target_member] += int(tk.get("story_points", 2))
                    if src_name in sim_load:
                        sim_load[src_name] = max(0, sim_load[src_name] - int(tk.get("story_points", 2)))

                if not preview_moves:
                    st.success("Team workload is balanced - no automated reassignments needed right now.")
                else:
                    st.warning(f"Proposed rebalance: **{len(preview_moves)}** ticket(s) across **{len(available_members)}** available teammate(s).")
                    st.dataframe(
                        pd.DataFrame(
                            [
                                {
                                    "Ticket ID": tk["id"],
                                    "Summary": tk.get("summary", "")[:55],
                                    "Points": tk.get("story_points", 2),
                                    "Current Owner": src,
                                    "Proposed Owner": dst,
                                }
                                for tk, src, dst in preview_moves
                            ]
                        ),
                        width="stretch",
                        hide_index=True,
                    )
                    confirm_rebal = st.checkbox(
                        f"I confirm applying these {len(preview_moves)} workload reassignment(s)",
                        key="ld_rebal_confirm_chk",
                    )
                    if st.button(
                        "Confirm & Execute Smart Rebalance",
                        type="primary",
                        icon=":material/balance:",
                        disabled=not confirm_rebal,
                        key="ld_rebal_btn",
                    ):
                        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                        moved_log = []
                        first_tid = ""
                        for tk, src_name, target_member in preview_moves:
                            if not first_tid:
                                first_tid = tk["id"]
                            tk["assigned_to"] = target_member
                            if tk.get("status") == "Backlog":
                                tk["status"] = "To Do"
                            tk.setdefault("assigned_history", []).append(
                                {
                                    "from_status": tk.get("status"),
                                    "to_status": tk.get("status"),
                                    "assigned_to": target_member,
                                    "by": user_name,
                                    "timestamp": now_str,
                                    "note": f"Smart Rebalance from {src_name} to {target_member}",
                                }
                            )
                            moved_log.append(f"[{tk['id']}] {src_name} -> {target_member}")

                        if moved_log:
                            save_data(tickets, TICKET_JSON)
                            set_action_receipt(
                                title=f"Workload Rebalanced ({len(moved_log)} Ticket(s) Moved)",
                                ticket_id=first_tid,
                                subtitle=" · ".join(moved_log),
                            )
                            st.toast(f"Rebalanced {len(moved_log)} ticket(s)")
                            st.rerun()

    # Escalations & Blockers List
    st.write("")
    with st.container(border=True):
        st.markdown("#### Active Blockers & Critical Escalations")
        esc_items = [
            t
            for t in scoped_tickets
            if t.get("status") != "Done"
            and (t.get("status") == "Blocked" or t.get("blocked_by") or t.get("priority_str") == "Critical")
        ]
        if not esc_items:
            st.success("Zero blockers or critical escalations in this scope.")
        else:
            for et in esc_items:
                e1, e2 = st.columns([4.2, 1.1])
                with e1:
                    st.markdown(
                        f"**[{et['id']}]** {et.get('summary')} - "
                        f"`{et.get('status')}` · **{et.get('priority_str')}** · Owner: **{et.get('assigned_to')}**"
                        + (f" · Blocked by `{et['blocked_by']}`" if et.get("blocked_by") else "")
                    )
                with e2:
                    if st.button("Inspect", icon=":material/open_in_full:", key=f"ld_open_{et['id']}", use_container_width=True):
                        st.session_state.open_ticket_id = et["id"]
                        st.rerun()


# ============================================================
# DEDICATED PAGE: MY WORKSPACE (CLEAN 3-TAB PERSONAL HUB)
# ============================================================
def render_user_portal(tickets, users, user_names):
    if not st.session_state.get("user_auth"):
        render_unified_login(users, destination="My Workspace")
        return

    curr_auth = st.session_state.user_auth
    current_user = next(
        (u for u in users if u.get("id") == curr_auth.get("id") or u.get("name") == curr_auth.get("name")),
        curr_auth,
    )
    st.session_state.user_auth = current_user

    user_name = current_user.get("name", "User")
    user_email = current_user.get("email", "")
    user_email_pwd = current_user.get("email_password", "")
    user_role = current_user.get("role", "Member")

    email_badge = "Work Email Linked" if user_email_pwd else "Shared Workspace Email"
    render_page_header(
        f"My Workspace · {user_name}",
        f"{user_role} · {current_user.get('department', 'General')} · {current_user.get('team', '')}",
        badge_text=email_badge,
        badge_icon="user",
        variant="ajwine",
    )
    render_section_help("My Workspace")
    render_action_receipt(key_prefix="portal")

    my_assigned = [t for t in tickets if t.get("assigned_to") == user_name]
    my_active = [t for t in my_assigned if t.get("status") != "Done"]
    my_done = [t for t in my_assigned if t.get("status") == "Done"]
    my_submitted = [
        t
        for t in tickets
        if (user_email and t.get("email", "").strip().lower() == user_email.strip().lower())
        or t.get("name", "").strip().lower() == user_name.strip().lower()
    ]
    my_pts = sum(int(t.get("story_points", 2)) for t in my_active)
    my_hrs = sum(float(t.get("logged_hours", 0.0)) for t in my_assigned)

    render_kpi_row(
        [
            {"label": "Assigned Active", "value": len(my_active), "sub": f"{my_pts} active story pts", "color": "#4f46e5", "svg": "bolt"},
            {"label": "Completed by Me", "value": len(my_done), "sub": "Resolved & verified", "color": "#059669", "svg": "check_circle"},
            {"label": "Submitted by Me", "value": len(my_submitted), "sub": "Requests you reported", "color": "#0d9488", "svg": "send"},
            {"label": "Hours Logged", "value": f"{my_hrs:.1f}h", "sub": "Total tracked time", "color": "#ea580c", "svg": "clock"},
        ]
    )

    st.write("")

    tab_board, tab_submitted, tab_handover = st.tabs(
        [
            ":material/view_kanban: My Assigned Tasks",
            f":material/inbox: My Requests ({len(my_submitted)})",
            ":material/manage_accounts: Handover & Profile",
        ]
    )

    # TAB 1: MY ASSIGNED BOARD
    with tab_board:
        b1, b2 = st.columns([3, 1.2])
        with b1:
            u_search = st.text_input(
                "Filter my tasks",
                placeholder="Search by key, summary, priority, epic, or tag...",
                key="up_search",
                label_visibility="collapsed",
            ).strip()
        with b2:
            hide_done = st.checkbox("Hide Done", value=False, key="up_hide_done")

        scoped_my = search_tickets_engine(my_assigned, query=u_search) if u_search else my_assigned
        if not scoped_my:
            st.info("You currently have no matching tasks assigned. Visit **Create Request** or **Sprint Board** to pick up work.")
        else:
            stages = [s for s in AJWINE_STATUSES if not (hide_done and s == "Done")]
            active_stages = [
                s
                for s in stages
                if s in ("To Do", "In Progress", "In Review", "Done") or any(t.get("status") == s for t in scoped_my)
            ]
            cols = st.columns(len(active_stages))
            for idx, stg in enumerate(active_stages):
                items = [t for t in scoped_my if t.get("status") == stg]
                sm = STATUS_META[stg]
                stg_ic = svg_icon(sm.get("svg", "layers"), size=14, color=sm["color"], stroke_width=2.2)
                with cols[idx]:
                    st.markdown(
                        f"""
                        <div class="ei-col-header" style="background:{sm['bg']}; color:{sm['color']}; border:1px solid {sm['border']}; border-top:3px solid {sm['accent']};">
                            <span style="display:inline-flex; align-items:center; gap:6px;">{stg_ic}<span>{stg}</span></span>
                            <span style="background:#fff; padding:2px 7px; border-radius:9999px; font-family:'JetBrains Mono',monospace; font-size:0.71rem;">{len(items)}</span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if not items:
                        st.markdown(
                            '<div style="text-align:center; padding:16px 8px; color:#94a3b8; font-size:0.79rem; border:1px dashed #cbd5e1; border-radius:12px;">None</div>',
                            unsafe_allow_html=True,
                        )
                    else:
                        for mt in items:
                            render_ticket_card(mt, tickets, key_prefix=f"myb_{idx}")

    # TAB 2: MY SUBMITTED REQUESTS
    with tab_submitted:
        st.caption("Live progress, assignees, and updates on every ticket you submitted.")
        if not my_submitted:
            st.info("You have not submitted any requests yet.")
            if st.button("Submit Your First Request", type="primary", icon=":material/add_circle:", key="up_first_req"):
                st.session_state.active_page = "Create Request"
                st.rerun()
        else:
            for st_t in sorted(my_submitted, key=lambda x: x.get("timestamp", ""), reverse=True):
                st_m = STATUS_META.get(st_t.get("status", "To Do"), STATUS_META["To Do"])
                pri_m = AJWINE_PRIORITIES.get(st_t.get("priority_str", "Medium"), AJWINE_PRIORITIES["Medium"])
                with st.container(border=True):
                    r1, r2 = st.columns([4.2, 1.1])
                    with r1:
                        st.markdown(
                            f"**[{st_t['id']}] {st_t.get('summary', '')}**  \n"
                            f"<span class='ei-pill' style='background:{st_m['bg']}; color:{st_m['color']}; border:1px solid {st_m['border']};'>{st_t.get('status')}</span> &nbsp;"
                            f"<span class='ei-pill' style='background:{pri_m['bg']}; color:{pri_m['color']};'>{st_t.get('priority_str')}</span> &nbsp;"
                            f"<span style='font-size:0.82rem; color:#64748b;'>Owner: <strong>{_esc(st_t.get('assigned_to'))}</strong> · {_esc(st_t.get('team'))} · Submitted: {st_t.get('timestamp')}</span>",
                            unsafe_allow_html=True,
                        )
                    with r2:
                        if st.button("Open", icon=":material/open_in_full:", key=f"subm_open_{st_t['id']}", use_container_width=True):
                            st.session_state.open_ticket_id = st_t["id"]
                            st.rerun()

    # TAB 3: HANDOVER & PROFILE
    with tab_handover:
        col_re, col_prof = st.columns([1.05, 1])

        with col_re:
            with st.container(border=True):
                st.markdown("#### Reassign & Handover Task")
                st.caption("Transfer an active issue to a colleague with clear handover notes.")
                if not my_active:
                    st.info("You have no active tasks to reassign.")
                else:
                    colleagues = [u["name"] for u in users if u.get("name") != user_name and u.get("status", "Active") == "Active"]
                    if not colleagues:
                        st.warning("No other active team members available.")
                    else:
                        re_opts = [f"[{t['id']}] {t.get('summary', '')[:55]}" for t in my_active]
                        picked_re = st.selectbox("Select Task to Hand Off", re_opts, key="re_sel")
                        re_id = picked_re.split("]")[0].replace("[", "").strip()
                        sel_tk = next(t for t in tickets if t["id"] == re_id)

                        target_u = st.selectbox("Hand Off To*", colleagues, key="re_target")
                        reason = st.text_area("Handover Notes / Context*", placeholder="Share progress, blockers, and immediate next step...", height=85, key="re_reason")

                        n1, n2, n3 = st.columns(3)
                        with n1:
                            rn_new = st.checkbox("Email Assignee", value=True, key="re_nnew")
                        with n2:
                            rn_req = st.checkbox("Email Reporter", value=True, key="re_nreq")
                        with n3:
                            rn_adm = st.checkbox("Email Admin", value=False, key="re_nadm")
                        rn_cc = st.text_input("Additional CC", placeholder="manager@ei.study", key="re_cc")

                        ho_sender_ctx = resolve_sender_credentials(
                            preferred_user=current_user,
                            users_list=users,
                            context_label="User",
                        )
                        st.caption(f"Handover emails send from: **{ho_sender_ctx['display_label']}**")

                        confirm_ho = st.checkbox(
                            f"I confirm handing over [{re_id}] to {target_u} and dispatching selected emails",
                            key="re_confirm_chk",
                        )

                        if st.button("Confirm & Send Handover", type="primary", icon=":material/swap_horiz:", disabled=not confirm_ho, use_container_width=True, key="re_submit"):
                            if not reason.strip():
                                st.error("Please enter handover notes so your colleague has context.")
                            else:
                                now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                                sel_tk["assigned_to"] = target_u
                                sel_tk.setdefault("assigned_history", []).append(
                                    {
                                        "from_status": sel_tk.get("status"),
                                        "to_status": sel_tk.get("status"),
                                        "assigned_to": target_u,
                                        "by": user_name,
                                        "timestamp": now_str,
                                        "note": f"Handover to {target_u}: {reason.strip()}",
                                    }
                                )

                                delivery_report = []
                                target_obj = get_user_by_name(target_u, users)
                                if rn_new and target_obj and target_obj.get("email"):
                                    ok, msg = send_mail(
                                        target_obj["email"],
                                        f"Task Reassigned: [{re_id}] {sel_tk.get('summary')}",
                                        f"Hi {target_u},\n\n{user_name} handed over [{re_id}] \"{sel_tk.get('summary')}\" to you.\n\nHandover Notes:\n{reason.strip()}\n\nOpen Ei Workspace to continue.",
                                        cc_emails=rn_cc,
                                        from_email=ho_sender_ctx["from_email"],
                                        from_pwd=ho_sender_ctx["from_pwd"],
                                        from_name=ho_sender_ctx["from_name"],
                                        reply_to=ho_sender_ctx["reply_to"],
                                    )
                                    delivery_report.append(
                                        {
                                            "event": "Handover",
                                            "recipient": f"New Assignee ({target_u})",
                                            "email": target_obj["email"],
                                            "from_email": extract_sent_from_address(msg, ho_sender_ctx["from_email"]),
                                            "status": "sent" if ok else "failed",
                                            "detail": msg,
                                            "timestamp": now_str,
                                        }
                                    )
                                if rn_req and sel_tk.get("email"):
                                    ok, msg = send_mail(
                                        sel_tk["email"],
                                        f"Assignment Update: [{re_id}]",
                                        f"Hi {sel_tk.get('name')},\n\nYour request [{re_id}] has been reassigned to {target_u} by {user_name}.\nNotes: {reason.strip()}",
                                        cc_emails=rn_cc,
                                        from_email=ho_sender_ctx["from_email"],
                                        from_pwd=ho_sender_ctx["from_pwd"],
                                        from_name=ho_sender_ctx["from_name"],
                                        reply_to=ho_sender_ctx["reply_to"],
                                    )
                                    delivery_report.append(
                                        {
                                            "event": "Handover",
                                            "recipient": f"Reporter ({sel_tk.get('name')})",
                                            "email": sel_tk["email"],
                                            "from_email": extract_sent_from_address(msg, ho_sender_ctx["from_email"]),
                                            "status": "sent" if ok else "failed",
                                            "detail": msg,
                                            "timestamp": now_str,
                                        }
                                    )
                                if rn_adm:
                                    ok, msg = send_mail(
                                        SENDER_EMAIL,
                                        f"Task Reassigned: [{re_id}] -> {target_u}",
                                        f"Ticket [{re_id}] reassigned from {user_name} to {target_u}.\nReason: {reason.strip()}",
                                        cc_emails=rn_cc,
                                        from_email=ho_sender_ctx["from_email"],
                                        from_pwd=ho_sender_ctx["from_pwd"],
                                        from_name=ho_sender_ctx["from_name"],
                                        reply_to=ho_sender_ctx["reply_to"],
                                    )
                                    delivery_report.append(
                                        {
                                            "event": "Handover",
                                            "recipient": "Workspace Admin",
                                            "email": SENDER_EMAIL,
                                            "from_email": extract_sent_from_address(msg, ho_sender_ctx["from_email"]),
                                            "status": "sent" if ok else "failed",
                                            "detail": msg,
                                            "timestamp": now_str,
                                        }
                                    )

                                sel_tk.setdefault("delivery_log", []).extend(delivery_report)
                                save_data(tickets, TICKET_JSON)
                                set_action_receipt(
                                    title=f"Handover Confirmed ({user_name} -> {target_u})",
                                    ticket_id=re_id,
                                    subtitle=f"{sel_tk.get('summary', '')} · Note: {reason.strip()[:80]}",
                                    delivery_report=delivery_report,
                                )
                                st.toast(f"Reassigned {re_id} to {target_u}")
                                st.rerun()

        with col_prof:
            with st.container(border=True):
                st.markdown("#### Profile & Work Email Setup")
                st.caption("Link your Zoho Mail App Password so ticket updates and handovers arrive directly from your own work inbox.")
                with st.form("up_profile_form"):
                    st.text_input("Full Name", value=user_name, disabled=True)
                    st.text_input("Role & Team", value=f"{user_role} · {current_user.get('team', '')}", disabled=True)
                    new_email = st.text_input("Corporate Work Email*", value=user_email)
                    new_portal_pwd = st.text_input(
                        "Workspace Login Password*",
                        value=current_user.get("portal_password") or current_user.get("password", "user123"),
                        type="password",
                    )
                    new_email_pwd = st.text_input(
                        "Zoho Mail App Password (Optional)",
                        value=user_email_pwd,
                        type="password",
                        help="Add your Zoho Mail App Password so outgoing updates come directly from your work email. Leave blank to use the shared workspace email.",
                    )

                    b1, b2 = st.columns(2)
                    with b1:
                        save_prof = st.form_submit_button("Save Profile", type="primary", icon=":material/save:", use_container_width=True)
                    with b2:
                        test_smtp = st.form_submit_button("Send Test Email", icon=":material/mark_email_read:", use_container_width=True)

                    if save_prof:
                        if new_email.strip() and "@" in new_email and new_portal_pwd.strip():
                            current_user["email"] = new_email.strip()
                            current_user["portal_password"] = new_portal_pwd.strip()
                            current_user["email_password"] = new_email_pwd.strip()
                            for idx, u in enumerate(users):
                                if u.get("id") == current_user.get("id"):
                                    users[idx] = current_user
                                    break
                            save_data(users, USERS_JSON)
                            st.session_state.user_auth = current_user
                            st.success("Profile and work email settings saved.")
                            st.rerun()
                        else:
                            st.error("Please provide a valid work email and password.")

                    if test_smtp:
                        if new_email.strip() and new_email_pwd.strip():
                            ok, msg = send_mail(
                                new_email.strip(),
                                "Ei Workspace - Work Email Verified",
                                f"Hi {user_name},\n\nYour work email connection for {new_email.strip()} is verified and ready. Ticket updates you send will now come directly from your own inbox.\n\nEi Workspace",
                                from_email=new_email.strip(),
                                from_pwd=new_email_pwd.strip(),
                                from_name=user_name,
                                allow_fallback=False,
                            )
                            if ok:
                                st.success(msg)
                            else:
                                st.error(msg)
                        else:
                            st.warning("Enter both your Work Email and Zoho App Password to send a test email.")
