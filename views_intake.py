"""
Ei Workspace — Executive Request Intake with Pre-Submit Confirmation Dialog,
Per-Recipient Email & Storage Delivery Receipt, Copyable Ticket ID,
and Self-Service Request Status Tracker (100% Flat Vector Icons, Zero Emojis).
"""
import html
from datetime import datetime

import streamlit as st

from components import (
    build_storage_status_text,
    render_action_receipt,
    render_delivery_report_block,
    render_page_header,
    render_status_stepper,
    render_story_point_help_box,
    set_action_receipt,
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
    TICKET_JSON,
)
from icons import svg_icon
from storage import (
    SENDER_EMAIL,
    SENDER_PWD,
    extract_sent_from_address,
    generate_short_id,
    get_actor_name,
    get_user_by_name,
    load_org_structure,
    resolve_sender_credentials,
    save_data,
    send_mail,
)
from views_guide import render_section_help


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


def _dispatch_creation_emails(t, users, notify_user=True, notify_ass=True, notify_adm=True, cc_str=""):
    """
    Sends configured request-creation notifications from the assigned owner's Zoho Mail
    (falling back to the default workspace account only if unassigned or no Zoho App Password
    is configured) and returns a detailed per-recipient delivery report.
    """
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    assigned_to = t.get("assigned_to", "Unassigned")
    ass_user = get_user_by_name(assigned_to, users) if assigned_to != "Unassigned" else None
    sender_ctx = resolve_sender_credentials(preferred_user=ass_user, users_list=users, context_label="Assignee")

    report = []

    # 1. Requester notification (sent from Assignee's Zoho Mail)
    if notify_user and t.get("email"):
        body = (
            f"Hi {t['name']},\n\n"
            f"Your request [{t['id']}] \"{t['summary']}\" has been logged in Ei Workspace.\n\n"
            f"Type: {t['issue_type']} | Priority: {t['priority_str']} | Assigned To: {assigned_to}\n"
            f"Team: {t['team']} | Sprint: {t['sprint']}\n\n"
            f"Requirements:\n{t['requirements']}\n\n"
            f"Track live progress anytime using key {t['id']}.\n\nBest regards,\n"
            f"{assigned_to if assigned_to != 'Unassigned' else 'Ei Workspace'}"
        )
        ok, msg = send_mail(
            t["email"],
            f"Request Logged: [{t['id']}] {t['summary']}",
            body,
            cc_emails=cc_str,
            from_email=sender_ctx["from_email"],
            from_pwd=sender_ctx["from_pwd"],
            from_name=sender_ctx["from_name"],
            reply_to=sender_ctx["reply_to"],
        )
        report.append(
            {
                "event": "Request Submitted",
                "recipient": f"Requester ({t['name']})",
                "email": t["email"],
                "from_email": extract_sent_from_address(msg, sender_ctx["from_email"]),
                "status": "sent" if ok else "failed",
                "detail": msg,
                "timestamp": now_str,
            }
        )
    else:
        report.append(
            {
                "event": "Request Submitted",
                "recipient": f"Requester ({t['name']})",
                "email": t.get("email", ""),
                "status": "skipped",
                "detail": "Disabled in notification preferences",
                "timestamp": now_str,
            }
        )

    # 2. Assignee notification (sent from Assignee's Zoho Mail when configured)
    if notify_ass:
        if ass_user and ass_user.get("email"):
            body = (
                f"Hi {assigned_to},\n\n"
                f"New {t['issue_type']} [{t['id']}] \"{t['summary']}\" assigned to you by {t['name']} ({t.get('email', '')}).\n\n"
                f"Priority: {t['priority_str']} | Points: {t['story_points']} | Sprint: {t['sprint']}\n\n"
                f"Requirements:\n{t['requirements']}\n\n"
                f"Open Ei Workspace to start work."
            )
            ok, msg = send_mail(
                ass_user["email"],
                f"New Assignment: [{t['id']}] {t['summary']}",
                body,
                cc_emails=cc_str,
                from_email=sender_ctx["from_email"],
                from_pwd=sender_ctx["from_pwd"],
                from_name=sender_ctx["from_name"],
                reply_to=t.get("email") or sender_ctx["reply_to"],
            )
            report.append(
                {
                    "event": "Request Submitted",
                    "recipient": f"Assignee ({assigned_to})",
                    "email": ass_user["email"],
                    "from_email": extract_sent_from_address(msg, sender_ctx["from_email"]),
                    "status": "sent" if ok else "failed",
                    "detail": msg,
                    "timestamp": now_str,
                }
            )
        else:
            report.append(
                {
                    "event": "Request Submitted",
                    "recipient": "Assignee",
                    "email": assigned_to,
                    "status": "skipped",
                    "detail": "Unassigned (will notify upon assignment)",
                    "timestamp": now_str,
                }
            )
    else:
        report.append(
            {
                "event": "Request Submitted",
                "recipient": f"Assignee ({assigned_to})",
                "email": "",
                "status": "skipped",
                "detail": "Disabled in notification preferences",
                "timestamp": now_str,
            }
        )

    # 3. Admin notification (sent from Assignee's Zoho Mail when assigned, else workspace default)
    if notify_adm:
        body = (
            f"New Ticket Logged: [{t['id']}] {t['summary']}\n"
            f"Reporter: {t['name']} ({t['email']}) | Assignee: {assigned_to} | Priority: {t['priority_str']}"
        )
        ok, msg = send_mail(
            SENDER_EMAIL,
            f"Ticket Alert: [{t['id']}] {t['summary']}",
            body,
            cc_emails=cc_str,
            from_email=sender_ctx["from_email"],
            from_pwd=sender_ctx["from_pwd"],
            from_name=sender_ctx["from_name"],
            reply_to=sender_ctx["reply_to"],
        )
        report.append(
            {
                "event": "Request Submitted",
                "recipient": "Workspace Admin",
                "email": SENDER_EMAIL,
                "from_email": extract_sent_from_address(msg, sender_ctx["from_email"]),
                "status": "sent" if ok else "failed",
                "detail": msg,
                "timestamp": now_str,
            }
        )
    else:
        report.append(
            {
                "event": "Request Submitted",
                "recipient": "Workspace Admin",
                "email": SENDER_EMAIL,
                "status": "skipped",
                "detail": "Disabled in notification preferences",
                "timestamp": now_str,
            }
        )

    if cc_str and cc_str.strip():
        sent_rows = [r for r in report if r["status"] == "sent"]
        any_sent = bool(sent_rows)
        report.append(
            {
                "event": "Request Submitted",
                "recipient": "Additional CC",
                "email": cc_str.strip(),
                "from_email": sent_rows[0].get("from_email", sender_ctx["from_email"]) if any_sent else "",
                "status": "sent" if any_sent else "failed",
                "detail": "Included on dispatched emails" if any_sent else "Not sent — please verify email settings",
                "timestamp": now_str,
            }
        )

    return report


@st.dialog("Review & Confirm Request Submission", width="large")
def _open_confirm_submission_dialog(tickets, users):
    """Pre-submission confirmation dialog showing full request summary and email recipients."""
    pending = st.session_state.get("pending_intake_submission")
    if not isinstance(pending, dict):
        st.rerun()
        return
    t_preview = pending["ticket_payload"]
    notif = pending["notifications"]
    pri_m = AJWINE_PRIORITIES.get(t_preview["priority_str"], AJWINE_PRIORITIES["Medium"])
    it_m = AJWINE_ISSUE_TYPES.get(t_preview["issue_type"], AJWINE_ISSUE_TYPES["Task"])

    st.markdown(
        f"""
        <div class="ei-surface-soft" style="padding:14px 16px; border-left:4px solid {pri_m['color']}; margin-bottom:12px;">
            <div style="display:flex; flex-wrap:wrap; gap:6px; align-items:center; margin-bottom:6px;">
                <span class="ei-pill" style="background:{it_m['bg']}; color:{it_m['color']};">{_esc(t_preview['issue_type'])}</span>
                <span class="ei-pill" style="background:{pri_m['bg']}; color:{pri_m['color']};">{_esc(t_preview['priority_str'])} Priority</span>
                <span class="ei-meta-chip">{t_preview['story_points']} pts</span>
                <span class="ei-meta-chip">{_esc(t_preview['sprint'])}</span>
            </div>
            <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:1.06rem; color:var(--ei-ink);">
                {_esc(t_preview['summary'])}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"**Requester:** {t_preview['name']} (`{t_preview['email']}`)")
        st.markdown(f"**Category:** {t_preview['type']}")
        st.markdown(f"**Assigned Team:** {t_preview['team']}")
    with c2:
        st.markdown(f"**Assignee:** {t_preview['assigned_to']}")
        st.markdown(f"**Component:** {t_preview['component']}")
        st.markdown(f"**Starter Subtasks:** {len(t_preview.get('subtasks', []))} item(s)")

    with st.expander("Preview Requirements & Context", expanded=True, icon=":material/description:"):
        st.markdown("**Requirements / Deliverables**")
        st.write(t_preview["requirements"])
        st.markdown("**Context**")
        st.write(t_preview["description"])

    # Show exactly who will send and receive notifications
    ass_u_preview = get_user_by_name(t_preview["assigned_to"], users) if t_preview["assigned_to"] != "Unassigned" else None
    sender_preview = resolve_sender_credentials(preferred_user=ass_u_preview, users_list=users, context_label="Assignee")

    planned_targets = []
    if notif.get("notify_user"):
        planned_targets.append(f"Requester ({t_preview['email']})")
    if notif.get("notify_ass") and t_preview["assigned_to"] != "Unassigned":
        planned_targets.append(f"Assignee ({ass_u_preview['email'] if ass_u_preview else t_preview['assigned_to']})")
    if notif.get("notify_adm"):
        planned_targets.append(f"Workspace Admin ({SENDER_EMAIL})")
    if notif.get("cc_str", "").strip():
        planned_targets.append(f"CC ({notif['cc_str'].strip()})")

    st.info(
        f"**Email Sending From:** {sender_preview['display_label']}  \n"
        f"**Who Will Be Notified:** {', '.join(planned_targets) if planned_targets else 'None (saved in workspace without sending emails)'}"
    )

    b1, b2 = st.columns([1, 1.8])
    with b1:
        if st.button("Back & Edit", icon=":material/arrow_back:", use_container_width=True, key="intake_cfm_back"):
            st.session_state.pending_intake_submission = None
            st.rerun()
    with b2:
        if st.button("Confirm & Submit Request", type="primary", icon=":material/check_circle:", use_container_width=True, key="intake_cfm_go"):
            t_id = generate_short_id("EI", [x.get("id") for x in tickets])
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

            new_ticket = dict(t_preview)
            new_ticket["id"] = t_id
            new_ticket["timestamp"] = now_str
            for cm in new_ticket.get("comments", []):
                cm["timestamp"] = now_str
            for h in new_ticket.get("assigned_history", []):
                h["timestamp"] = now_str

            delivery_report = _dispatch_creation_emails(
                new_ticket,
                users,
                notify_user=notif.get("notify_user", True),
                notify_ass=notif.get("notify_ass", True),
                notify_adm=notif.get("notify_adm", True),
                cc_str=notif.get("cc_str", ""),
            )
            new_ticket["delivery_log"] = delivery_report

            tickets.append(new_ticket)
            save_data(tickets, TICKET_JSON)

            set_action_receipt(
                title="Request Submitted & Confirmed",
                ticket_id=t_id,
                subtitle=f"{new_ticket['summary']} · Routed to {new_ticket['assigned_to']} ({new_ticket['team']})",
                delivery_report=delivery_report,
                show_copy_id=True,
            )

            st.session_state.pending_intake_submission = None
            st.session_state.selected_tpl_id = ""
            st.session_state.tpl_override = None
            st.toast(f"Confirmed! Ticket ID: {t_id}")
            st.rerun()


def render_create_request_or_issue(tickets, users, user_names):
    """Streamlined, guided Request Intake with 3-Step Flow, Pre-Submit Confirmation & Receipt."""
    render_page_header(
        "Submit a New Request",
        "Pick an optional starter template, describe what you need, and review everything before confirming to get your Ticket ID.",
        badge_text="Guided Request",
        badge_icon="plus",
        variant="warm",
    )
    render_section_help("Create Request")

    # Show live confirmation & delivery receipt if a request was just submitted
    render_action_receipt(key_prefix="intake")

    # Visual 3-Step Flow Indicator for effortless orientation
    has_receipt = isinstance(st.session_state.get("last_action_receipt"), dict)
    st.markdown(
        f"""
        <div class="ei-flow-steps">
            <span class="ei-flow-step {'ei-flow-step-active' if not has_receipt else ''}">
                <span class="ei-flow-badge {'ei-flow-badge-active' if not has_receipt else ''}">1</span>
                <span>Template (Optional)</span>
            </span>
            <span class="ei-flow-div"></span>
            <span class="ei-flow-step {'ei-flow-step-active' if not has_receipt else ''}">
                <span class="ei-flow-badge {'ei-flow-badge-active' if not has_receipt else ''}">2</span>
                <span>Describe Your Request</span>
            </span>
            <span class="ei-flow-div"></span>
            <span class="ei-flow-step {'ei-flow-step-active' if has_receipt else ''}">
                <span class="ei-flow-badge {'ei-flow-badge-active' if has_receipt else ''}">3</span>
                <span>Review, Confirm &amp; Get Ticket ID</span>
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Trigger Confirmation Dialog once (popped so closing with X never ghost-reopens)
    if st.session_state.pop("open_confirm_intake_modal", False) and isinstance(
        st.session_state.get("pending_intake_submission"), dict
    ):
        _open_confirm_submission_dialog(tickets, users)

    _, _, dyn_teams = load_org_structure()

    # Deep-link prefill from Ei Apps & Guides ("Request Support")
    tool_prefill = st.session_state.pop("prefill_tool_context", None)
    if isinstance(tool_prefill, dict):
        st.session_state.selected_tpl_id = "custom_tool"
        st.session_state.tpl_override = {
            "svg": "sliders",
            "label": f"Platform Support: {tool_prefill.get('title', '')}",
            "support_type": "Existing Dashboard Modification",
            "issue_type": "Task",
            "priority": "Medium",
            "story_points": 3,
            "team": "Core Engineering & Platform Team",
            "component": "General",
            "epic": DEFAULT_EPICS[0],
            "summary": f"[{tool_prefill.get('title', '')}] Support / Enhancement Request",
            "url": tool_prefill.get("url", ""),
            "requirements": f"Platform: {tool_prefill.get('title', '')}\nRequested change or issue observed:\n- ",
            "description": f"Submitted directly from Ei Apps & Guides for {tool_prefill.get('title', '')}.",
            "subtasks": ["Reproduce / review requested change", "Implement & verify update"],
        }

    # --- STEP 1: COMPACT FLAT-ICON TEMPLATE PILLS ---
    with st.container(border=True):
        st.markdown("**1. Start from a Template** *(optional - click any pill to pre-fill fields & starter checklist)*")
        tpl_label_map = {f"{tp.get('mat', ':material/description:')} {tp['label']}": tp for tp in REQUEST_TEMPLATES}
        pill_options = list(tpl_label_map.keys())

        cur_tpl_id = st.session_state.get("selected_tpl_id", "")
        default_pill = None
        if cur_tpl_id and cur_tpl_id != "custom_tool":
            for lbl, tp in tpl_label_map.items():
                if tp["id"] == cur_tpl_id:
                    default_pill = lbl
                    break

        picked_pill = st.pills(
            "Templates",
            pill_options,
            default=default_pill,
            selection_mode="single",
            label_visibility="collapsed",
            key="intake_tpl_pills",
        )

        active_tpl = None
        if picked_pill:
            active_tpl = tpl_label_map[picked_pill]
            st.session_state.selected_tpl_id = active_tpl["id"]
            st.session_state.tpl_override = None
        elif cur_tpl_id == "custom_tool" and isinstance(st.session_state.get("tpl_override"), dict):
            active_tpl = st.session_state.tpl_override
        else:
            st.session_state.selected_tpl_id = ""

        if active_tpl:
            tpl_ic = svg_icon(active_tpl.get("svg", "check_circle"), size=16, color="#0d9488", stroke_width=2.2)
            bc1, bc2 = st.columns([4.8, 1])
            with bc1:
                st.markdown(
                    f"""
                    <div style="background:rgba(13,148,136,0.10); border:1px solid rgba(13,148,136,0.32); border-radius:10px; padding:9px 14px; font-size:0.84rem; color:var(--ei-teal); display:flex; align-items:center; gap:9px;">
                        {tpl_ic}
                        <span><strong>{_esc(active_tpl['label'])}</strong> applied - pre-filled fields + <strong>{len(active_tpl.get('subtasks', []))} starter checklist items</strong>.</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with bc2:
                if cur_tpl_id == "custom_tool":
                    if st.button("Clear", icon=":material/close:", use_container_width=True, key="clr_custom_tpl"):
                        st.session_state.selected_tpl_id = ""
                        st.session_state.tpl_override = None
                        st.rerun()

    st.write("")

    # --- STEP 2: CLEAN SEGMENTED FORM MODE SWITCH ---
    mode_opts = [":material/bolt: Quick Request (Recommended)", ":material/tune: Detailed Sprint Task"]
    mode = st.segmented_control(
        "Intake Mode",
        mode_opts,
        default=mode_opts[0],
        label_visibility="collapsed",
        key="intake_form_mode",
    ) or mode_opts[0]

    u_auth = st.session_state.get("user_auth") or {}
    default_name = u_auth.get("name", "")
    default_email = u_auth.get("email", "")
    assign_options = ["Unassigned"] + user_names
    form_ver = (active_tpl["id"] if active_tpl and "id" in active_tpl else cur_tpl_id) or "blank"

    # ==========================================
    # MODE 1: QUICK SUPPORT REQUEST
    # ==========================================
    if mode == mode_opts[0]:
        with st.container(border=True):
            st.markdown("#### Request Details")
            st.caption("Complete the details below, then click Review & Confirm to verify recipients and generate your Ticket ID.")

            with st.form(f"simple_req_form_{form_ver}", clear_on_submit=False):
                c_r1, c_r2 = st.columns(2)
                with c_r1:
                    req_name = st.text_input("Your Name*", value=default_name, placeholder="Enter your full name")
                with c_r2:
                    req_email = st.text_input("Your Work Email*", value=default_email, placeholder="name@ei.study")

                req_summary_in = st.text_input(
                    "Request Headline / Summary*",
                    value=active_tpl["summary"] if active_tpl else "",
                    placeholder="e.g., Add city filter to Skill Book Dashboard",
                )

                c_ctx1, c_ctx2, c_ctx3 = st.columns([1.6, 1.1, 1.3])
                with c_ctx1:
                    def_sup = active_tpl["support_type"] if active_tpl and active_tpl.get("support_type") in SUPPORT_TYPES else SUPPORT_TYPES[0]
                    req_support = st.selectbox("Category*", SUPPORT_TYPES, index=SUPPORT_TYPES.index(def_sup))
                with c_ctx2:
                    pri_keys = list(AJWINE_PRIORITIES.keys())
                    def_pri = active_tpl["priority"] if active_tpl and active_tpl.get("priority") in pri_keys else "Medium"
                    req_priority = st.selectbox("Priority*", pri_keys, index=pri_keys.index(def_pri))
                with c_ctx3:
                    req_assign = st.selectbox("Preferred Assignee (Optional)", assign_options, index=0)

                req_requirements = st.text_area(
                    "Deliverables & Requirements*",
                    value=active_tpl["requirements"] if active_tpl else "",
                    placeholder="List key metrics, audience, dimensions, or steps to reproduce...",
                    height=110,
                )
                req_desc = st.text_area(
                    "Business Context & Target Timeline*",
                    value=active_tpl["description"] if active_tpl else "",
                    placeholder="Why is this needed and when is it required?",
                    height=85,
                )

                with st.expander("Reference Link & Email Notification Preferences", expanded=False, icon=":material/mail:"):
                    req_url = st.text_input(
                        "Reference Dashboard / Figma / Document URL",
                        value=active_tpl.get("url", "") if active_tpl else "",
                        placeholder="https://...",
                    )
                    n1, n2, n3 = st.columns(3)
                    with n1:
                        notify_user = st.checkbox("Email Me (Requester)", value=True, key=f"s_nu_{form_ver}")
                    with n2:
                        notify_ass = st.checkbox("Email Assignee", value=True, key=f"s_na_{form_ver}")
                    with n3:
                        notify_adm = st.checkbox("Email Admin", value=True, key=f"s_nad_{form_ver}")
                    req_cc = st.text_input("Additional CC (comma-separated)", placeholder="manager@ei.study")

                submit_simple = st.form_submit_button("Review & Confirm Request", type="primary", icon=":material/fact_check:", use_container_width=True)

            if submit_simple:
                if not (req_name.strip() and "@" in req_email and req_summary_in.strip() and req_requirements.strip() and req_desc.strip()):
                    st.error("Please fill in Your Name, a valid Work Email, Headline, Deliverables, and Context.")
                else:
                    if active_tpl:
                        i_type = active_tpl.get("issue_type", "Task")
                        assigned_team = active_tpl.get("team", dyn_teams[0])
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

                    ticket_payload = {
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
                                "timestamp": "",
                                "text": f"Submitted support request ({req_support}).",
                            }
                        ],
                        "assigned_history": [
                            {
                                "from_status": "Created",
                                "to_status": status_val,
                                "assigned_to": req_assign,
                                "by": req_name.strip(),
                                "timestamp": "",
                                "note": f"Submitted via {'Template: ' + active_tpl['label'] if active_tpl else 'Quick Request form'}",
                            }
                        ],
                    }
                    st.session_state.pending_intake_submission = {
                        "ticket_payload": ticket_payload,
                        "notifications": {
                            "notify_user": notify_user,
                            "notify_ass": notify_ass,
                            "notify_adm": notify_adm,
                            "cc_str": req_cc,
                        },
                    }
                    st.session_state.open_confirm_intake_modal = True
                    st.rerun()

    # ==========================================
    # MODE 2: DETAILED AGILE ENGINEERING ISSUE
    # ==========================================
    else:
        with st.container(border=True):
            st.markdown("#### Full Agile Issue Specification")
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
                    def_tm = active_tpl["team"] if active_tpl and active_tpl.get("team") in dyn_teams else dyn_teams[0]
                    a_team = st.selectbox("Team*", dyn_teams, index=dyn_teams.index(def_tm))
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

                a_req = st.text_area("Acceptance Criteria & Requirements*", value=active_tpl["requirements"] if active_tpl else "", height=105)
                a_desc = st.text_area("Detailed Context / User Story*", value=active_tpl["description"] if active_tpl else "", height=90)

                with st.expander("Due Date, Blockers, Labels & Notifications", expanded=False, icon=":material/tune:"):
                    p1, p2, p3 = st.columns(3)
                    with p1:
                        a_due = st.date_input("Target Due Date", value=None)
                    with p2:
                        a_blocked = st.text_input("Blocked By Issue Key", placeholder="e.g. EI-1001")
                    with p3:
                        a_labels = st.text_input("Labels (comma-separated)", placeholder="e.g. ats-2026, sql")
                    a_url = st.text_input("Reference URL", value=active_tpl.get("url", "") if active_tpl else "")
                    an1, an2, an3 = st.columns(3)
                    with an1:
                        a_nrep = st.checkbox("Notify Reporter", value=True, key=f"a_nr_{form_ver}")
                    with an2:
                        a_nass = st.checkbox("Notify Assignee", value=True, key=f"a_na_{form_ver}")
                    with an3:
                        a_nadm = st.checkbox("Notify Admin", value=True, key=f"a_nad_{form_ver}")
                    a_cc = st.text_input("Additional CC", placeholder="colleague@ei.study", key=f"a_cc_{form_ver}")

                submit_agile = st.form_submit_button("Review & Confirm Agile Issue", type="primary", icon=":material/fact_check:", use_container_width=True)

            if submit_agile:
                if not (a_name.strip() and "@" in a_email and a_summary.strip() and a_req.strip() and a_desc.strip()):
                    st.error("Please fill in Reporter Name, valid Email, Headline, Acceptance Criteria, and Description.")
                else:
                    init_status = "Blocked" if a_blocked.strip() else ("To Do" if a_sprint != "Backlog" else "Backlog")
                    subtasks = [{"title": s, "done": False} for s in active_tpl.get("subtasks", [])] if active_tpl else []

                    ticket_payload = {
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
                                "timestamp": "",
                                "text": f"Created {a_itype} under {a_comp} (Epic: {a_epic}).",
                            }
                        ],
                        "assigned_history": [
                            {
                                "from_status": "Created",
                                "to_status": init_status,
                                "assigned_to": a_ass,
                                "by": a_name.strip(),
                                "timestamp": "",
                                "note": f"Created Agile {a_itype}",
                            }
                        ],
                    }
                    st.session_state.pending_intake_submission = {
                        "ticket_payload": ticket_payload,
                        "notifications": {
                            "notify_user": a_nrep,
                            "notify_ass": a_nass,
                            "notify_adm": a_nadm,
                            "cc_str": a_cc,
                        },
                    }
                    st.session_state.open_confirm_intake_modal = True
                    st.rerun()


def render_track_request(tickets, users):
    """Executive Live Request Status Lookup with Delivery Verification & Milestone Stepper."""
    render_page_header(
        "Track Request Status",
        "Check live workflow progress, owner assignment, notification delivery status, and audit history using any Ticket Key or Work Email.",
        badge_text="Live Status Tracker",
        badge_icon="search",
        variant="violet",
    )
    render_section_help("Track Request")
    render_action_receipt(key_prefix="track")

    prefill = st.session_state.pop("track_query_prefill", None)
    if prefill is not None:
        st.session_state.track_lookup_val = prefill

    u_auth = st.session_state.get("user_auth")
    default_q = st.session_state.get("track_lookup_val", "")
    if not default_q and isinstance(u_auth, dict) and u_auth.get("email"):
        default_q = u_auth["email"]

    with st.container(border=True):
        c1, c2 = st.columns([3.8, 1])
        with c1:
            lookup = st.text_input(
                "Enter Ticket ID or Work Email",
                value=default_q,
                placeholder="Enter Ticket ID (e.g., EI-1001, EI-1003) or work email (e.g., neha.patel@ei.study)...",
                key="track_lookup_input",
                label_visibility="collapsed",
            ).strip()
            st.session_state.track_lookup_val = lookup
        with c2:
            if st.button("Clear", icon=":material/close:", use_container_width=True, key="track_clr"):
                st.session_state.track_lookup_val = ""
                st.rerun()

        if tickets:
            sample_keys = [t["id"] for t in tickets[-7:][::-1]]
            picked_key = st.pills(
                "Recent Tickets",
                sample_keys,
                selection_mode="single",
                key="trk_quick_pills",
            )
            if picked_key and picked_key != lookup:
                st.session_state.track_query_prefill = picked_key
                st.rerun()

    st.write("")

    if not lookup:
        st.info("Enter a Ticket ID (such as `EI-1001`) or click one of the recent ticket pills above to inspect live progress and delivery status.")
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
        st.warning(f"No tickets matched `{lookup}`. Verify your Ticket Key or Work Email.")
        return

    st.caption(f"Showing **{len(matches)}** matching request(s)")

    for t in matches:
        tid = t["id"]
        st_m = STATUS_META.get(t.get("status", "To Do"), STATUS_META["To Do"])
        pri_m = AJWINE_PRIORITIES.get(t.get("priority_str", "Medium"), AJWINE_PRIORITIES["Medium"])
        d_log = t.get("delivery_log", [])
        sent_cnt = sum(1 for d in d_log if d.get("status") == "sent")
        deliv_pill = (
            f"<span class='ei-pill' style='background:rgba(5,150,105,0.14); color:#059669;'>{sent_cnt} Notification(s) Sent</span>"
            if sent_cnt > 0
            else "<span class='ei-pill' style='background:rgba(13,148,136,0.12); color:#0d9488;'>Logged in Workspace</span>"
        )

        with st.container(border=True):
            st.markdown(f'<div class="ei-card-stripe" style="background:linear-gradient(90deg,{st_m["accent"]},{pri_m["color"]});"></div>', unsafe_allow_html=True)
            h1, h2 = st.columns([4, 1.2])
            with h1:
                st.markdown(f"#### [{tid}] {t.get('summary', 'Untitled')}")
                st.markdown(
                    f"<span class='ei-pill' style='background:{st_m['bg']}; color:{st_m['color']}; border:1px solid {st_m['border']};'>{t.get('status')}</span> &nbsp;"
                    f"<span class='ei-pill' style='background:{pri_m['bg']}; color:{pri_m['color']};'>{t.get('priority_str')} Priority</span> &nbsp;"
                    f"{deliv_pill} &nbsp;"
                    f"<span style='font-size:0.82rem; color:var(--ei-ink-light);'>Owner: <strong style='color:var(--ei-ink);'>{_esc(t.get('assigned_to'))}</strong> · {_esc(t.get('team'))}</span>",
                    unsafe_allow_html=True,
                )
            with h2:
                if st.button("Open Details", icon=":material/open_in_full:", key=f"trk_open_{tid}", use_container_width=True):
                    st.session_state.open_ticket_id = tid
                    st.rerun()

            render_status_stepper(t.get("status", "To Do"), t.get("blocked_by", ""))

            subtasks = t.get("subtasks", [])
            if subtasks:
                done_s = sum(1 for s in subtasks if s.get("done"))
                st.progress(done_s / len(subtasks), text=f"Checklist Progress: {done_s}/{len(subtasks)} steps completed")

            if d_log:
                with st.expander(f"Delivery & Notification Receipts ({len(d_log)})", icon=":material/mark_email_read:"):
                    render_delivery_report_block(d_log[::-1])

            with st.expander(
                f"Comments ({len(t.get('comments', []))}) & Audit Timeline ({len(t.get('assigned_history', []))})",
                icon=":material/forum:",
            ):
                col_c, col_h = st.columns([1.2, 1])
                with col_c:
                    for cm in t.get("comments", []):
                        st.markdown(
                            f"<div class='ei-comment'><strong>{_esc(cm.get('author'))}</strong> "
                            f"<span style='color:var(--ei-ink-light); font-size:0.76rem;'>({cm.get('timestamp')})</span><br/>{_esc(cm.get('text'))}</div>",
                            unsafe_allow_html=True,
                        )
                    follow_txt = st.text_input("Add follow-up note", key=f"trk_cm_{tid}", placeholder="Ask a question or provide additional context...")
                    fc1, fc2 = st.columns([1.2, 1])
                    with fc1:
                        email_ass_fu = st.checkbox("Email Assignee", value=False, key=f"trk_cm_mail_{tid}")
                    with fc2:
                        post_fu = st.button("Post Follow-Up", type="primary", icon=":material/send:", key=f"trk_cm_btn_{tid}", use_container_width=True)
                    if post_fu:
                        if follow_txt.strip():
                            now_fu = datetime.now().strftime("%Y-%m-%d %H:%M")
                            actor_fu = get_actor_name()
                            t.setdefault("comments", []).append(
                                {
                                    "author": actor_fu,
                                    "timestamp": now_fu,
                                    "text": follow_txt.strip(),
                                }
                            )
                            fu_deliv = []
                            if email_ass_fu and t.get("assigned_to") and t.get("assigned_to") != "Unassigned":
                                ass_fu = get_user_by_name(t.get("assigned_to"), users)
                                if ass_fu and ass_fu.get("email"):
                                    s_ctx = resolve_sender_credentials(
                                        preferred_user=st.session_state.get("user_auth"),
                                        users_list=users,
                                        fallback_user=ass_fu,
                                        context_label="User",
                                    )
                                    ok_f, msg_f = send_mail(
                                        ass_fu["email"],
                                        f"Follow-Up Comment on [{tid}]: {t.get('summary', '')}",
                                        f"Hi {t.get('assigned_to')},\n\n{actor_fu} posted a follow-up note on [{tid}] \"{t.get('summary', '')}\":\n\n{follow_txt.strip()}\n\nOpen Ei Workspace to respond.",
                                        from_email=s_ctx["from_email"],
                                        from_pwd=s_ctx["from_pwd"],
                                        from_name=s_ctx["from_name"],
                                        reply_to=s_ctx["reply_to"],
                                    )
                                    entry_f = {
                                        "event": "Follow-Up Comment",
                                        "recipient": f"Assignee ({t.get('assigned_to')})",
                                        "email": ass_fu["email"],
                                        "from_email": extract_sent_from_address(msg_f, s_ctx["from_email"]),
                                        "status": "sent" if ok_f else "failed",
                                        "detail": msg_f,
                                        "timestamp": now_fu,
                                    }
                                    fu_deliv.append(entry_f)
                                    t.setdefault("delivery_log", []).append(entry_f)
                            save_data(tickets, TICKET_JSON)
                            set_action_receipt(
                                title="Follow-Up Comment Posted",
                                ticket_id=tid,
                                subtitle=follow_txt.strip()[:90],
                                delivery_report=fu_deliv,
                            )
                            st.toast("Follow-up comment posted")
                            st.rerun()
                with col_h:
                    for h in reversed(t.get("assigned_history", [])):
                        st.markdown(f"- `{h.get('timestamp')}` **{h.get('from_status')} to {h.get('to_status')}** - {h.get('note')} *({h.get('by')})*")
