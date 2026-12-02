"""
Ei Workspace — Personal User Workspace, My Submitted Requests,
Reassignment Handover, Leadership Team Monitor (with Workload Rebalancer), & Profile/SMTP.
"""
from datetime import datetime

import pandas as pd
import streamlit as st

from components import (
    render_kpi_row,
    render_page_header,
    render_ticket_card,
    render_unified_login,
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
from storage import (
    SENDER_EMAIL,
    SENDER_PWD,
    get_user_by_name,
    save_data,
    search_tickets_engine,
    send_mail,
)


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
    is_leader = any(r in user_role.lower() for r in ["head", "manager", "lead", "admin"]) or bool(
        st.session_state.get("admin_auth")
    )

    email_badge = "Personal SMTP Connected" if user_email_pwd else "System Email Fallback"
    render_page_header(
        f"My Workspace · {user_name}",
        f"{user_role} · {current_user.get('department', 'General')} · {current_user.get('team', '')}",
        badge_text=email_badge,
        badge_bg="#f0fdf4" if user_email_pwd else "#f1f5f9",
        badge_color="#15803d" if user_email_pwd else "#475569",
    )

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
            {"label": "Assigned Active", "value": len(my_active), "sub": f"{my_pts} active story pts", "color": "#0e9289"},
            {"label": "Completed by Me", "value": len(my_done), "sub": "Resolved & verified", "color": "#16a34a"},
            {"label": "Submitted by Me", "value": len(my_submitted), "sub": "Requests you reported", "color": "#0284c7"},
            {"label": "Hours Logged", "value": f"{my_hrs:.1f}h", "sub": "Total tracked time", "color": "#ea580c"},
        ]
    )

    st.write("")

    tab_board, tab_submitted, tab_lead, tab_reassign, tab_profile = st.tabs(
        [
            "My Assigned Board",
            f"My Submitted Requests ({len(my_submitted)})",
            "Leadership Team Monitor",
            "Reassign & Handover",
            "Profile & Email Setup",
        ]
    )

    # ==========================================
    # TAB 1: MY ASSIGNED BOARD (ALL 6 STAGES VISIBLE)
    # ==========================================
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
            st.info("You currently have no matching tasks assigned. Visit **Create Request** or **Agile Board** to pick up work.")
        else:
            stages = [s for s in AJWINE_STATUSES if not (hide_done and s == "Done")]
            # Only show Backlog / Blocked columns if they have cards (or always show core 4 + any active Backlog/Blocked)
            active_stages = [
                s
                for s in stages
                if s in ("To Do", "In Progress", "In Review", "Done") or any(t.get("status") == s for t in scoped_my)
            ]
            cols = st.columns(len(active_stages))
            for idx, stg in enumerate(active_stages):
                items = [t for t in scoped_my if t.get("status") == stg]
                sm = STATUS_META[stg]
                with cols[idx]:
                    st.markdown(
                        f"""
                        <div class="ei-col-header" style="background:{sm['bg']}; color:{sm['color']}; border:1px solid {sm['border']};">
                            <span>{stg}</span>
                            <span style="background:#fff; padding:1px 7px; border-radius:9999px; font-family:'JetBrains Mono',monospace; font-size:0.72rem;">{len(items)}</span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if not items:
                        st.caption("None")
                    else:
                        for mt in items:
                            render_ticket_card(mt, tickets, key_prefix=f"myb_{idx}")

    # ==========================================
    # TAB 2: MY SUBMITTED REQUESTS
    # ==========================================
    with tab_submitted:
        st.markdown("#### Requests & Issues You Reported")
        st.caption("Track live progress, assignees, and updates on every ticket you submitted.")
        if not my_submitted:
            st.info("You haven't submitted any requests yet.")
            if st.button("+ Submit Your First Request", type="primary", key="up_first_req"):
                st.session_state.active_page = "Create Request"
                st.rerun()
        else:
            for st_t in sorted(my_submitted, key=lambda x: x.get("timestamp", ""), reverse=True):
                st_m = STATUS_META.get(st_t.get("status", "To Do"), STATUS_META["To Do"])
                pri_m = AJWINE_PRIORITIES.get(st_t.get("priority_str", "Medium"), AJWINE_PRIORITIES["Medium"])
                with st.container(border=True):
                    r1, r2 = st.columns([4.2, 1])
                    with r1:
                        st.markdown(
                            f"**[{st_t['id']}] {st_t.get('summary', '')}**  \n"
                            f"<span class='ei-pill' style='background:{st_m['bg']}; color:{st_m['color']}; border:1px solid {st_m['border']};'>{st_t.get('status')}</span> &nbsp;"
                            f"<span class='ei-pill' style='background:{pri_m['bg']}; color:{pri_m['color']};'>{st_t.get('priority_str')}</span> &nbsp;"
                            f"<span style='font-size:0.82rem; color:#64748b;'>Assignee: <strong>{st_t.get('assigned_to')}</strong> · Team: {st_t.get('team')} · Submitted: {st_t.get('timestamp')}</span>",
                            unsafe_allow_html=True,
                        )
                    with r2:
                        if st.button("Open", key=f"subm_open_{st_t['id']}", use_container_width=True):
                            st.session_state.open_ticket_id = st_t["id"]
                            st.rerun()

    # ==========================================
    # TAB 3: LEADERSHIP TEAM MONITOR (FULLY IMPLEMENTED!)
    # ==========================================
    with tab_lead:
        st.markdown("#### Leadership Team Monitor & Workload Rebalancer")
        if not is_leader:
            st.info(
                f"You are viewing read-only team capacity as **{user_role}**. "
                "Workload rebalancing controls are unlocked for Team Leads, Managers, Department Heads, and Administrators."
            )

        lc1, lc2 = st.columns(2)
        with lc1:
            scope_dept = st.selectbox("Filter Department", ["All Departments"] + DEPARTMENTS_LIST, key="ld_dept")
        with lc2:
            scope_team = st.selectbox("Filter Team", ["All Teams"] + TEAMS_LIST, key="ld_team")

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

        # Build Capacity Matrix per Member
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
                {"label": "Monitored Members", "value": len(scoped_users), "sub": "Active team members", "color": "#0e9289"},
                {"label": "Overloaded (>10p)", "value": len(overloaded_members), "sub": "Needs rebalancing", "color": "#dc2626"},
                {"label": "Available Capacity", "value": len(available_members), "sub": "≤5 active story pts", "color": "#16a34a"},
                {"label": "Unassigned Queue", "value": len(unassigned_open), "sub": "Ready for assignment", "color": "#ea580c"},
            ]
        )

        st.write("")
        if cap_rows:
            st.dataframe(pd.DataFrame(cap_rows).sort_values("Active Points", ascending=False), width="stretch", hide_index=True)

        # Smart Workload Rebalancer
        if is_leader:
            st.divider()
            st.markdown("##### Smart Workload Rebalancer")
            st.caption(
                "Automatically assigns unassigned Backlog/To Do items or shifts excess To Do story points from overloaded members (>10 pts) to teammates with available capacity."
            )
            movable = []
            # 1. Unassigned active items
            for ut in unassigned_open:
                if ut.get("status") in ("Backlog", "To Do"):
                    movable.append(("Unassigned", ut))
            # 2. Excess To Do / Backlog items from overloaded members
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
                st.success("Team workload is balanced — no automated reassignments needed right now.")
            else:
                st.warning(f"Identified **{len(movable)}** task(s) that can be balanced across **{len(available_members)}** available teammate(s).")
                if st.button("Execute Smart Workload Rebalance", type="primary", key="ld_rebal_btn"):
                    load_map = {r["Member"]: r["Active Points"] for r in cap_rows}
                    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                    moved_log = []
                    for src_name, tk in movable:
                        # Pick member with lowest current active points
                        target_member = min(load_map.keys(), key=lambda m: load_map[m])
                        if target_member == src_name:
                            continue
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
                                "note": f"Smart Rebalance from {src_name} → {target_member}",
                            }
                        )
                        load_map[target_member] += int(tk.get("story_points", 2))
                        if src_name in load_map:
                            load_map[src_name] = max(0, load_map[src_name] - int(tk.get("story_points", 2)))
                        moved_log.append(f"[{tk['id']}] {src_name} → {target_member}")

                    if moved_log:
                        save_data(tickets, TICKET_JSON)
                        st.success("Rebalanced: " + ", ".join(moved_log))
                        st.rerun()

        # Escalations & Blockers List
        st.divider()
        st.markdown("##### Active Blockers & Critical Escalations")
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
                e1, e2 = st.columns([4.2, 1])
                with e1:
                    st.markdown(
                        f"**[{et['id']}]** {et.get('summary')} — "
                        f"`{et.get('status')}` · **{et.get('priority_str')}** · Assignee: **{et.get('assigned_to')}**"
                        + (f" · Blocked by `{et['blocked_by']}`" if et.get("blocked_by") else "")
                    )
                with e2:
                    if st.button("Resolve / Open", key=f"ld_open_{et['id']}", use_container_width=True):
                        st.session_state.open_ticket_id = et["id"]
                        st.rerun()

    # ==========================================
    # TAB 4: REASSIGN & HANDOVER
    # ==========================================
    with tab_reassign:
        st.markdown("#### Reassign Task to a Colleague")
        st.caption("Cleanly hand off an active issue with handover notes and selective email notifications.")

        if not my_active:
            st.info("You have no active tasks to reassign.")
        else:
            colleagues = [u["name"] for u in users if u.get("name") != user_name and u.get("status", "Active") == "Active"]
            if not colleagues:
                st.warning("No other active team members available.")
            else:
                re_opts = [f"[{t['id']}] {t.get('summary', '')[:60]}" for t in my_active]
                picked_re = st.selectbox("Select Task to Hand Off", re_opts, key="re_sel")
                re_id = picked_re.split("]")[0].replace("[", "").strip()
                sel_tk = next(t for t in tickets if t["id"] == re_id)

                r1, r2 = st.columns(2)
                with r1:
                    with st.container(border=True):
                        st.markdown(f"**Key:** `{re_id}` · **{sel_tk.get('issue_type')}**")
                        st.markdown(f"**Summary:** {sel_tk.get('summary')}")
                        st.markdown(f"**Status:** `{sel_tk.get('status')}` · **Priority:** `{sel_tk.get('priority_str')}`")
                        st.markdown(f"**Reporter:** {sel_tk.get('name')} (`{sel_tk.get('email')}`)")
                with r2:
                    target_u = st.selectbox("Hand Off To*", colleagues, key="re_target")
                    reason = st.text_area("Handover Notes / Reason*", placeholder="Share context, current progress, and next step...", key="re_reason")

                n1, n2, n3 = st.columns(3)
                with n1:
                    rn_new = st.checkbox("Notify New Assignee", value=True, key="re_nnew")
                with n2:
                    rn_req = st.checkbox("Notify Reporter", value=True, key="re_nreq")
                with n3:
                    rn_adm = st.checkbox("Notify Admin", value=False, key="re_nadm")
                rn_cc = st.text_input("Additional CC", placeholder="manager@ei.study", key="re_cc")

                if st.button("Confirm Handover & Reassign", type="primary", use_container_width=True, key="re_submit"):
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
                        save_data(tickets, TICKET_JSON)

                        target_obj = get_user_by_name(target_u, users)
                        if rn_new and target_obj and target_obj.get("email"):
                            send_mail(
                                target_obj["email"],
                                f"Task Reassigned: [{re_id}] {sel_tk.get('summary')}",
                                f"Hi {target_u},\n\n{user_name} handed over [{re_id}] \"{sel_tk.get('summary')}\" to you.\n\nHandover Notes:\n{reason.strip()}\n\nOpen Ei Workspace to continue.",
                                cc_emails=rn_cc,
                                from_email=user_email,
                                from_pwd=user_email_pwd,
                            )
                        if rn_req and sel_tk.get("email"):
                            send_mail(
                                sel_tk["email"],
                                f"Assignment Update: [{re_id}]",
                                f"Hi {sel_tk.get('name')},\n\nYour request [{re_id}] has been reassigned to {target_u} by {user_name}.\nNotes: {reason.strip()}",
                                cc_emails=rn_cc,
                                from_email=user_email,
                                from_pwd=user_email_pwd,
                            )
                        if rn_adm:
                            send_mail(
                                SENDER_EMAIL,
                                f"Task Reassigned: [{re_id}] → {target_u}",
                                f"Ticket [{re_id}] reassigned from {user_name} to {target_u}.\nReason: {reason.strip()}",
                                cc_emails=rn_cc,
                                from_email=user_email,
                                from_pwd=user_email_pwd,
                            )
                        st.toast(f"Reassigned {re_id} to {target_u}")
                        st.rerun()

    # ==========================================
    # TAB 5: PROFILE & EMAIL CREDENTIALS
    # ==========================================
    with tab_profile:
        st.markdown("#### My Profile & Personal Zoho SMTP Setup")
        st.caption("Configure your corporate email and Zoho App Password so task emails send directly from your address.")

        with st.form("up_profile_form"):
            p1, p2 = st.columns(2)
            with p1:
                st.text_input("Full Name", value=user_name, disabled=True)
                new_email = st.text_input("Corporate Work Email*", value=user_email)
                new_portal_pwd = st.text_input(
                    "Workspace Login Password*",
                    value=current_user.get("portal_password") or current_user.get("password", "user123"),
                    type="password",
                )
            with p2:
                st.text_input("Role & Team", value=f"{user_role} · {current_user.get('team', '')}", disabled=True)
                new_email_pwd = st.text_input(
                    "Zoho Mail App Password (Optional)",
                    value=user_email_pwd,
                    type="password",
                    help="Leave blank to send notifications via the default Workspace system email.",
                )

            b1, b2 = st.columns(2)
            with b1:
                save_prof = st.form_submit_button("Save Profile & Credentials", type="primary", use_container_width=True)
            with b2:
                test_smtp = st.form_submit_button("Send Test Email", use_container_width=True)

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
                    st.success("Profile & email credentials saved!")
                    st.rerun()
                else:
                    st.error("Please provide a valid work email and password.")

            if test_smtp:
                if new_email.strip() and new_email_pwd.strip():
                    ok, msg = send_mail(
                        new_email.strip(),
                        "Ei Workspace — SMTP Connection Verified",
                        f"Hi {user_name},\n\nYour Zoho SMTP credentials for {new_email.strip()} are working properly.\n\n— Ei Workspace",
                        from_email=new_email.strip(),
                        from_pwd=new_email_pwd.strip(),
                    )
                    if ok:
                        st.success(msg)
                    else:
                        st.error(msg)
                else:
                    st.warning("Enter both your Work Email and Zoho App Password to run the test.")
