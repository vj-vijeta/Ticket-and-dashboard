"""
Ei Workspace — Admin Console: Issue Triage & Governance, Leaderboard,
User Management (with cascading Dept->Team), Directory CMS, & Required Cases Pack.
"""
import json
from datetime import datetime

import pandas as pd
import streamlit as st

from components import (
    end_session,
    render_action_receipt,
    render_kpi_row,
    render_page_header,
    render_unified_login,
    set_action_receipt,
)
from config import (
    AJWINE_PRIORITIES,
    AJWINE_STATUSES,
    COMPONENTS_LIST,
    DEFAULT_EPICS,
    DEFAULT_SPRINTS,
    DEPARTMENT_TEAMS_MAP,
    DEPARTMENTS_LIST,
    DIRECTORY_JSON,
    PRIORITY_INT_TO_STR,
    REQUEST_TEMPLATES,
    RESOLUTION_OPTIONS,
    STORY_POINT_HELP_TEXT,
    TEAMS_LIST,
    TICKET_JSON,
    USER_ROLE_OPTIONS,
    USERS_JSON,
)
from storage import (
    SENDER_EMAIL,
    SENDER_PWD,
    extract_sent_from_address,
    generate_short_id,
    get_actor_name,
    get_user_by_name,
    load_org_structure,
    merge_required_cases,
    resolve_sender_credentials,
    save_data,
    save_org_structure,
    search_tickets_engine,
    send_mail,
)
from views_guide import render_section_help


def render_admin_portal(tickets, users, user_names, directory):
    if not st.session_state.get("user_auth"):
        render_unified_login(users, destination="Admin Console")
        return

    if not st.session_state.get("admin_auth"):
        u = st.session_state.user_auth
        render_page_header(
            "Admin Console",
            "Governance, triage, user management, and directory publishing.",
            badge_text="Restricted Access",
            badge_icon="lock",
            variant="violet",
        )
        st.warning(
            f"Administrator privileges required. You are signed in as **{u.get('name')}** ({u.get('role')})."
        )
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Back to Sprint Board", type="primary", icon=":material/view_kanban:", use_container_width=True, key="adm_guard_board"):
                st.session_state.active_page = "Sprint Board"
                st.rerun()
        with c2:
            if st.button("Switch Account (Sign Out)", icon=":material/logout:", use_container_width=True, key="adm_guard_out"):
                end_session()
                st.rerun()
        return

    departments_list, dept_teams_map, teams_list = load_org_structure()

    render_page_header(
        "Admin Console",
        "Triage issues, monitor team & requester leaderboards, manage users, create teams & departments, and maintain the Enterprise Directory.",
        badge_text="Administrator",
        badge_icon="shield",
        variant="violet",
        stats=[(len(tickets), "Tickets"), (len(users), "Users"), (len(teams_list), "Teams"), (len(directory), "Platforms")],
    )
    render_section_help("Admin Console")
    render_action_receipt(key_prefix="admin")

    tab_triage, tab_leader, tab_users, tab_teams, tab_dir, tab_cases = st.tabs(
        [
            ":material/tune: Issue Triage",
            ":material/leaderboard: Leaderboard",
            ":material/group: Users",
            ":material/corporate_fare: Teams & Departments",
            ":material/apps: Directory CMS",
            ":material/backup: Starter Cases & Backup",
        ]
    )

    # ==========================================
    # TAB 1: ISSUE TRIAGE & GOVERNANCE
    # ==========================================
    with tab_triage:
        if not tickets:
            st.info("No tickets in the workspace yet. Visit **Templates & Required Cases** to load the starter cases pack.")
        else:
            c_f1, c_f2, c_f3 = st.columns([2, 1.4, 1.2])
            with c_f1:
                adm_search = st.text_input(
                    "Search issues",
                    placeholder="Key, summary, reporter, assignee, priority, epic...",
                    key="adm_search",
                ).strip()
            with c_f2:
                sel_pris = st.multiselect(
                    "Filter Priority",
                    list(AJWINE_PRIORITIES.keys()),
                    default=list(AJWINE_PRIORITIES.keys()),
                    key="adm_pri_filt",
                )
            with c_f3:
                sel_scope = st.selectbox("Queue Scope", ["All Issues", "Active Only", "Completed (Done)"], key="adm_scope")

            matched = search_tickets_engine(tickets, query=adm_search) if adm_search else list(tickets)
            matched = [t for t in matched if t.get("priority_str", "Medium") in sel_pris]
            if sel_scope == "Active Only":
                matched = [t for t in matched if t.get("status") != "Done"]
            elif sel_scope == "Completed (Done)":
                matched = [t for t in matched if t.get("status") == "Done"]

            if matched:
                df_view = pd.DataFrame(
                    [
                        {
                            "Key": t["id"],
                            "Type": t.get("issue_type"),
                            "Summary": t.get("summary"),
                            "Priority": f"P{t.get('priority', 3)} - {t.get('priority_str')}",
                            "Status": t.get("status"),
                            "Team": t.get("team"),
                            "Assignee": t.get("assigned_to"),
                            "Points": t.get("story_points"),
                            "Sprint": t.get("sprint"),
                            "Created": t.get("timestamp"),
                        }
                        for t in sorted(matched, key=lambda x: int(x.get("priority", 3)))
                    ]
                )
                st.dataframe(df_view, width="stretch", hide_index=True)
            else:
                st.info("No issues match the current filter.")

            st.divider()
            st.markdown("#### Full Issue Triage & Editor")

            edit_pool = matched if matched else tickets
            labels = [
                f"[{t['id']}] {t.get('summary', '')[:50]} — {t.get('status')} ({t.get('assigned_to')})"
                for t in edit_pool
            ]
            chosen = st.selectbox("Select Issue to Triage / Edit", labels, key="adm_triage_sel")
            tid = chosen.split("]")[0].replace("[", "").strip()
            curr_t = next(t for t in tickets if t["id"] == tid)

            with st.expander(f"Inspect Requirements & History for [{tid}]", expanded=False):
                st.markdown(f"**Reporter:** {curr_t.get('name')} (`{curr_t.get('email')}`)")
                st.markdown(f"**Requirements:**\n{curr_t.get('requirements', 'N/A')}")
                st.markdown(f"**Description:**\n{curr_t.get('description', 'N/A')}")
                if curr_t.get("url"):
                    st.markdown(f"**URL:** {curr_t['url']}")
                if curr_t.get("assigned_history"):
                    st.markdown("**Audit History:**")
                    for h in reversed(curr_t["assigned_history"]):
                        st.markdown(f"- `{h.get('timestamp')}` **{h.get('from_status')} → {h.get('to_status')}** ({h.get('by')}): {h.get('note')}")

            t_sum = st.text_input("Summary*", value=curr_t.get("summary", ""), key=f"adm_sum_{tid}")

            u1, u2, u3, u4 = st.columns(4)
            with u1:
                pri_opts = list(AJWINE_PRIORITIES.keys())
                cur_p_str = curr_t.get("priority_str", "Medium")
                new_p_str = st.selectbox("Priority", pri_opts, index=pri_opts.index(cur_p_str) if cur_p_str in pri_opts else 2, key=f"adm_p_{tid}")
            with u2:
                cur_s = curr_t.get("status", "To Do")
                new_s = st.selectbox("Workflow Status", AJWINE_STATUSES, index=AJWINE_STATUSES.index(cur_s) if cur_s in AJWINE_STATUSES else 1, key=f"adm_s_{tid}")
            with u3:
                ass_list = ["Unassigned"] + user_names
                cur_a = curr_t.get("assigned_to", "Unassigned")
                new_a = st.selectbox("Assignee", ass_list, index=ass_list.index(cur_a) if cur_a in ass_list else 0, key=f"adm_a_{tid}")
            with u4:
                pts_opts = [1, 2, 3, 5, 8, 13]
                cur_pts = int(curr_t.get("story_points", 2))
                new_pts = st.selectbox("Story Points", pts_opts, index=pts_opts.index(cur_pts) if cur_pts in pts_opts else 1, help=STORY_POINT_HELP_TEXT, key=f"adm_pts_{tid}")

            r1, r2, r3, r4 = st.columns(4)
            with r1:
                new_team = st.selectbox("Team", teams_list, index=teams_list.index(curr_t["team"]) if curr_t.get("team") in teams_list else 0, key=f"adm_tm_{tid}")
            with r2:
                new_comp = st.selectbox("Component", COMPONENTS_LIST, index=COMPONENTS_LIST.index(curr_t["component"]) if curr_t.get("component") in COMPONENTS_LIST else 0, key=f"adm_cp_{tid}")
            with r3:
                new_sp = st.selectbox("Sprint", DEFAULT_SPRINTS, index=DEFAULT_SPRINTS.index(curr_t["sprint"]) if curr_t.get("sprint") in DEFAULT_SPRINTS else 0, key=f"adm_sp_{tid}")
            with r4:
                new_ep = st.selectbox("Epic", DEFAULT_EPICS, index=DEFAULT_EPICS.index(curr_t["epic"]) if curr_t.get("epic") in DEFAULT_EPICS else 0, key=f"adm_ep_{tid}")

            b1, b2 = st.columns(2)
            with b1:
                new_blk = st.text_input("Blocked By (Key or Reason)", value=curr_t.get("blocked_by", ""), key=f"adm_blk_{tid}")
            with b2:
                res_opts = ["None"] + RESOLUTION_OPTIONS
                cur_res = curr_t.get("resolution") or "None"
                res_val = st.selectbox("Resolution (when Done)", res_opts, index=res_opts.index(cur_res) if cur_res in res_opts else (1 if new_s == "Done" else 0), key=f"adm_res_{tid}")

            adm_comment = st.text_area("Admin Note / Comment (logged to ticket & optional email)", key=f"adm_cm_{tid}", height=80)

            n1, n2, n3 = st.columns(3)
            with n1:
                n_rep = st.checkbox("Notify Reporter", value=True, key=f"adm_nr_{tid}")
            with n2:
                n_ass = st.checkbox("Notify Assignee", value=True, key=f"adm_na_{tid}")
            with n3:
                n_cc = st.text_input("Additional CC", placeholder="lead@ei.study", key=f"adm_cc_{tid}")

            triage_sender_ctx = resolve_sender_credentials(
                preferred_user=st.session_state.get("user_auth"),
                users_list=users,
                context_label="User",
            )
            st.caption(f"Outgoing ticket update notifications send from: **{triage_sender_ctx['display_label']}**")

            confirm_triage = st.checkbox(
                f"I confirm committing these updates to [{tid}] and sending selected email notifications",
                key=f"adm_cfm_chk_{tid}",
            )

            act1, act2 = st.columns([3, 1.3])
            with act1:
                if st.button("Confirm & Commit Triage Updates", type="primary", icon=":material/check_circle:", disabled=not confirm_triage, use_container_width=True, key=f"adm_commit_{tid}"):
                    if new_s == "Blocked" and not (new_blk.strip() or adm_comment.strip()):
                        st.error("Provide a Blocker Key/Reason or Admin Note before setting status to Blocked.")
                    elif not t_sum.strip():
                        st.error("Summary cannot be empty.")
                    else:
                        old_s = curr_t.get("status")
                        old_a = curr_t.get("assigned_to")
                        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                        actor_adm = get_actor_name()

                        curr_t["summary"] = t_sum.strip()
                        curr_t["priority_str"] = new_p_str
                        curr_t["priority"] = AJWINE_PRIORITIES[new_p_str]["level"]
                        curr_t["status"] = new_s
                        curr_t["assigned_to"] = new_a
                        if new_pts != cur_pts:
                            curr_t["story_points"] = new_pts
                            curr_t["estimated_hours"] = float(new_pts * 2)
                        curr_t["team"] = new_team
                        curr_t["component"] = new_comp
                        curr_t["sprint"] = new_sp
                        curr_t["epic"] = new_ep
                        curr_t["blocked_by"] = new_blk.strip()
                        curr_t["resolution"] = (res_val if res_val != "None" else "Done / Completed") if new_s == "Done" else ""

                        curr_t.setdefault("assigned_history", []).append(
                            {
                                "from_status": old_s,
                                "to_status": new_s,
                                "assigned_to": new_a,
                                "by": actor_adm,
                                "timestamp": now_str,
                                "note": adm_comment.strip() or new_blk.strip() or "Admin triage update",
                            }
                        )
                        if adm_comment.strip():
                            curr_t.setdefault("comments", []).append(
                                {"author": actor_adm, "timestamp": now_str, "text": adm_comment.strip()}
                            )

                        delivery_report = []
                        note_blk = f"\n\nNotes from {actor_adm}:\n{adm_comment.strip()}" if adm_comment.strip() else ""
                        if n_rep and curr_t.get("email"):
                            ok, msg = send_mail(
                                curr_t["email"],
                                f"Issue Update: [{tid}] ({new_s})",
                                f"Hi {curr_t.get('name', 'User')},\n\nYour issue [{tid}] \"{curr_t['summary']}\" was updated by {actor_adm}.\nStatus: {new_s} | Priority: {new_p_str} | Assignee: {new_a}{note_blk}\n\nBest regards,\n{actor_adm}",
                                cc_emails=n_cc,
                                from_email=triage_sender_ctx["from_email"],
                                from_pwd=triage_sender_ctx["from_pwd"],
                                from_name=triage_sender_ctx["from_name"],
                                reply_to=triage_sender_ctx["reply_to"],
                            )
                            delivery_report.append(
                                {
                                    "event": "Admin Triage",
                                    "recipient": f"Reporter ({curr_t.get('name', 'User')})",
                                    "email": curr_t["email"],
                                    "from_email": extract_sent_from_address(msg, triage_sender_ctx["from_email"]),
                                    "status": "sent" if ok else "failed",
                                    "detail": msg,
                                    "timestamp": now_str,
                                }
                            )
                        if n_ass and new_a != "Unassigned":
                            u_obj = get_user_by_name(new_a, users)
                            if u_obj and u_obj.get("email"):
                                ok, msg = send_mail(
                                    u_obj["email"],
                                    f"Task Assigned / Updated: [{tid}]",
                                    f"Hi {new_a},\n\n{actor_adm} assigned/updated [{tid}] \"{curr_t['summary']}\" for you.\nStatus: {new_s} | Priority: {new_p_str} | Sprint: {new_sp}{note_blk}",
                                    cc_emails=n_cc,
                                    from_email=triage_sender_ctx["from_email"],
                                    from_pwd=triage_sender_ctx["from_pwd"],
                                    from_name=triage_sender_ctx["from_name"],
                                    reply_to=triage_sender_ctx["reply_to"],
                                )
                                delivery_report.append(
                                    {
                                        "event": "Admin Triage",
                                        "recipient": f"Assignee ({new_a})",
                                        "email": u_obj["email"],
                                        "from_email": extract_sent_from_address(msg, triage_sender_ctx["from_email"]),
                                        "status": "sent" if ok else "failed",
                                        "detail": msg,
                                        "timestamp": now_str,
                                    }
                                )

                        curr_t.setdefault("delivery_log", []).extend(delivery_report)
                        save_data(tickets, TICKET_JSON)

                        set_action_receipt(
                            title=f"Admin Triage Committed ({old_s} -> {new_s})",
                            ticket_id=tid,
                            subtitle=f"{curr_t['summary']} · Assignee: {new_a} · Priority: {new_p_str}",
                            delivery_report=delivery_report,
                        )
                        st.toast(f"Committed changes for {tid}")
                        st.rerun()

            with act2:
                with st.popover("Delete Issue", use_container_width=True):
                    st.warning(f"Permanently delete **{tid}**?")
                    confirm_del = st.checkbox("Confirm permanent deletion", key=f"adm_del_chk_{tid}")
                    if st.button("Delete Now", type="primary", disabled=not confirm_del, use_container_width=True, key=f"adm_del_go_{tid}"):
                        tickets[:] = [x for x in tickets if x.get("id") != tid]
                        save_data(tickets, TICKET_JSON)
                        st.toast(f"Deleted ticket {tid}")
                        st.rerun()

    # ==========================================
    # TAB 2: LEADERBOARD & WORKLOAD
    # ==========================================
    with tab_leader:
        st.markdown("#### Requesters & Team Workload Breakdown")
        if not tickets:
            st.info("No tickets to analyze yet.")
        else:
            df = pd.DataFrame(tickets)
            for col_n, default_v in [
                ("assigned_to", "Unassigned"),
                ("name", "Unknown"),
                ("status", "To Do"),
                ("issue_type", "Task"),
                ("summary", ""),
                ("story_points", 2),
                ("timestamp", ""),
                ("priority_str", "Medium"),
            ]:
                if col_n not in df.columns:
                    df[col_n] = default_v
                df[col_n] = df[col_n].fillna(default_v)
            df["story_points"] = pd.to_numeric(df["story_points"], errors="coerce").fillna(0).astype(int)

            l1, l2 = st.columns(2)
            with l1:
                st.markdown("##### Top Requesters")
                lb = (
                    df.groupby("name")
                    .agg(Total_Submitted=("id", "count"), Active=("status", lambda x: sum(x != "Done")))
                    .reset_index()
                    .sort_values("Total_Submitted", ascending=False)
                )
                st.dataframe(lb, hide_index=True, width="stretch")
            with l2:
                st.markdown("##### Team Member Workload")
                td = (
                    df.groupby("assigned_to")
                    .agg(
                        Assigned=("id", "count"),
                        Active=("status", lambda x: sum(x != "Done")),
                        Points=("story_points", "sum"),
                    )
                    .reset_index()
                    .sort_values("Points", ascending=False)
                )
                st.dataframe(td, hide_index=True, width="stretch")

            st.divider()
            st.markdown("##### Issues by Requester")
            for _, row in lb.iterrows():
                r_name = row["name"]
                with st.expander(f"{r_name} ({row['Total_Submitted']} issues)"):
                    sub = df[df["name"] == r_name][["id", "issue_type", "summary", "priority_str", "status", "assigned_to", "story_points", "timestamp"]]
                    sub.columns = ["Key", "Type", "Summary", "Priority", "Status", "Assignee", "Points", "Created"]
                    st.dataframe(sub, hide_index=True, width="stretch")

    # ==========================================
    # TAB 3: USER MANAGEMENT (CASCADING DEPT -> TEAM)
    # ==========================================
    with tab_users:
        active_u = sum(1 for u in users if u.get("status", "Active") == "Active")
        admin_u = sum(1 for u in users if u.get("role") == "Administrator")
        render_kpi_row(
            [
                {"label": "Total Profiles", "value": len(users), "sub": "Registered users", "color": "#4f46e5", "svg": "users"},
                {"label": "Active Members", "value": active_u, "sub": f"{len(users) - active_u} inactive", "color": "#059669", "svg": "check_circle"},
                {"label": "Administrators", "value": admin_u, "sub": "Full console access", "color": "#7c3aed", "svg": "shield"},
                {"label": "Departments", "value": len(departments_list), "sub": f"{len(teams_list)} teams", "color": "#ea580c", "svg": "building"},
            ]
        )
        st.write("")

        tu_all, tu_add, tu_edit = st.tabs(["Directory", "Add New User", "Edit / Remove User"])

        with tu_all:
            f1, f2 = st.columns(2)
            with f1:
                fd = st.selectbox("Department", ["All Departments"] + departments_list, key="adm_u_fd")
            with f2:
                fr = st.selectbox("Role", ["All Roles"] + USER_ROLE_OPTIONS, key="adm_u_fr")
            fu = [
                u
                for u in users
                if (fd == "All Departments" or u.get("department") == fd)
                and (fr == "All Roles" or u.get("role") == fr)
            ]
            if fu:
                df_u = pd.DataFrame(
                    [
                        {
                            "ID": u.get("id", ""),
                            "Name": u.get("name", ""),
                            "Email": u.get("email", ""),
                            "Department": u.get("department", ""),
                            "Team": u.get("team", ""),
                            "Role": u.get("role", ""),
                            "Zoho SMTP": "Configured" if str(u.get("email_password", "")).strip() else "Not Set",
                            "Status": u.get("status", "Active"),
                        }
                        for u in fu
                    ]
                )
                st.dataframe(df_u, width="stretch", hide_index=True)
            else:
                st.info("No users match filter.")

        with tu_add:
            st.markdown("##### Add New Team Member")
            # Cascading Department -> Team placed outside form so team options update immediately!
            cd1, cd2 = st.columns(2)
            with cd1:
                nu_dept = st.selectbox("Department*", departments_list, key="adm_nu_dept")
            with cd2:
                nu_team = st.selectbox("Team*", dept_teams_map.get(nu_dept, teams_list), key="adm_nu_team")

            with st.form("adm_add_user_form", clear_on_submit=True):
                a1, a2 = st.columns(2)
                with a1:
                    nu_name = st.text_input("Full Name*")
                    nu_email = st.text_input("Work Email*", placeholder="name@ei.study")
                    nu_role = st.selectbox("Role*", USER_ROLE_OPTIONS, index=4)
                with a2:
                    nu_pwd = st.text_input("Portal Password*", value="user123")
                    nu_epwd = st.text_input("Zoho App Password (Optional)", type="password")
                    nu_stat = st.selectbox("Status", ["Active", "Inactive"])

                if st.form_submit_button("Create User", type="primary", use_container_width=True):
                    if not (nu_name.strip() and "@" in nu_email and nu_pwd.strip()):
                        st.error("Provide valid Full Name, Work Email, and Password.")
                    elif any(u.get("email", "").lower() == nu_email.strip().lower() for u in users):
                        st.error(f"Email `{nu_email}` is already registered.")
                    else:
                        uid = generate_short_id("USR", [u.get("id") for u in users])
                        users.append(
                            {
                                "id": uid,
                                "name": nu_name.strip(),
                                "email": nu_email.strip(),
                                "department": nu_dept,
                                "team": nu_team,
                                "role": nu_role,
                                "portal_password": nu_pwd.strip(),
                                "email_password": nu_epwd.strip(),
                                "status": nu_stat,
                            }
                        )
                        save_data(users, USERS_JSON)
                        ok_w, msg_w = send_mail(
                            nu_email.strip(),
                            "Welcome to Ei Workspace",
                            f"Hi {nu_name.strip()},\n\nYour Ei Workspace account is ready.\nDepartment: {nu_dept}\nTeam: {nu_team}\nRole: {nu_role}\nLogin Email: {nu_email.strip()}\nPassword: {nu_pwd.strip()}",
                            from_email=SENDER_EMAIL,
                            from_pwd=SENDER_PWD,
                            from_name="Ei Workspace",
                        )
                        set_action_receipt(
                            title=f"User Onboarded: {nu_name.strip()}",
                            ticket_id=uid,
                            subtitle=f"{nu_role} · {nu_dept} · {nu_team}",
                            delivery_report=[
                                {
                                    "event": "User Welcome Email",
                                    "recipient": f"New User ({nu_name.strip()})",
                                    "email": nu_email.strip(),
                                    "from_email": extract_sent_from_address(msg_w, SENDER_EMAIL),
                                    "status": "sent" if ok_w else "failed",
                                    "detail": msg_w,
                                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                                }
                            ],
                        )
                        st.rerun()

        with tu_edit:
            if not users:
                st.info("No users to edit.")
            else:
                u_labels = [f"{u.get('name')} — {u.get('role')} ({u.get('id')})" for u in users]
                picked_u = st.selectbox("Select User", u_labels, key="adm_eu_sel")
                u_idx = u_labels.index(picked_u)
                tu = users[u_idx]

                ed1, ed2 = st.columns(2)
                with ed1:
                    cur_d = tu.get("department", departments_list[0])
                    eu_dept = st.selectbox("Department", departments_list, index=departments_list.index(cur_d) if cur_d in departments_list else 0, key=f"eu_d_{tu['id']}")
                with ed2:
                    d_teams = dept_teams_map.get(eu_dept, teams_list) or teams_list
                    cur_tm = tu.get("team", d_teams[0])
                    eu_team = st.selectbox("Team", d_teams, index=d_teams.index(cur_tm) if cur_tm in d_teams else 0, key=f"eu_t_{tu['id']}")

                with st.form(f"adm_edit_u_{tu['id']}"):
                    e1, e2 = st.columns(2)
                    with e1:
                        eu_name = st.text_input("Full Name*", value=tu.get("name", ""))
                        eu_email = st.text_input("Work Email*", value=tu.get("email", ""))
                        cur_r = tu.get("role", "Member")
                        eu_role = st.selectbox("Role", USER_ROLE_OPTIONS, index=USER_ROLE_OPTIONS.index(cur_r) if cur_r in USER_ROLE_OPTIONS else 0)
                    with e2:
                        eu_pwd = st.text_input("Portal Password*", value=tu.get("portal_password") or "user123", type="password")
                        eu_epwd = st.text_input("Zoho App Password", value=tu.get("email_password", ""), type="password")
                        eu_stat = st.selectbox("Status", ["Active", "Inactive"], index=0 if tu.get("status", "Active") == "Active" else 1)

                    b1, b2 = st.columns(2)
                    with b1:
                        save_u = st.form_submit_button("Save Changes", type="primary", use_container_width=True)
                    with b2:
                        del_u = st.form_submit_button("Delete User", use_container_width=True)

                    if save_u:
                        if eu_name.strip() and "@" in eu_email and eu_pwd.strip():
                            old_n = tu.get("name")
                            tu.update(
                                {
                                    "name": eu_name.strip(),
                                    "email": eu_email.strip(),
                                    "department": eu_dept,
                                    "team": eu_team,
                                    "role": eu_role,
                                    "portal_password": eu_pwd.strip(),
                                    "email_password": eu_epwd.strip(),
                                    "status": eu_stat,
                                }
                            )
                            if old_n != eu_name.strip():
                                for tk in tickets:
                                    if tk.get("assigned_to") == old_n:
                                        tk["assigned_to"] = eu_name.strip()
                                save_data(tickets, TICKET_JSON)
                            save_data(users, USERS_JSON)
                            cur_auth = st.session_state.get("user_auth")
                            if isinstance(cur_auth, dict) and cur_auth.get("id") == tu.get("id"):
                                st.session_state.user_auth = dict(tu)
                            st.success(f"Updated {eu_name.strip()}.")
                            st.rerun()
                        else:
                            st.error("Valid Name, Email, and Password are required.")

                    if del_u:
                        del_name = tu.get("name")
                        for tk in tickets:
                            if tk.get("assigned_to") == del_name:
                                tk["assigned_to"] = "Unassigned"
                        save_data(tickets, TICKET_JSON)
                        users.pop(u_idx)
                        save_data(users, USERS_JSON)
                        st.success(f"Deleted user {del_name} and unassigned their tasks.")
                        st.rerun()

    # ==========================================
    # TAB 4: TEAMS & DEPARTMENTS MANAGER
    # ==========================================
    with tab_teams:
        st.markdown("#### Teams & Departments Architecture")
        st.caption("Create new teams or departments live - changes sync immediately to User Management, New Request intake, Sprint Board filters, and Team Capacity.")

        org_rows = []
        for dept in departments_list:
            for tm in dept_teams_map.get(dept, []):
                m_cnt = sum(1 for u in users if u.get("team") == tm and u.get("status", "Active") == "Active")
                t_cnt = sum(1 for tk in tickets if tk.get("team") == tm and tk.get("status") != "Done")
                org_rows.append(
                    {
                        "Department": dept,
                        "Team": tm,
                        "Active Members": m_cnt,
                        "Open Tickets": t_cnt,
                    }
                )
        if org_rows:
            st.dataframe(pd.DataFrame(org_rows), width="stretch", hide_index=True)

        st.write("")
        tm_c1, tm_c2 = st.columns(2)
        with tm_c1:
            with st.container(border=True):
                st.markdown("##### Add New Team to a Department")
                with st.form("adm_add_team_form", clear_on_submit=True):
                    parent_dept = st.selectbox("Parent Department*", departments_list)
                    new_team_name = st.text_input("New Team Name*", placeholder="e.g., AI & Automation Engineering Team")
                    if st.form_submit_button("Add Team", type="primary", icon=":material/group_add:", use_container_width=True):
                        clean_tm = new_team_name.strip()
                        if not clean_tm:
                            st.error("Please enter a team name.")
                        elif any(clean_tm.lower() == existing.lower() for existing in teams_list):
                            st.error(f"Team `{clean_tm}` already exists.")
                        else:
                            dept_teams_map.setdefault(parent_dept, []).append(clean_tm)
                            save_org_structure(departments_list, dept_teams_map)
                            st.success(f"Created team **{clean_tm}** under **{parent_dept}**.")
                            st.rerun()

            st.write("")
            with st.container(border=True):
                st.markdown("##### Create New Department")
                with st.form("adm_add_dept_form", clear_on_submit=True):
                    new_dept_name = st.text_input("Department Name*", placeholder="e.g., AI Research & Innovation")
                    starter_team = st.text_input("Initial Starter Team*", placeholder="e.g., Applied AI & ML Team")
                    if st.form_submit_button("Create Department", type="primary", icon=":material/add_business:", use_container_width=True):
                        cd = new_dept_name.strip()
                        st_tm = starter_team.strip()
                        if not (cd and st_tm):
                            st.error("Provide both a Department Name and an initial Starter Team.")
                        elif any(cd.lower() == d.lower() for d in departments_list):
                            st.error(f"Department `{cd}` already exists.")
                        else:
                            departments_list.append(cd)
                            dept_teams_map[cd] = [st_tm]
                            save_org_structure(departments_list, dept_teams_map)
                            st.success(f"Created department **{cd}** with team **{st_tm}**.")
                            st.rerun()

        with tm_c2:
            with st.container(border=True):
                st.markdown("##### Rename or Remove an Existing Team")
                st.caption("Renaming automatically migrates all assigned users and tickets to the new team name.")
                if not teams_list:
                    st.info("No teams available.")
                else:
                    picked_tm = st.selectbox("Select Team", teams_list, key="adm_manage_tm_sel")
                    owner_dept = next((d for d in departments_list if picked_tm in dept_teams_map.get(d, [])), departments_list[0])
                    st.caption(f"Department: **{owner_dept}**")

                    rename_val = st.text_input("Rename Team To", value=picked_tm, key="adm_rename_tm_in")
                    rb1, rb2 = st.columns(2)
                    with rb1:
                        if st.button("Save Rename", type="primary", icon=":material/edit:", use_container_width=True, key="adm_rename_tm_btn"):
                            rn = rename_val.strip()
                            if not rn or rn == picked_tm:
                                st.warning("Enter a different team name to rename.")
                            elif any(rn.lower() == x.lower() for x in teams_list):
                                st.error(f"Team `{rn}` already exists.")
                            else:
                                dept_teams_map[owner_dept] = [rn if x == picked_tm else x for x in dept_teams_map.get(owner_dept, [])]
                                save_org_structure(departments_list, dept_teams_map)
                                for u in users:
                                    if u.get("team") == picked_tm:
                                        u["team"] = rn
                                save_data(users, USERS_JSON)
                                for tk in tickets:
                                    if tk.get("team") == picked_tm:
                                        tk["team"] = rn
                                save_data(tickets, TICKET_JSON)
                                st.success(f"Renamed `{picked_tm}` to `{rn}` across all users and tickets.")
                                st.rerun()
                    with rb2:
                        if st.button("Remove Team", icon=":material/delete:", use_container_width=True, key="adm_remove_tm_btn"):
                            if len(dept_teams_map.get(owner_dept, [])) <= 1:
                                st.error("A department must keep at least 1 team. Add another team first.")
                            else:
                                fallback_tm = next(x for x in dept_teams_map[owner_dept] if x != picked_tm)
                                dept_teams_map[owner_dept] = [x for x in dept_teams_map[owner_dept] if x != picked_tm]
                                save_org_structure(departments_list, dept_teams_map)
                                for u in users:
                                    if u.get("team") == picked_tm:
                                        u["team"] = fallback_tm
                                save_data(users, USERS_JSON)
                                for tk in tickets:
                                    if tk.get("team") == picked_tm:
                                        tk["team"] = fallback_tm
                                save_data(tickets, TICKET_JSON)
                                st.success(f"Removed `{picked_tm}` and migrated members/tickets to `{fallback_tm}`.")
                                st.rerun()

    # ==========================================
    # TAB 5: DIRECTORY CMS
    # ==========================================
    with tab_dir:
        st.markdown("#### Enterprise Apps & Dashboards Directory CMS")
        td_pub, td_edit = st.tabs(["Publish New Tool", "Edit / Delete Existing"])
        cats = ["Application", "Dashboard for School", "Internal Dashboard", "Content & Campaign", "Other"]

        with td_pub:
            with st.form("adm_dir_add", clear_on_submit=True):
                p_title = st.text_input("Tool Name*")
                p_type = st.selectbox("Category", cats)
                p_url = st.text_input("Live URL", placeholder="https://...")
                p_desc = st.text_area("Overview / Description*", height=100)
                p_usage = st.text_area("Step-by-Step Usage Guide", height=120)
                if st.form_submit_button("Publish to Directory", type="primary", use_container_width=True):
                    if p_title.strip() and p_desc.strip():
                        directory.append(
                            {
                                "title": p_title.strip(),
                                "type": p_type,
                                "url": p_url.strip(),
                                "description": p_desc.strip(),
                                "usage": p_usage.strip(),
                            }
                        )
                        save_data(directory, DIRECTORY_JSON)
                        st.success(f"Published '{p_title.strip()}' to Directory.")
                        st.rerun()
                    else:
                        st.error("Tool Name and Description are required.")

        with td_edit:
            if not directory:
                st.info("Directory is empty.")
            else:
                titles = [d.get("title", "Untitled") for d in directory]
                sel_d = st.selectbox("Select Tool", titles, key="adm_dir_sel")
                d_idx = titles.index(sel_d)
                item = directory[d_idx]

                with st.form(f"adm_dir_edit_{d_idx}"):
                    et = st.text_input("Tool Name*", value=item.get("title", ""))
                    cur_c = item.get("type", "Other")
                    ec = st.selectbox("Category", cats, index=cats.index(cur_c) if cur_c in cats else 4)
                    eu = st.text_input("Live URL", value=item.get("url", ""))
                    ed = st.text_area("Description*", value=item.get("description", ""), height=100)
                    eus = st.text_area("Usage Guide", value=item.get("usage", ""), height=120)

                    b1, b2 = st.columns(2)
                    with b1:
                        upd = st.form_submit_button("Update Tool", type="primary", use_container_width=True)
                    with b2:
                        rmv = st.form_submit_button("Delete Tool", use_container_width=True)

                    if upd:
                        if et.strip() and ed.strip():
                            directory[d_idx] = {"title": et.strip(), "type": ec, "url": eu.strip(), "description": ed.strip(), "usage": eus.strip()}
                            save_data(directory, DIRECTORY_JSON)
                            st.success(f"Updated '{et.strip()}'.")
                            st.rerun()
                        else:
                            st.error("Tool Name and Description are required.")
                    if rmv:
                        directory.pop(d_idx)
                        save_data(directory, DIRECTORY_JSON)
                        st.success(f"Removed '{sel_d}'.")
                        st.rerun()

    # ==========================================
    # TAB 5: TEMPLATES & REQUIRED CASES PACK
    # ==========================================
    with tab_cases:
        st.markdown("#### Required Cases Pack & Clean Templates Library")
        st.caption("Ensure all reference Ei operational cases are present in the board, or export full workspace backups.")

        rc1, rc2 = st.columns([1.4, 1])
        with rc1:
            with st.container(border=True):
                st.markdown("##### Load / Restore Required Cases Pack")
                st.write(
                    "Populates 8 comprehensive reference tickets covering **all 6 workflow stages** "
                    "(`Backlog`, `To Do`, `In Progress`, `In Review`, `Blocked`, `Done`), all issue types "
                    "(`Story`, `Bug`, `Task`, `Campaign`, `Epic`), subtasks, work logs, blockers, and comments. "
                    "Safe & idempotent — existing tickets are preserved."
                )
                if st.button("Load Missing Required Cases", type="primary", use_container_width=True, key="adm_load_cases"):
                    _, added = merge_required_cases(tickets)
                    if added:
                        st.success(f"Loaded {added} required case(s) into the workspace!")
                        st.rerun()
                    else:
                        st.info("All required cases are already present in the database.")
        with rc2:
            with st.container(border=True):
                st.markdown("##### Export Workspace JSON Backup")
                st.write("Download a snapshot of tickets, users, and directory records.")
                snapshot = json.dumps({"tickets": tickets, "users": users, "directory": directory}, indent=2).encode("utf-8")
                st.download_button(
                    "Download Full Backup (.json)",
                    data=snapshot,
                    file_name=f"ei_workspace_backup_{datetime.now().strftime('%Y%m%d_%H%M')}.json",
                    mime="application/json",
                    use_container_width=True,
                )

        st.divider()
        st.markdown("##### Built-In Clean Request Templates (8 Cases)")
        tpl_df = pd.DataFrame(
            [
                {
                    "Template": tp["label"],
                    "Type": tp["issue_type"],
                    "Priority": tp["priority"],
                    "Points": tp["story_points"],
                    "Default Team": tp["team"],
                    "Component": tp["component"],
                    "Starter Subtasks": len(tp.get("subtasks", [])),
                }
                for tp in REQUEST_TEMPLATES
            ]
        )
        st.dataframe(tpl_df, width="stretch", hide_index=True)
