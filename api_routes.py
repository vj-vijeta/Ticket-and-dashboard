"""
Ei Workspace — Starlette REST API Routes for Ei Ajwine & Ei Apps & Guides.
"""
import json
from datetime import datetime

from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from config import (
    AJWINE_ISSUE_TYPES,
    AJWINE_PRIORITIES,
    AJWINE_STATUSES,
    COMPONENTS_LIST,
    DEADLINE_STATUS_META,
    DEADLINE_STATUSES,
    DEFAULT_EPICS,
    DEFAULT_SPRINTS,
    DIRECTORY_JSON,
    REQUEST_TEMPLATES,
    RESOLUTION_OPTIONS,
    STATUS_META,
    STORY_POINT_HELP_TEXT,
    SUPPORT_TYPES,
    TICKET_JSON,
    USER_ROLE_OPTIONS,
    USERS_JSON,
)
from guide_data import RBAC_MATRIX, SECTION_GUIDES, TOOL_USE_CASES, TOUR_STEPS
from storage import (
    ADMIN_PASSWORD,
    DEFAULT_ASSIGNEE_KEY,
    SENDER_EMAIL,
    SENDER_PWD,
    build_backlog_notification_plan,
    delete_issue_checklist_rule,
    dispatch_backlog_digest_emails,
    dispatch_creation_emails,
    extract_sent_from_address,
    generate_short_id,
    get_issue_checklist_catalog,
    get_user_by_name,
    is_mongo_available,
    load_backlog_notify_config,
    load_data,
    load_issue_checklist_rules,
    load_org_structure,
    merge_required_cases,
    normalize_ticket,
    notify_ticket_entered_backlog,
    resolve_checklist_for,
    resolve_sender_credentials,
    save_backlog_notify_config,
    save_data,
    save_org_structure,
    search_tickets_engine,
    send_mail,
    suggest_deadline_date,
    upsert_issue_checklist_rule,
)

_BOOTSTRAPPED_ONCE = False


def _sanitize_user(u, include_secrets=False):
    out = {
        "id": u.get("id", ""),
        "name": u.get("name", ""),
        "email": u.get("email", ""),
        "role": u.get("role", "Member"),
        "department": u.get("department", ""),
        "team": u.get("team", ""),
        "status": u.get("status", "Active"),
        "has_email_linked": bool(str(u.get("email_password", "")).strip()),
        "is_admin": u.get("role") == "Administrator" or u.get("id") == "USR-ADMIN" or bool(u.get("is_admin")),
    }
    if include_secrets:
        out["portal_password"] = u.get("portal_password") or u.get("password", "user123")
        out["email_password"] = u.get("email_password", "")
    return out


def _resolve_actor(request, users, body=None):
    actor_id = request.headers.get("X-Actor-Id", "").strip()
    if not actor_id and isinstance(body, dict):
        actor_id = str(body.get("actor_id", "")).strip()
    if actor_id:
        u = next((x for x in users if str(x.get("id", "")).strip() == actor_id), None)
        if u:
            is_adm = u.get("role") == "Administrator" or u.get("id") == "USR-ADMIN"
            role_low = str(u.get("role", "")).lower()
            is_lead = is_adm or any(k in role_low for k in ("head", "manager", "lead", "admin"))
            return {
                "user": u,
                "name": u.get("name", "User"),
                "is_admin": is_adm,
                "is_leader": is_lead,
            }
    fallback_name = ""
    if isinstance(body, dict):
        fallback_name = str(body.get("actor_name", "")).strip()
    return {
        "user": None,
        "name": fallback_name or "Guest",
        "is_admin": False,
        "is_leader": False,
    }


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


async def _json_body(request):
    try:
        return await request.json()
    except Exception:
        return {}


# ============================================================
# BOOTSTRAP & SEARCH
# ============================================================
async def api_bootstrap(request):
    global _BOOTSTRAPPED_ONCE
    tickets = load_data(TICKET_JSON)
    users = load_data(USERS_JSON)
    directory = load_data(DIRECTORY_JSON)

    if len(tickets) <= 1 and not _BOOTSTRAPPED_ONCE:
        _BOOTSTRAPPED_ONCE = True
        tickets, _ = merge_required_cases(tickets)
    else:
        _BOOTSTRAPPED_ONCE = True

    actor = _resolve_actor(request, users)
    dept_list, dept_map, flat_teams = load_org_structure()

    # Build SLA suggested deadline map for today
    suggested_deadlines = {
        pri: suggest_deadline_date(pri) for pri in AJWINE_PRIORITIES.keys()
    }

    return JSONResponse(
        {
            "tickets": tickets,
            "users": [_sanitize_user(u, include_secrets=actor["is_admin"]) for u in users],
            "current_user": _sanitize_user(actor["user"], include_secrets=True) if actor["user"] else None,
            "org": {
                "departments": dept_list,
                "dept_teams_map": dept_map,
                "teams": flat_teams,
            },
            "directory": directory,
            "storage_mode": "MongoDB + Local JSON" if is_mongo_available() else "Local JSON + Cloud Sync",
            "backlog_notify_config": load_backlog_notify_config(),
            "issue_checklists": get_issue_checklist_catalog(),
            "server_time": datetime.now().isoformat(),
            "config": {
                "issue_types": AJWINE_ISSUE_TYPES,
                "statuses": AJWINE_STATUSES,
                "status_meta": STATUS_META,
                "priorities": AJWINE_PRIORITIES,
                "deadline_statuses": DEADLINE_STATUSES,
                "deadline_status_meta": DEADLINE_STATUS_META,
                "suggested_deadlines": suggested_deadlines,
                "support_types": SUPPORT_TYPES,
                "components": COMPONENTS_LIST,
                "sprints": DEFAULT_SPRINTS,
                "epics": DEFAULT_EPICS,
                "resolutions": RESOLUTION_OPTIONS,
                "user_roles": USER_ROLE_OPTIONS,
                "templates": REQUEST_TEMPLATES,
                "sender_email": SENDER_EMAIL,
                "story_point_help": STORY_POINT_HELP_TEXT,
            },
            "guide": {
                "tool_use_cases": TOOL_USE_CASES,
                "section_guides": SECTION_GUIDES,
                "tour_steps": TOUR_STEPS,
                "rbac_matrix": RBAC_MATRIX,
            },
        }
    )


async def api_search_tickets(request):
    q = request.query_params.get("q", "").strip()
    tickets = load_data(TICKET_JSON)
    results = search_tickets_engine(tickets, query=q)
    return JSONResponse({"results": results, "count": len(results)})


# ============================================================
# AUTHENTICATION & PERSONAL PROFILE
# ============================================================
async def api_login(request):
    body = await _json_body(request)
    ident_norm = str(body.get("identifier", "")).strip().lower()
    in_pwd = str(body.get("password", ""))
    users = load_data(USERS_JSON)
    active_users = [u for u in users if u.get("status", "Active") == "Active"]

    if not ident_norm:
        if in_pwd and in_pwd == ADMIN_PASSWORD:
            admin_u = next(
                (u for u in active_users if u.get("id") == "USR-ADMIN" or u.get("role") == "Administrator"),
                None,
            )
            if admin_u:
                return JSONResponse({"ok": True, "user": _sanitize_user(admin_u, include_secrets=True)})
        return JSONResponse({"ok": False, "error": "Please enter your Work Email or User ID."}, status_code=400)

    matched = next(
        (
            u
            for u in active_users
            if u.get("email", "").strip().lower() == ident_norm
            or u.get("id", "").strip().lower() == ident_norm
            or u.get("name", "").strip().lower() == ident_norm
            or (
                ident_norm in ("admin", "usr-admin", "admin@ei.study", "administrator")
                and (u.get("id") == "USR-ADMIN" or u.get("role") == "Administrator")
            )
        ),
        None,
    )
    if not matched:
        return JSONResponse({"ok": False, "error": "Account not found. Check your Work Email or User ID."}, status_code=404)

    expected = matched.get("portal_password") or matched.get("password", "")
    is_admin = matched.get("role") == "Administrator" or matched.get("id") == "USR-ADMIN"
    valid = (in_pwd and in_pwd == expected) or (is_admin and in_pwd in ("admin", "admin123", ADMIN_PASSWORD))
    if not valid:
        return JSONResponse({"ok": False, "error": "Incorrect password. Please try again."}, status_code=401)

    return JSONResponse({"ok": True, "user": _sanitize_user(matched, include_secrets=True)})


async def api_sender_preview(request):
    body = await _json_body(request)
    users = load_data(USERS_JSON)
    actor = _resolve_actor(request, users, body)
    assigned_to = str(body.get("assigned_to", "Unassigned")).strip()
    mode = str(body.get("mode", "update")).strip()
    ass_obj = get_user_by_name(assigned_to, users) if assigned_to and assigned_to != "Unassigned" else None

    if mode == "create":
        ctx = resolve_sender_credentials(preferred_user=ass_obj, users_list=users, context_label="Assignee")
    else:
        ctx = resolve_sender_credentials(
            preferred_user=actor["user"],
            users_list=users,
            fallback_user=ass_obj,
            context_label="User",
        )
    return JSONResponse({"display_label": ctx["display_label"], "from_email": ctx["from_email"]})


async def api_update_my_profile(request):
    body = await _json_body(request)
    users = load_data(USERS_JSON)
    actor = _resolve_actor(request, users, body)
    if not actor["user"]:
        return JSONResponse({"ok": False, "error": "Sign in required."}, status_code=401)

    new_email = str(body.get("email", "")).strip()
    new_portal_pwd = str(body.get("portal_password", "")).strip()
    new_email_pwd = str(body.get("email_password", "")).strip()

    if not (new_email and "@" in new_email and new_portal_pwd):
        return JSONResponse({"ok": False, "error": "Please provide a valid work email and password."}, status_code=400)

    target = actor["user"]
    target["email"] = new_email
    target["portal_password"] = new_portal_pwd
    target["email_password"] = new_email_pwd
    save_data(users, USERS_JSON)

    return JSONResponse(
        {
            "ok": True,
            "user": _sanitize_user(target, include_secrets=True),
            "users": [_sanitize_user(u, include_secrets=actor["is_admin"]) for u in users],
        }
    )


async def api_test_my_email(request):
    body = await _json_body(request)
    users = load_data(USERS_JSON)
    actor = _resolve_actor(request, users, body)
    if not actor["user"]:
        return JSONResponse({"ok": False, "error": "Sign in required."}, status_code=401)

    email = str(body.get("email") or actor["user"].get("email", "")).strip()
    email_pwd = str(body.get("email_password") or actor["user"].get("email_password", "")).strip()
    user_name = actor["user"].get("name", "User")

    if not (email and email_pwd):
        return JSONResponse(
            {"ok": False, "error": "Enter both your Work Email and Zoho App Password to send a test email."},
            status_code=400,
        )

    ok, msg = send_mail(
        email,
        "Ei Workspace - Work Email Verified",
        f"Hi {user_name},\n\nYour work email connection for {email} is verified and ready. Ticket updates you send will now come directly from your own inbox.\n\nEi Workspace",
        from_email=email,
        from_pwd=email_pwd,
        from_name=user_name,
        allow_fallback=False,
    )
    return JSONResponse({"ok": ok, "message": msg}, status_code=200 if ok else 400)


# ============================================================
# TICKET CREATION, UPDATE, STAGE ADVANCE & DELETION
# ============================================================
async def api_create_ticket(request):
    body = await _json_body(request)
    tickets = load_data(TICKET_JSON)
    users = load_data(USERS_JSON)
    actor = _resolve_actor(request, users, body)
    _, _, dyn_teams = load_org_structure()

    summary = str(body.get("summary", "")).strip()
    req_name = str(body.get("name") or (actor["user"] or {}).get("name") or actor["name"]).strip()
    req_email = str(body.get("email") or (actor["user"] or {}).get("email") or SENDER_EMAIL).strip()
    support_type = str(body.get("type") or SUPPORT_TYPES[0]).strip()
    priority_str = str(body.get("priority_str") or "Medium").strip()
    if priority_str not in AJWINE_PRIORITIES:
        priority_str = "Medium"

    due_date = str(body.get("due_date") or "").strip()
    if not due_date:
        return JSONResponse(
            {"ok": False, "error": "A Target Deadline is required for every ticket."},
            status_code=400,
        )
    if not summary:
        return JSONResponse({"ok": False, "error": "Please enter a ticket headline / summary."}, status_code=400)
    if not req_name or "@" not in req_email:
        return JSONResponse({"ok": False, "error": "Please enter a valid Name and Work Email."}, status_code=400)

    def_itype, def_team, def_comp = _route_defaults_from_support_type(support_type)
    issue_type = str(body.get("issue_type") or def_itype).strip()
    team = str(body.get("team") or def_team).strip()
    if dyn_teams and team not in dyn_teams:
        team = dyn_teams[0]
    component = str(body.get("component") or def_comp).strip()
    epic = str(body.get("epic") or DEFAULT_EPICS[0]).strip()
    assigned_to = str(body.get("assigned_to") or "Unassigned").strip()
    blocked_by = str(body.get("blocked_by") or "").strip()

    try:
        story_points = int(body.get("story_points") or (5 if priority_str == "Critical" else (3 if priority_str == "High" else 2)))
    except Exception:
        story_points = 2
    try:
        estimated_hours = float(body.get("estimated_hours") or (story_points * 2))
    except Exception:
        estimated_hours = float(story_points * 2)

    sprint = str(body.get("sprint") or ("Sprint 1 - Q4 Launch" if assigned_to != "Unassigned" else "Backlog")).strip()
    if blocked_by:
        init_status = "Blocked"
    elif body.get("status") in AJWINE_STATUSES:
        init_status = body["status"]
    else:
        init_status = "To Do" if (sprint != "Backlog" and assigned_to != "Unassigned") else ("To Do" if sprint != "Backlog" and body.get("mode") == "agile" else "Backlog")

    raw_labels = body.get("labels", [])
    if isinstance(raw_labels, str):
        labels = [x.strip() for x in raw_labels.split(",") if x.strip()]
    elif isinstance(raw_labels, list):
        labels = [str(x).strip() for x in raw_labels if str(x).strip()]
    else:
        labels = []

    raw_subtasks = body.get("subtasks", [])
    subtasks = []
    for s in raw_subtasks:
        if isinstance(s, dict) and str(s.get("title", "")).strip():
            subtasks.append({"title": str(s["title"]).strip(), "done": bool(s.get("done", False))})
        elif isinstance(s, str) and s.strip():
            subtasks.append({"title": s.strip(), "done": False})
    if not subtasks and body.get("apply_default_checklist", True):
        for item in resolve_checklist_for(assigned_to, issue_type):
            subtasks.append({"title": item, "done": False})

    t_id = generate_short_id("EI", [x.get("id") for x in tickets])
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    requirements = str(body.get("requirements") or summary).strip()
    description = str(body.get("description") or f"Created via Ei Workspace ({support_type}).").strip()
    source_note = str(body.get("source_note") or "Submitted via New Request").strip()

    new_ticket = normalize_ticket(
        {
            "id": t_id,
            "summary": summary,
            "issue_type": issue_type,
            "name": req_name,
            "email": req_email,
            "type": support_type,
            "priority": AJWINE_PRIORITIES[priority_str]["level"],
            "priority_str": priority_str,
            "url": str(body.get("url") or "").strip(),
            "requirements": requirements,
            "description": description,
            "assigned_to": assigned_to,
            "story_points": story_points,
            "estimated_hours": estimated_hours,
            "logged_hours": 0.0,
            "work_logs": [],
            "blocked_by": blocked_by,
            "sprint": sprint,
            "epic": epic,
            "team": team,
            "component": component,
            "labels": labels,
            "due_date": due_date,
            "deadline_status": "Pending Acceptance",
            "proposed_due_date": "",
            "deadline_proposal_reason": "",
            "deadline_proposed_by": "",
            "deadline_proposed_at": "",
            "deadline_history": [
                {
                    "action": "Initial Deadline Set",
                    "from_date": "",
                    "to_date": due_date,
                    "by": req_name,
                    "reason": f"Target deadline set at ticket creation ({priority_str} priority)",
                    "timestamp": now_str,
                }
            ],
            "status": init_status,
            "resolution": "",
            "subtasks": subtasks,
            "custom_form": body.get("custom_form") if isinstance(body.get("custom_form"), dict) else {},
            "comments": [
                {
                    "author": req_name,
                    "timestamp": now_str,
                    "text": f"Submitted {issue_type} ({support_type}) · Target deadline: {due_date}.",
                }
            ],
            "assigned_history": [
                {
                    "from_status": "Created",
                    "to_status": init_status,
                    "assigned_to": assigned_to,
                    "by": req_name,
                    "timestamp": now_str,
                    "note": source_note,
                }
            ],
            "timestamp": now_str,
        }
    )

    notif = body.get("notifications") or {}
    delivery_report = dispatch_creation_emails(
        new_ticket,
        users,
        notify_user=bool(notif.get("notify_user", True)),
        notify_ass=bool(notif.get("notify_ass", True)),
        notify_adm=bool(notif.get("notify_adm", False if body.get("mode") == "quick_modal" else True)),
        cc_str=str(notif.get("cc_str", "")),
    )
    new_ticket["delivery_log"] = delivery_report

    # Guarantee every new Backlog ticket notifies the relevant user/team by email
    if new_ticket.get("status") == "Backlog":
        base_url = str(request.base_url).rstrip("/")
        already_sent = {str(r.get("email", "")).strip().lower() for r in delivery_report if r.get("status") == "sent"}
        bl_rep = notify_ticket_entered_backlog(
            new_ticket,
            users,
            actor_user=actor["user"],
            actor_name=actor["name"],
            reason="Created in Backlog",
            base_url=base_url,
        )
        for br in bl_rep:
            if str(br.get("email", "")).strip().lower() not in already_sent:
                delivery_report.append(br)

    tickets.append(new_ticket)
    save_data(tickets, TICKET_JSON)

    return JSONResponse(
        {
            "ok": True,
            "ticket": new_ticket,
            "tickets": tickets,
            "delivery_report": delivery_report,
        }
    )


async def api_update_ticket(request):
    ticket_id = request.path_params["ticket_id"]
    body = await _json_body(request)
    tickets = load_data(TICKET_JSON)
    users = load_data(USERS_JSON)
    actor = _resolve_actor(request, users, body)

    t = next((x for x in tickets if x.get("id", "").upper() == ticket_id.upper()), None)
    if not t:
        return JSONResponse({"ok": False, "error": f"Ticket {ticket_id} not found."}, status_code=404)

    old_st = t.get("status", "To Do")
    old_ass = t.get("assigned_to", "Unassigned")
    old_due = t.get("due_date", "")
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    actor_name = actor["name"]

    if "summary" in body:
        s_val = str(body["summary"]).strip()
        if not s_val:
            return JSONResponse({"ok": False, "error": "Summary cannot be empty."}, status_code=400)
        t["summary"] = s_val

    if "due_date" in body:
        new_due = str(body["due_date"]).strip()
        if not new_due:
            return JSONResponse({"ok": False, "error": "Every ticket must keep a valid deadline."}, status_code=400)
        if new_due != old_due:
            t["due_date"] = new_due
            t["proposed_due_date"] = ""
            t["deadline_proposal_reason"] = ""
            t["deadline_status"] = "Accepted" if actor["is_admin"] else "Pending Acceptance"
            t.setdefault("deadline_history", []).append(
                {
                    "action": "Deadline Updated",
                    "from_date": old_due,
                    "to_date": new_due,
                    "by": actor_name,
                    "reason": str(body.get("transition_note") or "Updated deadline in ticket properties").strip(),
                    "timestamp": now_str,
                }
            )

    if "status" in body and body["status"] in AJWINE_STATUSES:
        t["status"] = body["status"]
    if "assigned_to" in body:
        t["assigned_to"] = str(body["assigned_to"]).strip() or "Unassigned"
        if t["assigned_to"] != old_ass and t["status"] != "Done" and t.get("deadline_status") == "Accepted" and not actor["is_admin"]:
            t["deadline_status"] = "Pending Acceptance"
    if "priority_str" in body and body["priority_str"] in AJWINE_PRIORITIES:
        t["priority_str"] = body["priority_str"]
        t["priority"] = AJWINE_PRIORITIES[body["priority_str"]]["level"]
    if "issue_type" in body and str(body["issue_type"]).strip():
        t["issue_type"] = str(body["issue_type"]).strip()
    if "team" in body and str(body["team"]).strip():
        t["team"] = str(body["team"]).strip()
    if "component" in body and str(body["component"]).strip():
        t["component"] = str(body["component"]).strip()
    if "sprint" in body and str(body["sprint"]).strip():
        t["sprint"] = str(body["sprint"]).strip()
    if "epic" in body and str(body["epic"]).strip():
        t["epic"] = str(body["epic"]).strip()
    if "story_points" in body:
        try:
            t["story_points"] = int(body["story_points"])
        except Exception:
            pass
    if "estimated_hours" in body:
        try:
            t["estimated_hours"] = float(body["estimated_hours"])
        except Exception:
            pass
    if "blocked_by" in body:
        t["blocked_by"] = str(body["blocked_by"]).strip()
    if "url" in body:
        t["url"] = str(body["url"]).strip()
    if "requirements" in body:
        t["requirements"] = str(body["requirements"]).strip()
    if "description" in body:
        t["description"] = str(body["description"]).strip()
    if "custom_form" in body and isinstance(body["custom_form"], dict):
        t["custom_form"] = body["custom_form"]
    if "labels" in body:
        raw_lb = body["labels"]
        if isinstance(raw_lb, str):
            t["labels"] = [x.strip() for x in raw_lb.split(",") if x.strip()]
        elif isinstance(raw_lb, list):
            t["labels"] = [str(x).strip() for x in raw_lb if str(x).strip()]

    if "resolution" in body:
        res_v = str(body["resolution"]).strip()
        t["resolution"] = "" if res_v == "None" else res_v
    if t["status"] == "Done" and not t.get("resolution"):
        t["resolution"] = "Done / Completed"
    elif old_st == "Done" and t["status"] != "Done" and "resolution" not in body:
        t["resolution"] = ""

    trans_note = str(body.get("transition_note", "")).strip()
    if t["status"] == "Blocked" and body.get("require_blocker_reason") and not (t.get("blocked_by") or trans_note):
        return JSONResponse(
            {"ok": False, "error": "Provide a Blocker Key/Reason or Note before setting status to Blocked."},
            status_code=400,
        )

    if old_st != t["status"] or old_ass != t["assigned_to"] or trans_note or body.get("log_history"):
        note_val = trans_note or (
            f"Reassigned {old_ass} -> {t['assigned_to']}" if old_ass != t["assigned_to"] else f"Moved {old_st} -> {t['status']}"
        )
        t.setdefault("assigned_history", []).append(
            {
                "from_status": old_st,
                "to_status": t["status"],
                "assigned_to": t["assigned_to"],
                "by": actor_name,
                "timestamp": now_str,
                "note": note_val,
            }
        )

    if body.get("add_note_as_comment") and trans_note:
        t.setdefault("comments", []).append(
            {"author": actor_name, "timestamp": now_str, "text": trans_note}
        )

    # Optional Email Notifications
    delivery_report = []
    notify_rep = bool(body.get("notify_reporter", False))
    notify_ass = bool(body.get("notify_assignee", False))
    cc_emails = str(body.get("cc_emails", "")).strip()

    if notify_rep or notify_ass:
        upd_ass_obj = get_user_by_name(t["assigned_to"], users) if t["assigned_to"] != "Unassigned" else None
        sender_ctx = resolve_sender_credentials(
            preferred_user=actor["user"],
            users_list=users,
            fallback_user=upd_ass_obj,
            context_label="User",
        )
        note_part = f"\n\nNote from {actor_name}:\n{trans_note}" if trans_note else ""

        if notify_rep and t.get("email"):
            ok, msg = send_mail(
                t["email"],
                f"Issue Update: [{t['id']}] ({t['status']})",
                (
                    f"Hi {t.get('name', 'User')},\n\n"
                    f"Your issue [{t['id']}] \"{t.get('summary')}\" has been updated by {actor_name}:\n"
                    f"- Status: {old_st} -> {t['status']}\n"
                    f"- Assignee: {t['assigned_to']}\n"
                    f"- Priority: {t['priority_str']}\n"
                    f"- Target Deadline: {t['due_date']} ({t.get('deadline_status', 'Accepted')})"
                    f"{note_part}\n\nBest regards,\n{actor_name}"
                ),
                cc_emails=cc_emails,
                from_email=sender_ctx["from_email"],
                from_pwd=sender_ctx["from_pwd"],
                from_name=sender_ctx["from_name"],
                reply_to=sender_ctx["reply_to"],
            )
            entry = {
                "event": f"Ticket Update ({old_st} -> {t['status']})",
                "recipient": f"Reporter ({t.get('name', 'User')})",
                "email": t["email"],
                "from_email": extract_sent_from_address(msg, sender_ctx["from_email"]),
                "status": "sent" if ok else "failed",
                "detail": msg,
                "timestamp": now_str,
            }
            delivery_report.append(entry)
            t.setdefault("delivery_log", []).append(entry)

        if notify_ass and upd_ass_obj and upd_ass_obj.get("email"):
            ok_a, msg_a = send_mail(
                upd_ass_obj["email"],
                f"Issue Update: [{t['id']}] ({t['status']})",
                (
                    f"Hi {t['assigned_to']},\n\n"
                    f"Issue [{t['id']}] \"{t.get('summary')}\" was updated by {actor_name}:\n"
                    f"- Status: {old_st} -> {t['status']}\n"
                    f"- Priority: {t['priority_str']}\n"
                    f"- Target Deadline: {t['due_date']}"
                    f"{note_part}\n\nOpen Ei Workspace to review."
                ),
                cc_emails=cc_emails,
                from_email=sender_ctx["from_email"],
                from_pwd=sender_ctx["from_pwd"],
                from_name=sender_ctx["from_name"],
                reply_to=sender_ctx["reply_to"],
            )
            entry_a = {
                "event": f"Ticket Update ({old_st} -> {t['status']})",
                "recipient": f"Assignee ({t['assigned_to']})",
                "email": upd_ass_obj["email"],
                "from_email": extract_sent_from_address(msg_a, sender_ctx["from_email"]),
                "status": "sent" if ok_a else "failed",
                "detail": msg_a,
                "timestamp": now_str,
            }
            delivery_report.append(entry_a)
            t.setdefault("delivery_log", []).append(entry_a)

    # Automatically notify user(s) by email whenever any ticket moves into Backlog
    if old_st != "Backlog" and t.get("status") == "Backlog":
        base_url = str(request.base_url).rstrip("/")
        bl_rep = notify_ticket_entered_backlog(
            t,
            users,
            actor_user=actor["user"],
            actor_name=actor_name,
            reason=trans_note or f"Moved from {old_st} to Backlog",
            base_url=base_url,
        )
        delivery_report.extend(bl_rep)

    save_data(tickets, TICKET_JSON)
    return JSONResponse(
        {
            "ok": True,
            "ticket": normalize_ticket(t),
            "tickets": tickets,
            "delivery_report": delivery_report,
        }
    )


async def api_delete_ticket(request):
    ticket_id = request.path_params["ticket_id"]
    users = load_data(USERS_JSON)
    actor = _resolve_actor(request, users)
    if not actor["is_admin"]:
        return JSONResponse({"ok": False, "error": "Administrator privileges required."}, status_code=403)

    tickets = load_data(TICKET_JSON)
    before = len(tickets)
    tickets = [x for x in tickets if x.get("id", "").upper() != ticket_id.upper()]
    if len(tickets) == before:
        return JSONResponse({"ok": False, "error": "Ticket not found."}, status_code=404)
    save_data(tickets, TICKET_JSON)
    return JSONResponse({"ok": True, "tickets": tickets})


# ============================================================
# DEADLINE ACCEPTANCE & NEW DEADLINE PROPOSAL ENGINE
# ============================================================
async def api_ticket_deadline_action(request):
    ticket_id = request.path_params["ticket_id"]
    body = await _json_body(request)
    tickets = load_data(TICKET_JSON)
    users = load_data(USERS_JSON)
    actor = _resolve_actor(request, users, body)

    t = next((x for x in tickets if x.get("id", "").upper() == ticket_id.upper()), None)
    if not t:
        return JSONResponse({"ok": False, "error": f"Ticket {ticket_id} not found."}, status_code=404)

    action = str(body.get("action", "")).strip().lower()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    actor_name = actor["name"]
    notify_email = bool(body.get("notify_email", False))
    delivery_report = []

    ass_obj = get_user_by_name(t.get("assigned_to", ""), users) if t.get("assigned_to") != "Unassigned" else None
    sender_ctx = resolve_sender_credentials(
        preferred_user=actor["user"],
        users_list=users,
        fallback_user=ass_obj,
        context_label="User",
    )

    if action == "accept":
        cur_due = t.get("due_date", "")
        t["deadline_status"] = "Accepted"
        t["deadline_accepted_by"] = actor_name
        t["deadline_accepted_at"] = now_str
        t["proposed_due_date"] = ""
        t["deadline_proposal_reason"] = ""
        t["deadline_proposed_by"] = ""
        t["deadline_proposed_at"] = ""

        note = f"Accepted deadline {cur_due}"
        t.setdefault("deadline_history", []).append(
            {
                "action": "Deadline Accepted",
                "from_date": cur_due,
                "to_date": cur_due,
                "by": actor_name,
                "reason": str(body.get("reason") or "Committed to target deadline").strip(),
                "timestamp": now_str,
            }
        )
        t.setdefault("assigned_history", []).append(
            {
                "from_status": t.get("status"),
                "to_status": t.get("status"),
                "assigned_to": t.get("assigned_to"),
                "by": actor_name,
                "timestamp": now_str,
                "note": note,
            }
        )

        if notify_email and t.get("email"):
            ok, msg = send_mail(
                t["email"],
                f"Deadline Accepted on [{t['id']}]: {cur_due}",
                f"Hi {t.get('name', 'User')},\n\n{actor_name} accepted the target deadline ({cur_due}) for [{t['id']}] \"{t.get('summary')}\".\n\nBest regards,\n{actor_name}",
                from_email=sender_ctx["from_email"],
                from_pwd=sender_ctx["from_pwd"],
                from_name=sender_ctx["from_name"],
                reply_to=sender_ctx["reply_to"],
            )
            entry = {
                "event": "Deadline Accepted",
                "recipient": f"Reporter ({t.get('name', 'User')})",
                "email": t["email"],
                "from_email": extract_sent_from_address(msg, sender_ctx["from_email"]),
                "status": "sent" if ok else "failed",
                "detail": msg,
                "timestamp": now_str,
            }
            delivery_report.append(entry)
            t.setdefault("delivery_log", []).append(entry)

    elif action == "propose":
        prop_date = str(body.get("proposed_due_date", "")).strip()
        reason = str(body.get("reason", "")).strip()
        if not prop_date:
            return JSONResponse({"ok": False, "error": "Please select a proposed new deadline date."}, status_code=400)
        if not reason:
            return JSONResponse({"ok": False, "error": "Please provide a brief reason for proposing a new deadline."}, status_code=400)

        old_due = t.get("due_date", "")
        t["deadline_status"] = "Proposed"
        t["proposed_due_date"] = prop_date
        t["deadline_proposal_reason"] = reason
        t["deadline_proposed_by"] = actor_name
        t["deadline_proposed_at"] = now_str

        t.setdefault("deadline_history", []).append(
            {
                "action": "Proposed New Deadline",
                "from_date": old_due,
                "to_date": prop_date,
                "by": actor_name,
                "reason": reason,
                "timestamp": now_str,
            }
        )
        t.setdefault("assigned_history", []).append(
            {
                "from_status": t.get("status"),
                "to_status": t.get("status"),
                "assigned_to": t.get("assigned_to"),
                "by": actor_name,
                "timestamp": now_str,
                "note": f"Proposed new deadline {prop_date} (from {old_due}): {reason}",
            }
        )
        t.setdefault("comments", []).append(
            {
                "author": actor_name,
                "timestamp": now_str,
                "text": f"Proposed new deadline: {prop_date} (current: {old_due}). Reason: {reason}",
            }
        )

        if notify_email and t.get("email"):
            ok, msg = send_mail(
                t["email"],
                f"New Deadline Proposed on [{t['id']}]: {prop_date}",
                (
                    f"Hi {t.get('name', 'User')},\n\n"
                    f"{actor_name} proposed a revised deadline for [{t['id']}] \"{t.get('summary')}\":\n"
                    f"- Current Deadline: {old_due}\n"
                    f"- Proposed New Deadline: {prop_date}\n"
                    f"- Reason: {reason}\n\n"
                    f"Open Ei Workspace -> Track Ticket ({t['id']}) to approve or respond."
                ),
                from_email=sender_ctx["from_email"],
                from_pwd=sender_ctx["from_pwd"],
                from_name=sender_ctx["from_name"],
                reply_to=sender_ctx["reply_to"],
            )
            entry = {
                "event": "New Deadline Proposed",
                "recipient": f"Reporter ({t.get('name', 'User')})",
                "email": t["email"],
                "from_email": extract_sent_from_address(msg, sender_ctx["from_email"]),
                "status": "sent" if ok else "failed",
                "detail": msg,
                "timestamp": now_str,
            }
            delivery_report.append(entry)
            t.setdefault("delivery_log", []).append(entry)

    elif action == "approve_proposal":
        prop_date = t.get("proposed_due_date", "")
        if not prop_date:
            return JSONResponse({"ok": False, "error": "No pending deadline proposal to approve."}, status_code=400)

        old_due = t.get("due_date", "")
        proposer = t.get("deadline_proposed_by") or t.get("assigned_to", "")
        t["due_date"] = prop_date
        t["deadline_status"] = "Accepted"
        t["deadline_accepted_by"] = actor_name
        t["deadline_accepted_at"] = now_str
        t["proposed_due_date"] = ""
        t["deadline_proposal_reason"] = ""
        t["deadline_proposed_by"] = ""
        t["deadline_proposed_at"] = ""

        note_extra = str(body.get("reason") or "Approved proposed deadline").strip()
        t.setdefault("deadline_history", []).append(
            {
                "action": "Proposal Approved",
                "from_date": old_due,
                "to_date": prop_date,
                "by": actor_name,
                "reason": note_extra,
                "timestamp": now_str,
            }
        )
        t.setdefault("assigned_history", []).append(
            {
                "from_status": t.get("status"),
                "to_status": t.get("status"),
                "assigned_to": t.get("assigned_to"),
                "by": actor_name,
                "timestamp": now_str,
                "note": f"Approved new deadline {prop_date} (was {old_due})",
            }
        )
        t.setdefault("comments", []).append(
            {
                "author": actor_name,
                "timestamp": now_str,
                "text": f"Approved revised deadline {prop_date} (previously {old_due}).",
            }
        )

        if notify_email and ass_obj and ass_obj.get("email"):
            ok, msg = send_mail(
                ass_obj["email"],
                f"Proposed Deadline Approved on [{t['id']}]: {prop_date}",
                f"Hi {t.get('assigned_to')},\n\n{actor_name} approved the new deadline ({prop_date}) on [{t['id']}] \"{t.get('summary')}\".\n\nBest regards,\n{actor_name}",
                from_email=sender_ctx["from_email"],
                from_pwd=sender_ctx["from_pwd"],
                from_name=sender_ctx["from_name"],
                reply_to=sender_ctx["reply_to"],
            )
            entry = {
                "event": "Deadline Proposal Approved",
                "recipient": f"Assignee ({t.get('assigned_to')})",
                "email": ass_obj["email"],
                "from_email": extract_sent_from_address(msg, sender_ctx["from_email"]),
                "status": "sent" if ok else "failed",
                "detail": msg,
                "timestamp": now_str,
            }
            delivery_report.append(entry)
            t.setdefault("delivery_log", []).append(entry)

    elif action in ("decline_proposal", "counter"):
        old_due = t.get("due_date", "")
        old_prop = t.get("proposed_due_date", "")
        counter_date = str(body.get("counter_due_date", "")).strip()
        reason = str(body.get("reason") or "Kept original deadline").strip()

        final_due = counter_date if counter_date else old_due
        t["due_date"] = final_due
        t["deadline_status"] = "Pending Acceptance"
        t["proposed_due_date"] = ""
        t["deadline_proposal_reason"] = ""
        t["deadline_proposed_by"] = ""
        t["deadline_proposed_at"] = ""

        act_lbl = "Counter Deadline Set" if counter_date else "Proposal Declined"
        t.setdefault("deadline_history", []).append(
            {
                "action": act_lbl,
                "from_date": old_prop or old_due,
                "to_date": final_due,
                "by": actor_name,
                "reason": reason,
                "timestamp": now_str,
            }
        )
        t.setdefault("assigned_history", []).append(
            {
                "from_status": t.get("status"),
                "to_status": t.get("status"),
                "assigned_to": t.get("assigned_to"),
                "by": actor_name,
                "timestamp": now_str,
                "note": f"{act_lbl}: target deadline is {final_due}. {reason}",
            }
        )
        t.setdefault("comments", []).append(
            {
                "author": actor_name,
                "timestamp": now_str,
                "text": f"{act_lbl} (target deadline: {final_due}). Note: {reason}",
            }
        )

        if notify_email and ass_obj and ass_obj.get("email"):
            ok, msg = send_mail(
                ass_obj["email"],
                f"Deadline Update on [{t['id']}]: {final_due}",
                f"Hi {t.get('assigned_to')},\n\n{actor_name} responded to the deadline proposal on [{t['id']}] \"{t.get('summary')}\".\nTarget Deadline: {final_due}\nNote: {reason}",
                from_email=sender_ctx["from_email"],
                from_pwd=sender_ctx["from_pwd"],
                from_name=sender_ctx["from_name"],
                reply_to=sender_ctx["reply_to"],
            )
            entry = {
                "event": act_lbl,
                "recipient": f"Assignee ({t.get('assigned_to')})",
                "email": ass_obj["email"],
                "from_email": extract_sent_from_address(msg, sender_ctx["from_email"]),
                "status": "sent" if ok else "failed",
                "detail": msg,
                "timestamp": now_str,
            }
            delivery_report.append(entry)
            t.setdefault("delivery_log", []).append(entry)
    else:
        return JSONResponse({"ok": False, "error": f"Unknown deadline action: {action}"}, status_code=400)

    save_data(tickets, TICKET_JSON)
    return JSONResponse(
        {
            "ok": True,
            "ticket": normalize_ticket(t),
            "tickets": tickets,
            "delivery_report": delivery_report,
        }
    )


# ============================================================
# SUBTASKS, TIME LOGS, COMMENTS & HANDOVER
# ============================================================
async def api_ticket_subtasks(request):
    ticket_id = request.path_params["ticket_id"]
    body = await _json_body(request)
    tickets = load_data(TICKET_JSON)
    t = next((x for x in tickets if x.get("id", "").upper() == ticket_id.upper()), None)
    if not t:
        return JSONResponse({"ok": False, "error": "Ticket not found."}, status_code=404)

    action = body.get("action")
    subtasks = t.setdefault("subtasks", [])
    if action == "add":
        title = str(body.get("title", "")).strip()
        if title:
            subtasks.append({"title": title, "done": False})
    elif action == "toggle":
        idx = int(body.get("index", -1))
        if 0 <= idx < len(subtasks):
            subtasks[idx]["done"] = bool(body.get("done", not subtasks[idx].get("done")))
    elif action == "delete":
        idx = int(body.get("index", -1))
        if 0 <= idx < len(subtasks):
            subtasks.pop(idx)

    save_data(tickets, TICKET_JSON)
    return JSONResponse({"ok": True, "ticket": normalize_ticket(t), "tickets": tickets})


async def api_ticket_worklogs(request):
    ticket_id = request.path_params["ticket_id"]
    body = await _json_body(request)
    tickets = load_data(TICKET_JSON)
    users = load_data(USERS_JSON)
    actor = _resolve_actor(request, users, body)

    t = next((x for x in tickets if x.get("id", "").upper() == ticket_id.upper()), None)
    if not t:
        return JSONResponse({"ok": False, "error": "Ticket not found."}, status_code=404)

    try:
        hours = round(max(0.05, float(body.get("hours", 0))), 2)
    except Exception:
        return JSONResponse({"ok": False, "error": "Invalid hours value."}, status_code=400)

    desc = str(body.get("description", "")).strip() or "Logged work session"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    t["logged_hours"] = round(float(t.get("logged_hours", 0.0)) + hours, 2)
    t.setdefault("work_logs", []).append(
        {
            "author": actor["name"],
            "hours": hours,
            "date": now_str,
            "description": desc,
        }
    )
    save_data(tickets, TICKET_JSON)
    return JSONResponse({"ok": True, "ticket": normalize_ticket(t), "tickets": tickets})


async def api_ticket_comments(request):
    ticket_id = request.path_params["ticket_id"]
    body = await _json_body(request)
    tickets = load_data(TICKET_JSON)
    users = load_data(USERS_JSON)
    actor = _resolve_actor(request, users, body)

    t = next((x for x in tickets if x.get("id", "").upper() == ticket_id.upper()), None)
    if not t:
        return JSONResponse({"ok": False, "error": "Ticket not found."}, status_code=404)

    text = str(body.get("text", "")).strip()
    if not text:
        return JSONResponse({"ok": False, "error": "Comment cannot be empty."}, status_code=400)

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    actor_name = actor["name"]
    t.setdefault("comments", []).append(
        {"author": actor_name, "timestamp": now_str, "text": text}
    )

    delivery_report = []
    notify_rep = bool(body.get("notify_reporter", False))
    notify_ass = bool(body.get("notify_assignee", False))

    if notify_rep or notify_ass:
        ass_obj = get_user_by_name(t.get("assigned_to", ""), users) if t.get("assigned_to") != "Unassigned" else None
        s_ctx = resolve_sender_credentials(
            preferred_user=actor["user"],
            users_list=users,
            fallback_user=ass_obj,
            context_label="User",
        )
        sent_to = set()
        if notify_rep and t.get("email"):
            ok_r, msg_r = send_mail(
                t["email"],
                f"New Comment on [{t['id']}]: {t.get('summary', '')}",
                f"Hi {t.get('name', 'User')},\n\n{actor_name} commented on [{t['id']}] \"{t.get('summary', '')}\":\n\n{text}\n\nBest regards,\n{actor_name}",
                from_email=s_ctx["from_email"],
                from_pwd=s_ctx["from_pwd"],
                from_name=s_ctx["from_name"],
                reply_to=s_ctx["reply_to"],
            )
            sent_to.add(t["email"].strip().lower())
            e_r = {
                "event": "Comment Posted",
                "recipient": f"Reporter ({t.get('name', 'User')})",
                "email": t["email"],
                "from_email": extract_sent_from_address(msg_r, s_ctx["from_email"]),
                "status": "sent" if ok_r else "failed",
                "detail": msg_r,
                "timestamp": now_str,
            }
            delivery_report.append(e_r)
            t.setdefault("delivery_log", []).append(e_r)

        if notify_ass and ass_obj and ass_obj.get("email") and ass_obj["email"].strip().lower() not in sent_to:
            ok_a, msg_a = send_mail(
                ass_obj["email"],
                f"New Comment on [{t['id']}]: {t.get('summary', '')}",
                f"Hi {t.get('assigned_to', '')},\n\n{actor_name} commented on [{t['id']}] \"{t.get('summary', '')}\":\n\n{text}\n\nBest regards,\n{actor_name}",
                from_email=s_ctx["from_email"],
                from_pwd=s_ctx["from_pwd"],
                from_name=s_ctx["from_name"],
                reply_to=s_ctx["reply_to"],
            )
            e_a = {
                "event": "Comment Posted",
                "recipient": f"Assignee ({t.get('assigned_to', '')})",
                "email": ass_obj["email"],
                "from_email": extract_sent_from_address(msg_a, s_ctx["from_email"]),
                "status": "sent" if ok_a else "failed",
                "detail": msg_a,
                "timestamp": now_str,
            }
            delivery_report.append(e_a)
            t.setdefault("delivery_log", []).append(e_a)

    save_data(tickets, TICKET_JSON)
    return JSONResponse(
        {
            "ok": True,
            "ticket": normalize_ticket(t),
            "tickets": tickets,
            "delivery_report": delivery_report,
        }
    )


async def api_ticket_handover(request):
    ticket_id = request.path_params["ticket_id"]
    body = await _json_body(request)
    tickets = load_data(TICKET_JSON)
    users = load_data(USERS_JSON)
    actor = _resolve_actor(request, users, body)
    if not actor["user"]:
        return JSONResponse({"ok": False, "error": "Sign in required for task handover."}, status_code=401)

    t = next((x for x in tickets if x.get("id", "").upper() == ticket_id.upper()), None)
    if not t:
        return JSONResponse({"ok": False, "error": "Ticket not found."}, status_code=404)

    target_u = str(body.get("target_user", "")).strip()
    reason = str(body.get("reason", "")).strip()
    if not target_u or not reason:
        return JSONResponse({"ok": False, "error": "Select a colleague and enter handover notes."}, status_code=400)

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    user_name = actor["name"]
    t["assigned_to"] = target_u
    if t.get("status") != "Done":
        t["deadline_status"] = "Pending Acceptance"
    t.setdefault("assigned_history", []).append(
        {
            "from_status": t.get("status"),
            "to_status": t.get("status"),
            "assigned_to": target_u,
            "by": user_name,
            "timestamp": now_str,
            "note": f"Handover to {target_u}: {reason}",
        }
    )

    ho_sender_ctx = resolve_sender_credentials(preferred_user=actor["user"], users_list=users, context_label="User")
    delivery_report = []
    cc_str = str(body.get("cc_emails", "")).strip()
    target_obj = get_user_by_name(target_u, users)

    if body.get("notify_assignee", True) and target_obj and target_obj.get("email"):
        ok, msg = send_mail(
            target_obj["email"],
            f"Task Reassigned: [{t['id']}] {t.get('summary')}",
            f"Hi {target_u},\n\n{user_name} handed over [{t['id']}] \"{t.get('summary')}\" to you.\nTarget Deadline: {t.get('due_date')}\n\nHandover Notes:\n{reason}\n\nOpen Ei Workspace to accept or propose a new deadline.",
            cc_emails=cc_str,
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

    if body.get("notify_reporter", True) and t.get("email"):
        ok, msg = send_mail(
            t["email"],
            f"Assignment Update: [{t['id']}]",
            f"Hi {t.get('name')},\n\nYour request [{t['id']}] has been reassigned to {target_u} by {user_name}.\nNotes: {reason}",
            cc_emails=cc_str,
            from_email=ho_sender_ctx["from_email"],
            from_pwd=ho_sender_ctx["from_pwd"],
            from_name=ho_sender_ctx["from_name"],
            reply_to=ho_sender_ctx["reply_to"],
        )
        delivery_report.append(
            {
                "event": "Handover",
                "recipient": f"Reporter ({t.get('name')})",
                "email": t["email"],
                "from_email": extract_sent_from_address(msg, ho_sender_ctx["from_email"]),
                "status": "sent" if ok else "failed",
                "detail": msg,
                "timestamp": now_str,
            }
        )

    if body.get("notify_admin", False):
        ok, msg = send_mail(
            SENDER_EMAIL,
            f"Task Reassigned: [{t['id']}] -> {target_u}",
            f"Ticket [{t['id']}] reassigned from {user_name} to {target_u}.\nReason: {reason}",
            cc_emails=cc_str,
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

    t.setdefault("delivery_log", []).extend(delivery_report)
    save_data(tickets, TICKET_JSON)
    return JSONResponse(
        {
            "ok": True,
            "ticket": normalize_ticket(t),
            "tickets": tickets,
            "delivery_report": delivery_report,
        }
    )


# ============================================================
# SMART WORKLOAD REBALANCER
# ============================================================
async def api_capacity_rebalance(request):
    body = await _json_body(request)
    tickets = load_data(TICKET_JSON)
    users = load_data(USERS_JSON)
    actor = _resolve_actor(request, users, body)
    if not actor["is_leader"]:
        return JSONResponse(
            {"ok": False, "error": "Team Lead, Manager, Department Head, or Administrator access required."},
            status_code=403,
        )

    scope_dept = str(body.get("department", "All Departments")).strip()
    scope_team = str(body.get("team", "All Teams")).strip()

    scoped_users = [u for u in users if u.get("status", "Active") == "Active"]
    if scope_dept and scope_dept != "All Departments":
        scoped_users = [u for u in scoped_users if u.get("department") == scope_dept]
    if scope_team and scope_team != "All Teams":
        scoped_users = [u for u in scoped_users if u.get("team") == scope_team]

    scoped_names = {u["name"] for u in scoped_users}
    scoped_tickets = (
        tickets
        if (scope_dept == "All Departments" and scope_team == "All Teams")
        else [t for t in tickets if t.get("assigned_to") in scoped_names or t.get("team") == scope_team]
    )

    OVERLOAD_THRESHOLD = 10
    AVAILABLE_THRESHOLD = 5
    cap_rows = []
    for u in scoped_users:
        uname = u["name"]
        u_open = [t for t in tickets if t.get("assigned_to") == uname and t.get("status") != "Done"]
        u_pts = sum(int(t.get("story_points", 2)) for t in u_open)
        state = "Overloaded" if u_pts > OVERLOAD_THRESHOLD else ("Available" if u_pts <= AVAILABLE_THRESHOLD else "Balanced")
        cap_rows.append({"member": uname, "points": u_pts, "state": state})

    unassigned_open = [t for t in scoped_tickets if t.get("assigned_to") == "Unassigned" and t.get("status") != "Done"]
    overloaded = [r for r in cap_rows if r["state"] == "Overloaded"]
    available = [r for r in cap_rows if r["state"] == "Available"]

    movable = []
    for ut in unassigned_open:
        if ut.get("status") in ("Backlog", "To Do"):
            movable.append(("Unassigned", ut))
    for om in overloaded:
        om_movable = [
            t for t in tickets if t.get("assigned_to") == om["member"] and t.get("status") in ("Backlog", "To Do")
        ]
        om_movable.sort(key=lambda x: int(x.get("story_points", 2)))
        pts_now = om["points"]
        for cand in om_movable:
            if pts_now <= OVERLOAD_THRESHOLD:
                break
            movable.append((om["member"], cand))
            pts_now -= int(cand.get("story_points", 2))

    if not movable or not available or not cap_rows:
        return JSONResponse({"ok": True, "moves": [], "tickets": tickets})

    sim_load = {r["member"]: r["points"] for r in cap_rows}
    planned_moves = []
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    for src_name, tk in movable:
        target_member = min(sim_load.keys(), key=lambda m: sim_load[m])
        if target_member == src_name:
            continue
        planned_moves.append(
            {
                "ticket_id": tk["id"],
                "summary": tk.get("summary", ""),
                "points": tk.get("story_points", 2),
                "from_owner": src_name,
                "to_owner": target_member,
            }
        )
        sim_load[target_member] += int(tk.get("story_points", 2))
        if src_name in sim_load:
            sim_load[src_name] = max(0, sim_load[src_name] - int(tk.get("story_points", 2)))

        if body.get("execute"):
            old_st = tk.get("status", "Backlog")
            tk["assigned_to"] = target_member
            if old_st == "Backlog":
                tk["status"] = "To Do"
            tk["deadline_status"] = "Pending Acceptance"
            tk.setdefault("assigned_history", []).append(
                {
                    "from_status": old_st,
                    "to_status": tk["status"],
                    "assigned_to": target_member,
                    "by": actor["name"],
                    "timestamp": now_str,
                    "note": f"Smart Rebalance from {src_name} to {target_member}",
                }
            )

    if body.get("execute") and planned_moves:
        save_data(tickets, TICKET_JSON)

    return JSONResponse({"ok": True, "moves": planned_moves, "tickets": tickets})


# ============================================================
# ADMIN CONSOLE: USERS, TEAMS/DEPARTMENTS, DIRECTORY CMS & BACKUP
# ============================================================
async def api_admin_create_user(request):
    body = await _json_body(request)
    users = load_data(USERS_JSON)
    actor = _resolve_actor(request, users, body)
    if not actor["is_admin"]:
        return JSONResponse({"ok": False, "error": "Administrator privileges required."}, status_code=403)

    name = str(body.get("name", "")).strip()
    email = str(body.get("email", "")).strip()
    dept = str(body.get("department", "")).strip()
    team = str(body.get("team", "")).strip()
    role = str(body.get("role", "Member")).strip()
    pwd = str(body.get("portal_password", "user123")).strip()
    epwd = str(body.get("email_password", "")).strip()
    status = str(body.get("status", "Active")).strip()

    if not (name and "@" in email and pwd):
        return JSONResponse({"ok": False, "error": "Provide valid Full Name, Work Email, and Password."}, status_code=400)
    if any(u.get("email", "").lower() == email.lower() for u in users):
        return JSONResponse({"ok": False, "error": f"Email {email} is already registered."}, status_code=400)

    uid = generate_short_id("USR", [u.get("id") for u in users])
    new_u = {
        "id": uid,
        "name": name,
        "email": email,
        "department": dept,
        "team": team,
        "role": role,
        "portal_password": pwd,
        "email_password": epwd,
        "status": status,
    }
    users.append(new_u)
    save_data(users, USERS_JSON)

    ok_w, msg_w = send_mail(
        email,
        "Welcome to Ei Workspace",
        f"Hi {name},\n\nYour Ei Workspace account is ready.\nDepartment: {dept}\nTeam: {team}\nRole: {role}\nLogin Email: {email}\nPassword: {pwd}",
        from_email=SENDER_EMAIL,
        from_pwd=SENDER_PWD,
        from_name="Ei Workspace",
    )
    delivery_report = [
        {
            "event": "User Welcome Email",
            "recipient": f"New User ({name})",
            "email": email,
            "from_email": extract_sent_from_address(msg_w, SENDER_EMAIL),
            "status": "sent" if ok_w else "failed",
            "detail": msg_w,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
    ]
    return JSONResponse(
        {
            "ok": True,
            "user": _sanitize_user(new_u, include_secrets=True),
            "users": [_sanitize_user(u, include_secrets=True) for u in users],
            "delivery_report": delivery_report,
        }
    )


async def api_admin_update_user(request):
    user_id = request.path_params["user_id"]
    body = await _json_body(request)
    users = load_data(USERS_JSON)
    actor = _resolve_actor(request, users, body)
    if not actor["is_admin"]:
        return JSONResponse({"ok": False, "error": "Administrator privileges required."}, status_code=403)

    tu = next((u for u in users if u.get("id") == user_id), None)
    if not tu:
        return JSONResponse({"ok": False, "error": "User not found."}, status_code=404)

    name = str(body.get("name", tu.get("name", ""))).strip()
    email = str(body.get("email", tu.get("email", ""))).strip()
    pwd = str(body.get("portal_password", tu.get("portal_password") or "user123")).strip()
    if not (name and "@" in email and pwd):
        return JSONResponse({"ok": False, "error": "Valid Name, Email, and Password are required."}, status_code=400)

    old_name = tu.get("name")
    tu.update(
        {
            "name": name,
            "email": email,
            "department": str(body.get("department", tu.get("department", ""))).strip(),
            "team": str(body.get("team", tu.get("team", ""))).strip(),
            "role": str(body.get("role", tu.get("role", "Member"))).strip(),
            "portal_password": pwd,
            "email_password": str(body.get("email_password", tu.get("email_password", ""))).strip(),
            "status": str(body.get("status", tu.get("status", "Active"))).strip(),
        }
    )

    tickets = load_data(TICKET_JSON)
    if old_name != name:
        for tk in tickets:
            if tk.get("assigned_to") == old_name:
                tk["assigned_to"] = name
        save_data(tickets, TICKET_JSON)
    save_data(users, USERS_JSON)

    return JSONResponse(
        {
            "ok": True,
            "users": [_sanitize_user(u, include_secrets=True) for u in users],
            "tickets": tickets,
        }
    )


async def api_admin_delete_user(request):
    user_id = request.path_params["user_id"]
    users = load_data(USERS_JSON)
    actor = _resolve_actor(request, users)
    if not actor["is_admin"]:
        return JSONResponse({"ok": False, "error": "Administrator privileges required."}, status_code=403)

    tu = next((u for u in users if u.get("id") == user_id), None)
    if not tu:
        return JSONResponse({"ok": False, "error": "User not found."}, status_code=404)

    del_name = tu.get("name")
    tickets = load_data(TICKET_JSON)
    for tk in tickets:
        if tk.get("assigned_to") == del_name:
            tk["assigned_to"] = "Unassigned"
    save_data(tickets, TICKET_JSON)

    users = [u for u in users if u.get("id") != user_id]
    save_data(users, USERS_JSON)
    return JSONResponse(
        {
            "ok": True,
            "users": [_sanitize_user(u, include_secrets=True) for u in users],
            "tickets": tickets,
        }
    )


async def api_admin_org_manage(request):
    body = await _json_body(request)
    users = load_data(USERS_JSON)
    actor = _resolve_actor(request, users, body)
    if not actor["is_admin"]:
        return JSONResponse({"ok": False, "error": "Administrator privileges required."}, status_code=403)

    departments_list, dept_teams_map, teams_list = load_org_structure()
    tickets = load_data(TICKET_JSON)
    action = str(body.get("action", "")).strip()

    if action == "add_team":
        parent_dept = str(body.get("department", "")).strip()
        new_team = str(body.get("team", "")).strip()
        if not (parent_dept and new_team):
            return JSONResponse({"ok": False, "error": "Select a department and enter a team name."}, status_code=400)
        if any(new_team.lower() == t.lower() for t in teams_list):
            return JSONResponse({"ok": False, "error": f"Team '{new_team}' already exists."}, status_code=400)
        dept_teams_map.setdefault(parent_dept, []).append(new_team)
        save_org_structure(departments_list, dept_teams_map)

    elif action == "add_department":
        new_dept = str(body.get("department", "")).strip()
        starter_team = str(body.get("starter_team", "")).strip()
        if not (new_dept and starter_team):
            return JSONResponse({"ok": False, "error": "Provide both Department Name and Initial Starter Team."}, status_code=400)
        if any(new_dept.lower() == d.lower() for d in departments_list):
            return JSONResponse({"ok": False, "error": f"Department '{new_dept}' already exists."}, status_code=400)
        departments_list.append(new_dept)
        dept_teams_map[new_dept] = [starter_team]
        save_org_structure(departments_list, dept_teams_map)

    elif action == "rename_team":
        old_tm = str(body.get("old_team", "")).strip()
        new_tm = str(body.get("new_team", "")).strip()
        if not new_tm or new_tm == old_tm:
            return JSONResponse({"ok": False, "error": "Enter a different team name to rename."}, status_code=400)
        if any(new_tm.lower() == x.lower() for x in teams_list):
            return JSONResponse({"ok": False, "error": f"Team '{new_tm}' already exists."}, status_code=400)
        owner_dept = next((d for d in departments_list if old_tm in dept_teams_map.get(d, [])), None)
        if not owner_dept:
            return JSONResponse({"ok": False, "error": "Team not found."}, status_code=404)
        dept_teams_map[owner_dept] = [new_tm if x == old_tm else x for x in dept_teams_map[owner_dept]]
        save_org_structure(departments_list, dept_teams_map)
        for u in users:
            if u.get("team") == old_tm:
                u["team"] = new_tm
        save_data(users, USERS_JSON)
        for tk in tickets:
            if tk.get("team") == old_tm:
                tk["team"] = new_tm
        save_data(tickets, TICKET_JSON)

    elif action == "remove_team":
        target_tm = str(body.get("team", "")).strip()
        owner_dept = next((d for d in departments_list if target_tm in dept_teams_map.get(d, [])), None)
        if not owner_dept:
            return JSONResponse({"ok": False, "error": "Team not found."}, status_code=404)
        if len(dept_teams_map.get(owner_dept, [])) <= 1:
            return JSONResponse({"ok": False, "error": "A department must keep at least 1 team. Add another team first."}, status_code=400)
        fallback_tm = next(x for x in dept_teams_map[owner_dept] if x != target_tm)
        dept_teams_map[owner_dept] = [x for x in dept_teams_map[owner_dept] if x != target_tm]
        save_org_structure(departments_list, dept_teams_map)
        for u in users:
            if u.get("team") == target_tm:
                u["team"] = fallback_tm
        save_data(users, USERS_JSON)
        for tk in tickets:
            if tk.get("team") == target_tm:
                tk["team"] = fallback_tm
        save_data(tickets, TICKET_JSON)
    else:
        return JSONResponse({"ok": False, "error": "Invalid org action."}, status_code=400)

    d_list, d_map, f_teams = load_org_structure()
    return JSONResponse(
        {
            "ok": True,
            "org": {"departments": d_list, "dept_teams_map": d_map, "teams": f_teams},
            "users": [_sanitize_user(u, include_secrets=True) for u in users],
            "tickets": tickets,
        }
    )


async def api_admin_directory_manage(request):
    body = await _json_body(request)
    users = load_data(USERS_JSON)
    actor = _resolve_actor(request, users, body)
    if not actor["is_admin"]:
        return JSONResponse({"ok": False, "error": "Administrator privileges required."}, status_code=403)

    directory = load_data(DIRECTORY_JSON)
    action = str(body.get("action", "")).strip()

    if action == "add":
        title = str(body.get("title", "")).strip()
        desc = str(body.get("description", "")).strip()
        if not (title and desc):
            return JSONResponse({"ok": False, "error": "Tool Name and Description are required."}, status_code=400)
        directory.append(
            {
                "title": title,
                "type": str(body.get("type", "Application")).strip(),
                "url": str(body.get("url", "")).strip(),
                "description": desc,
                "usage": str(body.get("usage", "")).strip(),
            }
        )
        save_data(directory, DIRECTORY_JSON)

    elif action == "update":
        idx = int(body.get("index", -1))
        if not (0 <= idx < len(directory)):
            return JSONResponse({"ok": False, "error": "Platform entry not found."}, status_code=404)
        title = str(body.get("title", "")).strip()
        desc = str(body.get("description", "")).strip()
        if not (title and desc):
            return JSONResponse({"ok": False, "error": "Tool Name and Description are required."}, status_code=400)
        directory[idx] = {
            "title": title,
            "type": str(body.get("type", "Application")).strip(),
            "url": str(body.get("url", "")).strip(),
            "description": desc,
            "usage": str(body.get("usage", "")).strip(),
        }
        save_data(directory, DIRECTORY_JSON)

    elif action == "delete":
        idx = int(body.get("index", -1))
        if not (0 <= idx < len(directory)):
            return JSONResponse({"ok": False, "error": "Platform entry not found."}, status_code=404)
        directory.pop(idx)
        save_data(directory, DIRECTORY_JSON)
    else:
        return JSONResponse({"ok": False, "error": "Invalid directory action."}, status_code=400)

    return JSONResponse({"ok": True, "directory": directory})


async def api_admin_seed_cases(request):
    body = await _json_body(request)
    users = load_data(USERS_JSON)
    actor = _resolve_actor(request, users, body)
    if not actor["is_admin"]:
        return JSONResponse({"ok": False, "error": "Administrator privileges required."}, status_code=403)

    tickets = load_data(TICKET_JSON)
    tickets, added = merge_required_cases(tickets)
    return JSONResponse({"ok": True, "added": added, "tickets": tickets})


async def api_admin_backup(request):
    users = load_data(USERS_JSON)
    actor = _resolve_actor(request, users)
    if not actor["is_admin"]:
        return JSONResponse({"ok": False, "error": "Administrator privileges required."}, status_code=403)

    tickets = load_data(TICKET_JSON)
    directory = load_data(DIRECTORY_JSON)
    dept_list, dept_map, _ = load_org_structure()
    payload = json.dumps(
        {
            "exported_at": datetime.now().isoformat(),
            "tickets": tickets,
            "users": users,
            "directory": directory,
            "departments": [{"department": d, "teams": dept_map.get(d, [])} for d in dept_list],
        },
        indent=2,
    )
    fname = f"ei_workspace_backup_{datetime.now().strftime('%Y%m%d_%H%M')}.json"
    return Response(
        payload,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )


# ============================================================
# BACKLOG EMAIL NOTIFICATIONS (PREVIEW, DISPATCH & DAILY SCHEDULE)
# ============================================================
async def api_backlogs_notify_preview(request):
    body = await _json_body(request)
    scope = str(body.get("scope") or request.query_params.get("scope") or "backlog_only").strip()
    include_reporters = bool(body.get("include_reporters", True))
    tickets = load_data(TICKET_JSON)
    users = load_data(USERS_JSON)
    target_tickets, plan = build_backlog_notification_plan(
        tickets, users, scope=scope, include_reporters=include_reporters
    )
    clean_plan = [
        {k: v for k, v in item.items() if k != "_rec"}
        for item in plan
    ]
    return JSONResponse(
        {
            "ok": True,
            "scope": scope,
            "total_tickets": len(target_tickets),
            "total_recipients": len(clean_plan),
            "recipients": clean_plan,
            "config": load_backlog_notify_config(),
        }
    )


async def api_backlogs_notify_send(request):
    body = await _json_body(request)
    scope = str(body.get("scope") or "backlog_only").strip()
    include_reporters = bool(body.get("include_reporters", True))
    tickets = load_data(TICKET_JSON)
    users = load_data(USERS_JSON)
    actor = _resolve_actor(request, users, body)
    base_url = str(request.base_url).rstrip("/")

    result = dispatch_backlog_digest_emails(
        tickets,
        users,
        scope=scope,
        include_reporters=include_reporters,
        actor_user=actor["user"],
        base_url=base_url,
    )
    return JSONResponse({"ok": True, "tickets": tickets, **result})


async def api_backlogs_notify_config(request):
    body = await _json_body(request)
    cfg = load_backlog_notify_config()
    if "auto_daily_enabled" in body:
        cfg["auto_daily_enabled"] = bool(body["auto_daily_enabled"])
    if "daily_hour" in body:
        try:
            cfg["daily_hour"] = max(0, min(23, int(body["daily_hour"])))
        except Exception:
            pass
    if "scope" in body and body["scope"] in ("backlog_only", "all_pending"):
        cfg["scope"] = body["scope"]
    if "include_reporters" in body:
        cfg["include_reporters"] = bool(body["include_reporters"])
    save_backlog_notify_config(cfg)
    return JSONResponse({"ok": True, "config": cfg})


# ============================================================
# PER-ASSIGNEE ISSUE TYPES & CHECKLISTS (SELF-SERVICE BY ASSIGNEE)
# ============================================================
async def api_issue_checklists_get(request):
    cat = get_issue_checklist_catalog()
    assignee = str(request.query_params.get("assignee") or "").strip()
    if assignee:
        return JSONResponse(
            {
                "ok": True,
                "assignee": assignee,
                "custom_types": cat["by_assignee"].get(assignee, []),
                "issue_checklists": cat,
            }
        )
    return JSONResponse({"ok": True, "issue_checklists": cat})


async def api_issue_checklists_upsert(request):
    body = await _json_body(request)
    users = load_data(USERS_JSON)
    actor = _resolve_actor(request, users, body)

    if not actor["user"]:
        return JSONResponse(
            {"ok": False, "error": "Please sign in first to create or customize Issue Types & Checklists."},
            status_code=401,
        )

    target_assignee = str(body.get("assignee") or actor["user"]["name"]).strip()
    issue_type = str(body.get("issue_type") or "").strip()
    description = str(body.get("description") or "").strip()
    raw_checklist = body.get("checklist", [])

    if not issue_type:
        return JSONResponse({"ok": False, "error": "Issue Type name is required."}, status_code=400)

    # Assignees can freely manage their own Issue Types & Checklists; Admins can manage any assignee or workspace defaults
    if not actor["is_admin"]:
        if target_assignee.lower() != actor["user"]["name"].lower():
            return JSONResponse(
                {"ok": False, "error": "You can only create or edit Issue Types & Checklists for your own profile."},
                status_code=403,
            )
        target_assignee = actor["user"]["name"]
    elif target_assignee in ("Workspace Defaults", "Default", DEFAULT_ASSIGNEE_KEY):
        target_assignee = DEFAULT_ASSIGNEE_KEY

    if isinstance(raw_checklist, str):
        checklist_items = [ln.strip() for ln in raw_checklist.splitlines() if ln.strip()]
    elif isinstance(raw_checklist, list):
        checklist_items = raw_checklist
    else:
        checklist_items = []

    if not checklist_items:
        return JSONResponse(
            {"ok": False, "error": "Please add at least one checklist item for this Issue Type."},
            status_code=400,
        )

    rule, catalog = upsert_issue_checklist_rule(
        assignee=target_assignee,
        issue_type=issue_type,
        checklist=checklist_items,
        description=description,
        actor_name=actor["name"],
    )
    return JSONResponse({"ok": True, "rule": rule, "issue_checklists": catalog})


async def api_issue_checklists_delete(request):
    rule_id = request.path_params["rule_id"]
    users = load_data(USERS_JSON)
    actor = _resolve_actor(request, users)

    if not actor["user"]:
        return JSONResponse({"ok": False, "error": "Please sign in first."}, status_code=401)

    rules = load_issue_checklist_rules()
    target = next((r for r in rules if r["id"] == rule_id), None)
    if not target:
        return JSONResponse({"ok": False, "error": "Issue Type rule not found."}, status_code=404)

    if not actor["is_admin"] and target["assignee"].lower() != actor["user"]["name"].lower():
        return JSONResponse(
            {"ok": False, "error": "You can only delete your own Issue Types & Checklists."},
            status_code=403,
        )

    _, catalog = delete_issue_checklist_rule(rule_id)
    return JSONResponse({"ok": True, "issue_checklists": catalog})


API_ROUTES = [
    Route("/api/bootstrap", api_bootstrap, methods=["GET"]),
    Route("/api/tickets/search", api_search_tickets, methods=["GET"]),
    Route("/api/auth/login", api_login, methods=["POST"]),
    Route("/api/sender-preview", api_sender_preview, methods=["POST"]),
    Route("/api/users/me/profile", api_update_my_profile, methods=["PUT"]),
    Route("/api/users/me/test-email", api_test_my_email, methods=["POST"]),
    Route("/api/tickets", api_create_ticket, methods=["POST"]),
    Route("/api/tickets/{ticket_id}", api_update_ticket, methods=["PUT"]),
    Route("/api/tickets/{ticket_id}", api_delete_ticket, methods=["DELETE"]),
    Route("/api/tickets/{ticket_id}/deadline", api_ticket_deadline_action, methods=["POST"]),
    Route("/api/tickets/{ticket_id}/subtasks", api_ticket_subtasks, methods=["POST"]),
    Route("/api/tickets/{ticket_id}/worklogs", api_ticket_worklogs, methods=["POST"]),
    Route("/api/tickets/{ticket_id}/comments", api_ticket_comments, methods=["POST"]),
    Route("/api/tickets/{ticket_id}/handover", api_ticket_handover, methods=["POST"]),
    Route("/api/issue-checklists", api_issue_checklists_get, methods=["GET"]),
    Route("/api/issue-checklists", api_issue_checklists_upsert, methods=["POST"]),
    Route("/api/issue-checklists/{rule_id}", api_issue_checklists_delete, methods=["DELETE"]),
    Route("/api/backlogs/notify-preview", api_backlogs_notify_preview, methods=["GET", "POST"]),
    Route("/api/backlogs/notify", api_backlogs_notify_send, methods=["POST"]),
    Route("/api/backlogs/notify-config", api_backlogs_notify_config, methods=["PUT"]),
    Route("/api/capacity/rebalance", api_capacity_rebalance, methods=["POST"]),
    Route("/api/admin/users", api_admin_create_user, methods=["POST"]),
    Route("/api/admin/users/{user_id}", api_admin_update_user, methods=["PUT"]),
    Route("/api/admin/users/{user_id}", api_admin_delete_user, methods=["DELETE"]),
    Route("/api/admin/org", api_admin_org_manage, methods=["POST"]),
    Route("/api/admin/directory", api_admin_directory_manage, methods=["POST"]),
    Route("/api/admin/seed-cases", api_admin_seed_cases, methods=["POST"]),
    Route("/api/admin/backup", api_admin_backup, methods=["GET"]),
]
