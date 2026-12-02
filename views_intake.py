"""
Ei Workspace — Streamlined Request/Issue Intake (with 1-Click Clean Templates)
& Self-Service Request Status Tracker.
"""
import html
from datetime import datetime

import streamlit as st

from components import (
    render_page_header,
    render_status_stepper,
    render_story_point_help_box,
)
from config import (
    AJWINE_ISSUE_TYPES,
    AJWINE_PRIORITIES,
    COMPONENTS_LIST,
    DEFAULT_EPICS,
    DEFAULT_SPRINTS,
    REQUEST_TEMPLATES,
    STATUS_META,
    STORY_POINT_HELP_TEXT,
    SUPPORT_TYPES,
    TEAMS_LIST,
    TICKET_JSON,
)
from storage import (
    SENDER_EMAIL,
    SENDER_PWD,
    generate_short_id,
    get_actor_name,
    get_user_by_name,
    save_data,
    send_mail,
)


def _esc(v):
    return html.escape(str(v or ""))


def _route_defaults_from_support_type(support_type):
    if any(k in support_type for k in ["Bug", "Error"]):
        return "Bug", "Core Engineering & Platform Team", "Data & Analytics Pipeline"
    if any(k in support_type for k in ["Poster", "Creative", "Content", "Copywriting", "Video", "Social"]):
        return "Campaign", "Campaigns & Content Strategy Team", "Marketing & Creative Campaigns"
    if any(k in support_type for k in ["Email", "WhatsApp"]):
        return "Campaign", "Digital Marketing & Broadcast Team", "Mail Automation Engine"
    if "School" in support_type or "ATS" in support_type:
        return "Task", "School Relationship Management Team", "School Dashboards Directory"
    if "New Dashboard" in support_type:
        return "Story", "Data Engineering & SQL Analytics Team", "Data & Analytics Pipeline"
    if "Dashboard" in support_type or "SQL" in support_type or "Data Extraction" in support_type:
        return "Task", "Data Engineering & SQL Analytics Team", "Data & Analytics Pipeline"
    return "Task", "Core Engineering & Platform Team", "General"


def render_create_request_or_issue(tickets, users, user_names):
    """Unified Intake with 1-Click Clean Templates + Simple Request & Full Agile Issue modes."""
    render_page_header(
        "Create Request or Issue",
        "Pick a ready-to-use template for common Ei workflows, or submit a custom request or engineering issue.",
        badge_text="Clean Templates",
    )

    # Check if we just submitted a ticket so we show a helpful confirmation card
    last_created = st.session_state.get("last_created_ticket")
    if isinstance(last_created, dict):
        with st.container(border=True):
            st.success(
                f"Created **[{last_created['id']}] {last_created['summary']}** "
                f"— routed to **{last_created['assigned_to']}** ({last_created['team']})."
            )
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                if st.button("Open Issue Details", type="primary", use_container_width=True, key="post_open_dlg"):
                    st.session_state.open_ticket_id = last_created["id"]
                    st.session_state.last_created_ticket = None
                    st.rerun()
            with c2:
                if st.button("View on Agile Board", use_container_width=True, key="post_go_board"):
                    st.session_state.last_created_ticket = None
                    st.session_state.active_page = "Agile Board"
                    st.rerun()
            with c3:
                if st.button("Track Status", use_container_width=True, key="post_go_track"):
                    st.session_state.track_query_prefill = last_created["id"]
                    st.session_state.last_created_ticket = None
                    st.session_state.active_page = "Track Request"
                    st.rerun()
            with c4:
                if st.button("Dismiss", use_container_width=True, key="post_dismiss"):
                    st.session_state.last_created_ticket = None
                    st.rerun()
        st.write("")

    # Handle deep-link prefill from Apps & Guides ("Report Issue for this Tool")
    tool_prefill = st.session_state.pop("prefill_tool_context", None)
    if isinstance(tool_prefill, dict):
        st.session_state.selected_tpl_id = "custom_tool"
        st.session_state.tpl_override = {
            "label": f"Tool Support: {tool_prefill.get('title', '')}",
            "support_type": "Existing Dashboard Modification",
            "issue_type": "Task",
            "priority": "Medium",
            "story_points": 3,
            "team": "Core Engineering & Platform Team",
            "component": "General",
            "epic": DEFAULT_EPICS[0],
            "summary": f"[{tool_prefill.get('title', '')}] Support / Enhancement Request",
            "url": tool_prefill.get("url", ""),
            "requirements": f"Tool: {tool_prefill.get('title', '')}\nRequested change or issue observed:\n- ",
            "description": f"Submitted directly from Ei Apps & Guides for {tool_prefill.get('title', '')}.",
            "subtasks": ["Reproduce / review requested change", "Implement & verify update"],
        }

    # --- STEP 1: 1-CLICK TEMPLATE GALLERY ---
    st.markdown("#### 1. Choose a Clean Template *(Optional — pre-fills best-practice fields & checklist)*")
    active_tpl_id = st.session_state.get("selected_tpl_id", "")

    for row_start in (0, 4):
        row_tpls = REQUEST_TEMPLATES[row_start : row_start + 4]
        t_cols = st.columns(4)
        for col, tpl in zip(t_cols, row_tpls):
            is_sel = active_tpl_id == tpl["id"]
            with col:
                with st.container(border=True):
                    border_tag = "#0e9289" if is_sel else "#64748b"
                    bg_tag = "#e6f6f4" if is_sel else "#f1f5f9"
                    st.markdown(
                        f"""
                        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                            <span style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.9rem; color:#18181c;">{_esc(tpl['label'])}</span>
                        </div>
                        <span class="ei-pill" style="background:{bg_tag}; color:{border_tag}; margin-bottom:6px;">{_esc(tpl['tag'])}</span>
                        <div style="font-size:0.79rem; color:#64748b; min-height:36px; line-height:1.35; margin:4px 0 8px 0;">
                            {_esc(tpl['short_desc'])}
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if st.button(
                        "Selected ✓" if is_sel else "Use Template",
                        key=f"tpl_use_{tpl['id']}",
                        type="primary" if is_sel else "secondary",
                        use_container_width=True,
                    ):
                        if is_sel:
                            st.session_state.selected_tpl_id = ""
                            st.session_state.tpl_override = None
                        else:
                            st.session_state.selected_tpl_id = tpl["id"]
                            st.session_state.tpl_override = None
                        st.rerun()

    # Resolve currently selected template object
    active_tpl = None
    if active_tpl_id == "custom_tool" and isinstance(st.session_state.get("tpl_override"), dict):
        active_tpl = st.session_state.tpl_override
    elif active_tpl_id:
        active_tpl = next((x for x in REQUEST_TEMPLATES if x["id"] == active_tpl_id), None)

    if active_tpl:
        bc1, bc2 = st.columns([4.5, 1])
        with bc1:
            st.info(
                f"Active Template: **{active_tpl['label']}** — pre-filled below with "
                f"**{len(active_tpl.get('subtasks', []))} starter checklist items**."
            )
        with bc2:
            if st.button("Clear Template", use_container_width=True, key="clr_active_tpl"):
                st.session_state.selected_tpl_id = ""
                st.session_state.tpl_override = None
                st.rerun()

    st.write("")
    st.markdown("#### 2. Complete Request / Issue Details")

    u_auth = st.session_state.get("user_auth") or {}
    default_name = u_auth.get("name", "")
    default_email = u_auth.get("email", "")
    assign_options = ["Unassigned"] + user_names

    tab_simple, tab_agile = st.tabs(
        ["Simple Support Request (Quick Intake)", "Full Agile Engineering Issue (Sprints & Estimation)"]
    )

    # Dynamic key suffix so switching templates cleanly refreshes form default values
    form_ver = active_tpl_id or "blank"

    # ==========================================
    # TAB 1: SIMPLE SUPPORT REQUEST
    # ==========================================
    with tab_simple:
        with st.form(f"simple_req_form_{form_ver}", clear_on_submit=False):
            c_r1, c_r2 = st.columns(2)
            with c_r1:
                req_name = st.text_input("Your Name*", value=default_name, placeholder="Enter your full name")
            with c_r2:
                req_email = st.text_input("Your Work Email*", value=default_email, placeholder="name@ei.study")

            c_ctx1, c_ctx2, c_ctx3 = st.columns([1.6, 1.1, 1.3])
            with c_ctx1:
                def_sup = active_tpl["support_type"] if active_tpl and active_tpl.get("support_type") in SUPPORT_TYPES else SUPPORT_TYPES[0]
                req_support = st.selectbox("Type of Support Needed*", SUPPORT_TYPES, index=SUPPORT_TYPES.index(def_sup))
            with c_ctx2:
                pri_keys = list(AJWINE_PRIORITIES.keys())
                def_pri = active_tpl["priority"] if active_tpl and active_tpl.get("priority") in pri_keys else "Medium"
                req_priority = st.selectbox("Priority*", pri_keys, index=pri_keys.index(def_pri))
            with c_ctx3:
                req_assign = st.selectbox("Assign To (Optional)", assign_options, index=0)

            req_summary_in = st.text_input(
                "Request Headline / Summary*",
                value=active_tpl["summary"] if active_tpl else "",
                placeholder="Short one-line headline for your request",
            )
            req_url = st.text_input(
                "Reference Asset / Dashboard / Figma URL (Optional)",
                value=active_tpl.get("url", "") if active_tpl else "",
                placeholder="https://...",
            )
            req_requirements = st.text_area(
                "Specific Requirements & Deliverables*",
                value=active_tpl["requirements"] if active_tpl else "",
                placeholder="List key metrics, audience, dimensions, copy, or deliverables needed...",
                height=115,
            )
            req_desc = st.text_area(
                "Background & Business Context*",
                value=active_tpl["description"] if active_tpl else "",
                placeholder="Why is this needed and when is it required?",
                height=95,
            )

            with st.expander("Email Notification Preferences", expanded=False):
                n1, n2, n3 = st.columns(3)
                with n1:
                    notify_user = st.checkbox("Notify Me (Requester)", value=True, key=f"s_nu_{form_ver}")
                with n2:
                    notify_ass = st.checkbox("Notify Assignee", value=True, key=f"s_na_{form_ver}")
                with n3:
                    notify_adm = st.checkbox("Notify Admin", value=True, key=f"s_nad_{form_ver}")
                req_cc = st.text_input("Additional CC (comma-separated emails)", placeholder="manager@ei.study")

            submit_simple = st.form_submit_button("Submit Support Request", type="primary", use_container_width=True)

        if submit_simple:
            if not (req_name.strip() and "@" in req_email and req_summary_in.strip() and req_requirements.strip() and req_desc.strip()):
                st.error("Please fill in Your Name, a valid Work Email, Headline, Requirements, and Context.")
            else:
                t_id = generate_short_id("EI", [x.get("id") for x in tickets])
                now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

                if active_tpl:
                    i_type = active_tpl.get("issue_type", "Task")
                    assigned_team = active_tpl.get("team", TEAMS_LIST[0])
                    comp = active_tpl.get("component", "General")
                    epic_val = active_tpl.get("epic", DEFAULT_EPICS[0])
                    sp_pts = int(active_tpl.get("story_points", 2))
                    subtasks = [{"title": s, "done": False} for s in active_tpl.get("subtasks", [])]
                else:
                    i_type, assigned_team, comp = _route_defaults_from_support_type(req_support)
                    epic_val = DEFAULT_EPICS[0]
                    sp_pts = 5 if req_priority == "Critical" else (3 if req_priority == "High" else 2)
                    subtasks = []

                sprint_val = "Sprint 1 - Q4 Launch" if req_assign != "Unassigned" else "Backlog"
                status_val = "To Do" if req_assign != "Unassigned" else "Backlog"

                new_ticket = {
                    "id": t_id,
                    "summary": req_summary_in.strip(),
                    "issue_type": i_type,
                    "name": req_name.strip(),
                    "email": req_email.strip(),
                    "type": req_support,
                    "priority": AJWINE_PRIORITIES[req_priority]["level"],
                    "priority_str": req_priority,
                    "url": req_url.strip(),
                    "requirements": req_requirements.strip(),
                    "description": req_desc.strip(),
                    "assigned_to": req_assign,
                    "story_points": sp_pts,
                    "estimated_hours": float(sp_pts * 2),
                    "logged_hours": 0.0,
                    "work_logs": [],
                    "blocked_by": "",
                    "sprint": sprint_val,
                    "epic": epic_val,
                    "team": assigned_team,
                    "component": comp,
                    "labels": ["support-request", req_support.lower().split()[0]],
                    "due_date": "",
                    "status": status_val,
                    "resolution": "",
                    "subtasks": subtasks,
                    "comments": [
                        {
                            "author": req_name.strip(),
                            "timestamp": now_str,
                            "text": f"Submitted support request ({req_support}).",
                        }
                    ],
                    "assigned_history": [
                        {
                            "from_status": "Created",
                            "to_status": status_val,
                            "assigned_to": req_assign,
                            "by": req_name.strip(),
                            "timestamp": now_str,
                            "note": f"Submitted via {'Template: ' + active_tpl['label'] if active_tpl else 'Simple Request form'}",
                        }
                    ],
                    "timestamp": now_str,
                }
                tickets.append(new_ticket)
                save_data(tickets, TICKET_JSON)

                _dispatch_creation_emails(
                    new_ticket,
                    users,
                    notify_user=notify_user,
                    notify_ass=notify_ass,
                    notify_adm=notify_adm,
                    cc_str=req_cc,
                )

                st.session_state.last_created_ticket = {
                    "id": t_id,
                    "summary": new_ticket["summary"],
                    "assigned_to": req_assign,
                    "team": assigned_team,
                }
                st.session_state.selected_tpl_id = ""
                st.session_state.tpl_override = None
                st.rerun()

    # ==========================================
    # TAB 2: FULL AGILE ISSUE
    # ==========================================
    with tab_agile:
        render_story_point_help_box("Fibonacci Story Point Reference", expanded=False)
        with st.form(f"agile_issue_form_{form_ver}", clear_on_submit=False):
            r1, r2 = st.columns(2)
            with r1:
                a_name = st.text_input("Reporter Name*", value=default_name)
            with r2:
                a_email = st.text_input("Reporter Work Email*", value=default_email)

            j1, j2, j3 = st.columns([1.1, 2.2, 1.1])
            with j1:
                it_opts = list(AJWINE_ISSUE_TYPES.keys())
                def_it = active_tpl["issue_type"] if active_tpl and active_tpl.get("issue_type") in it_opts else "Story"
                a_itype = st.selectbox("Issue Type*", it_opts, index=it_opts.index(def_it))
            with j2:
                a_summary = st.text_input(
                    "Issue Headline / Summary*",
                    value=active_tpl["summary"] if active_tpl else "",
                    placeholder="e.g., Build ASSET Student Performance Visualizer",
                )
            with j3:
                pri_opts = list(AJWINE_PRIORITIES.keys())
                def_p = active_tpl["priority"] if active_tpl and active_tpl.get("priority") in pri_opts else "Medium"
                a_priority = st.selectbox("Priority*", pri_opts, index=pri_opts.index(def_p))

            x1, x2, x3, x4 = st.columns(4)
            with x1:
                def_st = active_tpl["support_type"] if active_tpl and active_tpl.get("support_type") in SUPPORT_TYPES else SUPPORT_TYPES[0]
                a_sup = st.selectbox("Category*", SUPPORT_TYPES, index=SUPPORT_TYPES.index(def_st))
            with x2:
                a_ass = st.selectbox("Assignee", assign_options, index=0)
            with x3:
                def_tm = active_tpl["team"] if active_tpl and active_tpl.get("team") in TEAMS_LIST else TEAMS_LIST[0]
                a_team = st.selectbox("Team*", TEAMS_LIST, index=TEAMS_LIST.index(def_tm))
            with x4:
                def_cp = active_tpl["component"] if active_tpl and active_tpl.get("component") in COMPONENTS_LIST else COMPONENTS_LIST[0]
                a_comp = st.selectbox("Component", COMPONENTS_LIST, index=COMPONENTS_LIST.index(def_cp))

            e1, e2, e3, e4 = st.columns(4)
            with e1:
                pts_opts = [1, 2, 3, 5, 8, 13]
                def_pts = active_tpl["story_points"] if active_tpl and active_tpl.get("story_points") in pts_opts else 2
                a_pts = st.selectbox("Story Points", pts_opts, index=pts_opts.index(def_pts), help=STORY_POINT_HELP_TEXT)
            with e2:
                a_hrs = st.number_input("Est. Hours", min_value=0.5, max_value=200.0, value=float(def_pts * 2), step=0.5)
            with e3:
                a_sprint = st.selectbox("Target Sprint", DEFAULT_SPRINTS, index=0)
            with e4:
                def_ep = active_tpl["epic"] if active_tpl and active_tpl.get("epic") in DEFAULT_EPICS else DEFAULT_EPICS[0]
                a_epic = st.selectbox("Epic", DEFAULT_EPICS, index=DEFAULT_EPICS.index(def_ep))

            p1, p2, p3 = st.columns(3)
            with p1:
                a_due = st.date_input("Target Due Date (Optional)", value=None)
            with p2:
                a_blocked = st.text_input("Blocked By Issue Key (Optional)", placeholder="e.g. EI-1001")
            with p3:
                a_labels = st.text_input("Labels (comma-separated)", placeholder="e.g. ats-2026, sql, q4")

            a_url = st.text_input("Reference URL (Optional)", value=active_tpl.get("url", "") if active_tpl else "")
            a_req = st.text_area("Acceptance Criteria & Requirements*", value=active_tpl["requirements"] if active_tpl else "", height=110)
            a_desc = st.text_area("Detailed Context / User Story*", value=active_tpl["description"] if active_tpl else "", height=95)

            with st.expander("Email Notification Preferences", expanded=False):
                an1, an2, an3 = st.columns(3)
                with an1:
                    a_nrep = st.checkbox("Notify Reporter", value=True, key=f"a_nr_{form_ver}")
                with an2:
                    a_nass = st.checkbox("Notify Assignee", value=True, key=f"a_na_{form_ver}")
                with an3:
                    a_nadm = st.checkbox("Notify Admin", value=True, key=f"a_nad_{form_ver}")
                a_cc = st.text_input("Additional CC", placeholder="colleague@ei.study", key=f"a_cc_{form_ver}")

            submit_agile = st.form_submit_button("Create Agile Issue", type="primary", use_container_width=True)

        if submit_agile:
            if not (a_name.strip() and "@" in a_email and a_summary.strip() and a_req.strip() and a_desc.strip()):
                st.error("Please fill in Reporter Name, valid Email, Headline, Acceptance Criteria, and Description.")
            else:
                t_id = generate_short_id("EI", [x.get("id") for x in tickets])
                now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                init_status = "Blocked" if a_blocked.strip() else ("To Do" if a_sprint != "Backlog" else "Backlog")
                subtasks = [{"title": s, "done": False} for s in active_tpl.get("subtasks", [])] if active_tpl else []

                new_ticket = {
                    "id": t_id,
                    "summary": a_summary.strip(),
                    "issue_type": a_itype,
                    "name": a_name.strip(),
                    "email": a_email.strip(),
                    "type": a_sup,
                    "priority": AJWINE_PRIORITIES[a_priority]["level"],
                    "priority_str": a_priority,
                    "url": a_url.strip(),
                    "requirements": a_req.strip(),
                    "description": a_desc.strip(),
                    "assigned_to": a_ass,
                    "story_points": a_pts,
                    "estimated_hours": float(a_hrs),
                    "logged_hours": 0.0,
                    "work_logs": [],
                    "blocked_by": a_blocked.strip(),
                    "sprint": a_sprint,
                    "epic": a_epic,
                    "team": a_team,
                    "component": a_comp,
                    "labels": [x.strip() for x in a_labels.split(",") if x.strip()],
                    "due_date": a_due.strftime("%Y-%m-%d") if a_due else "",
                    "status": init_status,
                    "resolution": "",
                    "subtasks": subtasks,
                    "comments": [
                        {
                            "author": a_name.strip(),
                            "timestamp": now_str,
                            "text": f"Created {a_itype} under {a_comp} (Epic: {a_epic}).",
                        }
                    ],
                    "assigned_history": [
                        {
                            "from_status": "Created",
                            "to_status": init_status,
                            "assigned_to": a_ass,
                            "by": a_name.strip(),
                            "timestamp": now_str,
                            "note": f"Created Agile {a_itype}",
                        }
                    ],
                    "timestamp": now_str,
                }
                tickets.append(new_ticket)
                save_data(tickets, TICKET_JSON)

                _dispatch_creation_emails(
                    new_ticket,
                    users,
                    notify_user=a_nrep,
                    notify_ass=a_nass,
                    notify_adm=a_nadm,
                    cc_str=a_cc,
                )

                st.session_state.last_created_ticket = {
                    "id": t_id,
                    "summary": new_ticket["summary"],
                    "assigned_to": a_ass,
                    "team": a_team,
                }
                st.session_state.selected_tpl_id = ""
                st.session_state.tpl_override = None
                st.rerun()


def _dispatch_creation_emails(t, users, notify_user=True, notify_ass=True, notify_adm=True, cc_str=""):
    assigned_to = t.get("assigned_to", "Unassigned")
    ass_user = get_user_by_name(assigned_to, users) if assigned_to != "Unassigned" else None
    from_email = ass_user.get("email") if (ass_user and ass_user.get("email")) else SENDER_EMAIL
    from_pwd = ass_user.get("email_password", "") if (ass_user and ass_user.get("email")) else SENDER_PWD

    if notify_user and t.get("email"):
        body = (
            f"Hi {t['name']},\n\n"
            f"Your request [{t['id']}] \"{t['summary']}\" has been logged in Ei Workspace.\n\n"
            f"Type: {t['issue_type']} | Priority: {t['priority_str']} | Assigned To: {assigned_to}\n"
            f"Team: {t['team']} | Sprint: {t['sprint']}\n\n"
            f"Requirements:\n{t['requirements']}\n\n"
            f"Track live progress anytime using key {t['id']}.\n\nBest regards,\nEi Workspace"
        )
        send_mail(t["email"], f"Request Logged: [{t['id']}] {t['summary']}", body, cc_emails=cc_str, from_email=from_email, from_pwd=from_pwd)

    if notify_ass and ass_user and ass_user.get("email"):
        body = (
            f"Hi {assigned_to},\n\n"
            f"New {t['issue_type']} [{t['id']}] \"{t['summary']}\" assigned to you by {t['name']}.\n\n"
            f"Priority: {t['priority_str']} | Points: {t['story_points']} | Sprint: {t['sprint']}\n\n"
            f"Requirements:\n{t['requirements']}\n\n"
            f"Open Ei Workspace to start work."
        )
        send_mail(ass_user["email"], f"New Assignment: [{t['id']}] {t['summary']}", body, cc_emails=cc_str, from_email=SENDER_EMAIL, from_pwd=SENDER_PWD)

    if notify_adm:
        body = (
            f"New Ticket Logged: [{t['id']}] {t['summary']}\n"
            f"Reporter: {t['name']} ({t['email']}) | Assignee: {assigned_to} | Priority: {t['priority_str']}"
        )
        send_mail(SENDER_EMAIL, f"Ticket Alert: [{t['id']}] {t['summary']}", body, cc_emails=cc_str, from_email=SENDER_EMAIL, from_pwd=SENDER_PWD)


def render_track_request(tickets, users):
    """Self-service Request Status Lookup by Ticket ID or Requester Email/Name."""
    render_page_header(
        "Track Request Status",
        "Look up live workflow stage, assignee, checklist progress, and timeline by Ticket Key or Work Email.",
        badge_text="Self-Service Tracker",
    )

    prefill = st.session_state.pop("track_query_prefill", None)
    if prefill is not None:
        st.session_state.track_lookup_val = prefill

    u_auth = st.session_state.get("user_auth")
    default_q = st.session_state.get("track_lookup_val", "")
    if not default_q and isinstance(u_auth, dict) and u_auth.get("email"):
        default_q = u_auth["email"]

    c1, c2 = st.columns([3.2, 1])
    with c1:
        lookup = st.text_input(
            "Enter Ticket ID (e.g. EI-1001) or Work Email",
            value=default_q,
            placeholder="e.g. EI-1001, EI-1003, or neha.patel@ei.study",
            key="track_lookup_input",
        ).strip()
        st.session_state.track_lookup_val = lookup
    with c2:
        st.write("")
        st.write("")
        if st.button("Clear", use_container_width=True, key="track_clr"):
            st.session_state.track_lookup_val = ""
            st.rerun()

    # Quick sample keys for immediate discoverability
    if tickets:
        sample_keys = [t["id"] for t in tickets[:6]]
        st.caption("Quick jump:")
        q_cols = st.columns(len(sample_keys))
        for col, sk in zip(q_cols, sample_keys):
            with col:
                if st.button(sk, key=f"trk_qk_{sk}", use_container_width=True):
                    st.session_state.track_query_prefill = sk
                    st.rerun()

    st.divider()

    if not lookup:
        st.info("Enter a Ticket ID (like `EI-1001`) or your corporate email above to view live status and timeline.")
        return

    q_low = lookup.lower()
    matches = [
        t
        for t in tickets
        if q_low in str(t.get("id", "")).lower()
        or q_low in str(t.get("email", "")).lower()
        or q_low in str(t.get("name", "")).lower()
    ]

    if not matches:
        st.warning(f"No tickets matched `{lookup}`. Double-check your Ticket Key or Work Email.")
        return

    st.caption(f"Found **{len(matches)}** matching request(s).")

    for t in matches:
        tid = t["id"]
        st_m = STATUS_META.get(t.get("status", "To Do"), STATUS_META["To Do"])
        pri_m = AJWINE_PRIORITIES.get(t.get("priority_str", "Medium"), AJWINE_PRIORITIES["Medium"])

        with st.container(border=True):
            h1, h2 = st.columns([4, 1.2])
            with h1:
                st.markdown(f"#### [{tid}] {t.get('summary', 'Untitled')}")
                st.markdown(
                    f"<span class='ei-pill' style='background:{st_m['bg']}; color:{st_m['color']}; border:1px solid {st_m['border']};'>{t.get('status')}</span> &nbsp;"
                    f"<span class='ei-pill' style='background:{pri_m['bg']}; color:{pri_m['color']};'>{t.get('priority_str')} Priority</span> &nbsp;"
                    f"<span style='font-size:0.84rem; color:#64748b;'>Assignee: <strong>{t.get('assigned_to')}</strong> · Team: {t.get('team')} · Logged: {t.get('timestamp')}</span>",
                    unsafe_allow_html=True,
                )
            with h2:
                if st.button("Open Full Modal", key=f"trk_open_{tid}", use_container_width=True):
                    st.session_state.open_ticket_id = tid
                    st.rerun()

            render_status_stepper(t.get("status", "To Do"), t.get("blocked_by", ""))

            subtasks = t.get("subtasks", [])
            if subtasks:
                done_s = sum(1 for s in subtasks if s.get("done"))
                st.progress(done_s / len(subtasks), text=f"Checklist Progress: {done_s}/{len(subtasks)} steps completed")

            # Follow-up comment right from tracker
            with st.expander(f"Comments ({len(t.get('comments', []))}) & Timeline ({len(t.get('assigned_history', []))})"):
                col_c, col_h = st.columns([1.2, 1])
                with col_c:
                    for cm in t.get("comments", []):
                        st.markdown(
                            f"<div class='ei-comment'><strong>{_esc(cm.get('author'))}</strong> "
                            f"<span style='color:#64748b; font-size:0.76rem;'>({cm.get('timestamp')})</span><br/>{_esc(cm.get('text'))}</div>",
                            unsafe_allow_html=True,
                        )
                    follow_txt = st.text_input("Add follow-up note", key=f"trk_cm_{tid}", placeholder="Ask a question or provide additional info...")
                    if st.button("Post Follow-Up", key=f"trk_cm_btn_{tid}"):
                        if follow_txt.strip():
                            t.setdefault("comments", []).append(
                                {
                                    "author": get_actor_name(),
                                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                                    "text": follow_txt.strip(),
                                }
                            )
                            save_data(tickets, TICKET_JSON)
                            st.toast("Follow-up comment posted!")
                            st.rerun()
                with col_h:
                    for h in reversed(t.get("assigned_history", [])):
                        st.markdown(f"- `{h.get('timestamp')}` **{h.get('from_status')} → {h.get('to_status')}** — {h.get('note')} *({h.get('by')})*")
