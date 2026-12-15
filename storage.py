"""
Ei Workspace — Data Persistence (MongoDB + Local JSON + Async GitHub Sync),
Ticket & Deadline Normalization, Smart Ticket-ID & Synonym Search Engine,
and Multi-User Zoho SMTP Engine.
"""
import base64
import copy
import json
import os
import random
import re
import smtplib
import threading
import time
import tomllib
from datetime import datetime, timedelta
from email.message import EmailMessage

import pymongo
import requests

from config import (
    AJWINE_ISSUE_TYPES,
    AJWINE_PRIORITIES,
    AJWINE_STATUSES,
    BASE_DIR,
    COLLECTION_MAP,
    DEADLINE_STATUSES,
    DEFAULT_EPICS,
    DEFAULT_ISSUE_CHECKLISTS,
    DEFAULT_USERS,
    DEPARTMENT_TEAMS_MAP,
    DEPARTMENTS_LIST,
    DIRECTORY_JSON,
    ISSUE_CHECKLISTS_JSON,
    LEGACY_TEAM_ALIAS_MAP,
    PRIORITY_INT_TO_STR,
    REQUIRED_CASES_SEED,
    TEAMS_JSON,
    TEAMS_LIST,
    TICKET_JSON,
    USERS_JSON,
)


# --- SECRETS LOADER (.streamlit/secrets.toml + ENV FALLBACK) ---
def _load_secrets_dict():
    candidates = [
        os.path.join(BASE_DIR, ".streamlit", "secrets.toml"),
        os.path.join(os.path.dirname(BASE_DIR), ".streamlit", "secrets.toml"),
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                with open(path, "rb") as f:
                    return tomllib.load(f)
            except Exception:
                pass
    return {}


_SECRETS_CACHE = _load_secrets_dict()


def _get_secret(key, default=""):
    if key in os.environ and os.environ[key]:
        return os.environ[key]
    val = _SECRETS_CACHE.get(key)
    return val if val not in (None, "") else default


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


# --- FAST MONGODB CONNECTION CHECK (TTL CACHED SO API NEVER BLOCKS) ---
_MONGO_CLIENT = None
_MONGO_LOCK = threading.Lock()
_MONGO_PING_STATE = {"ts": 0.0, "ok": False}


def get_mongo_client():
    global _MONGO_CLIENT
    if _MONGO_CLIENT is None:
        with _MONGO_LOCK:
            if _MONGO_CLIENT is None:
                _MONGO_CLIENT = pymongo.MongoClient(
                    MONGO_URI,
                    serverSelectionTimeoutMS=600,
                    connectTimeoutMS=600,
                )
    return _MONGO_CLIENT


def is_mongo_available():
    now = time.monotonic()
    if now - _MONGO_PING_STATE["ts"] < 30.0:
        return _MONGO_PING_STATE["ok"]
    try:
        client = get_mongo_client()
        client.admin.command("ping")
        _MONGO_PING_STATE["ok"] = True
    except Exception:
        _MONGO_PING_STATE["ok"] = False
    _MONGO_PING_STATE["ts"] = now
    return _MONGO_PING_STATE["ok"]


def get_db():
    return get_mongo_client()[MONGO_DB_NAME]


# --- ID & DEADLINE HELPERS ---
def generate_short_id(prefix="EI", existing_ids=None):
    existing = {str(x).upper() for x in (existing_ids or []) if x}
    for _ in range(80):
        candidate = f"{prefix}-{random.randint(1000, 9999)}"
        if candidate.upper() not in existing:
            return candidate
    return f"{prefix}-{random.randint(10000, 99999)}"


def add_business_days(start_dt, business_days):
    cur = start_dt
    remaining = max(1, int(business_days))
    while remaining > 0:
        cur += timedelta(days=1)
        if cur.weekday() < 5:
            remaining -= 1
    return cur


def suggest_deadline_date(priority_str="Medium", base_dt=None):
    """Computes an SLA-aligned target deadline (YYYY-MM-DD) for a given priority."""
    base = base_dt or datetime.now()
    sla_days = AJWINE_PRIORITIES.get(priority_str, AJWINE_PRIORITIES["Medium"]).get("sla_days", 5)
    target = add_business_days(base, sla_days)
    return target.strftime("%Y-%m-%d")


def _parse_created_dt(ts_str):
    if not ts_str:
        return datetime.now()
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(str(ts_str).strip()[:16], fmt)
        except Exception:
            continue
    return datetime.now()


# --- TICKET NORMALIZER (GUARANTEES EVERY TICKET HAS A VALID DEADLINE & NEGOTIATION FIELDS) ---
def normalize_ticket(t):
    """Ensures every ticket has complete, consistent Ajwine & Deadline fields."""
    t = dict(t)

    # Convert legacy IDs
    t_id = str(t.get("id", "") or "").strip()
    if t_id.startswith("VJ-"):
        t["id"] = t_id.replace("VJ-", "EI-")
    elif t_id:
        t["id"] = t_id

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

    # Harmonize legacy team aliases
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
    if not t.get("timestamp"):
        t["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M")

    # --- MANDATORY DEADLINE & NEGOTIATION FIELDS ---
    raw_due = str(t.get("due_date") or "").strip()
    if not raw_due:
        created_dt = _parse_created_dt(t["timestamp"])
        t["due_date"] = suggest_deadline_date(t["priority_str"], base_dt=created_dt)
    else:
        t["due_date"] = raw_due

    t["proposed_due_date"] = str(t.get("proposed_due_date") or "").strip()
    t["deadline_proposal_reason"] = str(t.get("deadline_proposal_reason") or "").strip()
    t["deadline_proposed_by"] = str(t.get("deadline_proposed_by") or "").strip()
    t["deadline_proposed_at"] = str(t.get("deadline_proposed_at") or "").strip()
    if not isinstance(t.get("deadline_history"), list):
        t["deadline_history"] = []

    raw_ds = str(t.get("deadline_status") or "").strip()
    if t["proposed_due_date"]:
        t["deadline_status"] = "Proposed"
    elif raw_ds in DEADLINE_STATUSES:
        t["deadline_status"] = raw_ds
    elif t["status"] in ("Done", "In Progress", "In Review"):
        t["deadline_status"] = "Accepted"
    else:
        t["deadline_status"] = "Pending Acceptance"

    t["deadline_accepted_by"] = str(t.get("deadline_accepted_by") or "").strip()
    t["deadline_accepted_at"] = str(t.get("deadline_accepted_at") or "").strip()

    if "resolution" not in t:
        t["resolution"] = "Done / Completed" if t["status"] == "Done" else ""
    if not isinstance(t.get("custom_form"), dict):
        t["custom_form"] = {}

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
                needs_persist = False
                # Merge any records added to local JSON via git pull that are not yet in local MongoDB
                if os.path.exists(local_file):
                    try:
                        with open(local_file, "r", encoding="utf-8") as jf:
                            file_docs = json.load(jf)
                        if isinstance(file_docs, list) and file_docs:
                            if col_name in ("tickets", "users"):
                                known_ids = {str(d.get("id", "")).strip() for d in docs if d.get("id")}
                                for fd in file_docs:
                                    fid = str(fd.get("id", "")).strip()
                                    if fid and fid not in known_ids:
                                        docs.append(fd)
                                        known_ids.add(fid)
                                        needs_persist = True
                            elif col_name == "teams":
                                by_dept = {str(d.get("department", "")).strip(): d for d in docs if isinstance(d, dict)}
                                for fd in file_docs:
                                    fdept = str(fd.get("department", "")).strip()
                                    if not fdept:
                                        continue
                                    if fdept not in by_dept:
                                        docs.append(fd)
                                        by_dept[fdept] = fd
                                        needs_persist = True
                                    else:
                                        cur_tms = by_dept[fdept].setdefault("teams", [])
                                        for ftm in fd.get("teams", []):
                                            if ftm not in cur_tms:
                                                cur_tms.append(ftm)
                                                needs_persist = True
                    except Exception:
                        pass

                if col_name == "tickets":
                    normed = []
                    for d in docs:
                        had_due = bool(str(d.get("due_date") or "").strip())
                        nt = normalize_ticket(d)
                        if not had_due:
                            needs_persist = True
                        normed.append(nt)
                    docs = normed
                elif col_name == "directory":
                    docs = _dedupe_directory(docs)
                if needs_persist:
                    save_data(docs, filename)
                elif filename.endswith(".json"):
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
                needs_persist = any(not str(d.get("due_date") or "").strip() for d in data)
                data = [normalize_ticket(d) for d in data]
                if needs_persist:
                    save_data(data, filename)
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

    if col_name == "tickets":
        data = [normalize_ticket(d) for d in data]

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
            "display_label": f"{pref_name} ({pref_email})" if pref_name else pref_email,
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
            "display_label": f"{fb_name} ({fb_email})" if fb_name else fb_email,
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
            "display_label": f"{sys_email} (Shared workspace email — replies go to {who})",
        }

    return {
        "from_email": sys_email,
        "from_pwd": sys_pwd,
        "from_name": "Ei Workspace",
        "reply_to": sys_email,
        "requested_email": sys_email,
        "using_system_fallback": True,
        "display_label": f"{sys_email} (Workspace default email)",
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
            return False, f"Please enter a Zoho App Password for {req_email}."
        if not sys_email or not sys_pwd:
            return False, "Email notifications are not connected right now — your request is safely saved."
        sender = sys_email
        pwd = sys_pwd
        if req_email.lower() != sys_email.lower():
            missing_user_pwd_fallback = True
            reply_addr = reply_addr or req_email
    else:
        sender = sys_email
        pwd = sys_pwd

    if not sender or not pwd:
        return False, "Email notifications are not connected right now — your request is safely saved."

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
            return True, f"Sent via {sender} (shared workspace email; replies go to {req_email})."
        return True, f"Sent from {sender}."
    except Exception:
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
                return True, f"Sent via {sys_email} (could not sign in to {sender}; please verify your Zoho App Password in My Workspace)."
            except Exception:
                return False, "Could not deliver email right now — your update is safely saved in the workspace."
        return False, f"Could not connect to {sender}. Please double-check your email address and Zoho App Password."


def extract_sent_from_address(detail_msg, planned_sender=""):
    """Extracts the actual From email address reported by send_mail()."""
    m = re.search(r"Sent (?:via fallback |via |from )([^\s()]+@[^\s(),;]+)", str(detail_msg or ""))
    if m:
        return m.group(1).rstrip(".")
    return str(planned_sender or SENDER_EMAIL)


def dispatch_creation_emails(t, users, notify_user=True, notify_ass=True, notify_adm=True, cc_str=""):
    """Dispatches request creation notifications and returns a detailed delivery report."""
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    assigned_to = t.get("assigned_to", "Unassigned")
    ass_user = get_user_by_name(assigned_to, users) if assigned_to != "Unassigned" else None
    sender_ctx = resolve_sender_credentials(preferred_user=ass_user, users_list=users, context_label="Assignee")

    report = []

    if notify_user and t.get("email"):
        body = (
            f"Hi {t['name']},\n\n"
            f"Your request [{t['id']}] \"{t['summary']}\" has been logged in Ei Workspace.\n\n"
            f"Type: {t['issue_type']} | Priority: {t['priority_str']} | Assigned To: {assigned_to}\n"
            f"Target Deadline: {t['due_date']} ({t.get('deadline_status', 'Pending Acceptance')})\n"
            f"Team: {t['team']} | Sprint: {t['sprint']}\n\n"
            f"Requirements:\n{t['requirements']}\n\n"
            f"Track live progress anytime using Ticket ID {t['id']}.\n\nBest regards,\n"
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
                "recipient": f"Requester ({t.get('name', 'User')})",
                "email": t.get("email", ""),
                "status": "skipped",
                "detail": "Disabled in notification preferences",
                "timestamp": now_str,
            }
        )

    if notify_ass:
        if ass_user and ass_user.get("email"):
            body = (
                f"Hi {assigned_to},\n\n"
                f"New {t['issue_type']} [{t['id']}] \"{t['summary']}\" assigned to you by {t['name']} ({t.get('email', '')}).\n\n"
                f"Priority: {t['priority_str']} | Points: {t['story_points']} | Target Deadline: {t['due_date']}\n"
                f"Please review and Accept or Propose a New Deadline in Ei Workspace.\n\n"
                f"Requirements:\n{t['requirements']}"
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

    if notify_adm:
        body = (
            f"New Ticket Logged: [{t['id']}] {t['summary']}\n"
            f"Reporter: {t['name']} ({t['email']}) | Assignee: {assigned_to} | Priority: {t['priority_str']} | Deadline: {t['due_date']}"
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


# --- BACKLOG EMAIL NOTIFICATION ENGINE ---
BACKLOG_NOTIFY_CFG_FILE = "backlog_notify_config.json"


def load_backlog_notify_config():
    default_cfg = {
        "auto_daily_enabled": True,
        "daily_hour": 9,
        "scope": "backlog_only",
        "include_reporters": True,
        "last_sent_date": "",
        "last_sent_at": "",
        "last_summary": "",
    }
    path = _local_path(BACKLOG_NOTIFY_CFG_FILE)
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                default_cfg.update(data)
        except Exception:
            pass
    return default_cfg


def save_backlog_notify_config(cfg):
    path = _local_path(BACKLOG_NOTIFY_CFG_FILE)
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=4)
    except Exception:
        pass


def is_ticket_overdue(t, now_dt=None):
    if t.get("status") == "Done":
        return False
    due = str(t.get("due_date") or "").strip()
    if not due:
        return False
    now = now_dt or datetime.now()
    try:
        if len(due) == 10:
            due_dt = datetime.strptime(due, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
        else:
            due_dt = datetime.strptime(due[:16].replace("T", " "), "%Y-%m-%d %H:%M")
        return due_dt < now
    except Exception:
        return False


def select_backlog_tickets(tickets, scope="backlog_only"):
    """Selects tickets for backlog notification emails."""
    active = [t for t in tickets if t.get("status") != "Done"]
    if scope == "all_pending":
        return [
            t
            for t in active
            if t.get("status") in ("Backlog", "To Do", "Blocked")
            or is_ticket_overdue(t)
            or t.get("deadline_status") in ("Pending Acceptance", "Proposed")
        ]
    return [t for t in active if t.get("status") == "Backlog"]


def build_backlog_notification_plan(tickets, users, scope="backlog_only", include_reporters=True):
    """Groups backlog tickets per recipient user email so every user receives one clear digest."""
    target_tickets = select_backlog_tickets(tickets, scope=scope)
    users_by_name = {str(u.get("name", "")).strip().lower(): u for u in users if u.get("status", "Active") != "Inactive"}
    active_users = [u for u in users if u.get("status", "Active") != "Inactive" and str(u.get("email", "")).strip()]

    recipients = {}

    def _ensure_rec(email, name, role_hint=""):
        key = str(email or "").strip().lower()
        if not key or "@" not in key:
            return None
        if key not in recipients:
            recipients[key] = {
                "email": str(email).strip(),
                "name": str(name or email).strip(),
                "role_hint": role_hint,
                "assigned": [],
                "reported": [],
                "unassigned_team": [],
            }
        return recipients[key]

    for t in target_tickets:
        tid = t.get("id")
        ass_name = str(t.get("assigned_to") or "Unassigned").strip()
        if ass_name and ass_name != "Unassigned":
            u_ass = users_by_name.get(ass_name.lower())
            if u_ass and u_ass.get("email"):
                rec = _ensure_rec(u_ass["email"], u_ass["name"], "Assignee")
                if rec and not any(x["id"] == tid for x in rec["assigned"]):
                    rec["assigned"].append(t)
        else:
            # Notify team members responsible for this unassigned backlog item, or workspace admin
            team_name = str(t.get("team") or "").strip().lower()
            team_members = [u for u in active_users if str(u.get("team", "")).strip().lower() == team_name]
            if team_members:
                for tm_u in team_members:
                    rec = _ensure_rec(tm_u["email"], tm_u["name"], f"Team ({t.get('team')})")
                    if rec and not any(x["id"] == tid for x in rec["unassigned_team"]):
                        rec["unassigned_team"].append(t)
            elif SENDER_EMAIL:
                rec = _ensure_rec(SENDER_EMAIL, "Workspace Admin", "Admin")
                if rec and not any(x["id"] == tid for x in rec["unassigned_team"]):
                    rec["unassigned_team"].append(t)

        if include_reporters and t.get("email"):
            rec = _ensure_rec(t["email"], t.get("name") or t["email"], "Requester")
            if rec and not any(x["id"] == tid for x in rec["assigned"]) and not any(x["id"] == tid for x in rec["reported"]):
                rec["reported"].append(t)

    plan = []
    for rec in recipients.values():
        all_ids = [x["id"] for x in rec["assigned"] + rec["reported"] + rec["unassigned_team"]]
        if not all_ids:
            continue
        plan.append(
            {
                "email": rec["email"],
                "name": rec["name"],
                "assigned_count": len(rec["assigned"]),
                "reported_count": len(rec["reported"]),
                "unassigned_count": len(rec["unassigned_team"]),
                "total_count": len(all_ids),
                "ticket_ids": all_ids,
                "_rec": rec,
            }
        )
    plan.sort(key=lambda x: x["total_count"], reverse=True)
    return target_tickets, plan


def _format_backlog_line(t, base_url):
    overdue_flag = " [OVERDUE]" if is_ticket_overdue(t) else ""
    ds = t.get("deadline_status", "Pending Acceptance")
    prop = f" (Proposed: {t['proposed_due_date']})" if t.get("proposed_due_date") else ""
    return (
        f"- [{t['id']}] {t.get('summary', '')}\n"
        f"  Stage: {t.get('status')} | Priority: {t.get('priority_str')} | Deadline: {t.get('due_date')}{overdue_flag} ({ds}{prop})\n"
        f"  Owner: {t.get('assigned_to', 'Unassigned')} | Team: {t.get('team', '')}\n"
        f"  Open Ticket: {base_url}/Ajwine?ticket={t['id']}"
    )


def dispatch_backlog_digest_emails(
    tickets,
    users,
    scope="backlog_only",
    include_reporters=True,
    actor_user=None,
    base_url="http://localhost:8504",
):
    """Sends personalized Backlog reminder emails to every affected user and logs delivery."""
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    target_tickets, plan = build_backlog_notification_plan(
        tickets, users, scope=scope, include_reporters=include_reporters
    )
    sender_ctx = resolve_sender_credentials(preferred_user=actor_user, users_list=users, context_label="User")

    report = []
    sent_cnt = 0
    failed_cnt = 0
    tickets_by_id = {t["id"]: t for t in tickets}

    for item in plan:
        rec = item["_rec"]
        sections = []
        if rec["assigned"]:
            sections.append(
                "ASSIGNED TO YOU:\n" + "\n\n".join(_format_backlog_line(t, base_url) for t in rec["assigned"])
            )
        if rec["unassigned_team"]:
            sections.append(
                "UNASSIGNED IN YOUR TEAM BACKLOG:\n"
                + "\n\n".join(_format_backlog_line(t, base_url) for t in rec["unassigned_team"])
            )
        if rec["reported"]:
            sections.append(
                "REQUESTS YOU SUBMITTED (IN BACKLOG / PENDING):\n"
                + "\n\n".join(_format_backlog_line(t, base_url) for t in rec["reported"])
            )

        scope_lbl = "Backlog Tickets" if scope == "backlog_only" else "Backlog & Pending Deadline Tickets"
        subject = f"Ei Ajwine Reminder: {item['total_count']} {scope_lbl} Need Your Attention"
        body = (
            f"Hi {rec['name']},\n\n"
            f"Here is your Ei Ajwine notification covering {item['total_count']} backlog item(s).\n"
            f"Please review deadlines (Accept or Propose a New Deadline if needed) and update progress:\n\n"
            + "\n\n".join(sections)
            + f"\n\nOpen Ei Ajwine: {base_url}/\n\nBest regards,\nEi Ajwine Workspace"
        )

        ok, msg = send_mail(
            rec["email"],
            subject,
            body,
            from_email=sender_ctx["from_email"],
            from_pwd=sender_ctx["from_pwd"],
            from_name=sender_ctx["from_name"] or "Ei Ajwine",
            reply_to=sender_ctx["reply_to"],
        )
        if ok:
            sent_cnt += 1
        else:
            failed_cnt += 1

        entry = {
            "event": "Backlog Mail Alert",
            "recipient": f"{rec['name']} ({item['total_count']} ticket(s))",
            "email": rec["email"],
            "from_email": extract_sent_from_address(msg, sender_ctx["from_email"]),
            "status": "sent" if ok else "failed",
            "detail": msg,
            "timestamp": now_str,
        }
        report.append(entry)

        for tid in item["ticket_ids"]:
            tk = tickets_by_id.get(tid)
            if tk:
                tk.setdefault("delivery_log", []).append(entry)
                tk["last_backlog_notified_at"] = now_str

    if target_tickets:
        save_data(tickets, TICKET_JSON)

    cfg = load_backlog_notify_config()
    if sent_cnt > 0:
        cfg["last_sent_date"] = datetime.now().strftime("%Y-%m-%d")
    cfg["last_sent_at"] = now_str
    cfg["last_summary"] = f"Notified {sent_cnt}/{len(plan)} user(s) for {len(target_tickets)} backlog ticket(s)"
    save_backlog_notify_config(cfg)

    return {
        "total_tickets": len(target_tickets),
        "total_recipients": len(plan),
        "sent_count": sent_cnt,
        "failed_count": failed_cnt,
        "delivery_report": report,
        "config": cfg,
    }


def notify_ticket_entered_backlog(
    t,
    users,
    actor_user=None,
    actor_name="Ei Workspace",
    reason="Queued in Backlog",
    base_url="http://localhost:8504",
):
    """Automatically notifies assignee, reporter (and team/admin if unassigned) when a ticket enters Backlog."""
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    sender_ctx = resolve_sender_credentials(preferred_user=actor_user, users_list=users, context_label="User")
    report = []
    emailed = set()

    def _send_one(email, recipient_label, greeting_name):
        em_low = str(email or "").strip().lower()
        if not em_low or "@" not in em_low or em_low in emailed:
            return
        emailed.add(em_low)
        body = (
            f"Hi {greeting_name},\n\n"
            f"Ticket [{t['id']}] \"{t.get('summary', '')}\" is now in Backlog ({reason}).\n\n"
            f"- Priority: {t.get('priority_str', 'Medium')}\n"
            f"- Target Deadline: {t.get('due_date', '')} ({t.get('deadline_status', 'Pending Acceptance')})\n"
            f"- Assignee: {t.get('assigned_to', 'Unassigned')}\n"
            f"- Team: {t.get('team', '')}\n\n"
            f"Please review, accept the deadline or propose a revised date, and schedule into a sprint:\n"
            f"{base_url}/Ajwine?ticket={t['id']}\n\nBest regards,\n{actor_name}"
        )
        ok, msg = send_mail(
            email,
            f"Backlog Alert: [{t['id']}] {t.get('summary', '')}",
            body,
            from_email=sender_ctx["from_email"],
            from_pwd=sender_ctx["from_pwd"],
            from_name=sender_ctx["from_name"] or actor_name,
            reply_to=sender_ctx["reply_to"],
        )
        entry = {
            "event": "Backlog Notification",
            "recipient": recipient_label,
            "email": email,
            "from_email": extract_sent_from_address(msg, sender_ctx["from_email"]),
            "status": "sent" if ok else "failed",
            "detail": msg,
            "timestamp": now_str,
        }
        report.append(entry)
        t.setdefault("delivery_log", []).append(entry)

    # 1. Assignee (or team members / admin if unassigned)
    ass_name = str(t.get("assigned_to") or "Unassigned").strip()
    if ass_name != "Unassigned":
        ass_u = get_user_by_name(ass_name, users)
        if ass_u and ass_u.get("email"):
            _send_one(ass_u["email"], f"Assignee ({ass_name})", ass_name)
    else:
        team_low = str(t.get("team") or "").strip().lower()
        team_users = [u for u in users if u.get("status", "Active") != "Inactive" and str(u.get("team", "")).strip().lower() == team_low and u.get("email")]
        if team_users:
            for tu in team_users:
                _send_one(tu["email"], f"Team Member ({tu['name']})", tu["name"])
        elif SENDER_EMAIL:
            _send_one(SENDER_EMAIL, "Workspace Admin", "Workspace Admin")

    # 2. Requester
    if t.get("email"):
        _send_one(t["email"], f"Requester ({t.get('name', 'User')})", t.get("name", "User"))

    if report:
        t["last_backlog_notified_at"] = now_str
    return report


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
    """Multi-token relevance search for Ajwine tickets with #1 priority for Ticket ID lookup."""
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

    q_raw = str(query).strip().lower().lstrip("#")
    q_compact = re.sub(r"[^a-z0-9]", "", q_raw)
    q_clean = clean_search_text(query).strip()
    raw_tokens = [t for t in q_clean.split() if t]
    if not raw_tokens and not q_compact:
        return filtered

    expanded_tokens = set(raw_tokens)
    for tok in raw_tokens:
        if tok in SEARCH_SYNONYMS:
            expanded_tokens.update(SEARCH_SYNONYMS[tok])

    scored = []
    for t in filtered:
        raw_id = str(t.get("id", "")).strip().lower()
        compact_id = re.sub(r"[^a-z0-9]", "", raw_id)
        num_id = re.sub(r"[^0-9]", "", raw_id)
        id_str = clean_search_text(raw_id)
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

        # High-priority Ticket ID matching (EI-1001, EI1001, 1001, #EI-1001)
        if q_raw == raw_id or (q_compact and (q_compact == compact_id or q_compact == num_id)):
            score += 600.0
            matched_raw.update(raw_tokens)
        elif q_compact and (q_compact in compact_id or raw_id.startswith(q_raw)):
            score += 350.0
            matched_raw.update(raw_tokens)

        if q_clean and (q_clean in id_str or q_clean in summary_str):
            score += 90.0
            matched_raw.update(raw_tokens)
        elif q_clean and q_clean in assignee_str:
            score += 70.0
            matched_raw.update(raw_tokens)
        elif q_clean and (q_clean in desc_str or q_clean in req_str):
            score += 40.0
            matched_raw.update(raw_tokens)

        for tok in expanded_tokens:
            tok_hit = False
            if tok in id_str or tok == compact_id or tok == num_id:
                score += 60.0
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

        coverage = len(matched_raw) / len(raw_tokens) if raw_tokens else (1.0 if score > 0 else 0.0)
        if coverage == 1.0:
            score += 60.0
        elif coverage >= 0.5:
            score += 20.0
        elif score < 300.0:
            score = 0.0

        if score > 0:
            scored.append((t, score))

    scored.sort(key=lambda x: x[1], reverse=True)
    return [x[0] for x in scored]


# --- PER-ASSIGNEE ISSUE TYPES & CHECKLISTS ENGINE ---
DEFAULT_ASSIGNEE_KEY = "__DEFAULT__"


def _clean_checklist_items(items):
    cleaned = []
    seen = set()
    for raw in (items or []):
        text = str(raw.get("title", "") if isinstance(raw, dict) else raw).strip()
        if text and text.lower() not in seen:
            seen.add(text.lower())
            cleaned.append(text)
    return cleaned


def load_issue_checklist_rules():
    """Loads stored per-assignee & workspace-default issue type checklist rules."""
    raw = load_data(ISSUE_CHECKLISTS_JSON)
    rules = []
    if isinstance(raw, list):
        for r in raw:
            if not isinstance(r, dict):
                continue
            assignee = str(r.get("assignee") or "").strip()
            issue_type = str(r.get("issue_type") or "").strip()
            if not assignee or not issue_type:
                continue
            rules.append(
                {
                    "id": str(r.get("id") or generate_short_id("ICT", [x["id"] for x in rules])),
                    "assignee": assignee,
                    "issue_type": issue_type,
                    "description": str(r.get("description") or "").strip(),
                    "form_template": str(r.get("form_template") or "").strip(),
                    "checklist": _clean_checklist_items(r.get("checklist", [])),
                    "updated_by": str(r.get("updated_by") or assignee).strip(),
                    "updated_at": str(r.get("updated_at") or "").strip(),
                }
            )
    return rules


def get_issue_checklist_catalog(rules=None):
    """Builds the structured catalog of global & per-assignee issue types and checklists."""
    if rules is None:
        rules = load_issue_checklist_rules()

    global_defaults = {k: list(v) for k, v in DEFAULT_ISSUE_CHECKLISTS.items()}
    global_descriptions = {k: v.get("desc", "") for k, v in AJWINE_ISSUE_TYPES.items()}
    by_assignee = {}
    all_types = list(AJWINE_ISSUE_TYPES.keys())
    all_types_low = {t.lower() for t in all_types}

    for r in rules:
        ass = r["assignee"]
        it = r["issue_type"]
        if it.lower() not in all_types_low:
            all_types.append(it)
            all_types_low.add(it.lower())

        if ass == DEFAULT_ASSIGNEE_KEY:
            global_defaults[it] = list(r["checklist"])
            if r["description"]:
                global_descriptions[it] = r["description"]
        else:
            by_assignee.setdefault(ass, []).append(
                {
                    "id": r["id"],
                    "assignee": ass,
                    "issue_type": it,
                    "description": r["description"],
                    "form_template": r.get("form_template", ""),
                    "checklist": list(r["checklist"]),
                    "is_custom": it not in AJWINE_ISSUE_TYPES,
                    "updated_by": r["updated_by"],
                    "updated_at": r["updated_at"],
                }
            )

    return {
        "rules": rules,
        "global_defaults": global_defaults,
        "global_descriptions": global_descriptions,
        "by_assignee": by_assignee,
        "all_issue_types": all_types,
    }


def resolve_checklist_for(assignee, issue_type, rules=None):
    """Returns checklist item strings for (assignee, issue_type), falling back to global defaults."""
    cat = get_issue_checklist_catalog(rules)
    ass_clean = str(assignee or "").strip()
    it_clean = str(issue_type or "").strip()
    if ass_clean and ass_clean in cat["by_assignee"]:
        for entry in cat["by_assignee"][ass_clean]:
            if entry["issue_type"].lower() == it_clean.lower():
                return list(entry["checklist"])
    for k, vals in cat["global_defaults"].items():
        if k.lower() == it_clean.lower():
            return list(vals)
    return []


def upsert_issue_checklist_rule(assignee, issue_type, checklist, description="", actor_name="Workspace User"):
    """Creates or updates an Issue Type + Checklist rule for a specific assignee (or __DEFAULT__)."""
    rules = load_issue_checklist_rules()
    ass_clean = str(assignee or "").strip()
    it_clean = str(issue_type or "").strip()
    desc_clean = str(description or "").strip()
    items = _clean_checklist_items(checklist)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    existing = next(
        (r for r in rules if r["assignee"].lower() == ass_clean.lower() and r["issue_type"].lower() == it_clean.lower()),
        None,
    )
    if existing:
        existing["assignee"] = ass_clean
        existing["issue_type"] = it_clean
        existing["description"] = desc_clean
        existing["checklist"] = items
        existing["updated_by"] = actor_name
        existing["updated_at"] = now_str
        saved_rule = existing
    else:
        saved_rule = {
            "id": generate_short_id("ICT", [r["id"] for r in rules]),
            "assignee": ass_clean,
            "issue_type": it_clean,
            "description": desc_clean,
            "checklist": items,
            "updated_by": actor_name,
            "updated_at": now_str,
        }
        rules.append(saved_rule)

    save_data(rules, ISSUE_CHECKLISTS_JSON)
    return saved_rule, get_issue_checklist_catalog(rules)


def delete_issue_checklist_rule(rule_id):
    """Deletes a stored Issue Type + Checklist rule by ID."""
    rules = load_issue_checklist_rules()
    new_rules = [r for r in rules if r["id"] != rule_id]
    if len(new_rules) == len(rules):
        return False, get_issue_checklist_catalog(rules)
    save_data(new_rules, ISSUE_CHECKLISTS_JSON)
    return True, get_issue_checklist_catalog(new_rules)
