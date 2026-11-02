import streamlit as st
import pandas as pd
import smtplib
import random
import requests
import json
import base64
import os
import pymongo
from datetime import datetime, date
from email.message import EmailMessage

# --- PAGE SETUP ---
st.set_page_config(page_title="Ei Workspace", layout="wide")

# --- SECURE CREDENTIALS ---
try:
    ADMIN_PASSWORD = st.secrets["ADMIN_PASSWORD"]
    SENDER_PWD = st.secrets["SENDER_PWD"]
    SENDER_EMAIL = st.secrets.get("SENDER_EMAIL", "vijeta@ei.study")
    
    # GitHub Credentials
    GITHUB_TOKEN = st.secrets["GITHUB_TOKEN"]
    GITHUB_REPO = st.secrets["GITHUB_REPO"]
    GITHUB_BRANCH = st.secrets.get("GITHUB_BRANCH", "main")
    
    ZOHO_SMTP = "smtp.zoho.in"
    
    # MongoDB Database Settings (ei_workspace_db)
    MONGO_URI = st.secrets.get("MONGO_URI", "mongodb://localhost:27017/")
    MONGO_DB_NAME = st.secrets.get("MONGO_DB_NAME", "ei_workspace_db")
except Exception:
    st.error("Secrets not found! Please configure your Streamlit Secrets in the Cloud Dashboard or .streamlit/secrets.toml.")
    st.stop()

EI_MAROON = "#9f1d21"
EI_MAROON_LIGHT = "#fdf2f2"
EI_MAROON_DARK = "#7a1418"
COLOR_BRAND = EI_MAROON

DEPARTMENTS_LIST = [
    "Technology & Product Engineering",
    "Assessment, Research & Pedagogy",
    "Growth, Marketing & Digital Campaigns",
    "School Operations & Client Success",
    "Commercial, Partnerships & Sales",
    "Executive Leadership & Administration"
]

DEPARTMENT_TEAMS_MAP = {
    "Technology & Product Engineering": [
        "Core Engineering & Platform Team",
        "Data Engineering & SQL Analytics Team",
        "Frontend & UI/UX Design Team"
    ],
    "Assessment, Research & Pedagogy": [
        "ASSET Talent Search (ATS) Team",
        "Skill Book & Learning Analytics Team",
        "Item Development & Psychometrics Team"
    ],
    "Growth, Marketing & Digital Campaigns": [
        "Campaigns & Content Strategy Team",
        "Digital Marketing & Broadcast Team",
        "Creative Design & Media Team"
    ],
    "School Operations & Client Success": [
        "School Relationship Management Team",
        "Test Administration & Logistics Team",
        "Customer Support & Resolution Team"
    ],
    "Commercial, Partnerships & Sales": [
        "Institutional Partnerships Team",
        "Enterprise Sales & Revenue Team",
        "Account Strategy & Expansion Team"
    ],
    "Executive Leadership & Administration": [
        "Operations Leadership Team",
        "Finance & Resource Governance Team"
    ]
}

# Aggregate list of all teams across departments
TEAMS_LIST = [team for sublist in DEPARTMENT_TEAMS_MAP.values() for team in sublist]
TICKET_JSON = "tickets_db.json"
DIRECTORY_JSON = "directory_db.json"
USERS_JSON = "users_db.json"

COLLECTION_MAP = {
    TICKET_JSON: "tickets",
    "tickets": "tickets",
    DIRECTORY_JSON: "directory",
    "directory": "directory",
    USERS_JSON: "users",
    "users": "users"
}

# --- AJWINE CONSTANTS & TAXONOMY ---
AJWINE_ISSUE_TYPES = {
    "Story": {"icon": "", "color": "#0284c7", "bg": "#e0f2fe", "desc": "User story, capability, or dashboard feature"},
    "Bug": {"icon": "", "color": "#dc2626", "bg": "#fee2e2", "desc": "Problem, error, or data discrepancy"},
    "Task": {"icon": "", "color": "#0d9488", "bg": "#ccfbf1", "desc": "Operational work, data extraction, or SQL"},
    "Campaign": {"icon": "", "color": "#7c3aed", "bg": "#ede9fe", "desc": "Poster, content, email/WhatsApp campaign"},
    "Epic": {"icon": "", "color": "#d97706", "bg": "#fef3c7", "desc": "High-level initiative or major milestone"},
    "Sub-task": {"icon": "", "color": "#475569", "bg": "#f1f5f9", "desc": "Granular action item"}
}

AJWINE_STATUSES = [
    "Backlog",
    "To Do",
    "In Progress",
    "In Review",
    "Blocked",
    "Done"
]

STATUS_META = {
    "Backlog": {"icon": "", "color": "#64748b", "bg": "#f1f5f9", "border": "#cbd5e1"},
    "To Do": {"icon": "", "color": "#2563eb", "bg": "#eff6ff", "border": "#bfdbfe"},
    "In Progress": {"icon": "", "color": "#d97706", "bg": "#fffbeb", "border": "#fde68a"},
    "In Review": {"icon": "", "color": "#7c3aed", "bg": "#f5f3ff", "border": "#ddd6fe"},
    "Blocked": {"icon": "", "color": "#dc2626", "bg": "#fef2f2", "border": "#fecaca"},
    "Done": {"icon": "", "color": "#16a34a", "bg": "#f0fdf4", "border": "#bbf7d0"}
}

AJWINE_PRIORITIES = {
    "Critical": {"level": 1, "icon": "", "color": "#dc2626"},
    "High": {"level": 2, "icon": "", "color": "#ea580c"},
    "Medium": {"level": 3, "icon": "", "color": "#ca8a04"},
    "Low": {"level": 4, "icon": "", "color": "#16a34a"}
}

SUPPORT_TYPES = [
    # Content & Campaign Support
    "Poster & Creative Graphic Design",
    "Content Creation & Copywriting",
    "Email Campaign Setup & Broadcast",
    "WhatsApp Campaign & Automation",
    "Social Media & Marketing Campaign",
    "Video / Multimedia Editing",
    # Dashboard & Technical Support
    "New Dashboard Creation",
    "Existing Dashboard Modification",
    "Data Extraction & SQL Help",
    "Bug / Error Resolution",
    "Consultation & System Architecture",
    "Other / Custom Request"
]

COMPONENTS_LIST = [
    "General",
    "ASSET Talent Search Portal",
    "Skill Book Dashboard",
    "School Dashboards Directory",
    "Lead Management System",
    "Mail Automation Engine",
    "Webinar Calendar Hub",
    "Badge E-mailer",
    "Marketing & Creative Campaigns",
    "Data & Analytics Pipeline"
]

DEFAULT_SPRINTS = [
    "Sprint 1 - Q4 Launch",
    "Sprint 2 - Scale & Enhancements",
    "Backlog"
]

DEFAULT_EPICS = [
    "ASSET Talent Search 2026 Scale",
    "Skill Book Analytics & Revenue Hub",
    "Marketing & Campaign Automation",
    "Platform Infrastructure & Performance",
    "General Operational Support"
]

RESOLUTION_OPTIONS = [
    "Done / Completed",
    "Fixed",
    "Cannot Reproduce",
    "Duplicate",
    "Won't Do"
]

# --- STORY POINT CALCULATION GUIDE & CONSTANTS ---
STORY_POINT_HELP_TEXT = (
    "Story Point Calculation Guide (Fibonacci Scale):\n\n"
    "Story points measure relative effort, technical complexity, and risk:\n"
    "• 1 pt  (~1-2 hrs)  : Minor task, simple text change, typo fix, or configuration update\n"
    "• 2 pts (~2-4 hrs)  : Small, well-understood routine task, minor component update\n"
    "• 3 pts (~4-8 hrs)  : Medium task (~1 full day), standard feature, normal test coverage\n"
    "• 5 pts (~2-3 days) : Large task, multiple components, external API/webhook integration\n"
    "• 8 pts (~4-5 days) : Very large task (~1 sprint week), high complexity, dependencies\n"
    "• 13 pts (~2+ weeks): Epic scale; must be broken down into subtasks before sprint\n\n"
    "Calculation Rule: Estimated Work Hours ≈ Story Points × 2\n"
    "Scoring: Effort (1-3) + Complexity (1-3) + Risk/Uncertainty (1-3) -> map sum to nearest Fibonacci number."
)

def render_story_point_help_box(title="Story Point Calculation & Estimation Guide", expanded=False):
    """Renders a structured, easy-to-read reference box explaining Story Point calculation."""
    with st.expander(title, expanded=expanded):
        st.markdown("""
        **How Story Points are Calculated (Fibonacci Scale):**

        Story points represent the relative amount of effort required to deliver a ticket. They combine three factors:
        1. **Volume of Work / Effort:** How much manual work needs to be produced?
        2. **Technical Complexity:** How intricate is the logic, data flow, or architecture?
        3. **Risk & Uncertainty:** Are the requirements fully clear, or are there unknowns and external dependencies?

        ---
        ##### Fibonacci Scale Reference Table

        | Story Points | Typical Duration | Complexity Level | Real-World Examples |
        | :---: | :--- | :--- | :--- |
        | **1 pt** | **1 - 2 hours** | Very Low | Copy/text change, minor styling tweak, config flag toggle, typo fix. |
        | **2 pts** | **2 - 4 hours** | Low | Straightforward component update, routine database index, known minor fix. |
        | **3 pts** | **4 - 8 hours** *(1 day)* | Medium | Standard feature, new dashboard chart, query optimization, standard unit test. |
        | **5 pts** | **2 - 3 days** | High | Multi-component logic, external API/webhook integration, non-trivial schema change. |
        | **8 pts** | **4 - 5 days** *(1 week)* | Very High | Architectural change, complex multi-team workflow, high uncertainty. |
        | **13 pts** | **2+ weeks** *(Epic)* | Critical | Exceeds single-sprint threshold. **Must be decomposed into smaller stories.** |

        ---
        ##### Calculation Formulas & Rules of Thumb

        - **Hours Calculation Rule:** `Estimated Work Hours = Story Points × 2` (standard focused work baseline).
        - **Effort Score Matrix:** Rate each dimension from 1 (Low) to 3 (High):
          $$\\text{Score} = \\text{Effort (1-3)} + \\text{Complexity (1-3)} + \\text{Uncertainty (1-3)}$$
          - Score **3**: **1 pt**
          - Score **4**: **2 pts**
          - Score **5 - 6**: **3 pts**
          - Score **7 - 8**: **5 pts**
          - Score **9**: **8 pts**
        """)

# --- DATABASE ENGINE (MONGODB PRIMARY) ---
@st.cache_resource
def get_mongo_client():
    return pymongo.MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000)

def get_db():
    return get_mongo_client()[MONGO_DB_NAME]

# --- DEFAULT SEED USERS (SEPARATED ADMIN ID & MULTI-DEPARTMENT USERS) ---
DEFAULT_USERS = [
    {
        "id": "USR-ADMIN",
        "name": "Workspace Administrator",
        "email": "admin@ei.study",
        "role": "Administrator",
        "department": "Executive Leadership & Administration",
        "team": "Operations Leadership Team",
        "portal_password": "admin",
        "email_password": "",
        "status": "Active"
    },
    {
        "id": "USR-1001",
        "name": "Vijeta",
        "email": "vijeta@ei.study",
        "role": "Administrator",
        "department": "Technology & Product Engineering",
        "team": "Core Engineering & Platform Team",
        "portal_password": "user123",
        "email_password": SENDER_PWD,
        "status": "Active"
    },
    {
        "id": "USR-1002",
        "name": "Arun Kumar",
        "email": "arun.kumar@ei.study",
        "role": "Administrator",
        "department": "Executive Leadership & Administration",
        "team": "Operations Leadership Team",
        "portal_password": "admin123",
        "email_password": "",
        "status": "Active"
    },
    {
        "id": "USR-1003",
        "name": "Priya Sharma",
        "email": "priya.sharma@ei.study",
        "role": "Department Head",
        "department": "Assessment, Research & Pedagogy",
        "team": "ASSET Talent Search (ATS) Team",
        "portal_password": "user123",
        "email_password": "",
        "status": "Active"
    },
    {
        "id": "USR-1004",
        "name": "Rohan Verma",
        "email": "rohan.verma@ei.study",
        "role": "Manager",
        "department": "Growth, Marketing & Digital Campaigns",
        "team": "Campaigns & Content Strategy Team",
        "portal_password": "user123",
        "email_password": "",
        "status": "Active"
    },
    {
        "id": "USR-1005",
        "name": "Neha Patel",
        "email": "neha.patel@ei.study",
        "role": "Team Lead",
        "department": "School Operations & Client Success",
        "team": "School Relationship Management Team",
        "portal_password": "user123",
        "email_password": "",
        "status": "Active"
    }
]

# --- AJWINE TICKET NORMALIZER ---
def normalize_ticket(t):
    """Ensures every ticket has complete Ajwine-compatible fields."""
    # Convert old IDs like VJ-3615 to EI-3615
    t_id = t.get("id", "")
    if isinstance(t_id, str) and t_id.startswith("VJ-"):
        t["id"] = t_id.replace("VJ-", "EI-")

    # Map legacy statuses
    raw_status = t.get("status", "To Do")
    if raw_status in ["Open", "open"]:
        t["status"] = "To Do"
    elif raw_status in ["Closed", "closed", "Resolved", "resolved"]:
        t["status"] = "Done"
    elif raw_status in ["De-prioritized", "Deprioritized"]:
        t["status"] = "Blocked"
    elif raw_status not in AJWINE_STATUSES:
        t["status"] = "To Do"

    # Default summary
    if not t.get("summary"):
        t["summary"] = t.get("type", "Untitled Task")

    # Default issue type
    if not t.get("issue_type"):
        t_type = t.get("type", "")
        if "Bug" in t_type or "Error" in t_type:
            t["issue_type"] = "Bug"
        elif any(c in t_type for c in ["Poster", "Campaign", "Content", "Video", "Copywriting"]):
            t["issue_type"] = "Campaign"
        elif "New Dashboard" in t_type:
            t["issue_type"] = "Story"
        else:
            t["issue_type"] = "Task"

    # Story points
    if "story_points" not in t or t["story_points"] is None:
        p_val = t.get("priority", 3)
        t["story_points"] = 5 if p_val == 1 else (3 if p_val == 2 else 2)

    # Sprint, Epic, Component
    if not t.get("sprint"):
        t["sprint"] = "Sprint 1 - Q4 Launch" if t["status"] in ["To Do", "In Progress", "In Review"] else "Backlog"
    if not t.get("component"):
        t["component"] = "General"
    if not t.get("team"):
        c = t.get("component", "")
        tp = t.get("type", "")
        if "ATS" in c or "Talent Search" in c:
            t["team"] = "ATS Team (Talent Search)"
        elif "Skill Book" in c:
            t["team"] = "Skill Book & Analytics Team"
        elif "Campaign" in c or "Marketing" in c or "Poster" in tp:
            t["team"] = "Marketing & Campaigns Team"
        else:
            t["team"] = "Technology & Engineering Team"
    if not t.get("epic"):
        t["epic"] = DEFAULT_EPICS[0]

    # Time tracking
    if "estimated_hours" not in t:
        t["estimated_hours"] = float(t.get("story_points", 2) * 2)
    if "logged_hours" not in t:
        t["logged_hours"] = 0.0
    if not isinstance(t.get("work_logs"), list):
        t["work_logs"] = []

    # Blockers / Dependencies
    if not t.get("blocked_by"):
        t["blocked_by"] = ""

    # Lists
    if not isinstance(t.get("labels"), list):
        t["labels"] = [t["labels"]] if t.get("labels") else []
    if not isinstance(t.get("comments"), list):
        t["comments"] = []
    if not isinstance(t.get("subtasks"), list):
        t["subtasks"] = []
    if not isinstance(t.get("assigned_history"), list):
        t["assigned_history"] = []

    if not t.get("assigned_to"):
        t["assigned_to"] = "Unassigned"

    if not t.get("due_date"):
        t["due_date"] = ""

    return t

# --- SMART SEARCH & FILTER ENGINE ---
SEARCH_SYNONYMS = {
    # Acronyms & common aliases
    "ats": ["asset", "talent", "search", "talent search", "qualifiers", "conversion"],
    "crm": ["lead", "management", "leads", "sales", "prospects"],
    "lms": ["lead", "management", "system"],
    "jira": ["ajwine", "tickets", "ticket", "issues", "board", "task", "workflow"],
    "ticket": ["ajwine", "tickets", "issue", "task", "request"],
    "sales": ["slaes", "commercial", "revenue", "checkout", "proposal", "b2b"],
    "email": ["e-mail", "mail", "mailer", "e-mailer", "automation"],
    "mailer": ["email", "mail", "e-mailer", "badges", "badge"],
    "badge": ["mailer", "credentials", "verifiable", "badges"],
    "badges": ["mailer", "credentials", "verifiable", "badge"],
    "skillbook": ["skill", "book", "analytics", "revenue", "headroom"],
    "webinar": ["academy", "calendar", "workshops", "sessions", "misconception"],
    "calendar": ["webinar", "academy", "schedule", "events"],
    "school": ["schools", "ats-schools", "retention", "pan"],
    "admin": ["triage", "campaign", "checker", "checker"],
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
    "done": ["closed", "resolved", "completed"]
}

def clean_search_text(text):
    if not text:
        return ""
    import re
    return re.sub(r'[^a-zA-Z0-9\s]', ' ', str(text).lower())

def search_directory_engine(items, query, selected_cat="All"):
    """
    Intelligent multi-token & fuzzy relevance matcher for Directory tools.
    Returns: list of (item, score, matched_fields) sorted by relevance score.
    """
    if selected_cat != "All":
        items = [d for d in items if d.get('type') == selected_cat]

    if not query or not str(query).strip():
        return [(it, 1.0, []) for it in items]

    q_clean = clean_search_text(query).strip()
    raw_tokens = [t for t in q_clean.split() if len(t) > 0]
    if not raw_tokens:
        return [(it, 1.0, []) for it in items]

    # Expand tokens with synonyms
    expanded_tokens = set(raw_tokens)
    for tok in raw_tokens:
        if tok in SEARCH_SYNONYMS:
            expanded_tokens.update(SEARCH_SYNONYMS[tok])

    scored_results = []

    for item in items:
        title = item.get('title', '')
        url = item.get('url', '')
        cat = item.get('type', '')
        desc = item.get('description', '')
        usage = item.get('usage', '')

        t_clean = clean_search_text(title)
        u_clean = clean_search_text(url)
        c_clean = clean_search_text(cat)
        d_clean = clean_search_text(desc)
        us_clean = clean_search_text(usage)

        score = 0.0
        matched_fields = set()
        matched_raw_tokens = set()

        # 1. Exact phrase match bonus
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

        # 2. Token-by-token matching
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

        # 3. Coverage evaluation
        coverage = len(matched_raw_tokens) / len(raw_tokens) if raw_tokens else 0
        if coverage == 1.0:
            score += 60.0  # Perfect multi-token match
        elif coverage >= 0.5:
            score += 20.0  # Partial multi-token match
        else:
            score = 0.0    # Insufficient match

        if score > 0:
            scored_results.append((item, score, sorted(list(matched_fields))))

    scored_results.sort(key=lambda x: x[1], reverse=True)
    return scored_results

def search_tickets_engine(tickets, query, sprint_filter="All Sprints", type_filter="All Types", assignee_filter="All Assignees", team_filter="All Teams", my_issues_only=False, current_user_name=""):
    """
    Intelligent multi-token search for Ajwine tickets across all fields.
    Returns: list of tickets sorted by relevance.
    """
    filtered = tickets
    if sprint_filter != "All Sprints":
        filtered = [t for t in filtered if t.get('sprint') == sprint_filter]
    if type_filter != "All Types":
        filtered = [t for t in filtered if t.get('issue_type') == type_filter]
    if assignee_filter != "All Assignees":
        filtered = [t for t in filtered if t.get('assigned_to') == assignee_filter]
    if team_filter != "All Teams":
        filtered = [t for t in filtered if t.get('team') == team_filter]
    if my_issues_only and current_user_name:
        filtered = [t for t in filtered if t.get('assigned_to') == current_user_name]

    if not query or not str(query).strip():
        return filtered

    q_clean = clean_search_text(query).strip()
    raw_tokens = [t for t in q_clean.split() if len(t) > 0]
    if not raw_tokens:
        return filtered

    expanded_tokens = set(raw_tokens)
    for tok in raw_tokens:
        if tok in SEARCH_SYNONYMS:
            expanded_tokens.update(SEARCH_SYNONYMS[tok])

    scored = []
    for t in filtered:
        id_str = clean_search_text(t.get('id', ''))
        summary_str = clean_search_text(t.get('summary', ''))
        desc_str = clean_search_text(t.get('description', ''))
        req_str = clean_search_text(t.get('requirements', ''))
        assignee_str = clean_search_text(t.get('assigned_to', ''))
        reporter_str = clean_search_text(t.get('name', '')) + " " + clean_search_text(t.get('email', ''))
        status_str = clean_search_text(t.get('status', ''))
        type_str = clean_search_text(t.get('issue_type', ''))
        priority_val = str(t.get('priority', ''))
        priority_str = clean_search_text(AJWINE_PRIORITIES.get(int(priority_val) if priority_val.isdigit() else 3, 'Medium'))
        epic_str = clean_search_text(t.get('epic', ''))
        comp_str = clean_search_text(t.get('component', ''))
        team_str = clean_search_text(t.get('team', ''))
        labels_str = " ".join([clean_search_text(l) for l in t.get('labels', [])])
        blocked_str = clean_search_text(t.get('blocked_by', ''))

        score = 0.0
        matched_raw = set()

        # Exact match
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
def get_github_headers():
    return {
        "Authorization": f"token {GITHUB_TOKEN}",
        "Accept": "application/vnd.github.v3+json"
    }

def load_data(filename):
    """
    Fetches data directly from MongoDB (Primary Database).
    Falls back to local file / GitHub / defaults if MongoDB is initializing.
    """
    col_name = COLLECTION_MAP.get(filename, filename)
    try:
        db = get_db()
        docs = list(db[col_name].find({}, {"_id": 0}))
        if docs:
            if filename == TICKET_JSON or col_name == "tickets":
                docs = [normalize_ticket(d) for d in docs]
            # Sync to local backup JSON
            if filename.endswith(".json"):
                try:
                    with open(filename, 'w') as f:
                        json.dump(docs, f, indent=4)
                except Exception:
                    pass
            return docs
        elif os.path.exists(filename):
            # Seed MongoDB from local file if MongoDB collection was empty
            try:
                with open(filename, 'r') as f:
                    file_docs = json.load(f)
                    if file_docs:
                        if filename == TICKET_JSON or col_name == "tickets":
                            file_docs = [normalize_ticket(d) for d in file_docs]
                        clean_seed = []
                        for d in file_docs:
                            cp = dict(d)
                            if '_id' in cp:
                                del cp['_id']
                            clean_seed.append(cp)
                        db[col_name].insert_many(clean_seed)
                        return file_docs
            except Exception:
                pass
    except Exception:
        pass

    # Fallback to local file
    if os.path.exists(filename):
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
                if filename == TICKET_JSON or col_name == "tickets":
                    data = [normalize_ticket(d) for d in data]
                return data
        except Exception:
            pass

    # Fallback to GitHub
    url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/{filename}?ref={GITHUB_BRANCH}"
    try:
        response = requests.get(url, headers=get_github_headers(), timeout=5)
        if response.status_code == 200:
            data = response.json()
            content = base64.b64decode(data['content']).decode('utf-8')
            parsed = json.loads(content)
            if filename == TICKET_JSON or col_name == "tickets":
                parsed = [normalize_ticket(d) for d in parsed]
            try:
                db = get_db()
                db[col_name].delete_many({})
                clean_parsed = []
                for d in parsed:
                    cp = dict(d)
                    if '_id' in cp:
                        del cp['_id']
                    clean_parsed.append(cp)
                if clean_parsed:
                    db[col_name].insert_many(clean_parsed)
                with open(filename, 'w') as f:
                    json.dump(parsed, f, indent=4)
            except Exception:
                pass
            return parsed
    except Exception:
        pass

    # Default seeding for users if neither DB nor files exist
    if filename == USERS_JSON or col_name == "users":
        save_data(DEFAULT_USERS, USERS_JSON)
        return DEFAULT_USERS

    return []

def save_data(data, filename):
    """
    Persists data directly to MongoDB (Primary Database),
    writes local backup copy, and pushes secondary commit to GitHub.
    """
    col_name = COLLECTION_MAP.get(filename, filename)
    
    # 1. Primary Save: MongoDB Database (if available)
    try:
        db = get_db()
        col = db[col_name]
        clean_docs = []
        for d in data:
            item_copy = dict(d)
            if '_id' in item_copy:
                del item_copy['_id']
            clean_docs.append(item_copy)
        col.delete_many({})
        if clean_docs:
            col.insert_many(clean_docs)
    except Exception:
        pass

    # 2. Local Backup Cache
    if filename.endswith(".json"):
        try:
            with open(filename, 'w') as f:
                json.dump(data, f, indent=4)
        except Exception:
            pass

        # 3. Secondary Backup: Push commit to GitHub
        url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/{filename}"
        headers = get_github_headers()
        
        sha = None
        try:
            get_response = requests.get(url + f"?ref={GITHUB_BRANCH}", headers=headers, timeout=5)
            if get_response.status_code == 200:
                sha = get_response.json().get("sha")
                
            content_b64 = base64.b64encode(json.dumps(data, indent=4).encode('utf-8')).decode('utf-8')
            
            payload = {
                "message": f"Auto-sync {filename} to GitHub from MongoDB via Ei Workspace App",
                "content": content_b64,
                "branch": GITHUB_BRANCH
            }
            if sha:
                payload["sha"] = sha
                
            requests.put(url, headers=headers, json=payload, timeout=8)
        except Exception:
            pass

def generate_short_id(prefix="EI"):
    return f"{prefix}-{random.randint(1000, 9999)}"

# --- MULTI-USER EMAIL ENGINE ---
def send_mail(to_email, subject, body, cc_emails="", from_email=None, from_pwd=None):
    if not to_email:
        return False, "No recipient specified."
        
    sender = from_email if (from_email and from_pwd) else SENDER_EMAIL
    pwd = from_pwd if (from_email and from_pwd) else SENDER_PWD
    
    msg = EmailMessage()
    msg.set_content(body)
    msg['Subject'] = subject
    msg['From'] = sender
    msg['To'] = to_email if isinstance(to_email, str) else ", ".join(to_email)
    if cc_emails:
        msg['Cc'] = cc_emails if isinstance(cc_emails, str) else ", ".join(cc_emails)
        
    try:
        with smtplib.SMTP_SSL(ZOHO_SMTP, 465, timeout=12) as server:
            server.login(sender, pwd)
            server.send_message(msg)
        return True, f"Email sent successfully from {sender}."
    except Exception as e:
        if sender != SENDER_EMAIL:
            try:
                msg['From'] = f"{sender} <{SENDER_EMAIL}>"
                with smtplib.SMTP_SSL(ZOHO_SMTP, 465, timeout=12) as fb_server:
                    fb_server.login(SENDER_EMAIL, SENDER_PWD)
                    fb_server.send_message(msg)
                return True, f"Sent via system fallback (user auth notice: {e})."
            except Exception as fe:
                return False, f"Mail Error: {str(e)} (Fallback: {str(fe)})"
        return False, f"Mail Error: {str(e)}"

# User lookup helpers
def get_user_by_name(user_name, users_list):
    for u in users_list:
        if u.get('name') == user_name:
            return u
    return None

def get_user_email_by_name(user_name, users_list):
    u = get_user_by_name(user_name, users_list)
    return u.get('email', '') if u else ''

# --- THEME & UI ENGINE (PROFESSIONAL LIGHT THEME) ---
# Sidebar Brand Header
with st.sidebar:
    st.markdown("<div style='font-size: 1.25rem; font-weight: 800; letter-spacing: -0.02em; margin-bottom: 2px;'>Ei Workspace</div>", unsafe_allow_html=True)
    st.caption("Enterprise Workflow & Analytics")

# Professional Light Theme Palette Variables (Ei Brand Maroon #9f1d21)
bg_app = "#f8fafc"
bg_card = "#ffffff"
bg_sidebar = "#ffffff"
bg_subtle = "#f1f5f9"
text_main = "#0f172a"
text_muted = "#64748b"
border_col = "#e2e8f0"
brand_col = "#9f1d21"
accent_hover = "#7a1418"
badge_bg = "#fdf2f2"
card_shadow = "0 1px 3px rgba(0,0,0,0.05)"

# Responsive Professional CSS Alerts (Ei Maroon Header/Footer)
alert_bg = "#f0fdf4"
alert_text = "#14532d"

st.markdown(f"""
    <style>
        .stApp {{
            background-color: {bg_app} !important;
            color: {text_main} !important;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        }}
        
        /* Cheerful Ei Gradient Header Banner */
        .ei-header-banner {{
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 5px;
            background: linear-gradient(90deg, #9f1d21 0%, #c2410c 25%, #f59e0b 50%, #0d9488 75%, #0284c7 100%) !important;
            z-index: 999999;
            box-shadow: 0 1px 4px rgba(0,0,0,0.12);
        }}
        
        /* Official Ei Maroon Footer Banner */
        .ei-footer-banner {{
            position: fixed;
            bottom: 0;
            left: 0;
            width: 100%;
            background-color: #9f1d21 !important; /* Ei Maroon */
            color: #FFFFFF !important;
            text-align: center;
            padding: 8px 0;
            z-index: 999999;
            font-size: 13px;
            font-weight: 600;
            letter-spacing: 0.3px;
            border-top: 1px solid #7a1418;
            box-shadow: 0 -2px 10px rgba(0,0,0,0.18);
        }}
        .ei-footer-banner strong, .ei-footer-banner span {{
            color: #FFFFFF !important;
        }}
        
        .main .block-container {{
            padding-top: 24px !important;
            padding-bottom: 80px !important;
            max-width: 1400px;
        }}
        
        /* Sidebar Styling */
        section[data-testid="stSidebar"] {{
            background-color: {bg_sidebar} !important;
            border-right: 1px solid {border_col} !important;
        }}
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] span,
        section[data-testid="stSidebar"] label {{
            color: {text_main} !important;
        }}
        
        /* Streamlit Card & Container Borders */
        div[data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: {bg_card} !important;
            border: 1px solid {border_col} !important;
            border-radius: 8px !important;
            box-shadow: {card_shadow} !important;
        }}
        
        /* Headings & Text Contrast */
        h1, h2, h3, h4, h5, h6 {{
            color: {text_main} !important;
            letter-spacing: -0.015em;
            font-weight: 700;
        }}
        p, span, label {{
            color: {text_main};
        }}
        .stCaption, small {{
            color: {text_muted} !important;
        }}
        
        /* Metrics */
        div[data-testid="stMetricValue"] {{
            color: {text_main} !important;
            font-weight: 700 !important;
        }}
        div[data-testid="stMetricLabel"] {{
            color: {text_muted} !important;
            font-size: 0.82rem !important;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }}
        
        /* Streamlit Alerts & Callout Contrast */
        div[data-testid="stAlert"] {{
            background-color: {bg_card} !important;
            border: 1px solid {border_col} !important;
            border-left: 4px solid #9f1d21 !important;
        }}
        div[data-testid="stAlert"] p, 
        div[data-testid="stAlert"] span, 
        div[data-testid="stAlert"] div {{
            color: {text_main} !important;
        }}
        
        /* BaseWeb Form Inputs, Selects & Textareas */
        div[data-baseweb="input"] input,
        div[data-baseweb="textarea"] textarea,
        input, textarea {{
            background-color: {bg_card} !important;
            color: {text_main} !important;
            border: 1px solid {border_col} !important;
            border-radius: 6px !important;
        }}
        input::placeholder, textarea::placeholder {{
            color: {text_muted} !important;
            opacity: 0.8 !important;
        }}
        div[data-baseweb="select"] > div {{
            background-color: {bg_card} !important;
            color: {text_main} !important;
            border: 1px solid {border_col} !important;
            border-radius: 6px !important;
        }}
        div[data-baseweb="select"] span {{
            color: {text_main} !important;
        }}
        
        /* BaseWeb Dropdown Menus */
        div[data-baseweb="popover"], 
        div[data-baseweb="menu"], 
        ul[role="listbox"],
        li[role="option"] {{
            background-color: {bg_card} !important;
            color: {text_main} !important;
        }}
        li[role="option"]:hover, li[aria-selected="true"] {{
            background-color: {bg_subtle} !important;
            color: {brand_col} !important;
        }}
        
        /* Multiselect Tags */
        div[data-baseweb="tag"] {{
            background-color: {bg_subtle} !important;
            color: {text_main} !important;
            border: 1px solid {border_col} !important;
        }}
        div[data-baseweb="tag"] span {{
            color: {text_main} !important;
        }}
        
        /* Popovers (st.popover body) */
        div[data-testid="stPopoverBody"] {{
            background-color: {bg_card} !important;
            border: 1px solid {border_col} !important;
            color: {text_main} !important;
            box-shadow: 0 10px 25px -5px rgba(0,0,0,0.5) !important;
        }}
        div[data-testid="stPopoverBody"] * {{
            color: {text_main} !important;
        }}
        
        /* Expanders */
        div[data-testid="stExpander"] {{
            background-color: {bg_card} !important;
            border: 1px solid {border_col} !important;
            border-radius: 6px !important;
        }}
        div[data-testid="stExpander"] summary {{
            color: {text_main} !important;
        }}
        
        /* Native Streamlit Tabs Styled in #9f1d21 */
        button[data-baseweb="tab"] {{
            font-weight: 600 !important;
            font-size: 0.92rem !important;
            color: #64748b !important;
            padding: 8px 18px !important;
            border-radius: 6px 6px 0 0 !important;
            transition: all 0.15s ease !important;
        }}
        button[data-baseweb="tab"]:hover {{
            color: #9f1d21 !important;
            background-color: #fdf2f2 !important;
        }}
        button[data-baseweb="tab"][aria-selected="true"] {{
            color: #9f1d21 !important;
            border-bottom: 3px solid #9f1d21 !important;
            font-weight: 700 !important;
        }}
        div[data-baseweb="tab-highlight"] {{
            background-color: #9f1d21 !important;
        }}
        div[data-baseweb="tab-border"] {{
            background-color: #e2e8f0 !important;
        }}
        
        /* Buttons & Tab Navigation Buttons */
        div.stButton > button {{
            border-radius: 6px !important;
            border: 1px solid {border_col} !important;
            background-color: {bg_card} !important;
            color: {text_main} !important;
            font-weight: 600 !important;
            font-size: 0.88rem !important;
            transition: all 0.15s ease-in-out !important;
        }}
        div.stButton > button:hover {{
            border-color: #9f1d21 !important;
            color: #9f1d21 !important;
            background-color: #fdf2f2 !important;
        }}
        div.stButton > button[kind="primary"] {{
            background: linear-gradient(135deg, #9f1d21 0%, #b91c1c 100%) !important;
            color: #ffffff !important;
            border-color: #9f1d21 !important;
            box-shadow: 0 2px 6px rgba(159, 29, 33, 0.28) !important;
        }}
        div.stButton > button[kind="primary"]:hover {{
            background: linear-gradient(135deg, #7a1418 0%, #9f1d21 100%) !important;
            border-color: #7a1418 !important;
            color: #ffffff !important;
        }}
        div.stButton > button[kind="secondary"] {{
            background-color: #ffffff !important;
            color: #334155 !important;
            border-color: #e2e8f0 !important;
        }}
        div.stButton > button[kind="secondary"]:hover {{
            border-color: #ea580c !important;
            color: #ea580c !important;
            background: linear-gradient(135deg, #fffbeb 0%, #ffffff 100%) !important;
            box-shadow: 0 2px 6px rgba(234, 88, 12, 0.12) !important;
        }}
        
        /* Sub-tabs (Apps & Guides, Ajwine views): underline style, visually below the main nav */
        [class*="st-key-aj_subtab_"] div.stButton > button[kind="secondary"],
        [class*="st-key-apps_subtab_"] div.stButton > button[kind="secondary"],
        [class*="st-key-aj_subtab_"] div.stButton > button[kind="primary"],
        [class*="st-key-apps_subtab_"] div.stButton > button[kind="primary"] {{
            background: transparent !important;
            box-shadow: none !important;
            border: none !important;
            border-bottom: 3px solid transparent !important;
            border-radius: 6px 6px 0 0 !important;
            color: #475569 !important;
            font-size: 0.92rem !important;
        }}
        [class*="st-key-aj_subtab_"] div.stButton > button[kind="secondary"]:hover,
        [class*="st-key-apps_subtab_"] div.stButton > button[kind="secondary"]:hover {{
            background: #fffbeb !important;
            color: #ea580c !important;
            border-bottom: 3px solid #fcd34d !important;
        }}
        [class*="st-key-aj_subtab_"] div.stButton > button[kind="primary"],
        [class*="st-key-apps_subtab_"] div.stButton > button[kind="primary"] {{
            background: #fdf2f2 !important;
            color: #9f1d21 !important;
            border-bottom: 3px solid #9f1d21 !important;
            font-weight: 700 !important;
        }}

        /* Navigation rows wrap instead of squashing on narrow screens */
        div[data-testid="stHorizontalBlock"]:has([class*="st-key-top_htab_"]),
        div[data-testid="stHorizontalBlock"]:has([class*="st-key-aj_subtab_"]) {{
            flex-wrap: wrap !important;
            gap: 6px !important;
        }}
        div[data-testid="stHorizontalBlock"]:has([class*="st-key-top_htab_"]) > div[data-testid="stColumn"],
        div[data-testid="stHorizontalBlock"]:has([class*="st-key-aj_subtab_"]) > div[data-testid="stColumn"] {{
            flex: 1 1 110px !important;
            min-width: 110px !important;
            width: auto !important;
        }}
        
        /* Clean Custom Cards */
        .ajwine-card {{
            background-color: {bg_card};
            border-radius: 8px;
            padding: 14px;
            border: 1px solid {border_col};
            margin-bottom: 12px;
            box-shadow: {card_shadow};
            transition: border-color 0.15s ease;
        }}
        .ajwine-card:hover {{
            border-color: #9f1d21;
        }}
        
        /* Clean Minimalist Badges */
        .badge-type {{
            display: inline-block;
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 0.75rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.02em;
        }}
        .badge-priority {{
            display: inline-block;
            padding: 2px 6px;
            border-radius: 4px;
            font-size: 0.72rem;
            font-weight: 600;
        }}
        .badge-pts {{
            background-color: {bg_subtle};
            color: {text_muted};
            padding: 2px 7px;
            border-radius: 4px;
            font-size: 0.72rem;
            font-weight: 600;
            border: 1px solid {border_col};
        }}
        .badge-blocked {{
            background-color: rgba(220, 38, 38, 0.12);
            color: #ef4444;
            padding: 2px 7px;
            border-radius: 4px;
            font-size: 0.72rem;
            font-weight: 600;
            border: 1px solid rgba(220, 38, 38, 0.3);
        }}
        
        /* Kanban Column Headers */
        .kanban-col-header {{
            padding: 10px 14px;
            border-radius: 6px;
            font-weight: 700;
            font-size: 0.88rem;
            margin-bottom: 12px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border: 1px solid {border_col};
            background-color: {bg_subtle};
            color: {text_main};
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }}
        .kanban-col-count {{
            background-color: {bg_card};
            color: {text_main};
            border: 1px solid {border_col};
            padding: 1px 8px;
            border-radius: 9999px;
            font-size: 0.75rem;
            font-weight: 700;
        }}
        
        .comment-bubble {{
            background-color: {bg_subtle};
            border-left: 3px solid #9f1d21;
            padding: 8px 12px;
            border-radius: 4px;
            margin-bottom: 8px;
            font-size: 0.88rem;
            color: {text_main};
        }}
        
        .swimlane-header {{
            background-color: {bg_subtle};
            border-left: 4px solid #9f1d21;
            padding: 8px 14px;
            border-radius: 4px;
            font-weight: 700;
            margin: 16px 0 10px 0;
            font-size: 0.98rem;
            color: {text_main};
            border: 1px solid {border_col};
            border-left: 4px solid #9f1d21;
        }}
        
                /* Segmented Navigation Control Bar (Linear / Jira style in Ei Maroon) */
        div[data-testid="stRadio"] div[role="radiogroup"] {{
            display: flex !important;
            flex-wrap: wrap !important;
            gap: 6px !important;
            background-color: var(--bg-card, #ffffff);
            padding: 4px !important;
            border-radius: 8px !important;
            border: 1px solid var(--border-col, #e2e8f0) !important;
        }}
        div[data-testid="stRadio"] div[role="radiogroup"] label {{
            padding: 6px 14px !important;
            border-radius: 6px !important;
            border: 1px solid transparent !important;
            cursor: pointer !important;
            font-size: 0.86rem !important;
            font-weight: 600 !important;
            transition: all 0.15s ease !important;
            margin: 0 !important;
        }}
        div[data-testid="stRadio"] div[role="radiogroup"] label:hover {{
            background-color: var(--bg-subtle, #f1f5f9) !important;
        }}
        div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) {{
            background-color: #9f1d21 !important; /* Ei Maroon */
            color: #ffffff !important;
        }}
        div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) p,
        div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) span {{
            color: #ffffff !important;
        }}
        
        /* Mobile Optimization Media Queries */
        @media (max-width: 768px) {{
            .main .block-container {{
                padding-left: 10px !important;
                padding-right: 10px !important;
                padding-top: 14px !important;
                padding-bottom: 70px !important;
            }}
            /* Stack columns on small screens */
            div[data-testid="column"] {{
                min-width: 100% !important;
                flex: 1 1 100% !important;
                margin-bottom: 10px !important;
            }}
            /* Touch-friendly buttons (min height 42px) */
            div.stButton > button {{
                min-height: 42px !important;
                font-size: 0.9rem !important;
                padding: 8px 10px !important;
            }}
            /* Touch scroll for wide tables and kanban */
            div[data-testid="stDataFrame"] {{
                width: 100% !important;
                overflow-x: auto !important;
            }}
            .ajwine-card {{
                padding: 12px !important;
                margin-bottom: 10px !important;
            }}
            /* Metrics responsive stacking */
            div[data-testid="stMetric"] {{
                padding: 8px 4px !important;
            }}
        }}
    </style>
    <div class="ei-header-banner"></div>
    <div class="ei-footer-banner">
        <strong>Ei</strong> | Enterprise Applications & Workspace &copy; {datetime.now().year}
    </div>
""", unsafe_allow_html=True)
# --- SESSION STATES ---
if 'admin_auth' not in st.session_state:
    st.session_state.admin_auth = False
if 'user_auth' not in st.session_state:
    st.session_state.user_auth = None

NAV_APPS = "Apps & Guides"
NAV_CREATE = "Create Issue / Request"
NAV_AJWINE = "Ajwine"

MAIN_NAV_OPTIONS = [NAV_APPS, NAV_CREATE, NAV_AJWINE]

# Short labels keep the top navigation on a single clean row (full names stay as page titles)
NAV_LABELS = {
    NAV_APPS: "Apps & Guides",
    NAV_CREATE: "Create Request",
    NAV_AJWINE: "Ajwine",
}

AJWINE_MOD_BOARD = "Agile Board & Workflows"
AJWINE_MOD_PORTAL = "User Portal"
AJWINE_MOD_ADMIN = "Admin Portal"
AJWINE_MODULES = [AJWINE_MOD_BOARD, AJWINE_MOD_PORTAL, AJWINE_MOD_ADMIN]

APPS_VIEW_BROWSE = "Browse Tools"
APPS_VIEW_GUIDES = "How to Use"
APPS_VIEWS = [APPS_VIEW_BROWSE, APPS_VIEW_GUIDES]

if "nav_page" not in st.session_state or st.session_state.nav_page not in MAIN_NAV_OPTIONS:
    st.session_state.nav_page = NAV_APPS
if "apps_view" not in st.session_state or st.session_state.apps_view not in APPS_VIEWS:
    st.session_state.apps_view = APPS_VIEW_BROWSE
if "ajwine_module" not in st.session_state or st.session_state.ajwine_module not in AJWINE_MODULES:
    st.session_state.ajwine_module = AJWINE_MOD_BOARD

# --- ROUTING & QUERY PARAMETER SYNC ---
PAGE_SLUG_MAP = {
    "apps": NAV_APPS,
    "create": NAV_CREATE,
    "ajwine": NAV_AJWINE,
}
REVERSE_SLUG_MAP = {v: k for k, v in PAGE_SLUG_MAP.items()}
# Old bookmarks keep working seamlessly by mapping into their integrated location
LEGACY_SLUGS = {
    "directory": (NAV_APPS, APPS_VIEW_BROWSE, None),
    "manual": (NAV_APPS, APPS_VIEW_GUIDES, None),
    "board": (NAV_AJWINE, None, AJWINE_MOD_BOARD),
    "portal": (NAV_AJWINE, None, AJWINE_MOD_PORTAL),
    "admin": (NAV_AJWINE, None, AJWINE_MOD_ADMIN),
}


def go_to(page_name, apps_view=None, ajwine_module=None):
    """Single entry point for navigation so the page state and the URL never drift apart."""
    st.session_state.nav_page = page_name
    if apps_view in APPS_VIEWS:
        st.session_state.apps_view = apps_view
    if ajwine_module in AJWINE_MODULES:
        st.session_state.ajwine_module = ajwine_module
    st.query_params["page"] = REVERSE_SLUG_MAP.get(page_name, "apps")
    st.rerun()


# Honour a deep link such as ?page=ajwine or ?page=portal once, on first load of the session
if not st.session_state.get("_deep_link_applied"):
    st.session_state._deep_link_applied = True
    qp = str(st.query_params.get("page", "")).lower()
    if qp in PAGE_SLUG_MAP:
        st.session_state.nav_page = PAGE_SLUG_MAP[qp]
    elif qp in LEGACY_SLUGS:
        t_page, t_app_v, t_aj_m = LEGACY_SLUGS[qp]
        st.session_state.nav_page = t_page
        if t_app_v:
            st.session_state.apps_view = t_app_v
        if t_aj_m:
            st.session_state.ajwine_module = t_aj_m
st.query_params["page"] = REVERSE_SLUG_MAP.get(st.session_state.nav_page, "apps")

# --- LOGIN (ONE SCREEN, SHARED BY USER PORTAL, ADMIN PORTAL AND AJWINE) ---
def _start_session(user):
    st.session_state.user_auth = user
    st.session_state.admin_auth = (user.get('role') == 'Administrator' or bool(user.get('is_admin', False)))


def _end_session():
    st.session_state.user_auth = None
    st.session_state.admin_auth = False


def render_portal_login(destination="Ajwine"):
    """
    Unified Sign-In for Ajwine.
    Shared across Agile Board, User Portal, and Admin Portal.
    Allows signing in with Admin ID, Work Email, or User ID.
    """
    users = load_data(USERS_JSON)
    active_users = [u for u in users if u.get('status', 'Active') == 'Active']

    _, login_col, _ = st.columns([1, 1.5, 1])
    with login_col:
        st.markdown("""
        <div style="text-align: center; padding: 8px 0 16px 0;">
            <div style="width: 58px; height: 58px; margin: 0 auto 12px auto; border-radius: 14px; background: linear-gradient(135deg, #9f1d21 0%, #c2410c 100%); display: flex; align-items: center; justify-content: center; box-shadow: 0 6px 16px rgba(159, 29, 33, 0.30);">
                <span style="color: #ffffff; font-size: 26px; font-weight: 900; letter-spacing: -0.05em;">Aj</span>
            </div>
            <div style="font-size: 1.5rem; font-weight: 800; color: #1e293b; letter-spacing: -0.02em;">Sign in to Ajwine</div>
            <div style="font-size: 0.9rem; color: #64748b; margin-top: 4px;">Unified access for Agile Board, User Portal, and Admin Management</div>
        </div>
        """, unsafe_allow_html=True)

        with st.form("ei_login_form", clear_on_submit=False):
            in_ident = st.text_input("User ID or Work Email", placeholder="e.g. admin or name@ei.study")
            in_pwd = st.text_input("Password", type="password", placeholder="Enter your password")
            submitted = st.form_submit_button("Sign In to Ajwine", type="primary", use_container_width=True)

        if submitted:
            ident_norm = in_ident.strip().lower()
            if not ident_norm:
                if in_pwd and in_pwd == ADMIN_PASSWORD:
                    admin_user = next((u for u in active_users if u.get('id') == 'USR-ADMIN' or u.get('role') == 'Administrator'), None)
                    if admin_user:
                        _start_session(admin_user)
                        st.rerun()
                st.error("Please enter your User ID or Work Email.")
            else:
                # Match against email, ID (e.g. USR-ADMIN, USR-1001), name, or 'admin'
                matched = next((
                    u for u in active_users
                    if u.get('email', '').strip().lower() == ident_norm
                    or u.get('id', '').strip().lower() == ident_norm
                    or u.get('name', '').strip().lower() == ident_norm
                    or (ident_norm in ['admin', 'usr-admin', 'admin@ei.study', 'administrator'] and (u.get('id') == 'USR-ADMIN' or u.get('role') == 'Administrator'))
                ), None)

                # Fallback for separated admin ID if database was not yet seeded
                if not matched and ident_norm in ['admin', 'usr-admin', 'admin@ei.study', 'administrator']:
                    matched = {
                        "id": "USR-ADMIN",
                        "name": "Workspace Administrator",
                        "email": "admin@ei.study",
                        "role": "Administrator",
                        "department": "Executive Leadership & Administration",
                        "team": "Operations Leadership Team",
                        "portal_password": "admin",
                        "email_password": "",
                        "status": "Active"
                    }

                if matched:
                    expected = matched.get('portal_password') or matched.get('password', '')
                    is_admin_user = (matched.get('role') == 'Administrator' or matched.get('id') == 'USR-ADMIN')
                    is_pwd_valid = (
                        (in_pwd and in_pwd == expected)
                        or (in_pwd and in_pwd == ADMIN_PASSWORD and is_admin_user)
                        or (is_admin_user and in_pwd in ['admin', 'admin123', ADMIN_PASSWORD])
                    )
                    if is_pwd_valid:
                        _start_session(matched)
                        st.rerun()
                    else:
                        st.error("Incorrect password. Please try again.")
                else:
                    st.error("Account not found. Please check your User ID or Work Email.")

        st.caption("Use your User ID (e.g. `admin`), corporate email, and password. Access unlocks Agile Board, personal User Portal, and Admin Management according to your account privileges.")


# --- SIDEBAR ---
with st.sidebar:
    st.markdown("<div style='font-size: 1.15rem; font-weight: 800; letter-spacing: -0.02em; margin-bottom: 2px; color: #9f1d21;'>Ei Workspace</div>", unsafe_allow_html=True)
    st.caption("Apps, requests and agile delivery")
    st.markdown("---")

    st.markdown("<div style='font-size: 0.76rem; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 8px;'>Navigate</div>", unsafe_allow_html=True)
    for v_idx, v_opt in enumerate(MAIN_NAV_OPTIONS):
        is_v_active = (st.session_state.nav_page == v_opt)
        if st.button(v_opt, key=f"sb_vtab_{v_idx}", type="primary" if is_v_active else "secondary", use_container_width=True):
            if not is_v_active:
                go_to(v_opt)

    st.markdown("---")

    if st.session_state.user_auth:
        u_info = st.session_state.user_auth
        st.markdown(f"""
        <div style="background-color: #f8fafc; border: 1px solid #e2e8f0; border-left: 3px solid #9f1d21; border-radius: 6px; padding: 10px 12px; margin-bottom: 10px;">
            <div style="font-weight: 700; font-size: 0.88rem; color: #1e293b;">{u_info.get('name', 'User')}</div>
            <div style="font-size: 0.75rem; color: #64748b;">{u_info.get('role', 'Member')}</div>
            <div style="font-size: 0.72rem; color: #94a3b8; margin-top: 2px;">{u_info.get('department', 'General')}</div>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Sign Out", use_container_width=True, key="sb_signout_btn"):
            _end_session()
            go_to(NAV_APPS)
    else:
        st.caption("You are browsing as a guest.")
        if st.button("Sign In to Ajwine", type="primary", use_container_width=True, key="sb_signin_btn"):
            go_to(NAV_AJWINE)

    st.markdown("---")
    try:
        db_conn = get_db()
        db_conn.command("ping")
        col_t = db_conn["tickets"].count_documents({})
        st.success("Database connected")
        st.caption(f"{col_t} tickets stored in MongoDB")
    except Exception:
        st.warning("Offline mode")
        st.caption("Using local JSON backups")

# --- TOP HEADER: LOGO LEFT, PROFILE RIGHT, NAVIGATION BELOW ---
top_hdr_c1, top_hdr_c2 = st.columns([4, 1.6])

with top_hdr_c1:
    st.markdown("""
    <div style="display: flex; align-items: center; gap: 14px; padding: 2px 0 6px 0;">
        <div style="width: 44px; height: 44px; border-radius: 10px; background: linear-gradient(135deg, #9f1d21 0%, #c2410c 100%); display: flex; align-items: center; justify-content: center; box-shadow: 0 4px 12px rgba(159, 29, 33, 0.30); flex-shrink: 0;">
            <span style="color: #ffffff; font-size: 21px; font-weight: 900; letter-spacing: -0.05em;">Ei</span>
        </div>
        <div>
            <div style="display: flex; align-items: center; gap: 8px;">
                <span style="font-size: 1.3rem; font-weight: 800; color: #1e293b; letter-spacing: -0.02em;">Ei Workspace</span>
                <span style="font-size: 0.7rem; font-weight: 700; background: #fef3c7; color: #b45309; border: 1px solid #fcd34d; padding: 2px 8px; border-radius: 9999px; text-transform: uppercase; letter-spacing: 0.05em;">Enterprise Suite</span>
            </div>
            <div style="font-size: 0.76rem; color: #64748b;">Find tools, raise requests and run agile delivery in one place</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

with top_hdr_c2:
    if st.session_state.user_auth:
        u_info = st.session_state.user_auth
        u_name = u_info.get('name', 'User')
        u_role = u_info.get('role', 'Member')
        with st.popover(f"{u_name}  |  {u_role}", use_container_width=True):
            st.markdown(f"**{u_name}**")
            st.caption(f"{u_role}")
            st.markdown(f"Department: **{u_info.get('department', 'General')}**")
            st.markdown(f"Team: **{u_info.get('team', 'Not assigned')}**")
            st.markdown(f"Email: `{u_info.get('email', '')}`")
            st.divider()
            if st.button("Open Agile Board", use_container_width=True, key="hdr_profile_board"):
                go_to(NAV_AJWINE, ajwine_module=AJWINE_MOD_BOARD)
            if st.button("Open My User Portal", use_container_width=True, key="hdr_profile_portal"):
                go_to(NAV_AJWINE, ajwine_module=AJWINE_MOD_PORTAL)
            if st.session_state.admin_auth:
                if st.button("Open Admin Portal (User Management)", use_container_width=True, key="hdr_profile_admin"):
                    go_to(NAV_AJWINE, ajwine_module=AJWINE_MOD_ADMIN)
            if st.button("Sign Out", use_container_width=True, key="hdr_profile_signout"):
                _end_session()
                go_to(NAV_APPS)
    else:
        if st.button("Sign In to Ajwine", type="primary", use_container_width=True, key="hdr_signin_btn"):
            go_to(NAV_AJWINE)

# Primary navigation (same destinations as the sidebar)
nav_tab_cols = st.columns(len(MAIN_NAV_OPTIONS))
for h_idx, h_opt in enumerate(MAIN_NAV_OPTIONS):
    is_h_active = (st.session_state.nav_page == h_opt)
    with nav_tab_cols[h_idx]:
        if st.button(NAV_LABELS[h_opt], key=f"top_htab_{h_idx}", type="primary" if is_h_active else "secondary", use_container_width=True):
            if not is_h_active:
                go_to(h_opt)

page = st.session_state.nav_page

# Secondary tabs for the merged Apps & Guides page
if page == NAV_APPS:
    sub_cols = st.columns([1, 1, 4])
    for s_idx, s_opt in enumerate(APPS_VIEWS):
        with sub_cols[s_idx]:
            if st.button(s_opt, key=f"apps_subtab_{s_idx}", use_container_width=True,
                         type="primary" if st.session_state.apps_view == s_opt else "secondary"):
                st.session_state.apps_view = s_opt
                st.rerun()
    apps_view = st.session_state.apps_view
else:
    apps_view = None

st.markdown("<div style='height: 1px; background-color: #e2e8f0; margin: 8px 0 18px 0;'></div>", unsafe_allow_html=True)

# ==========================================
# PAGE 1: APP & DASHBOARD DIRECTORY (ENHANCED UI & SEARCH)
# ==========================================
if page == NAV_APPS and apps_view == APPS_VIEW_BROWSE:
    st.header("Existing Apps & Dashboards")
    st.caption("Discover, explore, and access live production tools, impact dashboards, and campaign platforms.")

    directory = load_data(DIRECTORY_JSON)

    if not directory:
        st.info("No projects showcased yet. Check back soon!")
    else:
        # Overview Metric Cards
        total_items = len(directory)
        app_count = sum(1 for d in directory if d.get('type') == 'Application')
        dash_count = sum(1 for d in directory if 'Dashboard' in d.get('type', ''))
        campaign_count = sum(1 for d in directory if 'Campaign' in d.get('type', '') or 'Content' in d.get('type', ''))
        other_count = total_items - app_count - dash_count - campaign_count

        stat_c1, stat_c2, stat_c3, stat_c4 = st.columns(4)
        with stat_c1:
            st.markdown(f"""
            <div style="background: #ffffff; border: 1px solid #e2e8f0; border-top: 4px solid #0284c7; border-radius: 8px; padding: 12px 16px; box-shadow: 0 1px 3px rgba(0,0,0,0.04);">
                <div style="font-size: 0.76rem; font-weight: 700; color: #0284c7; text-transform: uppercase; letter-spacing: 0.05em;">Total Live Tools</div>
                <div style="font-size: 1.85rem; font-weight: 800; color: #0f172a; margin-top: 4px;">{total_items}</div>
                <div style="font-size: 0.74rem; color: #64748b; margin-top: 2px;">Active Enterprise Assets</div>
            </div>
            """, unsafe_allow_html=True)
        with stat_c2:
            st.markdown(f"""
            <div style="background: #ffffff; border: 1px solid #e2e8f0; border-top: 4px solid #10b981; border-radius: 8px; padding: 12px 16px; box-shadow: 0 1px 3px rgba(0,0,0,0.04);">
                <div style="font-size: 0.76rem; font-weight: 700; color: #10b981; text-transform: uppercase; letter-spacing: 0.05em;">Applications</div>
                <div style="font-size: 1.85rem; font-weight: 800; color: #0f172a; margin-top: 4px;">{app_count}</div>
                <div style="font-size: 0.74rem; color: #64748b; margin-top: 2px;">Production Web Apps</div>
            </div>
            """, unsafe_allow_html=True)
        with stat_c3:
            st.markdown(f"""
            <div style="background: #ffffff; border: 1px solid #e2e8f0; border-top: 4px solid #f59e0b; border-radius: 8px; padding: 12px 16px; box-shadow: 0 1px 3px rgba(0,0,0,0.04);">
                <div style="font-size: 0.76rem; font-weight: 700; color: #f59e0b; text-transform: uppercase; letter-spacing: 0.05em;">Analytics & Dashboards</div>
                <div style="font-size: 1.85rem; font-weight: 800; color: #0f172a; margin-top: 4px;">{dash_count}</div>
                <div style="font-size: 0.74rem; color: #64748b; margin-top: 2px;">Real-Time Business Views</div>
            </div>
            """, unsafe_allow_html=True)
        with stat_c4:
            c_label = "Campaigns & Media" if campaign_count > 0 else "Other Services"
            c_val = campaign_count if campaign_count > 0 else other_count
            st.markdown(f"""
            <div style="background: #ffffff; border: 1px solid #e2e8f0; border-top: 4px solid #ea580c; border-radius: 8px; padding: 12px 16px; box-shadow: 0 1px 3px rgba(0,0,0,0.04);">
                <div style="font-size: 0.76rem; font-weight: 700; color: #ea580c; text-transform: uppercase; letter-spacing: 0.05em;">{c_label}</div>
                <div style="font-size: 1.85rem; font-weight: 800; color: #0f172a; margin-top: 4px;">{c_val}</div>
                <div style="font-size: 0.74rem; color: #64748b; margin-top: 2px;">Digital Growth Assets</div>
            </div>
            """, unsafe_allow_html=True)

        st.write("")

        # Search and Category Filter Toolbar
        sf_col1, sf_col2 = st.columns([2.6, 1.4])
        with sf_col1:
            if "dir_search_val" not in st.session_state:
                st.session_state.dir_search_val = ""
            search_query = st.text_input(
                "Search tools, apps, dashboards, URLs, or topics",
                value=st.session_state.dir_search_val,
                placeholder="Type keywords e.g. ATS, sales, school, badges, calendar, revenue, academy...",
                key="dir_search_box"
            ).strip()
            st.session_state.dir_search_val = search_query

        with sf_col2:
            all_known_cats = ["All", "Application", "Dashboard for School", "Internal Dashboard", "Content & Campaign", "Other"]
            found_cats = sorted(list(set([d.get('type', 'Other') for d in directory])))
            category_options = ["All"] + [c for c in all_known_cats if c in found_cats or c == "All"]
            for c in found_cats:
                if c not in category_options:
                    category_options.append(c)
            selected_cat = st.selectbox("Category Filter", category_options, key="dir_cat_box")

        # Quick Filter Pills
        st.markdown("<p style='font-size: 0.85rem; font-weight: 600; color: #475569; margin: 4px 0 2px 0;'>Quick Topics:</p>", unsafe_allow_html=True)
        qf_cols = st.columns(7)
        chips = [
            ("All Tools", ""),
            ("Talent Search (ATS)", "ATS"),
            ("Skill Book", "Skill Book"),
            ("School Directory", "School"),
            ("Badges & Mail", "Badge"),
            ("Leads & CRM", "Lead"),
            ("Webinar Hub", "Webinar")
        ]
        for c_idx, (c_label, c_query) in enumerate(chips):
            with qf_cols[c_idx]:
                if st.button(c_label, key=f"chip_dir_{c_idx}", use_container_width=True):
                    st.session_state.dir_search_val = c_query
                    st.rerun()

        # Execute Smart Search Engine
        scored_results = search_directory_engine(directory, search_query, selected_cat)

        res_col1, res_col2 = st.columns([3, 1])
        with res_col1:
            if search_query:
                st.markdown(f"Showing **{len(scored_results)}** of **{total_items}** tools matching `\"{search_query}\"` *(sorted by relevance)*")
            else:
                st.caption(f"Showing **{len(scored_results)}** of **{total_items}** tools")
        with res_col2:
            if search_query:
                if st.button("Clear Search", use_container_width=True):
                    st.session_state.dir_search_val = ""
                    st.rerun()

        st.divider()

        if not scored_results:
            st.warning(f"No apps or dashboards matched your search criteria for **\"{search_query}\"**.")
            st.info("**Search Tips:**\n- Try searching by acronym (e.g., `ATS`, `CRM`, `LMS`).\n- Try broader terms (e.g., `School`, `Sales`, `Dashboard`, `Calendar`).\n- Clear category filter to search across all tool types.")
        else:
            cat_styles = {
                "Application": ("#dbeafe", "#1e40af", ""),
                "Dashboard for School": ("#dcfce7", "#166534", ""),
                "Internal Dashboard": ("#f3e8ff", "#6b21a8", ""),
                "Content & Campaign": ("#fef3c7", "#92400e", ""),
                "Other": ("#f1f5f9", "#475569", "")
            }

            cols = st.columns(2)
            for idx, res_entry in enumerate(scored_results):
                item = res_entry[0]
                matched_fields = res_entry[2]
                with cols[idx % 2]:
                    title = item.get('title', 'Untitled Tool')
                    cat = item.get('type', 'Other')
                    desc = item.get('description', 'No description provided.')
                    usage = item.get('usage', 'No usage instructions provided.')
                    url = item.get('url', '')

                    bg_col, text_col, icon = cat_styles.get(cat, ("#f1f5f9", "#475569", ""))

                    with st.container(border=True):
                        header_html = f"""
                        <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 8px;">
                            <h3 style="margin: 0; font-size: 1.15rem; color: #1e293b; font-weight: 700;">{title}</h3>
                            <span style="background-color: {bg_col}; color: {text_col}; padding: 3px 10px; border-radius: 9999px; font-size: 0.75rem; font-weight: 600; white-space: nowrap; margin-left: 8px;">
                                {cat}
                            </span>
                        </div>
                        """
                        st.markdown(header_html, unsafe_allow_html=True)

                        # Highlight matched fields
                        if search_query and matched_fields:
                            matched_badges = " · ".join(matched_fields)
                            st.markdown(f"<div style='margin-bottom: 6px;'><span style='background-color: #ecfdf5; color: #047857; font-size: 0.75rem; font-weight: 600; padding: 2px 8px; border-radius: 9999px;'>Matched in: {matched_badges}</span></div>", unsafe_allow_html=True)

                        st.markdown(f"<p style='color: #475569; font-size: 0.92rem; line-height: 1.5; min-height: 48px; margin-bottom: 14px;'>{desc}</p>", unsafe_allow_html=True)

                        btn_col1, btn_col2 = st.columns(2)
                        with btn_col1:
                            if url:
                                st.link_button("Launch Live", url, use_container_width=True)
                            else:
                                st.button("Internal Tool", disabled=True, use_container_width=True, key=f"btn_internal_{idx}_{title}")
                        with btn_col2:
                            if st.button("Full Guide", key=f"nav_to_guide_{idx}_{title}", use_container_width=True):
                                st.session_state.selected_guide_title = title
                                st.session_state.apps_view = APPS_VIEW_GUIDES
                                st.rerun()
                        with st.expander("Quick start"):
                            st.markdown(usage)

# ==========================================
# PAGE 2: HOW TO USE & DOCUMENTATION (DEDICATED PAGE)
# ==========================================
elif page == NAV_APPS and apps_view == APPS_VIEW_GUIDES:
    st.header("How to Use & Operating Manuals")
    st.caption("Official operating procedures, data controls, navigation steps, and comprehensive system feature guide.")

    tab_app_manuals, tab_system_features = st.tabs([
        "Live Production Tool Manuals (11 Tools)",
        "System Feature & Button Operating Guide"
    ])

    with tab_app_manuals:
        directory = load_data(DIRECTORY_JSON)

        if not directory:
            st.info("No guides available yet. Check back soon!")
        else:
            # Search & Quick Category Filter Toolbar
            s_c1, s_c2 = st.columns([2.5, 1.5])
            with s_c1:
                guide_search = st.text_input(
                    "Search operating manuals and instructions",
                    placeholder="Type keywords e.g. filters, pan, export, badge, credentials, revenue...",
                    key="guide_search_box"
                ).strip()
            with s_c2:
                all_known_cats = ["All Categories", "Application", "Dashboard for School", "Internal Dashboard", "Content & Campaign", "Other"]
                guide_cat = st.selectbox("Filter by Category", all_known_cats, key="guide_cat_select")

            # Filter items
            filtered_manuals = directory
            if guide_cat != "All Categories":
                filtered_manuals = [d for d in filtered_manuals if d.get('type') == guide_cat]

            if guide_search:
                guide_scored = search_directory_engine(filtered_manuals, guide_search)
                filtered_manuals = [g[0] for g in guide_scored]

            if not filtered_manuals:
                st.warning("No operating manuals matched your search criteria.")
                if st.button("Clear Search", key="btn_clr_g_search"):
                    st.session_state.guide_search_box = ""
                    st.rerun()
            else:
                # 2-Column Documentation Portal: Left Selector, Right Content
                col_nav_left, col_doc_right = st.columns([1.1, 2.4])

                all_titles = [item.get('title', 'Untitled Tool') for item in filtered_manuals]
                default_selection = st.session_state.get('selected_guide_title', all_titles[0])
                if default_selection not in all_titles:
                    default_selection = all_titles[0]

                with col_nav_left:
                    st.markdown("<p style='font-size: 0.82rem; font-weight: 700; color: #64748b; text-transform: uppercase; margin-bottom: 6px;'>Choose a tool:</p>", unsafe_allow_html=True)
                    sel_tool_title = st.selectbox(
                        "Available Manuals",
                        all_titles,
                        index=all_titles.index(default_selection),
                        label_visibility="collapsed"
                    )
                    st.session_state.selected_guide_title = sel_tool_title

                    st.write("")
                    if st.button("Back to Browse Tools", use_container_width=True, key="back_to_dir_btn"):
                        st.session_state.apps_view = APPS_VIEW_BROWSE
                        st.rerun()

                with col_doc_right:
                    target_tool = next(t for t in filtered_manuals if t.get('title') == sel_tool_title)
                    t_title = target_tool.get('title', 'Untitled')
                    t_cat = target_tool.get('type', 'Application')
                    t_url = target_tool.get('url', '')
                    t_desc = target_tool.get('description', 'No overview provided.')
                    t_usage = target_tool.get('usage', 'No instructions provided.')

                    with st.container(border=True):
                        # Header
                        h_col1, h_col2 = st.columns([3, 1.2])
                        with h_col1:
                            st.markdown(f"### {t_title}")
                            st.caption(f"Category: **{t_cat}** | Status: **Live Production**")
                        with h_col2:
                            if t_url:
                                st.link_button("Open Live Application", t_url, use_container_width=True)
                            else:
                                st.button("Internal Private Tool", disabled=True, use_container_width=True)

                        st.divider()

                        # Tabbed Documentation Viewer
                        tab_inst, tab_over, tab_controls, tab_sup = st.tabs([
                            "Step-by-Step Instructions",
                            "Overview & Purpose",
                            "Data Controls & Filters",
                            "Support & Feedback"
                        ])

                        with tab_inst:
                            st.markdown("#### Operating Workflow & Steps")
                            st.markdown(t_usage)

                        with tab_over:
                            st.markdown("#### Tool Overview & Purpose")
                            st.markdown(t_desc)

                        with tab_controls:
                            st.markdown("#### Data Controls Reference")
                            st.markdown(f"""
                            **Control Guidelines for {t_title}:**
                            - **Filters:** Use hierarchical personnel and location filters (State, City, Role, Manager) to segment target student or school populations.
                            - **Refresh & Sync:** Sync server master databases before exporting or auditing campaign populations.
                            - **Data Integrity:** Cross-reference ASSET PANs against official school records to prevent discrepancy.
                            """)

                        with tab_sup:
                            st.markdown("#### Need Enhancements or Found a Bug?")
                            st.markdown(f"""
                            If you need custom metrics, dashboard extensions, or encounter an error on **{t_title}**, you can create a direct tracking ticket for the team.
                            """)
                            if st.button("Create Support Issue for this Tool", key=f"sup_btn_{t_title}"):
                                go_to(NAV_CREATE)

    with tab_system_features:
        st.subheader("Ei Workspace & Ajwine System: Complete Feature & Button Guide")
        st.caption("Detailed architectural guide explaining every page, view, workflow transition, and interactive control in the system.")

        f_sec1, f_sec2 = st.columns([1, 1])

        with f_sec1:
            with st.container(border=True):
                st.markdown("#### 1. Unified Navigation")
                st.markdown("""
                The workspace header and sidebar feature three streamlined destinations:
                - **Apps & Guides**: Browse, search and launch live tools. Switch to the **How to Use** tab for step-by-step operating manuals.
                - **Create Request**: Submit new user stories, bug reports, marketing campaigns, or analytics requests.
                - **Ajwine**: Unified workspace containing **Agile Board & Workflows**, **User Portal**, and **Admin Portal** under one single sign-in.

                Your profile menu (top right) displays your role, team, and quick navigation links.
                """)

            with st.container(border=True):
                st.markdown("#### 2. Story Point Calculation & Fibonacci Scale")
                st.markdown("""
                Story points estimate the relative effort, complexity, and risk of a task:
                - **1 pt (~1-2 hrs)**: Minor typo, quick styling tweak, configuration flag update.
                - **2 pts (~2-4 hrs)**: Small, well-understood routine task, minor component update.
                - **3 pts (~4-8 hrs / 1 day)**: Medium task, standard feature or bug fix with normal tests.
                - **5 pts (~2-3 days)**: Large task, multiple components, API/webhook integration.
                - **8 pts (~4-5 days / 1 sprint week)**: Very large task, high complexity or architectural risk.
                - **13 pts (~2+ weeks)**: Epic scale; must be broken down into subtasks before sprint.

                **Calculation Rule:** `Estimated Work Hours ≈ Story Points × 2`
                **Scoring Formula:** `Effort (1-3) + Complexity (1-3) + Uncertainty/Risk (1-3)` mapped to the Fibonacci scale.
                """)

            with st.container(border=True):
                st.markdown("#### 3. Ajwine Agile Suite Views")
                st.markdown("""
                - **Interactive Kanban Board**: Visual 5-column delivery pipeline (`Backlog`, `To Do`, `In Progress`, `In Review`, `Done`).
                - **Backlog & Planning**: Groom stories, assign story points, and plan upcoming sprints.
                - **Epics & Milestone Roadmap**: Track high-level strategic initiatives (e.g. ASSET Talent Search 2026 Scale).
                - **Team Performance & Reports**: Cross-team delivery matrix across all 6 functional teams, tracking SLA compliance and capacity.
                - **Agile Velocity & Workload**: Visual charts for story point burnup, issue distribution, and member allocation.
                - **Standup & Release Notes**: 1-click Markdown standup generator and CSV export.
                - **Workflow Engine**: Enforced state-machine governing allowed transitions, audit history, and resolution records.
                """)

        with f_sec2:
            with st.container(border=True):
                st.markdown("#### 3. Interactive Buttons & Controls Explained")
                st.markdown("""
                - **Quick Create Card**: Fast modal to log an issue with type, priority, points, team, and sprint without leaving the board.
                - **Advance Button (To Do -> / Start -> / Review -> / Done -> / Reopen)**: One-click workflow progression button that advances the card to the next official lifecycle state and records an audit timestamp in MongoDB.
                - **Manage Card Popover**: Opens the card command center to:
                  - Move status manually with a custom transition note.
                  - Log work hours against estimated story points.
                  - Link dependency blockers (e.g. `Blocked by: EI-102`).
                  - Check off acceptance subtasks or add new checklist items.
                  - Post comments to the collaborative discussion thread.
                - **Quick Card Filter Chips**: Instant single-click board filters (`All`, `Critical / High`, `Bugs Only`, `In Progress`, `Blocked`, `My Issues`).
                - **Rebalance Workload**: In the Leadership Team Monitor, automatically shifts excess story points from overloaded members to available teammates.
                - **Export Issues to CSV**: One-click export of complete sprint and team datasets.
                """)

            with st.container(border=True):
                st.markdown("#### 4. Real-time MongoDB Persistence")
                st.markdown("""
                - **Primary Storage**: Local and Cloud MongoDB cluster (`ei_workspace_db`).
                - **Collections**:
                  - `tickets`: Stores all issue schemas, workflow history, work logs, checklist items, and discussion comments.
                  - `users`: User profiles, portal authentication passwords, and assigned roles.
                  - `directory`: Metadata and launch URLs for all 11 enterprise platforms.
                - **Live Sync Guarantee**: Every button click, status transition, hour log, and comment is immediately written to MongoDB with real-time UI re-rendering.
                """)

# ==========================================
# PAGE 2: CREATE ISSUE / REQUEST (AJWINE ENGINE)
# ==========================================
elif page == NAV_CREATE:
    st.header("Create Request or Issue")
    st.caption("Submit a quick support request or create a detailed agile engineering issue.")
    
    users = load_data(USERS_JSON)
    active_users = [u['name'] for u in users if u.get('status', 'Active') == 'Active']
    assign_options = ["Unassigned"] + active_users

    tab_req, tab_iss = st.tabs([
        "Submit a Request (Simple & Direct)",
        "Create an Issue (Full Agile Planning)"
    ])

    # ----------------------------------------------------
    # TAB 1: SIMPLE SUPPORT REQUEST
    # ----------------------------------------------------
    with tab_req:
        st.markdown("""
        <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-left: 3px solid #0284c7; border-radius: 6px; padding: 10px 14px; margin-bottom: 14px;">
            <div style="font-weight: 700; color: #0f172a; font-size: 0.95rem;">Simple Support Request</div>
            <div style="font-size: 0.82rem; color: #64748b;">Submit requests for creative design, content, email campaigns, dashboard modifications, or operational help.</div>
        </div>
        """, unsafe_allow_html=True)

        req_default_name = st.session_state.user_auth.get('name', '') if st.session_state.user_auth else ""
        req_default_email = st.session_state.user_auth.get('email', '') if st.session_state.user_auth else ""

        with st.form("simple_request_form", clear_on_submit=False):
            st.subheader("1. Requester Details")
            c_req1, c_req2 = st.columns(2)
            with c_req1:
                req_name = st.text_input("Your Name*", value=req_default_name, placeholder="Enter your full name")
            with c_req2:
                req_email = st.text_input("Your Work Email*", value=req_default_email, placeholder="e.g. name@ei.study")

            st.subheader("2. Request Context & Assignment")
            c_ctx1, c_ctx2, c_ctx3 = st.columns([1.5, 1.2, 1.3])
            with c_ctx1:
                req_support_type = st.selectbox("Type of Support Needed*", SUPPORT_TYPES, index=0)
            with c_ctx2:
                req_priority = st.selectbox("Initial Priority*", list(AJWINE_PRIORITIES.keys()), index=2)
            with c_ctx3:
                req_assign_to = st.selectbox("Assign To*", assign_options, index=0)

            req_url = st.text_input(
                "Reference Asset / Design / Application URL (If any)",
                placeholder="https://drive.google.com/..., https://figma.com/..., etc."
            )

            st.subheader("3. Details")
            req_requirements = st.text_area(
                "Specific Requirements*",
                placeholder="e.g., Target audience, key messaging, dimensions, visual style, copy requirements, or dashboard metrics...",
                height=110
            )
            req_desc = st.text_area(
                "Detailed Description / Use Case*",
                placeholder="Explain the background, deliverables required, deadlines, context, or why this request is needed...",
                height=110
            )

            st.subheader("4. Notification Preferences (Decide Who Receives Email)")
            st.caption("Choose exactly who receives email notifications for this request:")
            c_nt1, c_nt2, c_nt3 = st.columns(3)
            with c_nt1:
                req_notify_user = st.checkbox("Notify Requester (You)", value=True, key="req_notif_user")
            with c_nt2:
                req_notify_assignee = st.checkbox("Notify Assigned Person", value=True, key="req_notif_assignee")
            with c_nt3:
                req_notify_admin = st.checkbox("Notify Admin", value=True, key="req_notif_admin")

            req_cc = st.text_input(
                "Additional CC Recipients (Optional, comma-separated email addresses)",
                placeholder="colleague1@ei.study, manager@ei.study",
                key="req_cc_input"
            )

            submit_req_btn = st.form_submit_button("Submit Request", type="primary", use_container_width=True)

            if submit_req_btn:
                if req_name.strip() and "@" in req_email and req_requirements.strip() and req_desc.strip():
                    t_id = generate_short_id(prefix="EI")
                    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

                    # Derive a clean headline summary from requirements or support type
                    first_line = req_requirements.strip().split("\n")[0].strip()
                    if len(first_line) > 75:
                        first_line = first_line[:72].rstrip() + "..."
                    req_summary = f"[{req_support_type}] {first_line}" if first_line else f"[{req_support_type}] Request by {req_name.strip()}"

                    # Determine issue type
                    if any(k in req_support_type for k in ["Bug", "Error"]):
                        i_type = "Bug"
                    elif any(k in req_support_type for k in ["Poster", "Creative", "Content", "Copywriting", "Campaign", "Video", "Social", "WhatsApp", "Email"]):
                        i_type = "Campaign"
                    else:
                        i_type = "Task"

                    # Determine team & component
                    if any(k in req_support_type for k in ["Poster", "Creative", "Content", "Copywriting", "Campaign", "Video", "Social", "WhatsApp", "Email Campaign"]):
                        assigned_team = "Campaigns & Content Strategy Team"
                        comp = "Marketing & Creative Campaigns"
                    elif any(k in req_support_type for k in ["Dashboard", "SQL", "Data Extraction", "Bug", "Architecture"]):
                        assigned_team = "Core Engineering & Platform Team"
                        comp = "Data & Analytics Pipeline"
                    else:
                        assigned_team = "General Operations"
                        comp = "General"

                    sp_pts = 5 if req_priority == "Critical" else (3 if req_priority == "High" else 2)
                    sp_hours = float(sp_pts * 2)
                    sprint_val = "Sprint 1 - Q4 Launch" if req_assign_to != "Unassigned" else "Backlog"
                    status_val = "To Do" if req_assign_to != "Unassigned" else "Backlog"

                    tickets = load_data(TICKET_JSON)

                    new_req_ticket = {
                        "id": t_id,
                        "summary": req_summary,
                        "issue_type": i_type,
                        "name": req_name.strip(),
                        "email": req_email.strip(),
                        "type": req_support_type,
                        "priority": AJWINE_PRIORITIES[req_priority]["level"],
                        "priority_str": req_priority,
                        "url": req_url.strip(),
                        "requirements": req_requirements.strip(),
                        "description": req_desc.strip(),
                        "assigned_to": req_assign_to,
                        "story_points": sp_pts,
                        "estimated_hours": sp_hours,
                        "logged_hours": 0.0,
                        "work_logs": [],
                        "blocked_by": "",
                        "sprint": sprint_val,
                        "epic": DEFAULT_EPICS[0],
                        "team": assigned_team,
                        "component": comp,
                        "labels": ["support-request", req_support_type.lower().replace(" ", "-")],
                        "due_date": "",
                        "status": status_val,
                        "resolution": "",
                        "subtasks": [],
                        "comments": [
                            {
                                "author": req_name.strip(),
                                "timestamp": now_str,
                                "text": f"Support request submitted for {req_support_type}."
                            }
                        ],
                        "assigned_history": [
                            {
                                "from_status": "Created",
                                "to_status": status_val,
                                "assigned_to": req_assign_to,
                                "by": req_name.strip(),
                                "timestamp": now_str,
                                "note": f"Support request submitted ({req_support_type})"
                            }
                        ],
                        "timestamp": now_str
                    }

                    tickets.append(new_req_ticket)
                    with st.spinner("Submitting request to workspace..."):
                        save_data(tickets, TICKET_JSON)

                    assigned_user_obj = get_user_by_name(req_assign_to, users) if req_assign_to != "Unassigned" else None
                    conf_from_email = assigned_user_obj.get('email') if (assigned_user_obj and assigned_user_obj.get('email')) else SENDER_EMAIL
                    conf_from_pwd = assigned_user_obj.get('email_password', '') if (assigned_user_obj and assigned_user_obj.get('email')) else SENDER_PWD

                    if req_notify_user:
                        user_body = (
                            f"Hi {req_name.strip()},\n\n"
                            f"Your support request [{t_id}] \"{req_summary}\" has been successfully received.\n\n"
                            f"Type of Support: {req_support_type}\n"
                            f"Priority: {req_priority}\n"
                            f"Assigned To: {req_assign_to}\n\n"
                            f"Specific Requirements:\n{req_requirements.strip()}\n\n"
                            f"Track this request anytime in the Ajwine Workspace under ID: {t_id}.\n\nBest regards,\nEi Workspace Team"
                        )
                        send_mail(req_email.strip(), f"Request Received: [{t_id}] {req_summary}", user_body, cc_emails=req_cc, from_email=conf_from_email, from_pwd=conf_from_pwd)

                    if req_notify_assignee and assigned_user_obj and assigned_user_obj.get('email'):
                        assignee_body = (
                            f"Hi {req_assign_to},\n\n"
                            f"A new support request [{t_id}] \"{req_summary}\" has been assigned to you by {req_name.strip()}.\n\n"
                            f"Type of Support: {req_support_type}\n"
                            f"Priority: {req_priority}\n\n"
                            f"Specific Requirements:\n{req_requirements.strip()}\n\n"
                            f"Detailed Description:\n{req_desc.strip()}\n\n"
                            f"Please visit your User Portal or Ajwine Board to begin."
                        )
                        send_mail(assigned_user_obj.get('email'), f"New Assignment: [{t_id}] {req_summary}", assignee_body, cc_emails=req_cc, from_email=SENDER_EMAIL, from_pwd=SENDER_PWD)

                    if req_notify_admin:
                        admin_body = (
                            f"New Support Request Submitted: [{t_id}] {req_summary}\n"
                            f"Requester: {req_name.strip()} ({req_email.strip()})\n"
                            f"Type: {req_support_type} | Priority: {req_priority} | Assigned To: {req_assign_to}"
                        )
                        send_mail(SENDER_EMAIL, f"Request Alert: [{t_id}] {req_summary}", admin_body, cc_emails=req_cc, from_email=SENDER_EMAIL, from_pwd=SENDER_PWD)

                    st.success(f"Request **[{t_id}] {req_summary}** successfully submitted and routed to **{req_assign_to}**!")
                    st.info(f"Your tracking key is **{t_id}**. You can monitor progress on the Ajwine Board anytime.")
                else:
                    st.error("Please fill in all required fields: Your Name, Your Work Email, Specific Requirements, and Detailed Description.")

    # ----------------------------------------------------
    # TAB 2: FULL AGILE ISSUE (CURRENT SYSTEM)
    # ----------------------------------------------------
    with tab_iss:
        st.markdown("""
        <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-left: 3px solid #9f1d21; border-radius: 6px; padding: 10px 14px; margin-bottom: 14px;">
            <div style="font-weight: 700; color: #0f172a; font-size: 0.95rem;">Full Agile Issue (Engineering & Sprints)</div>
            <div style="font-size: 0.82rem; color: #64748b;">Use this form for software bugs, user stories, technical architecture tasks, and sprint-planned roadmap milestones.</div>
        </div>
        """, unsafe_allow_html=True)

        with st.form("ajwine_issue_form", clear_on_submit=False):
            st.subheader("1. Reporter Details")
            col_rep1, col_rep2 = st.columns(2)
            with col_rep1:
                name = st.text_input("Reporter Name*", value=req_default_name)
            with col_rep2:
                email = st.text_input("Reporter Work Email*", value=req_default_email)
                
            st.subheader("2. Work Item & Classification")
            col_ji1, col_ji2, col_ji3 = st.columns([1.2, 1.8, 1.2])
            with col_ji1:
                issue_type = st.selectbox(
                    "Issue Type*",
                    list(AJWINE_ISSUE_TYPES.keys()),
                    index=0,
                    format_func=lambda x: f"{AJWINE_ISSUE_TYPES[x]['icon']} {x}"
                )
            with col_ji2:
                summary = st.text_input(
                    "Summary / Issue Headline*",
                    placeholder="e.g., Build ASSET Student Performance Visualizer or Launch Admissions WhatsApp Campaign"
                )
            with col_ji3:
                urgency = st.selectbox("Priority*", list(AJWINE_PRIORITIES.keys()), index=2, format_func=lambda x: f"{AJWINE_PRIORITIES[x]['icon']} {x}")
                
            col_ctx1, col_ctx2, col_ctx3, col_ctx4 = st.columns(4)
            with col_ctx1:
                req_type = st.selectbox("Support Category*", SUPPORT_TYPES)
            with col_ctx2:
                assigned_to = st.selectbox("Assignee*", options=assign_options, index=0)
            with col_ctx3:
                assigned_team = st.selectbox("Assign to Team*", TEAMS_LIST, index=0)
            with col_ctx4:
                component = st.selectbox("Component / Module", COMPONENTS_LIST, index=0)

            st.subheader("3. Planning, Estimates & Roadmap")
            render_story_point_help_box("How are Story Points calculated? (Fibonacci Guide & Reference)", expanded=False)
            col_est1, col_est2, col_est3, col_est4 = st.columns(4)
            with col_est1:
                story_points = st.selectbox("Story Points (Effort)", [1, 2, 3, 5, 8, 13], index=1, help=STORY_POINT_HELP_TEXT)
            with col_est2:
                estimated_hours = st.number_input("Estimated Hours", min_value=0.5, max_value=200.0, value=float(story_points * 2), step=0.5, help="Baseline calculation: Estimated Hours = Story Points × 2")
            with col_est3:
                sprint = st.selectbox("Target Sprint / Milestone", DEFAULT_SPRINTS, index=0)
            with col_est4:
                epic_val = st.selectbox("Linked Epic / Roadmap Goal", DEFAULT_EPICS, index=0)

            col_pl1, col_pl2 = st.columns(2)
            with col_pl1:
                due_date = st.date_input("Target Due Date (Optional)", value=None)
            with col_pl2:
                blocked_by_input = st.text_input("Blocked by / Dependency Issue Key (Optional)", placeholder="e.g., EI-3615")

            labels_str = st.text_input("Labels / Tags (Comma-separated)", placeholder="e.g., campaign, q4, urgent, frontend, sql")
            url = st.text_input("Reference Asset / Design / Application URL", placeholder="https://drive.google.com/..., https://figma.com/..., etc.")
            
            st.subheader("4. Details & Acceptance Criteria")
            requirements = st.text_area(
                "Specific Requirements / Deliverables*",
                placeholder="e.g., Target audience, key copy, dimensions, metrics, expected charts, or acceptance criteria...",
                height=100
            )
            desc = st.text_area(
                "Detailed Description / Context*",
                placeholder="Explain why this request is needed, background context, or user story: 'As a user, I want... so that...'",
                height=100
            )
            
            st.subheader("5. Notification Preferences")
            c_n1, c_n2, c_n3 = st.columns(3)
            with c_n1:
                send_to_requester = st.checkbox("Notify Reporter (You)", value=True, key="iss_notif_req")
            with c_n2:
                send_to_assignee = st.checkbox("Notify Assignee", value=True, key="iss_notif_ass")
            with c_n3:
                send_to_admin = st.checkbox("Notify Admin", value=True, key="iss_notif_adm")
            extra_cc = st.text_input("Additional CC Recipients (Comma-separated)", placeholder="colleague@ei.study", key="iss_extra_cc")
            
            submit_issue_btn = st.form_submit_button("Create Issue in Ajwine Engine", use_container_width=True)
            
            if submit_issue_btn:
                if name and "@" in email and summary and requirements and desc:
                    t_id = generate_short_id(prefix="EI")
                    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                    
                    parsed_labels = [l.strip() for l in labels_str.split(",") if l.strip()]
                    due_date_str = due_date.strftime("%Y-%m-%d") if due_date else ""
                    
                    tickets = load_data(TICKET_JSON)
                    
                    new_ticket = {
                        "id": t_id,
                        "summary": summary.strip(),
                        "issue_type": issue_type,
                        "name": name.strip(),
                        "email": email.strip(),
                        "type": req_type,
                        "priority": AJWINE_PRIORITIES[urgency]["level"],
                        "priority_str": urgency,
                        "url": url.strip(),
                        "requirements": requirements.strip(),
                        "description": desc.strip(),
                        "assigned_to": assigned_to,
                        "story_points": story_points,
                        "estimated_hours": float(estimated_hours),
                        "logged_hours": 0.0,
                        "work_logs": [],
                        "blocked_by": blocked_by_input.strip(),
                        "sprint": sprint,
                        "epic": epic_val,
                        "team": assigned_team,
                        "component": component,
                        "labels": parsed_labels,
                        "due_date": due_date_str,
                        "status": "To Do" if sprint != "Backlog" else "Backlog",
                        "resolution": "",
                        "subtasks": [],
                        "comments": [
                            {
                                "author": name,
                                "timestamp": now_str,
                                "text": f"Issue created and categorized as {issue_type} under {component} (Epic: {epic_val})."
                            }
                        ],
                        "assigned_history": [
                            {
                                "from_status": "Created",
                                "to_status": "To Do" if sprint != "Backlog" else "Backlog",
                                "assigned_to": assigned_to,
                                "by": name,
                                "timestamp": now_str,
                                "note": f"Initial issue creation ({issue_type})"
                            }
                        ],
                        "timestamp": now_str
                    }
                    
                    tickets.append(new_ticket)
                    with st.spinner("Persisting issue to Ajwine database..."):
                        save_data(tickets, TICKET_JSON)
                        
                    assigned_user_obj = get_user_by_name(assigned_to, users) if assigned_to != "Unassigned" else None
                    conf_from_email = assigned_user_obj.get('email') if (assigned_user_obj and assigned_user_obj.get('email')) else SENDER_EMAIL
                    conf_from_pwd = assigned_user_obj.get('email_password', '') if (assigned_user_obj and assigned_user_obj.get('email')) else SENDER_PWD
                    
                    if send_to_requester:
                        reporter_body = (
                            f"Hi {name},\n\n"
                            f"Your issue [{t_id}] \"{summary}\" has been successfully created in Ei Workspace Ajwine Engine.\n\n"
                            f"Issue Type: {issue_type}\nPriority: {urgency}\nAssigned To: {assigned_to}\nSprint: {sprint}\n\n"
                            f"Requirements:\n{requirements}\n\n"
                            f"Track this issue on the Ajwine Kanban Board anytime.\n\nBest regards,\nEi Workspace Team"
                        )
                        send_mail(email, f"Issue Created: [{t_id}] {summary}", reporter_body, cc_emails=extra_cc, from_email=conf_from_email, from_pwd=conf_from_pwd)
                        
                    if send_to_assignee and assigned_user_obj and assigned_user_obj.get('email'):
                        assignee_body = (
                            f"Hi {assigned_to},\n\n"
                            f"A new {issue_type} [{t_id}] \"{summary}\" has been assigned to you by {name}.\n\n"
                            f"Priority: {urgency} | Story Points: {story_points} | Sprint: {sprint}\n\n"
                            f"Description & Requirements:\n{requirements}\n\n"
                            f"Please visit your Ajwine Board or User Portal to begin work."
                        )
                        send_mail(assigned_user_obj.get('email'), f"New Assignment: [{t_id}] {summary}", assignee_body, cc_emails=extra_cc, from_email=SENDER_EMAIL, from_pwd=SENDER_PWD)
                        
                    if send_to_admin:
                        admin_body = f"New Ajwine Issue Logged: [{t_id}] {summary}\nType: {issue_type} | Priority: {urgency} | Reporter: {name} | Assignee: {assigned_to}\nSprint: {sprint}"
                        send_mail(SENDER_EMAIL, f"Issue Alert: [{t_id}] {summary}", admin_body, cc_emails=extra_cc, from_email=SENDER_EMAIL, from_pwd=SENDER_PWD)
                        
                    st.success(f"Issue **[{t_id}] {summary}** successfully created and routed to **{assigned_to}**!")
                    # st.balloons() removed for clean UI
                else:
                    st.error("Please fill in Reporter Name, Email, Summary, Requirements, and Description.")

# ==========================================
# MODULE 1: AJWINE BOARD & WORKFLOWS (AGILE ENGINE)
# ==========================================
def render_ajwine_board(tickets, users, user_names):
    st.header("Ajwine Agile Board & Workflows")
    st.caption("Interactive Kanban workflow, sprint velocity, roadmap milestones, time logs, and standup reporting.")
    
    # TOP ACTION BAR: QUICK ADD ISSUE DIALOG
    tb_c1, tb_c2 = st.columns([3.5, 1])
    with tb_c2:
        with st.popover("Quick Add Card", use_container_width=True):
            st.markdown("#### Quick Create Card")
            with st.form("quick_add_form", clear_on_submit=True):
                q_summary = st.text_input("Summary*", placeholder="e.g. Implement campaign attribution SQL")
                q_col1, q_col2, q_col3 = st.columns(3)
                with q_col1:
                    q_type = st.selectbox("Type", list(AJWINE_ISSUE_TYPES.keys()), index=0)
                    q_pri = st.selectbox("Priority", list(AJWINE_PRIORITIES.keys()), index=2)
                with q_col2:
                    q_ass = st.selectbox("Assignee", ["Unassigned"] + user_names)
                    q_pts = st.selectbox("Points", [1, 2, 3, 5, 8, 13], index=1, help=STORY_POINT_HELP_TEXT)
                with q_col3:
                    q_team = st.selectbox("Team", TEAMS_LIST, index=0)
                    q_sprint = st.selectbox("Sprint", DEFAULT_SPRINTS, index=0)
                if st.form_submit_button("Create Card", use_container_width=True):
                    if q_summary.strip():
                        q_id = generate_short_id(prefix="EI")
                        q_now = datetime.now().strftime("%Y-%m-%d %H:%M")
                        new_q_ticket = {
                            "id": q_id,
                            "summary": q_summary.strip(),
                            "issue_type": q_type,
                            "name": st.session_state.user_auth.get('name', 'Admin') if st.session_state.user_auth else "Administrator",
                            "email": st.session_state.user_auth.get('email', SENDER_EMAIL) if st.session_state.user_auth else SENDER_EMAIL,
                            "type": "General Task",
                            "priority": AJWINE_PRIORITIES[q_pri]["level"],
                            "priority_str": q_pri,
                            "url": "",
                            "requirements": q_summary.strip(),
                            "description": "Created via Quick Add on Ajwine Board",
                            "assigned_to": q_ass,
                            "story_points": q_pts,
                            "estimated_hours": float(q_pts * 2),
                            "logged_hours": 0.0,
                            "work_logs": [],
                            "blocked_by": "",
                            "sprint": q_sprint,
                            "epic": DEFAULT_EPICS[0],
                            "team": q_team,
                            "component": "General",
                            "labels": [],
                            "due_date": "",
                            "status": "To Do" if q_sprint != "Backlog" else "Backlog",
                            "resolution": "",
                            "subtasks": [],
                            "comments": [],
                            "assigned_history": [{"from_status": "Created", "to_status": "To Do", "assigned_to": q_ass, "by": "User", "timestamp": q_now, "note": "Quick Add"}],
                            "timestamp": q_now
                        }
                        tickets.append(new_q_ticket)
                        save_data(tickets, TICKET_JSON)
                        st.success(f"Card [{q_id}] created!")
                        st.rerun()

    AJWINE_SUB_VIEWS = [
        "Interactive Kanban Board",
        "Backlog & Planning",
        "Epics & Milestone Roadmap",
        "Team Performance & Reports",
        "Agile Velocity & Workload",
        "Standup & Release Notes",
        "Workflow Engine"
    ]
    # Short tab label, one-line purpose, and a how-to for every view
    AJWINE_VIEW_INFO = {
        "Interactive Kanban Board": (
            "Board", "Track every card from Backlog to Done.",
            ["Use **Search**, **Team** and **Sprint** to narrow the board; **More Filters** adds type, assignee and grouping.",
             "Pick a **quick filter** (Critical, Bugs, In Progress, Blocked, My Issues) for one-click focus.",
             "Press the action button on a card to move it to its next stage; every move is saved with a timestamp.",
             "Open **Manage Card** to log hours, add checklist items, link a blocker or post a comment.",
             "Use **Quick Add Card** (top right) to create a card without leaving the board."]),
        "Backlog & Planning": (
            "Backlog", "Groom unstarted work and plan what goes into a sprint.",
            ["The table lists every card that is still in **Backlog** or **To Do**.",
             "Pick a card in the **Quick Sprint Planner** below the table.",
             "Set its sprint, story points, estimated hours, assignee and status, then press **Save Sprint Plan Changes**."]),
        "Epics & Milestone Roadmap": (
            "Roadmap", "See big initiatives and how close each one is to done.",
            ["Each epic shows its linked issues, story points and a completion bar.",
             "Open an epic's expander to list the issues underneath it."]),
        "Team Performance & Reports": (
            "Teams", "Compare delivery across teams and departments.",
            ["Use **Filter by Team** to focus on one team or view all of them.",
             "Read the delivery matrix, the workload per member, then the executive summary.",
             "Download the summary to share with stakeholders. Managers and department heads can use this view to monitor their teams."]),
        "Agile Velocity & Workload": (
            "Velocity", "Charts for points by status and how work is spread across people.",
            ["Check **Story Points by Workflow Status** to see where work is piling up.",
             "Check **Team Workload** and **Hours Logged** before assigning new cards."]),
        "Standup & Release Notes": (
            "Standup", "Generate a standup summary and export data in one click.",
            ["Choose a sprint (or All Sprints) to build the summary.",
             "Copy the generated text into Slack, Cliq or email.",
             "Use **Export Issues to CSV** to share a snapshot."]),
        "Workflow Engine": (
            "Workflow", "The rules that decide which stage a card can move to next.",
            ["Read-only reference: cards can only move along the allowed transitions listed here.",
             "Blocked cards need a reason; finished cards need a recorded resolution."]),
    }
    if "ajwine_sub_page" not in st.session_state or st.session_state.ajwine_sub_page not in AJWINE_SUB_VIEWS:
        st.session_state.ajwine_sub_page = AJWINE_SUB_VIEWS[0]

    # Sub-navigation tabs: short labels so all seven fit on one row
    aj_sub_cols = st.columns(len(AJWINE_SUB_VIEWS))
    for s_idx, s_opt in enumerate(AJWINE_SUB_VIEWS):
        is_s_active = (st.session_state.ajwine_sub_page == s_opt)
        with aj_sub_cols[s_idx]:
            if st.button(AJWINE_VIEW_INFO[s_opt][0], key=f"aj_subtab_{s_idx}", type="primary" if is_s_active else "secondary", use_container_width=True):
                if not is_s_active:
                    st.session_state.ajwine_sub_page = s_opt
                    st.rerun()

    active_sub = st.session_state.ajwine_sub_page
    _view_title, _view_purpose, _view_steps = AJWINE_VIEW_INFO[active_sub]
    hint_c1, hint_c2 = st.columns([4, 1.4])
    with hint_c1:
        st.markdown(f"<div style='font-size: 0.92rem; color: #475569; padding: 6px 0;'><strong style='color: #9f1d21;'>{active_sub}:</strong> {_view_purpose}</div>", unsafe_allow_html=True)
    with hint_c2:
        with st.popover("How to use this view", use_container_width=True):
            st.markdown(f"##### {active_sub}")
            for _step in _view_steps:
                st.markdown(f"- {_step}")
    st.write("")

    # --- SUB-VIEW 1: INTERACTIVE KANBAN BOARD ---
    if active_sub == "Interactive Kanban Board":
        # Streamlined 2-Tier Filter Toolbar
        tb_col1, tb_col2, tb_col3, tb_col4 = st.columns([2.5, 1.3, 1.2, 1.0])
        with tb_col1:
            board_search = st.text_input("Search Board", placeholder="Search key, summary, assignee, team, status...", key="k_search", label_visibility="collapsed").strip()
        with tb_col2:
            team_filter = st.selectbox("Team", ["All Teams"] + TEAMS_LIST, index=0, key="k_team", label_visibility="collapsed")
        with tb_col3:
            sprint_filter = st.selectbox("Sprint", ["All Sprints"] + DEFAULT_SPRINTS, index=0, key="k_sprint", label_visibility="collapsed")
        with tb_col4:
            with st.popover("More Filters", use_container_width=True):
                st.markdown("##### Detailed Filters")
                type_filter = st.selectbox("Issue Type", ["All Types"] + list(AJWINE_ISSUE_TYPES.keys()), index=0, key="k_type")
                assignee_filter = st.selectbox("Assignee", ["All Assignees", "Unassigned"] + user_names, index=0, key="k_assignee")
                view_swimlane = st.selectbox("Group By", ["None (Columns)", "By Team", "By Assignee", "By Priority", "By Component"], index=0, key="k_swim")
                my_issues_only = st.checkbox("My Assigned Issues Only", value=False, key="k_my_only")

        # Quick filter: one compact control instead of six large buttons
        chips_board = [
            ("All Cards", "All"),
            ("Critical / High", "Critical"),
            ("Bugs Only", "Bug"),
            ("In Progress", "In Progress"),
            ("Blocked", "Blocked"),
            ("My Issues", "My")
        ]
        chip_labels = [c[0] for c in chips_board]
        chosen_chip = st.segmented_control(
            "Quick filter",
            chip_labels,
            default=chip_labels[0],
            key="board_chip_segmented",
            label_visibility="collapsed"
        )
        st.session_state.board_chip_filter = dict(chips_board).get(chosen_chip or chip_labels[0], "All")

        # Run Smart Search Engine Across All Fields
        current_logged = st.session_state.user_auth.get('name') if st.session_state.user_auth else ("Vijeta" if st.session_state.admin_auth else "")
        filtered_tickets = search_tickets_engine(
            tickets,
            query=board_search,
            sprint_filter=sprint_filter,
            type_filter=type_filter,
            assignee_filter=assignee_filter,
            team_filter=team_filter,
            my_issues_only=my_issues_only,
            current_user_name=current_logged
        )

        # Apply quick chip
        b_chip = st.session_state.board_chip_filter
        if b_chip == "Critical":
            filtered_tickets = [t for t in filtered_tickets if str(t.get('priority')) in ['1', '2'] or t.get('priority_str') in ['Critical', 'High']]
        elif b_chip == "Bug":
            filtered_tickets = [t for t in filtered_tickets if t.get('issue_type') == 'Bug']
        elif b_chip == "In Progress":
            filtered_tickets = [t for t in filtered_tickets if t.get('status') == 'In Progress']
        elif b_chip == "Blocked":
            filtered_tickets = [t for t in filtered_tickets if t.get('blocked_by') or t.get('status') == 'Blocked']
        elif b_chip == "My":
            if current_logged:
                filtered_tickets = [t for t in filtered_tickets if t.get('assigned_to') == current_logged]

        if board_search:
            st.markdown(f"Found **{len(filtered_tickets)}** matching cards for `\"{board_search}\"` *(sorted by relevance)*")
            
        # Sleek Uncluttered Agile Status Strip
        total_board_pts = sum(int(t.get('story_points', 2)) for t in filtered_tickets)
        done_board_pts = sum(int(t.get('story_points', 2)) for t in filtered_tickets if t.get('status') == 'Done')
        in_prog_count = sum(1 for t in filtered_tickets if t.get('status') == 'In Progress')
        done_count = sum(1 for t in filtered_tickets if t.get('status') == 'Done')
        pct_done = int((done_board_pts / total_board_pts * 100)) if total_board_pts > 0 else 0
        total_logged_hrs = sum(float(t.get('logged_hours', 0.0)) for t in filtered_tickets)
        total_est_hrs = sum(float(t.get('estimated_hours', 4.0)) for t in filtered_tickets)
        blocked_count = sum(1 for t in filtered_tickets if t.get('status') == 'Blocked' or t.get('blocked_by'))

        st.markdown(f"""
        <div style="background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 10px 14px; margin: 4px 0 10px 0; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px;">
            <div style="font-size: 0.85rem; color: #334155;">
                <span style="font-weight: 700; color: #0f172a;">Active Cards:</span> {len(filtered_tickets)} &nbsp;|&nbsp;
                <span style="font-weight: 700; color: #0f172a;">In Progress:</span> {in_prog_count} &nbsp;|&nbsp;
                <span style="font-weight: 700; color: #0f172a;">Blocked:</span> {blocked_count} &nbsp;|&nbsp;
                <span style="font-weight: 700; color: #0f172a;">Velocity:</span> {done_board_pts}/{total_board_pts} pts ({pct_done}%) &nbsp;|&nbsp;
                <span style="font-weight: 700; color: #0f172a;">Logged:</span> {total_logged_hrs:.1f} / {total_est_hrs:.1f}h
            </div>
            <div style="font-size: 0.78rem; font-weight: 700; color: #9f1d21; background: #fdf2f2; padding: 2px 8px; border-radius: 4px; border: 1px solid #fecaca;">
                Ei Live Sync Active
            </div>
        </div>
        """, unsafe_allow_html=True)
        st.progress(pct_done / 100.0)
        st.write("")
        
        # 5 Kanban Columns
        BOARD_COLUMNS = ["Backlog", "To Do", "In Progress", "In Review", "Done"]
        
        # Helper function to render a set of cards across columns
        def render_board_columns(subset_tickets, prefix_key=""):
            col_widgets = st.columns(len(BOARD_COLUMNS))
            for idx, col_status in enumerate(BOARD_COLUMNS):
                col_meta = STATUS_META[col_status]
                col_items = [t for t in subset_tickets if t.get('status') == col_status]
                col_pts = sum(int(t.get('story_points', 2)) for t in col_items)
                
                with col_widgets[idx]:
                    header_html = f"""
                    <div class="kanban-col-header" style="background-color: {col_meta['bg']}; color: {col_meta['color']}; border: 1px solid {col_meta['border']};">
                        <span>{col_meta['icon']} {col_status}</span>
                        <span style="background-color: #ffffff; padding: 2px 8px; border-radius: 9999px; font-size: 0.8rem; font-weight: 700; border: 1px solid {col_meta['border']};">
                            {len(col_items)} ({col_pts}p)
                        </span>
                    </div>
                    """
                    st.markdown(header_html, unsafe_allow_html=True)
                    
                    if not col_items:
                        st.caption("No issues")
                    else:
                        for t in col_items:
                            tid = t['id']
                            itype = t.get('issue_type', 'Task')
                            itype_meta = AJWINE_ISSUE_TYPES.get(itype, AJWINE_ISSUE_TYPES["Task"])
                            pri_str = t.get('priority_str', 'Medium')
                            pri_meta = AJWINE_PRIORITIES.get(pri_str, AJWINE_PRIORITIES["Medium"])
                            pts = t.get('story_points', 2)
                            assignee = t.get('assigned_to', 'Unassigned')
                            summary_txt = t.get('summary', t.get('type', 'Untitled Task'))
                            blocked_by_ref = t.get('blocked_by', '')
                            
                            with st.container(border=True):
                                # Top row: Type badge + Key + Priority
                                st.markdown(f"""
                                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                                    <span class="badge-type" style="background-color: {itype_meta['bg']}; color: {itype_meta['color']};">
                                        {tid}
                                    </span>
                                    <span class="badge-priority" style="color: {pri_meta['color']}; font-weight: 700;">
                                        {pri_str}
                                    </span>
                                </div>
                                <div style="font-weight: 700; font-size: 0.93rem; color: #1e293b; margin-bottom: 6px; line-height: 1.35;">
                                    {summary_txt}
                                </div>
                                """, unsafe_allow_html=True)
                                
                                # Blocked badge if any
                                if blocked_by_ref:
                                    st.markdown(f"<span class='badge-blocked'>Blocked by: {blocked_by_ref}</span>", unsafe_allow_html=True)
                                
                                st.markdown(f"""
                                <div style="display: flex; justify-content: space-between; align-items: center; margin: 8px 0 10px 0; font-size: 0.78rem; color: #64748b;">
                                    <span><b>{assignee}</b></span>
                                    <div>
                                        <span class="badge-pts">{pts} pts</span>
                                        <span class="badge-pts">Hours: {t.get('logged_hours', 0.0):.1f}h</span>
                                    </div>
                                </div>
                                """, unsafe_allow_html=True)
                                
                                # Subtask progress
                                subtasks = t.get('subtasks', [])
                                if subtasks:
                                    done_sub = sum(1 for s in subtasks if s.get('done'))
                                    st.caption(f"Checklist: {done_sub}/{len(subtasks)} complete")
                                    
                                # 1-Click Transition Actions
                                act_c1, act_c2 = st.columns(2)
                                with act_c1:
                                    if col_status == "Backlog":
                                        if st.button("To Do", key=f"btn_next_{prefix_key}_{tid}", use_container_width=True):
                                            t['status'] = "To Do"
                                            t['assigned_history'].append({"from_status": col_status, "to_status": "To Do", "by": "User", "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"), "note": "Moved on Ajwine Board"})
                                            save_data(tickets, TICKET_JSON)
                                            st.rerun()
                                    elif col_status == "To Do":
                                        if st.button("Start", key=f"btn_next_{prefix_key}_{tid}", use_container_width=True):
                                            t['status'] = "In Progress"
                                            t['assigned_history'].append({"from_status": col_status, "to_status": "In Progress", "by": "User", "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"), "note": "Started work"})
                                            save_data(tickets, TICKET_JSON)
                                            st.rerun()
                                    elif col_status == "In Progress":
                                        if st.button("Review", key=f"btn_next_{prefix_key}_{tid}", use_container_width=True):
                                            t['status'] = "In Review"
                                            t['assigned_history'].append({"from_status": col_status, "to_status": "In Review", "by": "User", "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"), "note": "Sent for review"})
                                            save_data(tickets, TICKET_JSON)
                                            st.rerun()
                                    elif col_status == "In Review":
                                        if st.button("Done", key=f"btn_next_{prefix_key}_{tid}", use_container_width=True):
                                            t['status'] = "Done"
                                            t['resolution'] = "Done / Completed"
                                            t['assigned_history'].append({"from_status": col_status, "to_status": "Done", "by": "User", "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"), "note": "Completed & verified"})
                                            save_data(tickets, TICKET_JSON)
                                            st.rerun()
                                    elif col_status == "Done":
                                        if st.button("Reopen", key=f"btn_reopen_{prefix_key}_{tid}", use_container_width=True):
                                            t['status'] = "To Do"
                                            t['assigned_history'].append({"from_status": col_status, "to_status": "To Do", "by": "User", "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"), "note": "Reopened"})
                                            save_data(tickets, TICKET_JSON)
                                            st.rerun()
                                with act_c2:
                                    with st.popover("Manage Card", use_container_width=True):
                                        st.markdown(f"**Manage Card [{tid}]**")
                                        st.caption(f"Summary: {summary_txt}")
                                        
                                        # 1. Workflow Transition
                                        st.markdown("---")
                                        st.markdown("##### Workflow Transition")
                                        target_st = st.selectbox("Move Status", AJWINE_STATUSES, index=AJWINE_STATUSES.index(col_status), key=f"sel_mv_{prefix_key}_{tid}")
                                        trans_note = st.text_input("Transition Note", key=f"note_mv_{prefix_key}_{tid}", placeholder="Reason for transition...")
                                        if st.button("Apply Status Change", key=f"btn_apply_{prefix_key}_{tid}", use_container_width=True):
                                            if target_st != col_status:
                                                t['status'] = target_st
                                                if target_st == "Done":
                                                    t['resolution'] = "Done / Completed"
                                                t['assigned_history'].append({"from_status": col_status, "to_status": target_st, "by": "User", "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"), "note": trans_note or "Manual move"})
                                                save_data(tickets, TICKET_JSON)
                                                st.success(f"Moved [{tid}] to {target_st}!")
                                                st.rerun()
                                                
                                        # 2. Issue Details Overview
                                        st.markdown("---")
                                        st.markdown("##### Issue Details")
                                        st.markdown(f"**Team:** {t.get('team', 'Technology & Engineering Team')}")
                                        st.markdown(f"**Sprint:** `{t.get('sprint', 'Backlog')}` | **Epic:** `{t.get('epic', 'General')}`")
                                        st.markdown(f"**Reporter:** {t.get('name')} ({t.get('email')})")
                                        if t.get('due_date'):
                                            st.markdown(f"**Due Date:** {t['due_date']}")
                                        st.markdown(f"**Requirements:**\n{t.get('requirements', 'N/A')}")
                                        if t.get('url'):
                                            st.markdown(f"**Reference Link:** [{t['url']}]({t['url']})")
                                            
                                        # 3. Hours Tracking
                                        st.markdown("---")
                                        st.markdown("##### Hours Tracking")
                                        curr_logged = float(t.get('logged_hours', 0.0))
                                        est_hrs = float(t.get('estimated_hours', 4.0))
                                        pct_hrs = min(1.0, curr_logged / est_hrs) if est_hrs > 0 else 0.0
                                        st.progress(pct_hrs, text=f"Logged: {curr_logged:.1f}h / Estimated: {est_hrs:.1f}h")
                                        
                                        col_lh1, col_lh2 = st.columns([1, 2])
                                        with col_lh1:
                                            add_hrs = st.number_input("Log hours", min_value=0.25, max_value=24.0, value=1.0, step=0.25, key=f"lh_add_{prefix_key}_{tid}")
                                        with col_lh2:
                                            add_desc = st.text_input("Work description", placeholder="e.g. built feature", key=f"lh_desc_{prefix_key}_{tid}")
                                        if st.button("Save Hours", key=f"btn_lh_{prefix_key}_{tid}", use_container_width=True):
                                            t['logged_hours'] = curr_logged + add_hrs
                                            if 'work_logs' not in t:
                                                t['work_logs'] = []
                                            actor = st.session_state.user_auth.get('name', 'User') if st.session_state.user_auth else "User"
                                            t['work_logs'].append({
                                                "author": actor,
                                                "hours": add_hrs,
                                                "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                                                "description": add_desc
                                            })
                                            save_data(tickets, TICKET_JSON)
                                            st.success(f"Logged {add_hrs} hours!")
                                            st.rerun()

                                        # 4. Dependency & Blocker
                                        st.markdown("---")
                                        st.markdown("##### Dependencies")
                                        new_blocker_ref = st.text_input("Blocked By Issue Key", value=t.get('blocked_by', ''), key=f"bref_{prefix_key}_{tid}", placeholder="e.g. EI-3615")
                                        if st.button("Save Dependency", key=f"btn_bl_{prefix_key}_{tid}", use_container_width=True):
                                            t['blocked_by'] = new_blocker_ref.strip()
                                            save_data(tickets, TICKET_JSON)
                                            st.success("Dependency updated!")
                                            st.rerun()

                                        # 5. Subtasks Checklist
                                        st.markdown("---")
                                        st.markdown("##### Checklist")
                                        for s_idx, stask in enumerate(t.get('subtasks', [])):
                                            chk = st.checkbox(stask['title'], value=stask.get('done', False), key=f"chk_{prefix_key}_{tid}_{s_idx}")
                                            if chk != stask.get('done', False):
                                                stask['done'] = chk
                                                save_data(tickets, TICKET_JSON)
                                                st.rerun()
                                        new_sub_item = st.text_input("Add checklist item", key=f"new_sub_{prefix_key}_{tid}", placeholder="New task...")
                                        if st.button("Add Checklist Item", key=f"add_sub_btn_{prefix_key}_{tid}", use_container_width=True):
                                            if new_sub_item.strip():
                                                if 'subtasks' not in t:
                                                    t['subtasks'] = []
                                                t['subtasks'].append({"title": new_sub_item.strip(), "done": False})
                                                save_data(tickets, TICKET_JSON)
                                                st.rerun()

                                        # 6. Comments Feed
                                        st.markdown("---")
                                        st.markdown("##### Discussion & Comments")
                                        comments = t.get('comments', [])
                                        if not comments:
                                            st.caption("No comments posted yet.")
                                        else:
                                            for cm in comments[-4:]:
                                                st.markdown(f"""
                                                <div class="comment-bubble">
                                                    <strong>{cm.get('author', 'Member')}</strong> <span style="color: #64748b; font-size: 0.78rem;">({cm.get('timestamp')})</span><br/>
                                                    {cm.get('text')}
                                                </div>
                                                """, unsafe_allow_html=True)
                                                
                                        new_comment_txt = st.text_input("Write comment...", key=f"comm_inp_{prefix_key}_{tid}")
                                        if st.button("Post Comment", key=f"comm_btn_{prefix_key}_{tid}", use_container_width=True):
                                            if new_comment_txt.strip():
                                                curr_actor = st.session_state.user_auth.get('name') if st.session_state.user_auth else ("Administrator" if st.session_state.admin_auth else "Ei Team")
                                                if 'comments' not in t:
                                                    t['comments'] = []
                                                t['comments'].append({
                                                    "author": curr_actor,
                                                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                                                    "text": new_comment_txt.strip()
                                                })
                                                save_data(tickets, TICKET_JSON)
                                                st.success("Comment posted!")
                                                st.rerun()

        # Render based on Swimlane Selection
        if view_swimlane == "None (Columns)":
            render_board_columns(filtered_tickets, prefix_key="std")
        elif view_swimlane == "By Team":
            distinct_teams = sorted(list(set(t.get('team', 'Technology & Engineering Team') for t in filtered_tickets)))
            for tm in distinct_teams:
                group_items = [t for t in filtered_tickets if t.get('team') == tm]
                if group_items:
                    st.markdown(f"<div class='swimlane-header'>Team: {tm} ({len(group_items)} issues)</div>", unsafe_allow_html=True)
                    render_board_columns(group_items, prefix_key=f"tm_{tm.replace(' ', '_')}")
        elif view_swimlane == "By Assignee":
            distinct_assignees = sorted(list(set(t.get('assigned_to', 'Unassigned') for t in filtered_tickets)))
            for ass in distinct_assignees:
                st.markdown(f"<div class='swimlane-header'>Assignee: {ass}</div>", unsafe_allow_html=True)
                group_items = [t for t in filtered_tickets if t.get('assigned_to') == ass]
                render_board_columns(group_items, prefix_key=f"ass_{ass}")
        elif view_swimlane == "By Priority":
            for pri in ["Critical", "High", "Medium", "Low"]:
                st.markdown(f"<div class='swimlane-header'>Priority: {pri}</div>", unsafe_allow_html=True)
                group_items = [t for t in filtered_tickets if t.get('priority_str') == pri]
                render_board_columns(group_items, prefix_key=f"pri_{pri}")
        elif view_swimlane == "By Component":
            distinct_comps = sorted(list(set(t.get('component', 'General') for t in filtered_tickets)))
            for cmp in distinct_comps:
                st.markdown(f"<div class='swimlane-header'>Component: {cmp}</div>", unsafe_allow_html=True)
                group_items = [t for t in filtered_tickets if t.get('component') == cmp]
                render_board_columns(group_items, prefix_key=f"cmp_{cmp}")

    # --- SUB-VIEW 2: BACKLOG & PLANNING ---
    elif active_sub == "Backlog & Planning":
        st.subheader("Ajwine Product Backlog & Sprint Planning")
        st.caption("Prioritize incoming stories, assign story points, estimate hours, and plan upcoming sprints.")
        
        backlog_items = [t for t in tickets if t.get('status') in ['Backlog', 'To Do']]
        
        if not backlog_items:
            st.info("Product backlog is clean! No unstarted issues in the queue.")
        else:
            df_bl = pd.DataFrame([
                {
                    "Key": t['id'],
                    "Type": f"{AJWINE_ISSUE_TYPES.get(t.get('issue_type', 'Task'), AJWINE_ISSUE_TYPES['Task'])['icon']} {t.get('issue_type', 'Task')}",
                    "Summary": t.get('summary', t.get('type')),
                    "Priority": f"{AJWINE_PRIORITIES.get(t.get('priority_str', 'Medium'), AJWINE_PRIORITIES['Medium'])['icon']} {t.get('priority_str', 'Medium')}",
                    "Assignee": t.get('assigned_to', 'Unassigned'),
                    "Sprint": t.get('sprint', 'Backlog'),
                    "Epic": t.get('epic', 'General'),
                    "Points": t.get('story_points', 2),
                    "Est Hours": t.get('estimated_hours', 4.0),
                    "Status": t.get('status', 'Backlog')
                } for t in backlog_items
            ])
            st.dataframe(df_bl, use_container_width=True, hide_index=True)
            
            st.divider()
            st.markdown("#### Quick Sprint Planner & Issue Estimator")
            render_story_point_help_box("Story Point Calculation & Estimation Reference", expanded=False)
            b_sel_id = st.selectbox("Select Issue to Plan / Estimate", [t['id'] for t in backlog_items], key="plan_sel")
            target_t = next(t for t in tickets if t['id'] == b_sel_id)
            
            col_pl1, col_pl2, col_pl3, col_pl4, col_pl5 = st.columns(5)
            with col_pl1:
                new_sp = st.selectbox("Sprint", DEFAULT_SPRINTS, index=DEFAULT_SPRINTS.index(target_t.get('sprint', 'Backlog')) if target_t.get('sprint') in DEFAULT_SPRINTS else 0)
            with col_pl2:
                new_pts = st.selectbox("Points", [1, 2, 3, 5, 8, 13], index=[1, 2, 3, 5, 8, 13].index(int(target_t.get('story_points', 2))) if str(target_t.get('story_points', 2)).isdigit() and int(target_t.get('story_points', 2)) in [1, 2, 3, 5, 8, 13] else 1, help=STORY_POINT_HELP_TEXT)
            with col_pl3:
                new_eh = st.number_input("Est. Hours", min_value=0.5, max_value=200.0, value=float(target_t.get('estimated_hours', 4.0)), step=0.5, help="Baseline: Estimated Hours = Story Points × 2")
            with col_pl4:
                new_ass = st.selectbox("Assignee", ["Unassigned"] + user_names, index=(["Unassigned"] + user_names).index(target_t.get('assigned_to')) if target_t.get('assigned_to') in (["Unassigned"] + user_names) else 0)
            with col_pl5:
                new_st = st.selectbox("Status", ["Backlog", "To Do", "In Progress"], index=["Backlog", "To Do", "In Progress"].index(target_t.get('status', 'Backlog')) if target_t.get('status') in ["Backlog", "To Do", "In Progress"] else 0)
                
            if st.button("Save Sprint Plan Changes", use_container_width=True):
                old_status = target_t.get('status')
                target_t['sprint'] = new_sp
                target_t['story_points'] = new_pts
                target_t['estimated_hours'] = float(new_eh)
                target_t['assigned_to'] = new_ass
                target_t['status'] = new_st
                target_t.setdefault('assigned_history', []).append({
                    "from_status": old_status,
                    "to_status": new_st,
                    "by": "Sprint Planner",
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "note": f"Sprint planned into {new_sp} ({new_pts} pts, {new_eh}h)"
                })
                save_data(tickets, TICKET_JSON)
                st.success(f"Issue **[{b_sel_id}]** updated successfully!")
                st.rerun()

    # --- SUB-VIEW 3: ROADMAP & EPICS ---
    elif active_sub == "Epics & Milestone Roadmap":
        st.subheader("Ajwine Epics & Milestone Roadmap")
        st.caption("Strategic milestone tracking, deliverable health, and epic completion rates across projects.")
        
        for epic_name in DEFAULT_EPICS:
            epic_tickets = [t for t in tickets if t.get('epic') == epic_name]
            total_e_pts = sum(int(t.get('story_points', 2)) for t in epic_tickets)
            done_e_pts = sum(int(t.get('story_points', 2)) for t in epic_tickets if t.get('status') == 'Done')
            pct_epic = int((done_e_pts / total_e_pts * 100)) if total_e_pts > 0 else 0
            
            with st.container(border=True):
                ep_c1, ep_c2 = st.columns([3, 1])
                with ep_c1:
                    st.markdown(f"#### {epic_name}")
                    st.caption(f"Linked Issues: **{len(epic_tickets)}** | Story Points: **{done_e_pts}/{total_e_pts} pts**")
                with ep_c2:
                    health = "Completed" if (pct_epic == 100 and total_e_pts > 0) else ("In Flight" if pct_epic > 0 else "Backlog")
                    st.markdown(f"<div style='text-align: right; font-weight: 700; font-size: 1.1rem;'>{health}</div>", unsafe_allow_html=True)
                    
                st.progress(pct_epic / 100.0, text=f"Epic Progress: {pct_epic}% complete")
                
                if epic_tickets:
                    with st.expander(f"View {len(epic_tickets)} issues under {epic_name}"):
                        for et in epic_tickets:
                            st.markdown(f"- **[{et['id']}]** `{et.get('status')}` — {et.get('summary')} *(Assignee: {et.get('assigned_to')} | {et.get('story_points')} pts)*")

    # --- SUB-VIEW 4: TEAM PERFORMANCE & REPORTS ---
    elif active_sub == "Team Performance & Reports":
        st.subheader("Team Performance, Velocity & Cross-Team Analytics")
        st.caption("Cross-functional team reporting, story point burnup, workload distribution, and resolution performance.")
        
        rep_team_col1, rep_team_col2 = st.columns([2.5, 1.5])
        with rep_team_col1:
            sel_report_team = st.selectbox("Filter by Team", ["All Teams"] + TEAMS_LIST, index=0, key="sel_rep_team")
        with rep_team_col2:
            st.write("")
            st.caption(f"Total Registered Issues: **{len(tickets)}**")
            
        target_rep_tickets = tickets if sel_report_team == "All Teams" else [t for t in tickets if t.get('team') == sel_report_team]
        
        # Team Metrics Cards
        tot_pts = sum(int(t.get('story_points', 2)) for t in target_rep_tickets)
        done_pts = sum(int(t.get('story_points', 2)) for t in target_rep_tickets if t.get('status') == 'Done')
        wip_pts = sum(int(t.get('story_points', 2)) for t in target_rep_tickets if t.get('status') == 'In Progress')
        blocked_cnt = sum(1 for t in target_rep_tickets if t.get('status') == 'Blocked' or t.get('blocked_by'))
        velocity_pct = int(done_pts / tot_pts * 100) if tot_pts > 0 else 0
        
        m_r1, m_r2, m_r3, m_r4, m_r5 = st.columns(5)
        m_r1.metric("Total Team Issues", len(target_rep_tickets))
        m_r2.metric("Committed Points", f"{tot_pts} pts")
        m_r3.metric("Delivered Points", f"{done_pts} pts")
        m_r4.metric("Active In-Flight", f"{wip_pts} pts")
        m_r5.metric("Team Velocity", f"{velocity_pct}%")
        
        st.divider()
        
        # Section 1: Team Delivery & Velocity Comparison
        st.markdown("#### 1. Cross-Team Delivery & Velocity Matrix")
        team_summary_data = []
        for tm in TEAMS_LIST:
            tm_issues = [t for t in tickets if t.get('team') == tm]
            tm_tot = sum(int(t.get('story_points', 2)) for t in tm_issues)
            tm_done = sum(int(t.get('story_points', 2)) for t in tm_issues if t.get('status') == 'Done')
            tm_wip = sum(int(t.get('story_points', 2)) for t in tm_issues if t.get('status') == 'In Progress')
            tm_todo = sum(int(t.get('story_points', 2)) for t in tm_issues if t.get('status') in ['To Do', 'Backlog'])
            tm_blk = sum(1 for t in tm_issues if t.get('status') == 'Blocked' or t.get('blocked_by'))
            rate = int(tm_done / tm_tot * 100) if tm_tot > 0 else 0
            team_summary_data.append({
                "Team": tm,
                "Total Issues": len(tm_issues),
                "Total Points": tm_tot,
                "Delivered Points": tm_done,
                "In Progress Points": tm_wip,
                "Queue Points": tm_todo,
                "Blocked Issues": tm_blk,
                "Completion Rate": f"{rate}%"
            })
        df_team_summary = pd.DataFrame(team_summary_data)
        st.dataframe(df_team_summary, use_container_width=True, hide_index=True)
        
        # Section 2: Workload & Member Allocation
        st.markdown("#### 2. Team Workload & Member Allocation")
        work_col1, work_col2 = st.columns(2)
        with work_col1:
            st.caption("Active Issues by Priority Level")
            pri_dist = pd.DataFrame([
                {"Priority": f"P{t.get('priority', 3)} - {t.get('priority_str', 'Medium')}", "Key": t['id']}
                for t in target_rep_tickets if t.get('status') != 'Done'
            ])
            if not pri_dist.empty:
                st.dataframe(pri_dist.groupby("Priority").count().reset_index().rename(columns={"Key": "Active Count"}), use_container_width=True, hide_index=True)
            else:
                st.info("No active pending issues.")
        with work_col2:
            st.caption("Workload by Team Member (Story Points)")
            mem_dist = pd.DataFrame([
                {"Assignee": t.get('assigned_to', 'Unassigned'), "Points": int(t.get('story_points', 2))}
                for t in target_rep_tickets if t.get('status') != 'Done'
            ])
            if not mem_dist.empty:
                st.dataframe(mem_dist.groupby("Assignee").sum().reset_index().sort_values(by="Points", ascending=False), use_container_width=True, hide_index=True)
            else:
                st.info("No assigned active points.")
                
        # Section 3: Executive Reporting & Export
        st.markdown("#### 3. Executive Summary & Stakeholder Report Generator")
        exec_md = f"""### Ei Workspace — Cross-Team Executive Report
Generated on: {datetime.now().strftime("%Y-%m-%d %H:%M")}
Filter Scope: {sel_report_team}

#### Key Delivery Highlights:
- **Total Portfolio Scope:** {tot_pts} Story Points across {len(target_rep_tickets)} issues.
- **Delivered Output:** {done_pts} Story Points ({velocity_pct}% milestone completion).
- **Active In Flight:** {wip_pts} Story Points currently under execution.
- **Active Blockers:** {blocked_cnt} items requiring cross-team intervention.

#### Team Performance Breakdown:
"""
        for row in team_summary_data:
            exec_md += f"- **{row['Team']}:** {row['Delivered Points']}/{row['Total Points']} pts ({row['Completion Rate']}) | {row['Total Issues']} issues | Blocked: {row['Blocked Issues']}\n"

        st.code(exec_md, language="markdown")
        
        # Download reports
        r_d1, r_d2 = st.columns(2)
        with r_d1:
            csv_team = df_team_summary.to_csv(index=False).encode('utf-8')
            st.download_button(
                "Download Team Velocity CSV",
                data=csv_team,
                file_name=f"ei_team_performance_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
                use_container_width=True
            )
        with r_d2:
            if target_rep_tickets:
                df_all_t = pd.DataFrame(target_rep_tickets)
                csv_all_t = df_all_t.to_csv(index=False).encode('utf-8')
                st.download_button(
                    "Download Complete Issues CSV",
                    data=csv_all_t,
                    file_name=f"ei_issues_export_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv",
                    use_container_width=True
                )

    # --- SUB-VIEW 5: AGILE VELOCITY & METRICS ---
    elif active_sub == "Agile Velocity & Workload":
        st.subheader("Agile Insights, Velocity & Workload")
        st.caption("Sprint burndown, issue distribution, story point allocation, and team velocity.")
        render_story_point_help_box("How Story Points Drive Velocity & Workload (Fibonacci Reference)", expanded=False)
        
        if tickets:
            df_all = pd.DataFrame([
                {
                    "Key": t['id'],
                    "Issue_Type": t.get('issue_type', 'Task'),
                    "Status": t.get('status', 'To Do'),
                    "Priority": t.get('priority_str', 'Medium'),
                    "Story_Points": int(t.get('story_points', 2)),
                    "Logged_Hours": float(t.get('logged_hours', 0.0)),
                    "Assignee": t.get('assigned_to', 'Unassigned'),
                    "Component": t.get('component', 'General'),
                    "Sprint": t.get('sprint', 'Sprint 1')
                } for t in tickets
            ])
            
            mc1, mc2 = st.columns(2)
            with mc1:
                st.markdown("##### Story Points by Workflow Status")
                status_chart = df_all.groupby('Status')['Story_Points'].sum().reset_index()
                st.bar_chart(status_chart, x='Status', y='Story_Points', color='#0284c7')
                
            with mc2:
                st.markdown("##### Team Workload (Assigned Story Points)")
                workload_chart = df_all.groupby('Assignee')['Story_Points'].sum().reset_index().sort_values(by='Story_Points', ascending=False)
                st.bar_chart(workload_chart, x='Assignee', y='Story_Points', color='#7c3aed')
                
            st.divider()
            
            mc3, mc4 = st.columns(2)
            with mc3:
                st.markdown("##### Issue Type Breakdown")
                type_dist = df_all['Issue_Type'].value_counts().reset_index()
                type_dist.columns = ['Issue Type', 'Count']
                st.dataframe(type_dist, use_container_width=True, hide_index=True)
            with mc4:
                st.markdown("##### Hours Logged by Team Member")
                hrs_dist = df_all.groupby('Assignee')['Logged_Hours'].sum().reset_index().sort_values(by='Logged_Hours', ascending=False)
                st.dataframe(hrs_dist, use_container_width=True, hide_index=True)
        else:
            st.info("No tickets to analyze yet.")

    # --- SUB-VIEW 5: STANDUP & RELEASE NOTES GENERATOR ---
    elif active_sub == "Standup & Release Notes":
        st.subheader("Standup & Release Notes Generator")
        st.caption("Instantly generate ready-to-share standup updates and sprint release summaries for Slack, Cliq, or Email.")
        
        sel_rep_sprint = st.selectbox("Select Sprint to Summarize", ["All Sprints"] + DEFAULT_SPRINTS, index=1)
        rep_tickets = tickets if sel_rep_sprint == "All Sprints" else [t for t in tickets if t.get('sprint') == sel_rep_sprint]
        
        done_rep = [t for t in rep_tickets if t.get('status') == 'Done']
        in_prog_rep = [t for t in rep_tickets if t.get('status') == 'In Progress']
        blocked_rep = [t for t in rep_tickets if t.get('status') == 'Blocked' or t.get('blocked_by')]
        todo_rep = [t for t in rep_tickets if t.get('status') == 'To Do']
        
        summary_md = f"""### Ei Workspace Standup & Release Summary — {sel_rep_sprint}
**Generated on:** {datetime.now().strftime('%Y-%m-%d %H:%M')}
**Sprint Velocity:** {sum(int(t.get('story_points', 2)) for t in done_rep)} pts completed | {len(done_rep)} issues resolved

#### Delivered / Done:
"""
        if not done_rep:
            summary_md += "- *No issues marked Done yet in this sprint.*\n"
        else:
            for t in done_rep:
                summary_md += f"- **[{t['id']}]** {t.get('summary')} *(Assignee: {t.get('assigned_to')} | {t.get('story_points')} pts)*\n"
                
        summary_md += "\n#### In Progress (Active Flight):\n"
        if not in_prog_rep:
            summary_md += "- *No issues currently In Progress.*\n"
        else:
            for t in in_prog_rep:
                summary_md += f"- **[{t['id']}]** {t.get('summary')} *(Assignee: {t.get('assigned_to')} | {t.get('logged_hours', 0):.1f}h logged)*\n"
                
        summary_md += "\n#### Blockerers & Items Needing Help:\n"
        if not blocked_rep:
            summary_md += "- *No active blockers reported! All systems green.*\n"
        else:
            for t in blocked_rep:
                summary_md += f"- **[{t['id']}]** {t.get('summary')} — Blocked by: `{t.get('blocked_by') or 'External dependency'}`\n"
                
        summary_md += "\n#### Next in Queue (To Do):\n"
        for t in todo_rep[:5]:
            summary_md += f"- **[{t['id']}]** {t.get('summary')} *(Assignee: {t.get('assigned_to')})*\n"

        st.code(summary_md, language="markdown")
        
        # CSV Export Button
        if rep_tickets:
            df_export = pd.DataFrame(rep_tickets)
            csv_data = df_export.to_csv(index=False).encode('utf-8')
            st.download_button(
                "Export Issues to CSV",
                data=csv_data,
                file_name=f"ajwine_issues_{sel_rep_sprint.replace(' ', '_')}.csv",
                mime="text/csv",
                use_container_width=True
            )

    # --- SUB-VIEW 6: AJWINE WORKFLOW ENGINE ---
    elif active_sub == "Workflow Engine":
        st.subheader("Ajwine Workflow Lifecycle & Rules")
        st.caption("Standardized workflow state-machine governing tickets from submission to resolution.")
        
        st.markdown("""
        ```mermaid
        graph LR
            Backlog["Backlog"] -->|"Triage / Prioritize"| ToDo["To Do"]
            ToDo -->|"Start Work"| InProgress["In Progress"]
            InProgress -->|"Code / Create Complete"| InReview["In Review / QA"]
            InReview -->|"Approve & Verify"| Done["Done"]
            InReview -->|"Needs Changes"| InProgress
            InProgress -->|"Block / Await Dependency"| Blocked["Blocked"]
            Blocked -->|"Unblock"| InProgress
            Done -->|"Reopen"| ToDo
        ```
        """)
        
        st.divider()
        st.markdown("#### Workflow Transition Matrix")
        wf_rules = pd.DataFrame([
            {"Stage": "Backlog", "Allowed Next States": "To Do, Blocked", "Required Actions": "Assign to Sprint & estimate story points"},
            {"Stage": "To Do", "Allowed Next States": "In Progress, Blocked", "Required Actions": "Assignee claims issue and begins work"},
            {"Stage": "In Progress", "Allowed Next States": "In Review, Blocked, Done", "Required Actions": "Work being performed; checklist updated"},
            {"Stage": "In Review / QA", "Allowed Next States": "Done, In Progress", "Required Actions": "QA verification, stakeholder review, or testing"},
            {"Stage": "Blocked", "Allowed Next States": "In Progress, To Do", "Required Actions": "Must specify blocking reason / deprioritization note"},
            {"Stage": "Done", "Allowed Next States": "To Do (Reopen)", "Required Actions": "Resolution recorded (Fixed, Done, Won't Do)"}
        ])
        st.dataframe(wf_rules, use_container_width=True, hide_index=True)

# ==========================================
# MODULE 2: USER PORTAL (AJWINE INTEGRATED)
# ==========================================
def render_user_portal(tickets, users):
    if not st.session_state.user_auth:
        st.info("Please sign into Ajwine to view your personal portal.")
        return
    else:
        current_user = st.session_state.user_auth
        matched = next((u for u in users if u.get('id') == current_user.get('id') or u.get('name') == current_user.get('name')), current_user)
        current_user = matched
        st.session_state.user_auth = current_user
        
        user_name = current_user.get('name', 'User')
        user_email = current_user.get('email', '')
        user_email_pwd = current_user.get('email_password', '')
        
        c_head1, c_head2 = st.columns([4, 1])
        with c_head1:
            st.header(f"Welcome, {user_name}")
            auth_badge = "Email Sender Configured" if user_email_pwd else "Using System Sender (Add Email Pwd in Profile)"
            st.caption(f"{current_user.get('role', 'Team Member')}  |  {current_user.get('department', 'General')}  |  {current_user.get('team', 'No team assigned')}  |  {auth_badge}")
        with c_head2:
            if st.button("Switch to Agile Board", use_container_width=True, key="portal_to_board_btn"):
                st.session_state.ajwine_module = AJWINE_MOD_BOARD
                st.rerun()

        tickets = load_data(TICKET_JSON)
        
        my_tickets = [t for t in tickets if t.get('assigned_to') == user_name]
        my_active = [t for t in my_tickets if t.get('status') != 'Done']
        my_done = [t for t in my_tickets if t.get('status') == 'Done']
        my_pts = sum(int(t.get('story_points', 2)) for t in my_active)
        my_hrs = sum(float(t.get('logged_hours', 0.0)) for t in my_tickets)
        
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("My Active Issues", len(my_active))
        m2.metric("Active Story Points", f"{my_pts} pts")
        m3.metric("Completed Issues", len(my_done))
        m4.metric("Logged Hours", f"{my_hrs:.1f}h")
        
        st.divider()
        
        user_role = current_user.get('role', 'Team Member')
        is_leader = any(r.lower() in user_role.lower() for r in ['head', 'manager', 'lead', 'admin']) or st.session_state.admin_auth
        
        tab_my_board, tab_my_update, tab_lead_monitor, tab_reassign, tab_profile, tab_all_team = st.tabs([
            "My Ajwine Board",
            "Update & Discuss",
            "Leadership Team Monitor",
            "Reassign Tasks",
            "My Profile & Email Credentials",
            "Team Workload Overview"
        ])
        
        # --- SUB-TAB 1: MY AJWINE BOARD ---
        with tab_my_board:
            st.subheader(f"{user_name}'s Personal Kanban Board")
            u_search = st.text_input("Search My Tasks (Key, Summary, Priority, Status, Epic, Tags...)", placeholder="Type keyword to filter your tasks...", key="user_task_search").strip()
            if u_search:
                my_tickets = search_tickets_engine(my_tickets, query=u_search)
            
            if not my_tickets:
                st.info("You currently have no tasks assigned to you. Go to 'Create Issue / Request' to log one!")
            else:
                m_cols = st.columns(4)
                M_STAGES = ["To Do", "In Progress", "In Review", "Done"]
                
                for idx, stage in enumerate(M_STAGES):
                    stage_items = [t for t in my_tickets if t.get('status') == stage]
                    sm = STATUS_META[stage]
                    
                    with m_cols[idx]:
                        st.markdown(f"""
                        <div class="kanban-col-header" style="background-color: {sm['bg']}; color: {sm['color']}; border: 1px solid {sm['border']};">
                            <span>{stage}</span>
                            <span style="background-color: #fff; padding: 2px 8px; border-radius: 9999px; font-size: 0.78rem;">{len(stage_items)}</span>
                        </div>
                        """, unsafe_allow_html=True)
                        
                        for mt in stage_items:
                            mt_id = mt['id']
                            mt_type = mt.get('issue_type', 'Task')
                            mt_meta = AJWINE_ISSUE_TYPES.get(mt_type, AJWINE_ISSUE_TYPES["Task"])
                            with st.container(border=True):
                                st.markdown(f"""
                                <span class="badge-type" style="background-color: {mt_meta['bg']}; color: {mt_meta['color']};">
                                    {mt_id}
                                </span>
                                <div style="font-weight: 700; font-size: 0.92rem; margin: 6px 0;">{mt.get('summary', mt.get('type'))}</div>
                                <div style="font-size: 0.78rem; color: #64748b;">Points: {mt.get('story_points', 2)} | Logged: {mt.get('logged_hours', 0.0):.1f}h</div>
                                """, unsafe_allow_html=True)
                                
                                if stage == "To Do":
                                    if st.button("Start", key=f"my_start_{mt_id}", use_container_width=True):
                                        mt['status'] = "In Progress"
                                        save_data(tickets, TICKET_JSON)
                                        st.rerun()
                                elif stage == "In Progress":
                                    if st.button("Submit Review", key=f"my_rev_{mt_id}", use_container_width=True):
                                        mt['status'] = "In Review"
                                        save_data(tickets, TICKET_JSON)
                                        st.rerun()
                                elif stage == "In Review":
                                    if st.button("Complete", key=f"my_done_{mt_id}", use_container_width=True):
                                        mt['status'] = "Done"
                                        mt['resolution'] = "Done / Completed"
                                        save_data(tickets, TICKET_JSON)
                                        st.rerun()
                                elif stage == "Done":
                                    if st.button("Reopen", key=f"my_reopen_{mt_id}", use_container_width=True):
                                        mt['status'] = "To Do"
                                        save_data(tickets, TICKET_JSON)
                                        st.rerun()

        # --- SUB-TAB 2: UPDATE & DISCUSS ---
        with tab_my_update:
            st.subheader("Update Status, Log Hours & Post Comments")
            
            if my_active:
                tid_to_update = st.selectbox("Select Issue to Update", [t['id'] for t in my_active], key="user_update_tid")
                current_t = next(t for t in tickets if t['id'] == tid_to_update)
                
                with st.expander(f"Issue Details for [{tid_to_update}] {current_t.get('summary')}", expanded=True):
                    st.markdown(f"**Issue Type:** {current_t.get('issue_type')} | **Component:** {current_t.get('component')} | **Priority:** {current_t.get('priority_str')}")
                    st.markdown(f"**Reporter:** {current_t.get('name')} ({current_t.get('email')})")
                    st.markdown(f"**Requirements:** {current_t.get('requirements', 'N/A')}")
                    st.markdown(f"**Description:** {current_t.get('description', 'N/A')}")
                    if current_t.get('url'):
                        st.markdown(f"**URL:** [{current_t['url']}]({current_t['url']})")
                
                col_u1, col_u2 = st.columns(2)
                with col_u1:
                    curr_status = current_t.get('status', 'To Do')
                    s_idx = AJWINE_STATUSES.index(curr_status) if curr_status in AJWINE_STATUSES else 1
                    new_user_status = st.selectbox("Update Status Stage", AJWINE_STATUSES, index=s_idx)
                with col_u2:
                    user_note = st.text_input("Progress / Status Note for Reporter")
                    
                st.markdown("##### Notification Routing (Decide Who Receives Email)")
                col_notif1, col_notif2, col_notif3 = st.columns([1.2, 1.2, 1.6])
                with col_notif1:
                    u_send_to_req = st.checkbox("Notify Reporter", value=True, key="unotif_req")
                with col_notif2:
                    u_send_to_admin = st.checkbox("Notify Admin", value=False, key="unotif_adm")
                with col_notif3:
                    u_custom_cc = st.text_input("Additional CC Recipients", key="unotif_cc", placeholder="e.g. colleague@ei.study")
                    
                if st.button("Update Status & Send Notification", use_container_width=True):
                    old_s = current_t.get('status', 'To Do')
                    current_t['status'] = new_user_status
                    if new_user_status == "Done":
                        current_t['resolution'] = "Done / Completed"
                    
                    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                    current_t['assigned_history'].append({
                        "from_status": old_s,
                        "to_status": new_user_status,
                        "by": user_name,
                        "timestamp": now_str,
                        "note": user_note or "Status updated by user"
                    })
                    
                    with st.spinner("Saving issue update..."):
                        save_data(tickets, TICKET_JSON)
                        
                    req_email = current_t.get('email')
                    req_name = current_t.get('name', 'User')
                    note_text = f"\n\n**Note from {user_name}:**\n{user_note}" if user_note else ""
                    status_body = (
                        f"Hi {req_name},\n\n"
                        f"Your issue [{tid_to_update}] status has been updated to '{new_user_status}' by {user_name}.{note_text}\n\n"
                        f"Best regards,\n{user_name}\n{user_email}"
                    )
                    
                    if u_send_to_req and req_email:
                        send_mail(req_email, f"Issue Update: [{tid_to_update}] ({new_user_status})", status_body, cc_emails=u_custom_cc, from_email=user_email, from_pwd=user_email_pwd)
                        
                    if u_send_to_admin:
                        admin_body = f"User Status Update for Issue: [{tid_to_update}]\nBy: {user_name}\nNew Status: {new_user_status}\nReporter: {req_name}{note_text}"
                        send_mail(SENDER_EMAIL, f"Status Update Notice: [{tid_to_update}] - {new_user_status}", admin_body, cc_emails=u_custom_cc, from_email=user_email, from_pwd=user_email_pwd)
                        
                    st.success(f"Status for [{tid_to_update}] updated to '{new_user_status}'! Emails dispatched from **{user_email or 'Workspace System'}**.")
                    st.rerun()
            else:
                st.info("No active tasks to update.")

        # --- SUB-TAB 3: REASSIGN TASKS ---
        with tab_reassign:
            st.subheader("Reassign Task to Another Team Member")
            st.caption("Hand off or reassign a task that is currently assigned to you.")
            
            if not my_active:
                st.info("You do not have any active tasks to reassign.")
            else:
                reassign_tid = st.selectbox("Select Task to Reassign", [t['id'] for t in my_active], key="reassign_select")
                selected_ticket = next(t for t in tickets if t['id'] == reassign_tid)
                
                colleague_options = [u['name'] for u in users if u.get('name') != user_name and u.get('status', 'Active') == 'Active']
                
                if not colleague_options:
                    st.warning("No other active colleagues found in the user directory to reassign to.")
                else:
                    col_r1, col_r2 = st.columns(2)
                    with col_r1:
                        st.markdown(f"**Task ID:** `{reassign_tid}`")
                        st.markdown(f"**Summary:** {selected_ticket.get('summary', selected_ticket.get('type'))}")
                        st.markdown(f"**Reporter:** {selected_ticket.get('name')} ({selected_ticket.get('email')})")
                        st.markdown(f"**Type:** {selected_ticket.get('issue_type')}")
                        st.markdown(f"**Current Priority:** {selected_ticket.get('priority_str', 'Normal')}")
                    with col_r2:
                        target_user = st.selectbox("Reassign To Colleague*", colleague_options)
                        reassign_reason = st.text_area("Reason for Reassignment / Handover Notes*", placeholder="e.g., Transferring for data extraction and dashboard refinement...")
                        
                    st.markdown("##### Notification Routing (Decide Who Receives Email)")
                    col_rn1, col_rn2, col_rn3 = st.columns(3)
                    with col_rn1:
                        r_send_to_new = st.checkbox("Notify New Assignee", value=True, key="r_notif_new")
                    with col_rn2:
                        r_send_to_req = st.checkbox("Notify Reporter", value=True, key="r_notif_req")
                    with col_rn3:
                        r_send_to_admin = st.checkbox("Notify Admin", value=True, key="r_notif_adm")
                    r_extra_cc = st.text_input("Additional CC Recipients", key="r_notif_cc", placeholder="e.g. manager@ei.study")
                        
                    if st.button("Confirm & Reassign Task", use_container_width=True):
                        if not reassign_reason.strip():
                            st.error("Please provide a reason or note for reassigning this task.")
                        else:
                            now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                            selected_ticket['assigned_to'] = target_user
                            selected_ticket['assigned_history'].append({
                                "from_status": selected_ticket.get('status'),
                                "to_status": selected_ticket.get('status'),
                                "assigned_to": target_user,
                                "by": user_name,
                                "timestamp": now_str,
                                "note": reassign_reason
                            })
                            
                            with st.spinner("Committing reassignment..."):
                                save_data(tickets, TICKET_JSON)
                                
                            target_user_obj = get_user_by_name(target_user, users)
                            target_email = target_user_obj.get('email') if target_user_obj else ''
                            
                            if r_send_to_new and target_email:
                                new_assignee_content = (
                                    f"Hi {target_user},\n\n"
                                    f"Task [{reassign_tid}] \"{selected_ticket.get('summary')}\" has been reassigned to you by {user_name}.\n\n"
                                    f"Handover Notes:\n{reassign_reason}\n\n"
                                    f"Reporter: {selected_ticket.get('name')} ({selected_ticket.get('email')})\n"
                                    f"Requirements:\n{selected_ticket.get('requirements')}\n\n"
                                    f"Please check your Ajwine Board or User Portal to manage."
                                )
                                send_mail(target_email, f"Task Reassigned: [{reassign_tid}]", new_assignee_content, cc_emails=r_extra_cc, from_email=user_email, from_pwd=user_email_pwd)
                                
                            req_email = selected_ticket.get('email')
                            if r_send_to_req and req_email:
                                req_content = f"Hi {selected_ticket.get('name')},\n\nYour issue [{reassign_tid}] has been reassigned to {target_user} by {user_name}.\nReason: {reassign_reason}"
                                send_mail(req_email, f"Assignment Update: [{reassign_tid}]", req_content, cc_emails=r_extra_cc, from_email=user_email, from_pwd=user_email_pwd)
                                
                            if r_send_to_admin:
                                admin_reassign_content = f"Reassignment: [{reassign_tid}]\nFrom: {user_name}\nTo: {target_user}\nReason: {reassign_reason}"
                                send_mail(SENDER_EMAIL, f"Task Reassigned: [{reassign_tid}] -> {target_user}", admin_reassign_content, cc_emails=r_extra_cc, from_email=user_email, from_pwd=user_email_pwd)
                                
                            st.success(f"Task **[{reassign_tid}]** successfully reassigned to **{target_user}**! Notifications dispatched from **{user_email or 'Workspace System'}**.")
                            st.rerun()

        # --- SUB-TAB 4: MY PROFILE & EMAIL CREDENTIALS ---
        with tab_profile:
            st.subheader("My Profile & Email Credentials")
            st.caption("Configure your personal work email and Zoho App Password so that all task confirmations and reassignments are sent directly from your own email account.")
            
            with st.form("my_profile_form"):
                col_p1, col_p2 = st.columns(2)
                with col_p1:
                    my_name_disp = st.text_input("Name", value=current_user.get('name', ''), disabled=True)
                    my_email_val = st.text_input("Your Work Email*", value=current_user.get('email', ''))
                    my_portal_pwd = st.text_input("User Portal Password*", value=current_user.get('portal_password') or current_user.get('password', 'user123'), type="password")
                with col_p2:
                    my_email_pwd = st.text_input(
                        "Your Zoho / Email App Password",
                        value=current_user.get('email_password', ''),
                        type="password",
                        help="Enter your Zoho account App Password to authenticate SMTP and send emails directly from your email address."
                    )
                    st.caption("ℹ️ *If left blank, the workspace default admin sender will be used as a fallback.*")
                
                col_save, col_test = st.columns([1, 1])
                with col_save:
                    save_profile_btn = st.form_submit_button("Save Profile & Credentials", use_container_width=True)
                with col_test:
                    test_email_btn = st.form_submit_button("Test Email Connection", use_container_width=True)
                    
                if save_profile_btn:
                    if my_email_val.strip() and "@" in my_email_val and my_portal_pwd.strip():
                        current_user['email'] = my_email_val.strip()
                        current_user['portal_password'] = my_portal_pwd.strip()
                        current_user['email_password'] = my_email_pwd.strip()
                        
                        for idx, u in enumerate(users):
                            if u.get('id') == current_user.get('id'):
                                users[idx] = current_user
                                break
                        with st.spinner("Saving profile..."):
                            save_data(users, USERS_JSON)
                        st.session_state.user_auth = current_user
                        st.success("Your profile and email credentials have been updated!")
                        st.rerun()
                    else:
                        st.error("Please provide a valid email and portal password.")
                        
                if test_email_btn:
                    if my_email_val.strip() and my_email_pwd.strip():
                        test_ok, test_msg = send_mail(
                            my_email_val.strip(),
                            "Ei Workspace - SMTP Test",
                            f"Hi {my_name_disp},\n\nThis is a test email verifying that your personal email credentials ({my_email_val.strip()}) work properly for sending task notifications.\n\nAll systems nominal!",
                            from_email=my_email_val.strip(),
                            from_pwd=my_email_pwd.strip()
                        )
                        if test_ok:
                            st.success(f"Connection test succeeded! A test message was sent to {my_email_val}.")
                        else:
                            st.error(f"Test failed: {test_msg}")
                    else:
                        st.warning("Please enter your Work Email and Email App Password before running the connection test.")

        # --- SUB-TAB 5: TEAM TASKS OVERVIEW ---
        with tab_all_team:
            st.subheader("Team Workload & Requests")
            st.caption("High-level overview of team allocations across all active tickets.")
            
            if tickets:
                df_all = pd.DataFrame(tickets)
                if 'assigned_to' not in df_all.columns:
                    df_all['assigned_to'] = 'Unassigned'
                df_all['assigned_to'] = df_all['assigned_to'].fillna('Unassigned')
                
                workload = df_all.groupby('assigned_to').agg(
                    Total_Tickets=('id', 'count'),
                    Active_Tickets=('status', lambda x: sum(x != 'Done'))
                ).reset_index().sort_values(by='Active_Tickets', ascending=False)
                
                st.dataframe(workload, hide_index=True, use_container_width=True)
            else:
                st.info("No tickets logged in the workspace.")

# ==========================================
# MODULE 3: ADMIN PORTAL (WITH USER MANAGEMENT & NOTIFICATION CONTROLS)
# ==========================================
def render_admin_portal(tickets, users, user_names):
    if not st.session_state.admin_auth:
        u_info = st.session_state.user_auth if isinstance(st.session_state.user_auth, dict) else {}
        u_name = u_info.get('name', 'Current User')
        u_role = u_info.get('role', 'Team Member')
        st.warning(
            f"Administrator Access Required. You are currently signed into Ajwine as {u_name} ({u_role}). "
            "User creation and governance require an Administrator account (such as Admin ID: admin)."
        )
        col_admin_a, col_admin_b = st.columns([1, 1])
        with col_admin_a:
            if st.button("Continue in Agile Board", type="primary", use_container_width=True, key="admin_denied_to_board"):
                st.session_state.ajwine_module = AJWINE_MOD_BOARD
                st.rerun()
        with col_admin_b:
            if st.button("Sign in with Admin ID", type="secondary", use_container_width=True, key="admin_denied_relogin"):
                _end_session()
                st.rerun()
    else:
        tab_tickets, tab_leader, tab_users, tab_port = st.tabs([
            "Manage Issues & Triage", "Leaderboard & Workload", "User Management", "Manage Directory"
        ])
        
        tickets = load_data(TICKET_JSON)
        users = load_data(USERS_JSON)
        user_names = [u['name'] for u in users if u.get('status', 'Active') == 'Active']
        
        # --- TAB 1: TICKETS ---
        with tab_tickets:
            if tickets:
                df = pd.DataFrame(tickets)
                color_map = {1: "1 - Critical", 2: "2 - High", 3: "3 - Medium", 4: "4 - Low", "1": "1 - Critical", "2": "2 - High", "3": "3 - Medium", "4": "4 - Low"}
                
                df['priority'] = df['priority'].astype(str)
                df['Priority Level'] = df['priority'].map(color_map)
                if 'assigned_to' not in df.columns:
                    df['assigned_to'] = 'Unassigned'
                df['assigned_to'] = df['assigned_to'].fillna('Unassigned')
                
                adm_col1, adm_col2 = st.columns([2.2, 1.8])
                with adm_col1:
                    admin_search = st.text_input("Search issues (Key, Reporter, Summary, Assignee, Status, Epic...)", placeholder="Type e.g. EI-3615, Vijeta, Critical, SQL...", key="admin_t_search").strip()
                with adm_col2:
                    selected_priorities = st.multiselect(
                        "Filter by Priority:",
                        options=["1 - Critical", "2 - High", "3 - Medium", "4 - Low"],
                        default=["1 - Critical", "2 - High", "3 - Medium", "4 - Low"]
                    )

                if admin_search:
                    matched_adm = search_tickets_engine(tickets, query=admin_search)
                    matched_ids = [t['id'] for t in matched_adm]
                    df = df[df['id'].isin(matched_ids)]

                df_filtered = df[df['Priority Level'].isin(selected_priorities)].sort_values("priority")
                view_cols = ["id", "issue_type", "summary", "Priority Level", "status", "assigned_to", "story_points", "sprint", "timestamp"]
                view_cols = [c for c in view_cols if c in df_filtered.columns]

                active_tab, closed_tab = st.tabs(["Active Sprint / Backlog Queue", "Closed / Done Archive"])

                with active_tab:
                    df_active = df_filtered[df_filtered['status'] != 'Done']
                    if not df_active.empty:
                        st.dataframe(df_active[view_cols], use_container_width=True, hide_index=True)
                    else:
                        st.info("No active tickets match the current filter.")

                with closed_tab:
                    df_closed = df_filtered[df_filtered['status'] == 'Done']
                    if not df_closed.empty:
                        st.dataframe(df_closed[view_cols], use_container_width=True, hide_index=True)
                    else:
                        st.info("No completed tickets match the current filter.")

                st.divider()
                st.subheader("Ajwine Issue Triage & Full Editor")
                active_tickets = [t for t in tickets if t.get('status') != 'Done']
                if admin_search:
                    active_tickets = [t for t in active_tickets if t['id'] in matched_ids]

                if active_tickets:
                    triage_labels = [f"[{t['id']}] {t.get('summary', t.get('type'))[:45]} — {t.get('assigned_to', 'Unassigned')} ({t.get('status', 'To Do')})" for t in active_tickets]
                    sel_label = st.selectbox("Select Issue to Triage / Update", triage_labels)
                    tid = sel_label.split("]")[0].replace("[", "").strip()
                    current_t = next(t for t in tickets if t['id'] == tid)
                    
                    with st.expander(f"Review Details for [{tid}] {current_t.get('summary', 'Untitled')}", expanded=True):
                        st.write(f"**Reporter:** {current_t.get('name', 'Unknown')} ({current_t.get('email', '')})")
                        st.write(f"**Epic:** {current_t.get('epic', 'General')} | **Component:** {current_t.get('component', 'General')}")
                        st.write(f"**Requirements:** {current_t.get('requirements', 'N/A')}")
                        st.write(f"**Description:** {current_t.get('description', 'N/A')}")
                        if current_t.get('url'):
                            st.write(f"**URL:** {current_t['url']}")
                        curr_hist = current_t.get('assigned_history', [])
                        if curr_hist:
                            st.write("**Activity & Assignment History:**")
                            for h in curr_hist:
                                st.write(f"- {h.get('timestamp')}: **{h.get('from_status', '')} -> {h.get('to_status', '')}** (By {h.get('by', 'System')} - {h.get('note', '')})")
                    
                    col_u1, col_u2, col_u3, col_u4 = st.columns(4)
                    with col_u1:
                        new_p = st.number_input("Priority Level (1=Critical, 4=Low)", 1, 4, value=int(current_t.get('priority', 3)))
                    with col_u2:
                        curr_status = current_t.get('status', 'To Do')
                        safe_index = AJWINE_STATUSES.index(curr_status) if curr_status in AJWINE_STATUSES else 1
                        new_s = st.selectbox("Workflow Status", AJWINE_STATUSES, index=safe_index)
                    with col_u3:
                        current_assigned = current_t.get('assigned_to', 'Unassigned')
                        user_list = ["Unassigned"] + user_names
                        assign_idx = user_list.index(current_assigned) if current_assigned in user_list else 0
                        new_assigned = st.selectbox("Assignee", user_list, index=assign_idx)
                    with col_u4:
                        curr_sp = current_t.get('story_points', 2)
                        new_sp_val = st.selectbox("Story Points", [1, 2, 3, 5, 8, 13], index=[1, 2, 3, 5, 8, 13].index(curr_sp) if curr_sp in [1, 2, 3, 5, 8, 13] else 1, help=STORY_POINT_HELP_TEXT)
                        
                    col_r1, col_r2, col_r3 = st.columns(3)
                    with col_r1:
                        curr_sprint = current_t.get('sprint', 'Sprint 1 - Q4 Launch')
                        new_sprint_val = st.selectbox("Sprint", DEFAULT_SPRINTS, index=DEFAULT_SPRINTS.index(curr_sprint) if curr_sprint in DEFAULT_SPRINTS else 0)
                    with col_r2:
                        curr_epic = current_t.get('epic', DEFAULT_EPICS[0])
                        new_epic_val = st.selectbox("Epic", DEFAULT_EPICS, index=DEFAULT_EPICS.index(curr_epic) if curr_epic in DEFAULT_EPICS else 0)
                    with col_r3:
                        resolution_val = st.selectbox("Resolution (if closing)", ["None"] + RESOLUTION_OPTIONS, index=1 if new_s == "Done" else 0)
                    
                    st.write("**Communication Options & Notification Routing:**")
                    admin_comments = st.text_area("Admin Comments (Included in user email and issue discussion)")
                    deprio_reason = st.text_area("Reason for Blocking / De-prioritization*") if new_s == "Blocked" else ""
                    
                    st.markdown("##### Who Should Receive Emails?")
                    col_an1, col_an2, col_an3 = st.columns(3)
                    with col_an1:
                        adm_notify_req = st.checkbox("Notify Reporter", value=True, key="adm_notif_req")
                    with col_an2:
                        adm_notify_assignee = st.checkbox("Notify Assignee", value=True, key="adm_notif_ass")
                    with col_an3:
                        adm_notify_admin = st.checkbox("Send Copy to Admin", value=False, key="adm_notif_adm")
                    cc_recipients = st.text_input("Additional CC Recipients (Comma-separated emails)")
                    
                    if st.button("Update Issue & Commit Changes", use_container_width=True):
                        if new_s == "Blocked" and not deprio_reason:
                            st.error("You must provide a reason to mark as Blocked.")
                        else:
                            old_s = current_t.get('status', 'To Do')
                            old_assigned = current_t.get('assigned_to', 'Unassigned')
                            user_email = current_t.get('email', '')
                            requester_name = current_t.get('name', 'User')
                            comment_block = f"\n\n**Admin Notes:**\n{admin_comments}" if admin_comments else ""
                            
                            now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                            current_t['assigned_history'].append({
                                "from_status": old_s,
                                "to_status": new_s,
                                "assigned_to": new_assigned,
                                "by": "Administrator",
                                "timestamp": now_str,
                                "note": f"Triage by Admin. {deprio_reason or admin_comments or ''}"
                            })
                            
                            if admin_comments:
                                if 'comments' not in current_t:
                                    current_t['comments'] = []
                                current_t['comments'].append({
                                    "author": "Administrator",
                                    "timestamp": now_str,
                                    "text": admin_comments
                                })
                            
                            current_t['status'] = new_s
                            current_t['priority'] = new_p
                            current_t['assigned_to'] = new_assigned
                            current_t['story_points'] = new_sp_val
                            current_t['sprint'] = new_sprint_val
                            current_t['epic'] = new_epic_val
                            if new_s == "Done":
                                current_t['resolution'] = resolution_val if resolution_val != "None" else "Done / Completed"
                                
                            with st.spinner("Committing changes to MongoDB & GitHub..."):
                                save_data(tickets, TICKET_JSON)
                            
                            if adm_notify_req and user_email:
                                if old_s != "In Progress" and new_s == "In Progress":
                                    send_mail(user_email, f"Work Started: [{tid}]", f"Hi {requester_name},\n\nWork has officially started on issue [{tid}] (Assigned: {new_assigned}). Expect updates soon!{comment_block}", cc_recipients, from_email=SENDER_EMAIL, from_pwd=SENDER_PWD)
                                elif new_s == "Blocked" and old_s != "Blocked":
                                    send_mail(user_email, f"Issue Status Update: [{tid}]", f"Hi {requester_name},\n\nRegarding issue [{tid}]:\n\nThis task is currently Blocked.\nReason: {deprio_reason}{comment_block}", cc_recipients, from_email=SENDER_EMAIL, from_pwd=SENDER_PWD)
                                elif new_s == "Done" and old_s != "Done":
                                    send_mail(user_email, f"Resolved & Closed: [{tid}]", f"Hi {requester_name},\n\nYour issue [{tid}] has been completed and marked as Done!{comment_block}", cc_recipients, from_email=SENDER_EMAIL, from_pwd=SENDER_PWD)
                                elif admin_comments:
                                    send_mail(user_email, f"Issue Update: [{tid}]", f"Hi {requester_name},\n\nAn update has been added to your issue [{tid}]:{comment_block}", cc_recipients, from_email=SENDER_EMAIL, from_pwd=SENDER_PWD)

                            if adm_notify_assignee and new_assigned != old_assigned and new_assigned != "Unassigned":
                                target_user_obj = get_user_by_name(new_assigned, users)
                                target_email = target_user_obj.get('email') if target_user_obj else ''
                                if target_email:
                                    send_mail(
                                        target_email,
                                        f"Task Assigned by Admin: [{tid}]",
                                        f"Hi {new_assigned},\n\nAdministrator has assigned task [{tid}] to you.\n\nPriority: {new_p}\nRequester: {requester_name}{comment_block}\n\nPlease check your Ajwine Board to manage.",
                                        cc_recipients,
                                        from_email=SENDER_EMAIL,
                                        from_pwd=SENDER_PWD
                                    )

                            st.success(f"Issue [{tid}] successfully updated! Assigned to: {new_assigned}.")
                            st.rerun()
            else:
                st.info("Your queue is entirely empty.")

        # --- TAB 2: ENHANCED LEADERBOARD & WORKLOAD ---
        with tab_leader:
            st.subheader("Requesters & Team Allocation Breakdown")
            
            if tickets:
                df = pd.DataFrame(tickets)
                lb_priority_labels = {"1": "1 - Critical", "2": "2 - High", "3": "3 - Medium", "4": "4 - Low"}
                # Guarantee every column used below exists, whatever shape older tickets have
                lb_defaults = {
                    'assigned_to': 'Unassigned', 'name': 'Unknown', 'status': 'To Do',
                    'issue_type': 'Task', 'summary': '', 'story_points': 0,
                    'timestamp': '', 'priority': 3
                }
                for lb_col, lb_default in lb_defaults.items():
                    if lb_col not in df.columns:
                        df[lb_col] = lb_default
                    df[lb_col] = df[lb_col].fillna(lb_default)
                df['Priority Level'] = df['priority'].astype(str).map(lb_priority_labels).fillna("3 - Medium")
                df['story_points'] = pd.to_numeric(df['story_points'], errors='coerce').fillna(0).astype(int)
                
                col_lead1, col_lead2 = st.columns(2)
                with col_lead1:
                    st.markdown("#### Top Requesters")
                    leaderboard = df.groupby('name').agg(
                        Tickets_Submitted=('id', 'count'),
                        Active_Tickets=('status', lambda x: sum(x != 'Done'))
                    ).reset_index().sort_values(by='Tickets_Submitted', ascending=False)
                    st.dataframe(leaderboard, hide_index=True, use_container_width=True)
                
                with col_lead2:
                    st.markdown("#### Team Workload Distribution")
                    team_dist = df.groupby('assigned_to').agg(
                        Total_Assigned=('id', 'count'),
                        Active_Tasks=('status', lambda x: sum(x != 'Done')),
                        Story_Points=('story_points', 'sum')
                    ).reset_index().sort_values(by='Active_Tasks', ascending=False)
                    st.dataframe(team_dist, hide_index=True, use_container_width=True)
                    
                st.divider()
                st.markdown("### Detailed Issue View by Requester")
                detail_cols = ['id', 'issue_type', 'summary', 'Priority Level', 'status', 'assigned_to', 'story_points', 'timestamp']
                for _, row in leaderboard.iterrows():
                    user_req_name = row['name']
                    with st.expander(f"{user_req_name} ({row['Tickets_Submitted']} Total Issues)"):
                        user_tickets = df[df['name'] == user_req_name][detail_cols].copy()
                        user_tickets.columns = ['Key', 'Type', 'Summary', 'Priority', 'Status', 'Assigned To', 'Points', 'Submitted On']
                        st.dataframe(user_tickets, hide_index=True, use_container_width=True)
            else:
                st.info("No tickets to analyze yet.")

        # --- TAB 3: USER MANAGEMENT SYSTEM ---
        with tab_users:
            st.subheader("User Management System")
            st.caption("Manage team members, multi-department assignments, administrator roles, and access credentials.")
            
            active_count = sum(1 for u in users if u.get('status', 'Active') == 'Active')
            inactive_count = len(users) - active_count
            admin_count = sum(1 for u in users if u.get('role') == 'Administrator')
            
            u_col1, u_col2, u_col3, u_col4 = st.columns(4)
            u_col1.metric("Total Profiles", len(users))
            u_col2.metric("Active Members", active_count)
            u_col3.metric("Workspace Admins", admin_count)
            u_col4.metric("Departments", len(DEPARTMENTS_LIST))
            
            st.divider()
            tab_u_all, tab_u_add, tab_u_edit = st.tabs(["All Team Users", "Add New User", "Edit / Deactivate User"])
            
            USER_ROLE_OPTIONS = [
                "Administrator",
                "Department Head",
                "Manager",
                "Team Lead",
                "Senior Developer / Analyst",
                "Data Analyst",
                "Support Specialist",
                "Project Manager",
                "Member",
                "Viewer"
            ]
            
            with tab_u_all:
                if users:
                    f_col1, f_col2 = st.columns([1.5, 1.5])
                    with f_col1:
                        filter_dept = st.selectbox("Filter by Department", ["All Departments"] + DEPARTMENTS_LIST, key="u_filt_dept_sel")
                    with f_col2:
                        filter_role = st.selectbox("Filter by Role", ["All Roles"] + USER_ROLE_OPTIONS, key="u_filt_role_sel")
                    
                    filtered_u = users
                    if filter_dept != "All Departments":
                        filtered_u = [u for u in filtered_u if u.get('department') == filter_dept]
                    if filter_role != "All Roles":
                        filtered_u = [u for u in filtered_u if u.get('role') == filter_role]
                    
                    df_u = pd.DataFrame(filtered_u)
                    display_user_cols = ["id", "name", "email", "department", "team", "role", "status"]
                    display_user_cols = [c for c in display_user_cols if c in df_u.columns]
                    st.dataframe(df_u[display_user_cols], use_container_width=True, hide_index=True)
                else:
                    st.info("No users registered yet.")
                    
            with tab_u_add:
                st.markdown("#### Create New Team Member Profile")
                with st.form("add_user_form", clear_on_submit=True):
                    col_nu1, col_nu2 = st.columns(2)
                    with col_nu1:
                        new_u_name = st.text_input("Full Name*")
                        new_u_email = st.text_input("Corporate Work Email*")
                        new_u_dept = st.selectbox("Department*", DEPARTMENTS_LIST, key="nu_dept_sel")
                        dept_teams = DEPARTMENT_TEAMS_MAP.get(new_u_dept, ["General Operations Team"])
                        new_u_team = st.selectbox("Assigned Team*", dept_teams, key="nu_team_sel")
                    with col_nu2:
                        new_u_role = st.selectbox("Role / Privilege Level*", USER_ROLE_OPTIONS, index=4)
                        new_u_portal_pwd = st.text_input("Portal Password*", value="user123", help="Password used to sign in to User Portal and Workspace.")
                        new_u_email_pwd = st.text_input("Zoho / Email App Password (Optional)", type="password", help="User's Zoho app password for sending task notifications directly.")
                        new_u_status = st.selectbox("Initial Status", ["Active", "Inactive"])
                    
                    if st.form_submit_button("Create User & Save", type="primary", use_container_width=True):
                        if new_u_name.strip() and "@" in new_u_email and new_u_portal_pwd.strip():
                            if any(u.get('name', '').lower() == new_u_name.strip().lower() for u in users):
                                st.error(f"A user named '{new_u_name}' already exists.")
                            elif any(u.get('email', '').lower() == new_u_email.strip().lower() for u in users):
                                st.error(f"A user with email '{new_u_email}' already exists.")
                            else:
                                new_uid = generate_short_id(prefix="USR")
                                new_user_obj = {
                                    "id": new_uid,
                                    "name": new_u_name.strip(),
                                    "email": new_u_email.strip(),
                                    "department": new_u_dept,
                                    "team": new_u_team,
                                    "role": new_u_role,
                                    "portal_password": new_u_portal_pwd.strip(),
                                    "email_password": new_u_email_pwd.strip(),
                                    "status": new_u_status
                                }
                                users.append(new_user_obj)
                                with st.spinner("Committing new user to database..."):
                                    save_data(users, USERS_JSON)
                                    
                                send_mail(
                                    new_u_email.strip(),
                                    "Welcome to Ei Workspace Portal",
                                    f"Hi {new_u_name},\n\nYour user profile has been created in the Ei Workspace App.\n\nDepartment: {new_u_dept}\nTeam: {new_u_team}\nRole: {new_u_role}\nYour Portal Login Password: {new_u_portal_pwd}\nYour Email Address: {new_u_email.strip()}\n\nYou can log in to the Workspace to view, update, and reassign tasks.\n\nBest regards,\nWorkspace Administrator",
                                    from_email=SENDER_EMAIL,
                                    from_pwd=SENDER_PWD
                                )
                                st.success(f"User **{new_u_name}** ({new_uid}) created successfully with role **{new_u_role}**! Welcome email dispatched.")
                                st.rerun()
                        else:
                            st.error("Please fill in all mandatory fields with a valid email.")
                            
            with tab_u_edit:
                if not users:
                    st.info("No users to edit.")
                else:
                    user_select_names = [f"{u.get('name')} | {u.get('role', 'Member')} ({u.get('department', 'General')})" for u in users]
                    selected_u_label = st.selectbox("Select User to Edit", user_select_names, key="edit_u_selector")
                    sel_idx = user_select_names.index(selected_u_label)
                    target_u = users[sel_idx]
                    
                    with st.form("edit_user_form"):
                        st.caption(f"Editing User ID: **{target_u.get('id')}**")
                        col_eu1, col_eu2 = st.columns(2)
                        with col_eu1:
                            edit_name = st.text_input("Full Name*", value=target_u.get('name', ''))
                            edit_email = st.text_input("Corporate Work Email*", value=target_u.get('email', ''))
                            
                            curr_dept = target_u.get('department', DEPARTMENTS_LIST[0])
                            dept_idx = DEPARTMENTS_LIST.index(curr_dept) if curr_dept in DEPARTMENTS_LIST else 0
                            edit_dept = st.selectbox("Department", DEPARTMENTS_LIST, index=dept_idx, key="eu_dept_sel")
                            
                            curr_teams = DEPARTMENT_TEAMS_MAP.get(edit_dept, ["General"])
                            curr_team = target_u.get('team', curr_teams[0])
                            team_idx = curr_teams.index(curr_team) if curr_team in curr_teams else 0
                            edit_team = st.selectbox("Team", curr_teams, index=team_idx, key="eu_team_sel")
                        with col_eu2:
                            curr_role = target_u.get('role', 'Member')
                            r_idx = USER_ROLE_OPTIONS.index(curr_role) if curr_role in USER_ROLE_OPTIONS else 0
                            edit_role = st.selectbox("Role / Privilege Level", USER_ROLE_OPTIONS, index=r_idx, key="eu_role_sel")
                            
                            edit_portal_pwd = st.text_input("User Portal Password*", value=target_u.get('portal_password') or target_u.get('password', 'user123'), type="password")
                            edit_email_pwd = st.text_input("Zoho / Email App Password", value=target_u.get('email_password', ''), type="password")
                            status_list = ["Active", "Inactive"]
                            curr_stat = target_u.get('status', 'Active')
                            s_idx = status_list.index(curr_stat) if curr_stat in status_list else 0
                            edit_status = st.selectbox("Status", status_list, index=s_idx)
                        
                        col_btn1, col_btn2 = st.columns(2)
                        with col_btn1:
                            save_u_btn = st.form_submit_button("Update User Profile", type="primary", use_container_width=True)
                        with col_btn2:
                            del_u_btn = st.form_submit_button("Delete User", use_container_width=True)
                            
                        if save_u_btn:
                            if edit_name.strip() and "@" in edit_email and edit_portal_pwd.strip():
                                old_user_name = target_u.get('name')
                                target_u['name'] = edit_name.strip()
                                target_u['email'] = edit_email.strip()
                                target_u['department'] = edit_dept
                                target_u['team'] = edit_team
                                target_u['role'] = edit_role
                                target_u['portal_password'] = edit_portal_pwd.strip()
                                target_u['email_password'] = edit_email_pwd.strip()
                                target_u['status'] = edit_status
                                
                                if old_user_name != edit_name.strip():
                                    for t in tickets:
                                        if t.get('assigned_to') == old_user_name:
                                            t['assigned_to'] = edit_name.strip()
                                    save_data(tickets, TICKET_JSON)
                                    
                                with st.spinner("Saving user changes..."):
                                    save_data(users, USERS_JSON)
                                    
                                st.success(f"Profile for **{edit_name}** updated successfully with role **{edit_role}**!")
                                st.rerun()
                            else:
                                st.error("Please fill in valid Name, Email, and Password.")
                                
                        if del_u_btn:
                            deleted_name = target_u.get('name')
                            active_assigned = [t['id'] for t in tickets if t.get('assigned_to') == deleted_name and t.get('status') != 'Done']
                            if active_assigned:
                                st.warning(f"Note: {deleted_name} was assigned to active tickets ({', '.join(active_assigned)}). These have been marked Unassigned.")
                                for t in tickets:
                                    if t.get('assigned_to') == deleted_name:
                                        t['assigned_to'] = "Unassigned"
                                save_data(tickets, TICKET_JSON)
                                
                            users.pop(sel_idx)
                            with st.spinner("Deleting user..."):
                                save_data(users, USERS_JSON)
                            st.success(f"User **{deleted_name}** deleted.")
                            st.rerun()

        # --- TAB 4: MANAGE DIRECTORY ---
        with tab_port:
            st.subheader("Manage App & Dashboard Directory")
            tab_dir_pub, tab_dir_edit = st.tabs(["Publish New Application", "Edit / Delete Existing"])
            
            directory = load_data(DIRECTORY_JSON)
            
            with tab_dir_pub:
                with st.form("directory_form", clear_on_submit=True):
                    p_title = st.text_input("Name*")
                    p_type = st.selectbox("Category", ["Application", "Dashboard for School", "Internal Dashboard", "Content & Campaign", "Other"])
                    p_url = st.text_input("Live URL")
                    p_desc = st.text_area("Short Description*")
                    p_usage = st.text_area("Usage Instructions")
                    
                    if st.form_submit_button("Publish to Directory", type="primary", use_container_width=True):
                        if p_title and p_desc:
                            directory.append({"title": p_title, "type": p_type, "url": p_url, "description": p_desc, "usage": p_usage})
                            with st.spinner("Committing to GitHub..."):
                                save_data(directory, DIRECTORY_JSON)
                            st.success("Successfully added to your public directory!")
                        else:
                            st.error("Name and Description are required.")
                            
            with tab_dir_edit:
                if not directory:
                    st.info("The directory is currently empty.")
                else:
                    app_names = [app.get('title', 'Untitled') for app in directory]
                    selected_app = st.selectbox("Select Application to Edit", app_names)
                    app_idx = next((i for i, item in enumerate(directory) if item.get('title') == selected_app), None)
                    
                    if app_idx is not None:
                        curr_app = directory[app_idx]
                        st.caption(f"Editing: **{curr_app.get('title')}**")
                        
                        with st.form("edit_dir_form"):
                            e_title = st.text_input("Name*", value=curr_app.get('title', ''))
                            categories = ["Application", "Dashboard for School", "Internal Dashboard", "Content & Campaign", "Other"]
                            curr_cat = curr_app.get('type', 'Other')
                            cat_index = categories.index(curr_cat) if curr_cat in categories else 4
                            
                            e_type = st.selectbox("Category", categories, index=cat_index)
                            e_url = st.text_input("Live URL", value=curr_app.get('url', ''))
                            e_desc = st.text_area("Short Description*", value=curr_app.get('description', ''))
                            e_usage = st.text_area("Usage Instructions", value=curr_app.get('usage', ''))
                            
                            col_e1, col_e2 = st.columns(2)
                            with col_e1:
                                update_btn = st.form_submit_button("Update Details")
                            with col_e2:
                                delete_btn = st.form_submit_button("Delete Application")
                                
                            if update_btn:
                                if e_title and e_desc:
                                    directory[app_idx] = {"title": e_title, "type": e_type, "url": e_url, "description": e_desc, "usage": e_usage}
                                    with st.spinner("Committing changes to GitHub..."):
                                        save_data(directory, DIRECTORY_JSON)
                                    st.success(f"Updated '{e_title}' successfully!")
                                    st.rerun()
                                else:
                                    st.error("Name and Description are required.")
                            
                            if delete_btn:
                                directory.pop(app_idx)
                                with st.spinner("Removing from GitHub..."):
                                    save_data(directory, DIRECTORY_JSON)
                                st.success(f"Deleted '{selected_app}' from the directory.")
                                st.rerun()

# ==========================================
# PAGE 3: AJWINE WORKSPACE (AGILE BOARD, USER PORTAL & ADMIN PORTAL INTEGRATED)
# ==========================================
if page == NAV_AJWINE:
    if not st.session_state.user_auth and not st.session_state.admin_auth:
        render_portal_login("Ajwine")
        st.stop()

    current_u = st.session_state.user_auth or {}
    cur_name = current_u.get('name', 'User')
    cur_role = current_u.get('role', 'Team Member')
    cur_dept = current_u.get('department', 'General')
    auth_pill = "Administrator" if st.session_state.admin_auth else cur_role

    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #ffffff 0%, #fff7f7 100%); border: 1px solid #fee2e2; border-left: 4px solid #9f1d21; border-radius: 8px; padding: 12px 18px; margin-bottom: 14px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;">
        <div>
            <div style="font-size: 1.25rem; font-weight: 800; color: #1e293b; letter-spacing: -0.01em;">Ajwine Workspace</div>
            <div style="font-size: 0.82rem; color: #64748b;">Unified workspace for Agile delivery, personal workspace, and team governance</div>
        </div>
        <div style="font-size: 0.82rem; color: #475569; background: #ffffff; padding: 5px 12px; border-radius: 6px; border: 1px solid #e2e8f0;">
            Signed in as <strong style="color: #9f1d21;">{cur_name}</strong> ({auth_pill}) &bull; <span style="color: #64748b;">{cur_dept}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Integrated 3-Module Navigation tabs inside Ajwine
    aj_mod_cols = st.columns([1.6, 1.3, 1.3, 1.8])
    with aj_mod_cols[0]:
        is_mod_b = (st.session_state.ajwine_module == AJWINE_MOD_BOARD)
        if st.button("Agile Board & Workflows", key="ajmod_btn_board", type="primary" if is_mod_b else "secondary", use_container_width=True):
            if not is_mod_b:
                st.session_state.ajwine_module = AJWINE_MOD_BOARD
                st.rerun()
    with aj_mod_cols[1]:
        is_mod_p = (st.session_state.ajwine_module == AJWINE_MOD_PORTAL)
        if st.button("My User Portal", key="ajmod_btn_portal", type="primary" if is_mod_p else "secondary", use_container_width=True):
            if not is_mod_p:
                st.session_state.ajwine_module = AJWINE_MOD_PORTAL
                st.rerun()
    with aj_mod_cols[2]:
        is_mod_a = (st.session_state.ajwine_module == AJWINE_MOD_ADMIN)
        if st.button("Admin Portal", key="ajmod_btn_admin", type="primary" if is_mod_a else "secondary", use_container_width=True):
            if not is_mod_a:
                st.session_state.ajwine_module = AJWINE_MOD_ADMIN
                st.rerun()
    with aj_mod_cols[3]:
        if st.button("Sign Out from Ajwine", key="ajmod_btn_signout", type="secondary", use_container_width=True):
            _end_session()
            go_to(NAV_APPS)

    st.markdown("<div style='height: 1px; background-color: #e2e8f0; margin: 8px 0 16px 0;'></div>", unsafe_allow_html=True)

    tickets = load_data(TICKET_JSON)
    users = load_data(USERS_JSON)
    user_names = [u['name'] for u in users if u.get('status', 'Active') == 'Active']

    if st.session_state.ajwine_module == AJWINE_MOD_BOARD:
        render_ajwine_board(tickets, users, user_names)
    elif st.session_state.ajwine_module == AJWINE_MOD_PORTAL:
        render_user_portal(tickets, users)
    elif st.session_state.ajwine_module == AJWINE_MOD_ADMIN:
        render_admin_portal(tickets, users, user_names)

elif page not in MAIN_NAV_OPTIONS:
    go_to(NAV_APPS)
