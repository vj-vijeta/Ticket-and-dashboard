"""
Ei Workspace — Data Persistence (MongoDB + Local JSON + Async GitHub Sync),
Ticket Normalization, Smart Search Engine, and Multi-User Zoho SMTP Engine.
"""
import base64
import copy
import json
import os
import random
import re
import smtplib
import threading
from datetime import datetime
from email.message import EmailMessage

import pymongo
import requests
import streamlit as st

from config import (
    AJWINE_PRIORITIES,
    AJWINE_STATUSES,
    BASE_DIR,
    COLLECTION_MAP,
    DEFAULT_EPICS,
    DEFAULT_USERS,
    DEPARTMENT_TEAMS_MAP,
    DEPARTMENTS_LIST,
    DIRECTORY_JSON,
    LEGACY_TEAM_ALIAS_MAP,
    PRIORITY_INT_TO_STR,
    REQUIRED_CASES_SEED,
    TEAMS_JSON,
    TEAMS_LIST,
    TICKET_JSON,
    USERS_JSON,
)

# --- SECRETS LOADER (GRACEFUL FALLBACK) ---
def _get_secret(key, default=""):
    try:
        return st.secrets.get(key, default)
    except Exception:
        return default


ADMIN_PASSWORD = _get_secret("ADMIN_PASSWORD", "admin")
SENDER_PWD = _get_secret("SENDER_PWD", "")
SENDER_EMAIL = _get_secret("SENDER_EMAIL", "vijeta@ei.study")
GITHUB_TOKEN = _get_secret("GITHUB_TOKEN", "")
GITHUB_REPO = _get_secret("GITHUB_REPO", "")
GITHUB_BRANCH = _get_secret("GITHUB_BRANCH", "main")
ZOHO_SMTP = _get_secret("ZOHO_SMTP", "smtp.zoho.in")
MONGO_URI = _get_secret("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB_NAME = _get_secret("MONGO_DB_NAME", "ei_workspace_db")


def _local_path(filename):
    if os.path.isabs(filename):
        return filename
    return os.path.join(BASE_DIR, filename)


# --- FAST MONGODB CONNECTION CHECK (CACHED SO UI NEVER FREEZES) ---
@st.cache_resource
def get_mongo_client():
    return pymongo.MongoClient(MONGO_URI, serverSelectionTimeoutMS=600, connectTimeoutMS=600)


@st.cache_data(ttl=30, show_spinner=False)
def is_mongo_available():
    try:
        client = get_mongo_client()
        client.admin.command("ping")
        return True
    except Exception:
        return False


def get_db():
    return get_mongo_client()[MONGO_DB_NAME]


# --- ACTOR & SESSION HELPERS ---
def get_actor_name():
    u = st.session_state.get("user_auth")
    if isinstance(u, dict) and u.get("name"):
        return u["name"]
    if st.session_state.get("admin_auth"):
        return "Workspace Administrator"
    return "Guest"


def generate_short_id(prefix="EI", existing_ids=None):
    existing = set(existing_ids or [])
    for _ in range(50):
        candidate = f"{prefix}-{random.randint(1000, 9999)}"
        if candidate not in existing:
            return candidate
    return f"{prefix}-{random.randint(10000, 99999)}"


# --- TICKET NORMALIZER ---
def normalize_ticket(t):
    """Ensures every ticket has complete, consistent Ajwine fields."""
    t = dict(t)

    # Convert legacy IDs
    t_id = t.get("id", "")
    if isinstance(t_id, str) and t_id.startswith("VJ-"):
        t["id"] = t_id.replace("VJ-", "EI-")

    # Normalize status
    raw_status = t.get("status", "To Do")
    if raw_status in ["Open", "open"]:
        t["status"] = "To Do"
    elif raw_status in ["Closed", "closed", "Resolved", "resolved"]:
        t["status"] = "Done"
    elif raw_status in ["De-prioritized", "Deprioritized"]:
        t["status"] = "Blocked"
    elif raw_status not in AJWINE_STATUSES:
        t["status"] = "To Do"

    # Summary
    if not t.get("summary"):
        t["summary"] = t.get("type", "Untitled Task")

    # Issue type
    if not t.get("issue_type"):
        t_type = t.get("type", "")
        if "Bug" in t_type or "Error" in t_type:
            t["issue_type"] = "Bug"
        elif any(c in t_type for c in ["Poster", "Campaign", "Content", "Video", "Copywriting", "Email", "WhatsApp"]):
            t["issue_type"] = "Campaign"
        elif "New Dashboard" in t_type:
            t["issue_type"] = "Story"
        else:
            t["issue_type"] = "Task"

    # Synchronize priority int and priority_str
    raw_p = t.get("priority", 3)
    try:
        p_int = int(raw_p)
        if p_int not in (1, 2, 3, 4):
            p_int = 3
    except Exception:
        p_int = AJWINE_PRIORITIES.get(str(t.get("priority_str", "Medium")), {"level": 3})["level"]
    t["priority"] = p_int
    if t.get("priority_str") not in AJWINE_PRIORITIES or AJWINE_PRIORITIES[t["priority_str"]]["level"] != p_int:
        t["priority_str"] = PRIORITY_INT_TO_STR.get(p_int, "Medium")

    # Story points
    if "story_points" not in t or t["story_points"] is None:
        t["story_points"] = 5 if p_int == 1 else (3 if p_int == 2 else 2)
    else:
        try:
            t["story_points"] = int(t["story_points"])
        except Exception:
            t["story_points"] = 2

    # Sprint, Epic, Component
    if not t.get("sprint"):
        t["sprint"] = "Sprint 1 - Q4 Launch" if t["status"] in ["To Do", "In Progress", "In Review"] else "Backlog"
    if not t.get("component"):
        t["component"] = "General"
    if not t.get("epic"):
        t["epic"] = DEFAULT_EPICS[0]

    # Harmonize legacy aliases while preserving any custom admin-created teams
    raw_team = str(t.get("team", "") or "").strip()
    if raw_team in LEGACY_TEAM_ALIAS_MAP:
        t["team"] = LEGACY_TEAM_ALIAS_MAP[raw_team]
    elif not raw_team:
        c = t.get("component", "")
        tp = t.get("type", "")
        if "ATS" in c or "Talent Search" in c:
            t["team"] = "ASSET Talent Search (ATS) Team"
        elif "Skill Book" in c:
            t["team"] = "Skill Book & Learning Analytics Team"
        elif "Campaign" in c or "Marketing" in c or "Poster" in tp:
            t["team"] = "Campaigns & Content Strategy Team"
        else:
            t["team"] = "Core Engineering & Platform Team"
    else:
        t["team"] = raw_team

    # Time tracking
    try:
        t["estimated_hours"] = float(t.get("estimated_hours", t["story_points"] * 2))
    except Exception:
        t["estimated_hours"] = float(t["story_points"] * 2)
    try:
        t["logged_hours"] = float(t.get("logged_hours", 0.0))
    except Exception:
        t["logged_hours"] = 0.0

    if not isinstance(t.get("work_logs"), list):
        t["work_logs"] = []
    if not t.get("blocked_by"):
        t["blocked_by"] = ""
    if not isinstance(t.get("labels"), list):
        t["labels"] = [t["labels"]] if t.get("labels") else []
    if not isinstance(t.get("comments"), list):
        t["comments"] = []
    if not isinstance(t.get("subtasks"), list):
        t["subtasks"] = []
    if not isinstance(t.get("assigned_history"), list):
        t["assigned_history"] = []
    if not isinstance(t.get("delivery_log"), list):
        t["delivery_log"] = []
    if not t.get("assigned_to"):
        t["assigned_to"] = "Unassigned"
    if not t.get("due_date"):
        t["due_date"] = ""
    if "resolution" not in t:
        t["resolution"] = "Done / Completed" if t["status"] == "Done" else ""
    if not t.get("timestamp"):
        t["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M")

    return t


# --- GITHUB BACKUP HELPER (NON-BLOCKING) ---
def _get_github_headers():
    return {
        "Authorization": f"token {GITHUB_TOKEN}",
        "Accept": "application/vnd.github.v3+json",
    }


def _push_to_github_async(data, filename):
    if not GITHUB_TOKEN or not GITHUB_REPO or not filename.endswith(".json"):
        return

    def _worker():
        url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/{filename}"
        headers = _get_github_headers()
        try:
            sha = None
            get_resp = requests.get(f"{url}?ref={GITHUB_BRANCH}", headers=headers, timeout=5)
            if get_resp.status_code == 200:
                sha = get_resp.json().get("sha")
            content_b64 = base64.b64encode(json.dumps(data, indent=4).encode("utf-8")).decode("utf-8")
            payload = {
                "message": f"Auto-sync {filename} via Ei Workspace",
                "content": content_b64,
                "branch": GITHUB_BRANCH,
            }
            if sha:
                payload["sha"] = sha
            requests.put(url, headers=headers, json=payload, timeout=8)
        except Exception:
            pass

    threading.Thread(target=_worker, daemon=True).start()


def _dedupe_directory(docs):
    """Removes exact duplicate directory entries (by normalized title + url)."""
    seen = set()
    clean = []
    for d in docs:
        key = (str(d.get("title", "")).strip().lower(), str(d.get("url", "")).strip().lower())
        if key not in seen:
            seen.add(key)
            clean.append(d)
    return clean


# --- LOAD & SAVE DATA ---
def load_data(filename):
    """
    Loads data from MongoDB (if reachable) or local JSON (anchored to BASE_DIR),
    falling back to GitHub / built-in defaults.
    """
    col_name = COLLECTION_MAP.get(filename, filename)
    local_file = _local_path(filename)

    if is_mongo_available():
        try:
            db = get_db()
            docs = list(db[col_name].find({}, {"_id": 0}))
            if docs:
                if col_name == "tickets":
                    docs = [normalize_ticket(d) for d in docs]
                elif col_name == "directory":
                    docs = _dedupe_directory(docs)
                if filename.endswith(".json"):
                    try:
                        with open(local_file, "w", encoding="utf-8") as f:
                            json.dump(docs, f, indent=4)
                    except Exception:
                        pass
                return docs
            elif os.path.exists(local_file):
                with open(local_file, "r", encoding="utf-8") as f:
                    file_docs = json.load(f)
                if file_docs:
                    if col_name == "tickets":
                        file_docs = [normalize_ticket(d) for d in file_docs]
                    elif col_name == "directory":
                        file_docs = _dedupe_directory(file_docs)
                    clean_seed = [{k: v for k, v in dict(d).items() if k != "_id"} for d in file_docs]
                    db[col_name].insert_many(clean_seed)
                    return file_docs
        except Exception:
            pass

    if os.path.exists(local_file):
        try:
            with open(local_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            if col_name == "tickets":
                data = [normalize_ticket(d) for d in data]
            elif col_name == "directory":
                data = _dedupe_directory(data)
            return data
        except Exception:
            pass

    if GITHUB_TOKEN and GITHUB_REPO:
        url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/{filename}?ref={GITHUB_BRANCH}"
        try:
            resp = requests.get(url, headers=_get_github_headers(), timeout=5)
            if resp.status_code == 200:
                content = base64.b64decode(resp.json()["content"]).decode("utf-8")
                parsed = json.loads(content)
                if col_name == "tickets":
                    parsed = [normalize_ticket(d) for d in parsed]
                try:
                    with open(local_file, "w", encoding="utf-8") as f:
                        json.dump(parsed, f, indent=4)
                except Exception:
                    pass
                return parsed
        except Exception:
            pass

    if col_name == "users":
        seed_users = copy.deepcopy(DEFAULT_USERS)
        for u in seed_users:
            if u.get("email") == SENDER_EMAIL and SENDER_PWD:
                u["email_password"] = SENDER_PWD
        save_data(seed_users, USERS_JSON)
        return seed_users

    if col_name == "tickets":
        seed_tickets = [normalize_ticket(t) for t in copy.deepcopy(REQUIRED_CASES_SEED)]
        save_data(seed_tickets, TICKET_JSON)
        return seed_tickets

    return []


def save_data(data, filename):
    """
    Persists data to MongoDB (if reachable), local JSON backup (fast synchronous),
    and pushes secondary commit to GitHub in background thread.
    """
    col_name = COLLECTION_MAP.get(filename, filename)
    local_file = _local_path(filename)

    if is_mongo_available():
        try:
            db = get_db()
            col = db[col_name]
            clean_docs = [{k: v for k, v in dict(d).items() if k != "_id"} for d in data]
            col.delete_many({})
            if clean_docs:
                col.insert_many(clean_docs)
        except Exception:
            pass

    if filename.endswith(".json"):
        try:
            with open(local_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4)
        except Exception:
            pass
        _push_to_github_async(data, filename)


def merge_required_cases(tickets):
    """Merges missing REQUIRED_CASES_SEED tickets without duplicating IDs. Returns (updated_list, added_count)."""
    existing_ids = {t.get("id") for t in tickets}
    added = 0
    for seed_t in REQUIRED_CASES_SEED:
        if seed_t["id"] not in existing_ids:
            tickets.append(normalize_ticket(copy.deepcopy(seed_t)))
            existing_ids.add(seed_t["id"])
            added += 1
    if added > 0:
        save_data(tickets, TICKET_JSON)
    return tickets, added


# --- DYNAMIC DEPARTMENTS & TEAMS MANAGEMENT ---
def _default_org_records():
    return [
        {"department": dept, "teams": list(DEPARTMENT_TEAMS_MAP.get(dept, []))}
        for dept in DEPARTMENTS_LIST
    ]


def load_org_structure():
    """
    Returns (departments_list, dept_teams_map, flat_teams_list) backed by teams_db.json / MongoDB,
    seamlessly seeded from config defaults if not yet customized.
    """
    records = load_data(TEAMS_JSON)
    if not records or not isinstance(records, list):
        records = _default_org_records()
        save_data(records, TEAMS_JSON)

    dept_list = []
    dept_map = {}
    flat_teams = []
    for rec in records:
        if not isinstance(rec, dict):
            continue
        dept = str(rec.get("department", "")).strip()
        if not dept:
            continue
        teams = [str(tm).strip() for tm in rec.get("teams", []) if str(tm).strip()]
        if dept not in dept_map:
            dept_list.append(dept)
            dept_map[dept] = []
        for tm in teams:
            if tm not in dept_map[dept]:
                dept_map[dept].append(tm)
            if tm not in flat_teams:
                flat_teams.append(tm)

    if not dept_list:
        return list(DEPARTMENTS_LIST), copy.deepcopy(DEPARTMENT_TEAMS_MAP), list(TEAMS_LIST)
    return dept_list, dept_map, flat_teams


def save_org_structure(dept_list, dept_map):
    """Persists updated Departments & Teams hierarchy to MongoDB + teams_db.json."""
    records = [
        {"department": dept, "teams": list(dept_map.get(dept, []))}
        for dept in dept_list
        if str(dept).strip()
    ]
    save_data(records, TEAMS_JSON)


# --- USER LOOKUP HELPERS ---
def get_user_by_name(user_name, users_list):
    for u in users_list:
        if u.get("name") == user_name:
            return u
    return None


def get_user_email_by_name(user_name, users_list):
    u = get_user_by_name(user_name, users_list)
    return u.get("email", "") if u else ""


def get_fresh_user_record(user_ref, users_list=None):
    """Resolves the freshest persisted user record by dict, id, email, or name."""
    if not user_ref:
        return None
    if users_list is None:
        users_list = load_data(USERS_JSON)
    if isinstance(user_ref, dict):
        uid = str(user_ref.get("id", "")).strip().lower()
        uemail = str(user_ref.get("email", "")).strip().lower()
        uname = str(user_ref.get("name", "")).strip().lower()
        for u in users_list:
            if uid and str(u.get("id", "")).strip().lower() == uid:
                return u
        for u in users_list:
            if uemail and str(u.get("email", "")).strip().lower() == uemail:
                return u
        for u in users_list:
            if uname and str(u.get("name", "")).strip().lower() == uname:
                return u
        return user_ref
    key = str(user_ref).strip().lower()
    if not key or key == "unassigned":
        return None
    for u in users_list:
        if (
            str(u.get("name", "")).strip().lower() == key
            or str(u.get("email", "")).strip().lower() == key
            or str(u.get("id", "")).strip().lower() == key
        ):
            return u
    return None


def resolve_sender_credentials(preferred_user=None, users_list=None, fallback_user=None, context_label="User"):
    """
    Resolves outgoing Zoho Mail SMTP credentials strictly from the target user's Zoho account,
    falling back cleanly to the workspace default account (SENDER_EMAIL) only when no user
    Zoho App Password is available. Never pairs a user's email with SENDER_PWD.
    """
    pref = get_fresh_user_record(preferred_user, users_list)
    pref_email = str(pref.get("email", "")).strip() if isinstance(pref, dict) else ""
    pref_pwd = str(pref.get("email_password", "")).strip() if isinstance(pref, dict) else ""
    pref_name = str(pref.get("name", "")).strip() if isinstance(pref, dict) else ""

    if pref_email and pref_pwd:
        return {
            "from_email": pref_email,
            "from_pwd": pref_pwd,
            "from_name": pref_name,
            "reply_to": pref_email,
            "requested_email": pref_email,
            "using_system_fallback": False,
            "display_label": f"{pref_name} ({pref_email} — {context_label} Zoho Mail)" if pref_name else f"{pref_email} ({context_label} Zoho Mail)",
        }

    fb = get_fresh_user_record(fallback_user, users_list) if fallback_user else None
    fb_email = str(fb.get("email", "")).strip() if isinstance(fb, dict) else ""
    fb_pwd = str(fb.get("email_password", "")).strip() if isinstance(fb, dict) else ""
    fb_name = str(fb.get("name", "")).strip() if isinstance(fb, dict) else ""

    if fb_email and fb_pwd:
        return {
            "from_email": fb_email,
            "from_pwd": fb_pwd,
            "from_name": fb_name,
            "reply_to": pref_email or fb_email,
            "requested_email": pref_email or fb_email,
            "using_system_fallback": False,
            "display_label": f"{fb_name} ({fb_email} — Assignee Zoho Mail)" if fb_name else f"{fb_email} (Zoho Mail)",
        }

    sys_email = str(SENDER_EMAIL or "").strip()
    sys_pwd = str(SENDER_PWD or "").strip()
    if pref_email and pref_email.lower() != sys_email.lower():
        who = pref_name or pref_email
        return {
            "from_email": pref_email,
            "from_pwd": "",
            "from_name": pref_name,
            "reply_to": pref_email,
            "requested_email": pref_email,
            "using_system_fallback": True,
            "display_label": f"{sys_email} (Fallback — {who} has no Zoho App Password set yet; Reply-To: {pref_email})",
        }

    return {
        "from_email": sys_email,
        "from_pwd": sys_pwd,
        "from_name": "Ei Workspace",
        "reply_to": sys_email,
        "requested_email": sys_email,
        "using_system_fallback": True,
        "display_label": f"{sys_email} (Workspace Default Account)",
    }


def _format_from_header(display_name, email_addr):
    clean_name = re.sub(r'["\r\n<>]', "", str(display_name or "")).strip()
    if clean_name and clean_name.lower() != email_addr.lower():
        return f'"{clean_name}" <{email_addr}>'
    return email_addr


# --- MULTI-USER EMAIL ENGINE ---
def send_mail(
    to_email,
    subject,
    body,
    cc_emails="",
    from_email=None,
    from_pwd=None,
    from_name="",
    reply_to="",
    allow_fallback=True,
):
    if not to_email:
        return False, "No recipient specified."

    req_email = str(from_email or "").strip()
    req_pwd = str(from_pwd or "").strip()
    sys_email = str(SENDER_EMAIL or "").strip()
    sys_pwd = str(SENDER_PWD or "").strip()
    reply_addr = str(reply_to or "").strip()

    missing_user_pwd_fallback = False
    if req_email and req_pwd:
        sender = req_email
        pwd = req_pwd
    elif req_email and not req_pwd:
        if not allow_fallback:
            return False, f"No Zoho App Password configured for {req_email}."
        if not sys_email or not sys_pwd:
            return False, f"SMTP credentials not configured for {req_email} or system default."
        sender = sys_email
        pwd = sys_pwd
        if req_email.lower() != sys_email.lower():
            missing_user_pwd_fallback = True
            reply_addr = reply_addr or req_email
    else:
        sender = sys_email
        pwd = sys_pwd

    if not sender or not pwd:
        return False, "SMTP sender credentials not configured (saved locally without email)."

    msg = EmailMessage()
    msg.set_content(body)
    msg["Subject"] = subject
    if missing_user_pwd_fallback:
        fb_label = f"{from_name or req_email} via Ei Workspace"
        msg["From"] = _format_from_header(fb_label, sender)
    else:
        msg["From"] = _format_from_header(from_name, sender)
    msg["To"] = to_email if isinstance(to_email, str) else ", ".join(to_email)
    if cc_emails:
        msg["Cc"] = cc_emails if isinstance(cc_emails, str) else ", ".join(cc_emails)
    if reply_addr and reply_addr.lower() != sender.lower():
        msg["Reply-To"] = reply_addr

    try:
        with smtplib.SMTP_SSL(ZOHO_SMTP, 465, timeout=10) as server:
            server.login(sender, pwd)
            server.send_message(msg)
        if missing_user_pwd_fallback:
            return True, f"Sent via fallback {sender} ({req_email} has no Zoho App Password configured; Reply-To: {req_email})."
        return True, f"Sent from {sender}."
    except Exception as e:
        if allow_fallback and sender.lower() != sys_email.lower() and sys_email and sys_pwd:
            try:
                fb_label = f"{from_name or sender} via Ei Workspace"
                msg.replace_header("From", _format_from_header(fb_label, sys_email))
                if "Reply-To" in msg:
                    msg.replace_header("Reply-To", sender)
                else:
                    msg["Reply-To"] = sender
                with smtplib.SMTP_SSL(ZOHO_SMTP, 465, timeout=10) as fb_server:
                    fb_server.login(sys_email, sys_pwd)
                    fb_server.send_message(msg)
                return True, f"Sent via fallback {sys_email} (Zoho auth notice for {sender}: {e})."
            except Exception as fe:
                return False, f"Mail Error ({sender}): {e} (Fallback {sys_email}: {fe})"
        return False, f"Mail Error ({sender}): {e}"


def extract_sent_from_address(detail_msg, planned_sender=""):
    """Extracts the actual From email address reported by send_mail()."""
    m = re.search(r"Sent (?:via fallback |from )([^\s()]+@[^\s(),;]+)", str(detail_msg or ""))
    if m:
        return m.group(1).rstrip(".")
    return str(planned_sender or SENDER_EMAIL)


# --- SMART SEARCH & FILTER ENGINE ---
SEARCH_SYNONYMS = {
    "ats": ["asset", "talent", "search", "talent search", "qualifiers", "conversion"],
    "crm": ["lead", "management", "leads", "sales", "prospects"],
    "lms": ["lead", "management", "system"],
    "jira": ["ajwine", "tickets", "ticket", "issues", "board", "task", "workflow"],
    "ticket": ["ajwine", "tickets", "issue", "task", "request"],
    "sales": ["commercial", "revenue", "checkout", "proposal", "b2b"],
    "email": ["e-mail", "mail", "mailer", "e-mailer", "automation"],
    "mailer": ["email", "mail", "e-mailer", "badges", "badge"],
    "badge": ["mailer", "credentials", "verifiable", "badges"],
    "badges": ["mailer", "credentials", "verifiable", "badge"],
    "skillbook": ["skill", "book", "analytics", "revenue", "headroom"],
    "webinar": ["academy", "calendar", "workshops", "sessions", "misconception"],
    "calendar": ["webinar", "academy", "schedule", "events"],
    "school": ["schools", "ats-schools", "retention", "pan"],
    "admin": ["triage", "campaign", "checker"],
    "p1": ["1", "critical", "p1"],
    "p2": ["2", "high", "p2"],
    "p3": ["3", "medium", "p3"],
    "p4": ["4", "low", "p4"],
    "critical": ["1", "critical", "p1"],
    "high": ["2", "high", "p2"],
    "medium": ["3", "medium", "p3"],
    "low": ["4", "low", "p4"],
    "wip": ["in progress", "progress"],
    "todo": ["to do", "todo"],
    "done": ["closed", "resolved", "completed"],
}


def clean_search_text(text):
    if not text:
        return ""
    return re.sub(r"[^a-zA-Z0-9\s]", " ", str(text).lower())


def search_directory_engine(items, query, selected_cat="All"):
    """Multi-token & synonym relevance matcher for Directory tools."""
    if selected_cat and selected_cat not in ("All", "All Categories"):
        items = [d for d in items if d.get("type") == selected_cat]

    if not query or not str(query).strip():
        return [(it, 1.0, []) for it in items]

    q_clean = clean_search_text(query).strip()
    raw_tokens = [t for t in q_clean.split() if t]
    if not raw_tokens:
        return [(it, 1.0, []) for it in items]

    expanded_tokens = set(raw_tokens)
    for tok in raw_tokens:
        if tok in SEARCH_SYNONYMS:
            expanded_tokens.update(SEARCH_SYNONYMS[tok])

    scored_results = []
    for item in items:
        t_clean = clean_search_text(item.get("title", ""))
        u_clean = clean_search_text(item.get("url", ""))
        c_clean = clean_search_text(item.get("type", ""))
        d_clean = clean_search_text(item.get("description", ""))
        us_clean = clean_search_text(item.get("usage", ""))

        score = 0.0
        matched_fields = set()
        matched_raw_tokens = set()

        if q_clean in t_clean:
            score += 70.0
            matched_fields.add("Title")
            matched_raw_tokens.update(raw_tokens)
        elif q_clean in u_clean:
            score += 45.0
            matched_fields.add("URL")
            matched_raw_tokens.update(raw_tokens)
        elif q_clean in c_clean:
            score += 35.0
            matched_fields.add("Category")
            matched_raw_tokens.update(raw_tokens)
        elif q_clean in d_clean:
            score += 30.0
            matched_fields.add("Description")
            matched_raw_tokens.update(raw_tokens)

        for tok in expanded_tokens:
            tok_matched = False
            if tok in t_clean:
                score += 30.0
                matched_fields.add("Title")
                tok_matched = True
            if tok in u_clean:
                score += 25.0
                matched_fields.add("URL")
                tok_matched = True
            if tok in c_clean:
                score += 15.0
                matched_fields.add("Category")
                tok_matched = True
            if tok in d_clean:
                score += 10.0
                matched_fields.add("Description")
                tok_matched = True
            if tok in us_clean:
                score += 6.0
                matched_fields.add("Usage")
                tok_matched = True

            if tok_matched:
                for rt in raw_tokens:
                    if rt == tok or (rt in SEARCH_SYNONYMS and tok in SEARCH_SYNONYMS[rt]):
                        matched_raw_tokens.add(rt)

        coverage = len(matched_raw_tokens) / len(raw_tokens) if raw_tokens else 0
        if coverage == 1.0:
            score += 60.0
        elif coverage >= 0.5:
            score += 20.0
        else:
            score = 0.0

        if score > 0:
            scored_results.append((item, score, sorted(matched_fields)))

    scored_results.sort(key=lambda x: x[1], reverse=True)
    return scored_results


def search_tickets_engine(
    tickets,
    query="",
    sprint_filter="All Sprints",
    type_filter="All Types",
    priority_filter="All Priorities",
    assignee_filter="All Assignees",
    team_filter="All Teams",
    my_issues_only=False,
    current_user_name="",
):
    """Multi-token relevance search for Ajwine tickets across all fields."""
    filtered = list(tickets)
    if sprint_filter and sprint_filter != "All Sprints":
        filtered = [t for t in filtered if t.get("sprint") == sprint_filter]
    if type_filter and type_filter != "All Types":
        filtered = [t for t in filtered if t.get("issue_type") == type_filter]
    if priority_filter and priority_filter != "All Priorities":
        filtered = [t for t in filtered if t.get("priority_str") == priority_filter]
    if assignee_filter and assignee_filter != "All Assignees":
        filtered = [t for t in filtered if t.get("assigned_to") == assignee_filter]
    if team_filter and team_filter != "All Teams":
        filtered = [t for t in filtered if t.get("team") == team_filter]
    if my_issues_only and current_user_name:
        filtered = [t for t in filtered if t.get("assigned_to") == current_user_name]

    if not query or not str(query).strip():
        return filtered

    q_clean = clean_search_text(query).strip()
    raw_tokens = [t for t in q_clean.split() if t]
    if not raw_tokens:
        return filtered

    expanded_tokens = set(raw_tokens)
    for tok in raw_tokens:
        if tok in SEARCH_SYNONYMS:
            expanded_tokens.update(SEARCH_SYNONYMS[tok])

    scored = []
    for t in filtered:
        id_str = clean_search_text(t.get("id", ""))
        summary_str = clean_search_text(t.get("summary", ""))
        desc_str = clean_search_text(t.get("description", ""))
        req_str = clean_search_text(t.get("requirements", ""))
        assignee_str = clean_search_text(t.get("assigned_to", ""))
        reporter_str = clean_search_text(t.get("name", "")) + " " + clean_search_text(t.get("email", ""))
        status_str = clean_search_text(t.get("status", ""))
        type_str = clean_search_text(t.get("issue_type", ""))
        priority_val = str(t.get("priority", 3))
        p_int = int(priority_val) if priority_val.isdigit() else 3
        priority_str = clean_search_text(t.get("priority_str") or PRIORITY_INT_TO_STR.get(p_int, "Medium"))
        epic_str = clean_search_text(t.get("epic", ""))
        comp_str = clean_search_text(t.get("component", ""))
        team_str = clean_search_text(t.get("team", ""))
        labels_str = " ".join(clean_search_text(lb) for lb in t.get("labels", []))
        blocked_str = clean_search_text(t.get("blocked_by", ""))

        score = 0.0
        matched_raw = set()

        if q_clean in id_str or q_clean in summary_str:
            score += 90.0
            matched_raw.update(raw_tokens)
        elif q_clean in assignee_str:
            score += 70.0
            matched_raw.update(raw_tokens)
        elif q_clean in desc_str or q_clean in req_str:
            score += 40.0
            matched_raw.update(raw_tokens)

        for tok in expanded_tokens:
            tok_hit = False
            if tok in id_str:
                score += 40.0
                tok_hit = True
            if tok in summary_str:
                score += 35.0
                tok_hit = True
            if tok in assignee_str:
                score += 30.0
                tok_hit = True
            if tok in status_str:
                score += 25.0
                tok_hit = True
            if tok in priority_str or tok == priority_val:
                score += 25.0
                tok_hit = True
            if tok in type_str:
                score += 25.0
                tok_hit = True
            if tok in epic_str or tok in comp_str or tok in team_str:
                score += 20.0
                tok_hit = True
            if tok in labels_str:
                score += 20.0
                tok_hit = True
            if tok in reporter_str:
                score += 15.0
                tok_hit = True
            if tok in desc_str or tok in req_str:
                score += 10.0
                tok_hit = True
            if tok in blocked_str:
                score += 20.0
                tok_hit = True

            if tok_hit:
                for rt in raw_tokens:
                    if rt == tok or (rt in SEARCH_SYNONYMS and tok in SEARCH_SYNONYMS[rt]):
                        matched_raw.add(rt)

        coverage = len(matched_raw) / len(raw_tokens) if raw_tokens else 0
        if coverage == 1.0:
            score += 60.0
        elif coverage >= 0.5:
            score += 20.0
        else:
            score = 0.0

        if score > 0:
            scored.append((t, score))

    scored.sort(key=lambda x: x[1], reverse=True)
    return [x[0] for x in scored]
