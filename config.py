"""
Ei Workspace — Canonical Brand Tokens, Taxonomy, Templates & Required Cases.
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
LOGO_ICON_PATH = os.path.join(ASSETS_DIR, "ei_logo_icon.svg")
LOGO_HORIZ_PATH = os.path.join(ASSETS_DIR, "ei_logo_horizontal.svg")
FAVICON_PATH = os.path.join(ASSETS_DIR, "ei_logo_icon.png")

# --- ONE EI VIBRANT BRAND TOKENS ---
EI_LOGO = "#910d1a"          # Canonical Ei Crimson (Reserved for the Ei Logo Mark)
EI_LOGO_DARK = "#6f0a14"
EI_BRAND = "#0d9488"         # Primary Action Teal
EI_BRAND_FLOOR = "#0f766e"
EI_BRAND_LIGHT = "#ccfbf1"
EI_INDIGO = "#4f46e5"        # Secondary Creative Indigo
EI_CORAL = "#f97316"         # Warm Coral Accent
EI_AMBER = "#f59e0b"         # Warm Yellow-Pages Marigold
EI_VIOLET = "#7c3aed"        # Strategy & Insights Violet
EI_EMERALD = "#10b981"       # Success & Live Emerald
EI_ROSE = "#e11d48"          # Critical / Blocker Rose
EI_TEXT = "#18181b"
EI_TEXT_MID = "#475569"
EI_TEXT_LIGHT = "#64748b"
EI_BG_CANVAS = "#f6f8fc"
EI_BG_CARD = "#ffffff"
EI_BORDER = "#e2e8f0"

# --- DATA FILES & COLLECTIONS ---
TICKET_JSON = "tickets_db.json"
DIRECTORY_JSON = "directory_db.json"
USERS_JSON = "users_db.json"
TEAMS_JSON = "teams_db.json"
ISSUE_CHECKLISTS_JSON = "issue_checklists_db.json"

COLLECTION_MAP = {
    TICKET_JSON: "tickets",
    "tickets": "tickets",
    DIRECTORY_JSON: "directory",
    "directory": "directory",
    USERS_JSON: "users",
    "users": "users",
    TEAMS_JSON: "teams",
    "teams": "teams",
    ISSUE_CHECKLISTS_JSON: "issue_checklists",
    "issue_checklists": "issue_checklists",
}

# --- DEPARTMENTS & TEAMS ---
DEPARTMENTS_LIST = [
    "Technology & Product Engineering",
    "Assessment, Research & Pedagogy",
    "Growth, Marketing & Digital Campaigns",
    "School Operations & Client Success",
    "Commercial, Partnerships & Sales",
    "Executive Leadership & Administration",
]

DEPARTMENT_TEAMS_MAP = {
    "Technology & Product Engineering": [
        "Core Engineering & Platform Team",
        "Data Engineering & SQL Analytics Team",
        "Frontend & UI/UX Design Team",
    ],
    "Assessment, Research & Pedagogy": [
        "ASSET Talent Search (ATS) Team",
        "Skill Book & Learning Analytics Team",
        "Item Development & Psychometrics Team",
    ],
    "Growth, Marketing & Digital Campaigns": [
        "Campaigns & Content Strategy Team",
        "Digital Marketing & Broadcast Team",
        "Creative Design & Media Team",
    ],
    "School Operations & Client Success": [
        "School Relationship Management Team",
        "Test Administration & Logistics Team",
        "Customer Support & Resolution Team",
    ],
    "Commercial, Partnerships & Sales": [
        "Institutional Partnerships Team",
        "Enterprise Sales & Revenue Team",
        "Account Strategy & Expansion Team",
    ],
    "Executive Leadership & Administration": [
        "Operations Leadership Team",
        "Finance & Resource Governance Team",
    ],
}

TEAMS_LIST = [team for sublist in DEPARTMENT_TEAMS_MAP.values() for team in sublist]

# Maps legacy/inconsistent team names to canonical TEAMS_LIST values
LEGACY_TEAM_ALIAS_MAP = {
    "Technology & Engineering Team": "Core Engineering & Platform Team",
    "ATS Team (Talent Search)": "ASSET Talent Search (ATS) Team",
    "Skill Book & Analytics Team": "Skill Book & Learning Analytics Team",
    "Marketing & Campaigns Team": "Campaigns & Content Strategy Team",
    "General Operations": "Operations Leadership Team",
    "General Operations Team": "Operations Leadership Team",
}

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
    "Viewer",
]

# --- AJWINE TAXONOMY (FLAT VECTOR ICONS ONLY) ---
AJWINE_ISSUE_TYPES = {
    "Story": {"svg": "sparkles", "mat": ":material/auto_awesome:", "color": "#0d9488", "bg": "#ccfbf1", "border": "#5eead4", "desc": "User story, capability, or dashboard feature"},
    "Bug": {"svg": "bug", "mat": ":material/bug_report:", "color": "#e11d48", "bg": "#ffe4e6", "border": "#fda4af", "desc": "Defect, broken flow, or data discrepancy"},
    "Task": {"svg": "bolt", "mat": ":material/bolt:", "color": "#4f46e5", "bg": "#e0e7ff", "border": "#a5b4fc", "desc": "Operational work, SQL extraction, or maintenance"},
    "Campaign": {"svg": "megaphone", "mat": ":material/campaign:", "color": "#ea580c", "bg": "#ffedd5", "border": "#fdba74", "desc": "Poster, copy, email or WhatsApp campaign"},
    "Epic": {"svg": "rocket", "mat": ":material/rocket_launch:", "color": "#7c3aed", "bg": "#ede9fe", "border": "#c4b5fd", "desc": "High-level strategic initiative or milestone"},
    "Sub-task": {"svg": "clipboard_check", "mat": ":material/checklist:", "color": "#475569", "bg": "#f1f5f9", "border": "#cbd5e1", "desc": "Granular checklist action item"},
}

DEFAULT_ISSUE_CHECKLISTS = {
    "Story": [
        "Confirm requirements and acceptance criteria",
        "Build and test feature or dashboard deliverable",
        "Share preview and collect stakeholder sign-off",
    ],
    "Bug": [
        "Reproduce issue and identify root cause",
        "Implement fix and verify edge cases",
        "Confirm resolution with requester",
    ],
    "Task": [
        "Review scope, inputs, and dependencies",
        "Execute task deliverables",
        "Verify output quality before completion",
    ],
    "Campaign": [
        "Finalize creative copy, visuals, and target audience",
        "Verify links, dates, and brand guidelines",
        "Publish campaign and confirm delivery metrics",
    ],
    "Epic": [
        "Define milestones and linked tickets",
        "Review timeline and team capacity",
        "Confirm final milestone sign-off",
    ],
    "Sub-task": [
        "Complete sub-task deliverable",
        "Update parent ticket status",
    ],
}

AJWINE_STATUSES = [
    "Backlog",
    "To Do",
    "In Progress",
    "In Review",
    "Blocked",
    "Done",
]

STATUS_META = {
    "Backlog": {"svg": "inbox", "color": "#475569", "bg": "#f1f5f9", "border": "#cbd5e1", "dot": "#64748b", "accent": "#64748b"},
    "To Do": {"svg": "layers", "color": "#4338ca", "bg": "#eef2ff", "border": "#c7d2fe", "dot": "#4f46e5", "accent": "#6366f1"},
    "In Progress": {"svg": "bolt", "color": "#0f766e", "bg": "#ccfbf1", "border": "#5eead4", "dot": "#0d9488", "accent": "#14b8a6"},
    "In Review": {"svg": "eye", "color": "#7c3aed", "bg": "#f3e8ff", "border": "#d8b4fe", "dot": "#8b5cf6", "accent": "#8b5cf6"},
    "Blocked": {"svg": "alert_triangle", "color": "#be123c", "bg": "#ffe4e6", "border": "#fda4af", "dot": "#e11d48", "accent": "#f43f5e"},
    "Done": {"svg": "check_circle", "color": "#047857", "bg": "#d1fae5", "border": "#6ee7b7", "dot": "#10b981", "accent": "#10b981"},
}

AJWINE_PRIORITIES = {
    "Critical": {"level": 1, "svg": "alert_circle", "color": "#e11d48", "bg": "#ffe4e6", "sla_response": "2 hrs", "sla_resolve": "1 business day", "sla_days": 1},
    "High": {"level": 2, "svg": "flag", "color": "#ea580c", "bg": "#ffedd5", "sla_response": "4 hrs", "sla_resolve": "2 business days", "sla_days": 2},
    "Medium": {"level": 3, "svg": "activity", "color": "#d97706", "bg": "#fef3c7", "sla_response": "1 business day", "sla_resolve": "5 business days", "sla_days": 5},
    "Low": {"level": 4, "svg": "check", "color": "#059669", "bg": "#d1fae5", "sla_response": "2 business days", "sla_resolve": "10 business days", "sla_days": 10},
}

DEADLINE_STATUSES = [
    "Pending Acceptance",
    "Accepted",
    "Proposed",
]

DEADLINE_STATUS_META = {
    "Pending Acceptance": {"label": "Awaiting Acceptance", "color": "#d97706", "bg": "#fef3c7", "border": "#fde68a"},
    "Accepted": {"label": "Deadline Accepted", "color": "#059669", "bg": "#d1fae5", "border": "#6ee7b7"},
    "Proposed": {"label": "New Date Proposed", "color": "#7c3aed", "bg": "#ede9fe", "border": "#c4b5fd"},
}

PRIORITY_INT_TO_STR = {1: "Critical", 2: "High", 3: "Medium", 4: "Low"}

SUPPORT_TYPES = [
    "New Dashboard Creation",
    "Existing Dashboard Modification",
    "Bug / Error Resolution",
    "Data Extraction & SQL Help",
    "Poster & Creative Graphic Design",
    "Content Creation & Copywriting",
    "Email Campaign Setup & Broadcast",
    "WhatsApp Campaign & Automation",
    "Social Media & Marketing Campaign",
    "Video / Multimedia Editing",
    "School & ATS Operations Support",
    "Consultation & System Architecture",
    "Other / Custom Request",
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
    "Data & Analytics Pipeline",
]

DEFAULT_SPRINTS = [
    "Sprint 1 - Q4 Launch",
    "Sprint 2 - Scale & Enhancements",
    "Backlog",
]

DEFAULT_EPICS = [
    "ASSET Talent Search 2026 Scale",
    "Skill Book Analytics & Revenue Hub",
    "Marketing & Campaign Automation",
    "Platform Infrastructure & Performance",
    "General Operational Support",
]

RESOLUTION_OPTIONS = [
    "Done / Completed",
    "Fixed",
    "Cannot Reproduce",
    "Duplicate",
    "Won't Do",
]

STORY_POINT_HELP_TEXT = (
    "Fibonacci Story Points (Estimated Hours ≈ Story Points × 2):\n"
    "• 1 pt (~1-2 hrs): Typo, minor copy or config tweak\n"
    "• 2 pts (~2-4 hrs): Routine update, small SQL or design asset\n"
    "• 3 pts (~4-8 hrs / 1 day): Standard feature, chart, or bug fix\n"
    "• 5 pts (~2-3 days): Multi-component feature or integration\n"
    "• 8 pts (~4-5 days): High-complexity workflow or architecture\n"
    "• 13 pts (2+ wks): Epic-scale — break down before sprint"
)

# --- CLEAN 1-CLICK REQUEST & ISSUE TEMPLATES (ALL REQUIRED CASES IN HAND) ---
REQUEST_TEMPLATES = [
    {
        "id": "tpl_new_dashboard",
        "svg": "chart_bar",
        "mat": ":material/bar_chart:",
        "color": "#0d9488",
        "label": "New Dashboard",
        "tag": "Analytics · Story",
        "short_desc": "Build a new executive or school analytics dashboard with KPIs & filters.",
        "support_type": "New Dashboard Creation",
        "issue_type": "Story",
        "priority": "High",
        "story_points": 5,
        "team": "Data Engineering & SQL Analytics Team",
        "component": "Data & Analytics Pipeline",
        "epic": "Skill Book Analytics & Revenue Hub",
        "summary": "Build interactive KPI & regional performance dashboard",
        "requirements": (
            "- Target Audience: Leadership / Regional Managers\n"
            "- Key KPIs: Adoption count, Revenue, Conversion %, YoY Delta\n"
            "- Required Filters: State, City, Account Owner, Date Range\n"
            "- Export Format: CSV download + summary cards"
        ),
        "description": (
            "As an operations lead, I need a centralized dashboard to monitor live adoption "
            "and conversion metrics across schools without manual spreadsheet compilation."
        ),
        "subtasks": [
            "Confirm data schema & KPI definitions with stakeholder",
            "Build SQL aggregation queries & validate totals",
            "Design dashboard layout & interactive filters",
            "Stakeholder UAT sign-off & publish to Directory",
        ],
    },
    {
        "id": "tpl_dashboard_mod",
        "svg": "sliders",
        "mat": ":material/tune:",
        "color": "#4f46e5",
        "label": "Dashboard Update",
        "tag": "Enhancement · Task",
        "short_desc": "Add filters, columns, charts, or refresh logic to an existing dashboard.",
        "support_type": "Existing Dashboard Modification",
        "issue_type": "Task",
        "priority": "Medium",
        "story_points": 3,
        "team": "Skill Book & Learning Analytics Team",
        "component": "Skill Book Dashboard",
        "epic": "Skill Book Analytics & Revenue Hub",
        "summary": "Add new filter & drilldown column to existing dashboard",
        "requirements": (
            "- Target Dashboard: [Specify Dashboard Name]\n"
            "- Requested Change: Add new filter / metric column / export field\n"
            "- Expected Behavior: Filtered totals update dynamically"
        ),
        "description": (
            "Enhance an existing production dashboard with additional analytical slicing "
            "requested by regional managers during weekly reviews."
        ),
        "subtasks": [
            "Audit existing query & UI component",
            "Implement requested filter / chart update",
            "Verify numbers match source database",
        ],
    },
    {
        "id": "tpl_bug_report",
        "svg": "bug",
        "mat": ":material/bug_report:",
        "color": "#e11d48",
        "label": "Bug / Data Issue",
        "tag": "Incident · Bug",
        "short_desc": "Report a broken screen, incorrect count, login error, or sync mismatch.",
        "support_type": "Bug / Error Resolution",
        "issue_type": "Bug",
        "priority": "Critical",
        "story_points": 3,
        "team": "Core Engineering & Platform Team",
        "component": "ASSET Talent Search Portal",
        "epic": "Platform Infrastructure & Performance",
        "summary": "Fix data discrepancy / runtime error on production portal",
        "requirements": (
            "- Affected Tool / URL: [Paste link]\n"
            "- Steps to Reproduce:\n  1. Open portal and apply filter\n  2. Observe mismatch / error\n"
            "- Expected vs Actual Result: [Describe exact values]"
        ),
        "description": (
            "Production issue impacting user workflows or reporting accuracy. Requires root-cause "
            "diagnosis, verified patch, and regression check."
        ),
        "subtasks": [
            "Reproduce issue and capture logs / screenshots",
            "Identify root cause & apply fix",
            "Verify fix in production & close with requester",
        ],
    },
    {
        "id": "tpl_sql_extract",
        "svg": "database",
        "mat": ":material/database:",
        "color": "#0284c7",
        "label": "SQL / Data Extract",
        "tag": "Data · Task",
        "short_desc": "Request a one-time or recurring SQL export, PAN audit, or cohort list.",
        "support_type": "Data Extraction & SQL Help",
        "issue_type": "Task",
        "priority": "Medium",
        "story_points": 2,
        "team": "Data Engineering & SQL Analytics Team",
        "component": "Data & Analytics Pipeline",
        "epic": "ASSET Talent Search 2026 Scale",
        "summary": "Extract filtered school & student cohort dataset (CSV/XLSX)",
        "requirements": (
            "- Required Columns: School Code, School Name, City, State, Qualifiers, Registered\n"
            "- Cohort Criteria: Academic Year 2025-26, active partner schools\n"
            "- Output Format: Clean CSV / Excel ready for campaign import"
        ),
        "description": (
            "Need an audited data extract from the master database to support regional outreach "
            "and leadership reporting."
        ),
        "subtasks": [
            "Write & optimize SQL query",
            "Run duplicate & null-check validation",
            "Deliver verified CSV to requester",
        ],
    },
    {
        "id": "tpl_creative_poster",
        "svg": "palette",
        "mat": ":material/palette:",
        "color": "#ea580c",
        "label": "Poster & Creative",
        "tag": "Marketing · Campaign",
        "short_desc": "Design event posters, social banners, brochures, or webinar visuals.",
        "support_type": "Poster & Creative Graphic Design",
        "issue_type": "Campaign",
        "priority": "Medium",
        "story_points": 2,
        "team": "Creative Design & Media Team",
        "component": "Marketing & Creative Campaigns",
        "epic": "Marketing & Campaign Automation",
        "summary": "Design branded campaign banners & social media creatives",
        "requirements": (
            "- Deliverables: 1080x1080 (Instagram/LinkedIn), 1920x1080 (Banner), A4 PDF\n"
            "- Key Headline & CTA: [Event / Program Name & Registration Link]\n"
            "- Brand Guidelines: One Ei palette, official Ei logo mark"
        ),
        "description": (
            "Create visual collateral to drive registrations and awareness for an upcoming Ei "
            "academic initiative or webinar."
        ),
        "subtasks": [
            "Finalize copy & key dates with campaign owner",
            "Create initial design draft in Figma/Canva",
            "Incorporate review feedback & export final assets",
        ],
    },
    {
        "id": "tpl_email_whatsapp",
        "svg": "megaphone",
        "mat": ":material/campaign:",
        "color": "#d97706",
        "label": "Email / WhatsApp Blast",
        "tag": "Broadcast · Campaign",
        "short_desc": "Configure automated email/WhatsApp campaign sequences & badge sends.",
        "support_type": "Email Campaign Setup & Broadcast",
        "issue_type": "Campaign",
        "priority": "High",
        "story_points": 3,
        "team": "Digital Marketing & Broadcast Team",
        "component": "Mail Automation Engine",
        "epic": "Marketing & Campaign Automation",
        "summary": "Configure & launch targeted Email / WhatsApp campaign broadcast",
        "requirements": (
            "- Channel: Email Automation / WhatsApp Broadcast\n"
            "- Target Audience Segment: [Verified PAN / School Lead list]\n"
            "- Schedule Window: [Date & Time IST]\n"
            "- Tracking: Delivery rate, open rate, and CTA click logs"
        ),
        "description": (
            "Set up audience list, responsive message template, test send, and scheduled dispatch "
            "for stakeholder communication."
        ),
        "subtasks": [
            "Validate recipient CSV & deduplicate contacts",
            "Configure template & run internal test dispatch",
            "Execute broadcast & share delivery summary",
        ],
    },
    {
        "id": "tpl_school_ops",
        "svg": "building",
        "mat": ":material/school:",
        "color": "#059669",
        "label": "School / ATS Support",
        "tag": "Operations · Task",
        "short_desc": "School onboarding, PAN verification, dashboard links, or credential help.",
        "support_type": "School & ATS Operations Support",
        "issue_type": "Task",
        "priority": "High",
        "story_points": 2,
        "team": "School Relationship Management Team",
        "component": "School Dashboards Directory",
        "epic": "ASSET Talent Search 2026 Scale",
        "summary": "Onboard partner school & verify ATS portal access",
        "requirements": (
            "- School Name & Code: [Enter School Name / Code]\n"
            "- Issue / Need: Generate school dashboard link, sync PAN records, or issue badges\n"
            "- Primary Contact: [Principal / Coordinator Email]"
        ),
        "description": (
            "Operational request from School Relationship team to ensure seamless partner school "
            "experience and accurate live reporting."
        ),
        "subtasks": [
            "Verify school record in master database",
            "Provision dashboard link / verify PAN status",
            "Confirm access with school coordinator",
        ],
    },
    {
        "id": "tpl_architecture",
        "svg": "cpu",
        "mat": ":material/architecture:",
        "color": "#7c3aed",
        "label": "Architecture / API",
        "tag": "Engineering · Story",
        "short_desc": "Plan a new integration, automation pipeline, or technical consultation.",
        "support_type": "Consultation & System Architecture",
        "issue_type": "Story",
        "priority": "Medium",
        "story_points": 5,
        "team": "Core Engineering & Platform Team",
        "component": "Lead Management System",
        "epic": "Platform Infrastructure & Performance",
        "summary": "Design system integration & automated sync architecture",
        "requirements": (
            "- Platforms Involved: [e.g., CRM, ATS Portal, Skill Book Dashboard, Email Automation]\n"
            "- Objective: Automate manual workflow and reduce sync latency\n"
            "- Security / Access Needs: Role-based permissions & audit logging"
        ),
        "description": (
            "Technical discovery and architecture proposal to scale platform reliability and "
            "connect internal Ei tools seamlessly."
        ),
        "subtasks": [
            "Map current workflow bottlenecks & dependencies",
            "Draft architecture & API contract",
            "Review with Engineering & Ops leadership",
        ],
    },
]

# --- REQUIRED CASES SEED PACK (COVERS EVERY WORKFLOW STATE, TYPE, PRIORITY & TEAM) ---
REQUIRED_CASES_SEED = [
    {
        "id": "EI-1001",
        "summary": "ATS 2026 India Dashboard: Fix regional conversion percentage mismatch for West Zone",
        "issue_type": "Bug",
        "name": "Neha Patel",
        "email": "neha.patel@ei.study",
        "type": "Bug / Error Resolution",
        "priority": 1,
        "priority_str": "Critical",
        "url": "https://ats-in.ei-lab.study/",
        "requirements": "Conversion rate for Maharashtra & Gujarat schools excludes earlier qualifiers in live sync. Reconcile denominator against 31,421 total qualifiers.",
        "description": "Regional managers reported a 0.6% variance between the consolidated school table export and the top KPI card on the ATS India Dashboard.",
        "assigned_to": "Vijeta",
        "story_points": 3,
        "estimated_hours": 6.0,
        "logged_hours": 3.5,
        "work_logs": [
            {"author": "Vijeta", "hours": 2.0, "date": "2026-11-15 11:30", "description": "Traced aggregation discrepancy to earlier-qualifier join filter"},
            {"author": "Vijeta", "hours": 1.5, "date": "2026-11-16 14:15", "description": "Patched SQL view and verified against 337 school records"},
        ],
        "blocked_by": "",
        "sprint": "Sprint 1 - Q4 Launch",
        "epic": "ASSET Talent Search 2026 Scale",
        "team": "Core Engineering & Platform Team",
        "component": "ASSET Talent Search Portal",
        "labels": ["ats-2026", "data-integrity", "p1-hotfix"],
        "due_date": "2026-12-05",
        "status": "In Progress",
        "resolution": "",
        "subtasks": [
            {"title": "Reproduce variance on West Zone export", "done": True},
            {"title": "Fix SQL aggregation for earlier qualifiers", "done": True},
            {"title": "Deploy patch & confirm with Neha Patel", "done": False},
        ],
        "comments": [
            {"author": "Neha Patel", "timestamp": "2026-11-15 09:40", "text": "Flagged during Monday morning leadership review — West Zone totals need to match before Friday's board deck."},
            {"author": "Vijeta", "timestamp": "2026-11-16 14:20", "text": "Root cause isolated! Deploying verified fix to staging for final QA."},
        ],
        "assigned_history": [
            {"from_status": "Created", "to_status": "To Do", "assigned_to": "Vijeta", "by": "Neha Patel", "timestamp": "2026-11-15 09:35", "note": "Submitted via Bug Report template"},
            {"from_status": "To Do", "to_status": "In Progress", "assigned_to": "Vijeta", "by": "Vijeta", "timestamp": "2026-11-15 10:15", "note": "Started investigation"},
        ],
        "timestamp": "2026-11-15 09:35",
    },
    {
        "id": "EI-1002",
        "summary": "Skill Book Dashboard: Add State & City headroom comparison view",
        "issue_type": "Story",
        "name": "Arun Kumar",
        "email": "arun.kumar@ei.study",
        "type": "New Dashboard Creation",
        "priority": 2,
        "priority_str": "High",
        "url": "https://skill-book-dashboard.ei-lab.study/",
        "requirements": "Add side-by-side headroom vs realized revenue chart by State/UT with Account Owner & ACAD Consultant drilldowns and CSV export.",
        "description": "Leadership wants to identify top 15 under-penetrated cities for Q4 Skill Book retention & new-school expansion.",
        "assigned_to": "Priya Sharma",
        "story_points": 5,
        "estimated_hours": 10.0,
        "logged_hours": 7.0,
        "work_logs": [
            {"author": "Priya Sharma", "hours": 4.0, "date": "2026-11-14 16:00", "description": "Built headroom metric model and geospatial aggregation"},
            {"author": "Priya Sharma", "hours": 3.0, "date": "2026-11-16 12:00", "description": "Implemented interactive table & filter bindings"},
        ],
        "blocked_by": "",
        "sprint": "Sprint 1 - Q4 Launch",
        "epic": "Skill Book Analytics & Revenue Hub",
        "team": "Skill Book & Learning Analytics Team",
        "component": "Skill Book Dashboard",
        "labels": ["skillbook", "analytics", "q4-okr"],
        "due_date": "2026-12-08",
        "status": "In Review",
        "resolution": "",
        "subtasks": [
            {"title": "Validate headroom formula with Finance", "done": True},
            {"title": "Build interactive State/City chart", "done": True},
            {"title": "Final stakeholder review by Arun Kumar", "done": False},
        ],
        "comments": [
            {"author": "Priya Sharma", "timestamp": "2026-11-16 12:15", "text": "Ready for review — please check the City drilldown export button."},
        ],
        "assigned_history": [
            {"from_status": "Created", "to_status": "To Do", "assigned_to": "Priya Sharma", "by": "Arun Kumar", "timestamp": "2026-11-12 10:00", "note": "Q4 roadmap item"},
            {"from_status": "To Do", "to_status": "In Progress", "assigned_to": "Priya Sharma", "by": "Priya Sharma", "timestamp": "2026-11-13 09:30", "note": "Development started"},
            {"from_status": "In Progress", "to_status": "In Review", "assigned_to": "Priya Sharma", "by": "Priya Sharma", "timestamp": "2026-11-16 12:15", "note": "Submitted for UAT review"},
        ],
        "timestamp": "2026-11-12 10:00",
    },
    {
        "id": "EI-1003",
        "summary": "Launch ATS 2026 Qualifier Email & WhatsApp Registration Reminder Broadcast",
        "issue_type": "Campaign",
        "name": "Rohan Verma",
        "email": "rohan.verma@ei.study",
        "type": "Email Campaign Setup & Broadcast",
        "priority": 2,
        "priority_str": "High",
        "url": "https://mail-automation-ei.streamlit.app/",
        "requirements": "Segment 12,400 qualified students who have not yet registered. Prepare personalized email + WhatsApp copy with PAN lookup link.",
        "description": "Drive conversion from 2.4% toward 6.0% target ahead of the December registration deadline.",
        "assigned_to": "Rohan Verma",
        "story_points": 3,
        "estimated_hours": 6.0,
        "logged_hours": 1.0,
        "work_logs": [
            {"author": "Rohan Verma", "hours": 1.0, "date": "2026-11-16 10:00", "description": "Drafted email & WhatsApp templates for approval"},
        ],
        "blocked_by": "EI-1001",
        "sprint": "Sprint 1 - Q4 Launch",
        "epic": "Marketing & Campaign Automation",
        "team": "Digital Marketing & Broadcast Team",
        "component": "Mail Automation Engine",
        "labels": ["campaign", "whatsapp", "ats-conversion"],
        "due_date": "2026-12-06",
        "status": "Blocked",
        "resolution": "",
        "subtasks": [
            {"title": "Finalize bilingual email & WhatsApp copy", "done": True},
            {"title": "Sync verified non-registered PAN list", "done": False},
            {"title": "Run test batch & schedule live send", "done": False},
        ],
        "comments": [
            {"author": "Rohan Verma", "timestamp": "2026-11-16 15:00", "text": "Waiting on EI-1001 West Zone data reconciliation so we don't email already-registered students."},
        ],
        "assigned_history": [
            {"from_status": "Created", "to_status": "To Do", "assigned_to": "Rohan Verma", "by": "Rohan Verma", "timestamp": "2026-11-14 11:00", "note": "Campaign scheduled"},
            {"from_status": "To Do", "to_status": "Blocked", "assigned_to": "Rohan Verma", "by": "Rohan Verma", "timestamp": "2026-11-16 15:00", "note": "Blocked by EI-1001 qualifier list sync"},
        ],
        "timestamp": "2026-11-14 11:00",
    },
    {
        "id": "EI-1004",
        "summary": "Design Misconception-Mastery Webinar Series Posters & Social Kit",
        "issue_type": "Campaign",
        "name": "Priya Sharma",
        "email": "priya.sharma@ei.study",
        "type": "Poster & Creative Graphic Design",
        "priority": 3,
        "priority_str": "Medium",
        "url": "https://academy.ei-lab.study/",
        "requirements": "Create 4 branded creatives (Math, Science, Social Studies, SkillBook V2) in 1080x1080 and 1920x1080 formats with QR registration link.",
        "description": "Support December educator webinar calendar visibility across LinkedIn, Instagram, and school WhatsApp groups.",
        "assigned_to": "Rohan Verma",
        "story_points": 2,
        "estimated_hours": 4.0,
        "logged_hours": 0.0,
        "work_logs": [],
        "blocked_by": "",
        "sprint": "Sprint 1 - Q4 Launch",
        "epic": "Marketing & Campaign Automation",
        "team": "Campaigns & Content Strategy Team",
        "component": "Webinar Calendar Hub",
        "labels": ["creative", "webinar", "branding"],
        "due_date": "2026-12-10",
        "status": "To Do",
        "resolution": "",
        "subtasks": [
            {"title": "Confirm presenter headshots & session timings", "done": True},
            {"title": "Export final PNG/PDF assets", "done": False},
        ],
        "comments": [],
        "assigned_history": [
            {"from_status": "Created", "to_status": "To Do", "assigned_to": "Rohan Verma", "by": "Priya Sharma", "timestamp": "2026-11-15 16:45", "note": "Submitted via Poster & Creative template"},
        ],
        "timestamp": "2026-11-15 16:45",
    },
    {
        "id": "EI-1005",
        "summary": "Extract Master PAN Audit CSV for 45 New Partner Schools in South Zone",
        "issue_type": "Task",
        "name": "Neha Patel",
        "email": "neha.patel@ei.study",
        "type": "Data Extraction & SQL Help",
        "priority": 2,
        "priority_str": "High",
        "url": "https://ats-schools.ei-lab.study/admin",
        "requirements": "Generate audited CSV containing School Code, PAN, Student Name, Grade, and Qualification Status for Campaign Checker upload.",
        "description": "School coordinators need verified lists prior to parent orientation webinars next week.",
        "assigned_to": "Neha Patel",
        "story_points": 2,
        "estimated_hours": 4.0,
        "logged_hours": 1.5,
        "work_logs": [
            {"author": "Neha Patel", "hours": 1.5, "date": "2026-11-16 11:00", "description": "Pulled South Zone school codes and cross-checked active cohorts"},
        ],
        "blocked_by": "",
        "sprint": "Sprint 1 - Q4 Launch",
        "epic": "ASSET Talent Search 2026 Scale",
        "team": "School Relationship Management Team",
        "component": "School Dashboards Directory",
        "labels": ["sql", "south-zone", "school-ops"],
        "due_date": "2026-12-07",
        "status": "In Progress",
        "resolution": "",
        "subtasks": [
            {"title": "Run Master Data Campaign Checker validation", "done": True},
            {"title": "Share verified links with 45 school coordinators", "done": False},
        ],
        "comments": [],
        "assigned_history": [
            {"from_status": "Created", "to_status": "To Do", "assigned_to": "Neha Patel", "by": "Neha Patel", "timestamp": "2026-11-15 13:00", "note": "Created for South Zone rollout"},
            {"from_status": "To Do", "to_status": "In Progress", "assigned_to": "Neha Patel", "by": "Neha Patel", "timestamp": "2026-11-16 10:30", "note": "Started PAN validation"},
        ],
        "timestamp": "2026-11-15 13:00",
    },
    {
        "id": "EI-1006",
        "summary": "Integrate Lead Management System with Skill Book Sales Commercial Portal",
        "issue_type": "Epic",
        "name": "Arun Kumar",
        "email": "arun.kumar@ei.study",
        "type": "Consultation & System Architecture",
        "priority": 3,
        "priority_str": "Medium",
        "url": "https://lead-management-system.ei-lab.study/",
        "requirements": "Sync qualified school leads directly into Commercial Proposal drafts with automatic account owner mapping and status webhooks.",
        "description": "Eliminate duplicate manual lead entry between the Sales CRM and the B2B Commercial Checkout Portal.",
        "assigned_to": "Unassigned",
        "story_points": 8,
        "estimated_hours": 16.0,
        "logged_hours": 0.0,
        "work_logs": [],
        "blocked_by": "",
        "sprint": "Backlog",
        "epic": "Platform Infrastructure & Performance",
        "team": "Core Engineering & Platform Team",
        "component": "Lead Management System",
        "labels": ["architecture", "crm-sync", "q1-roadmap"],
        "due_date": "2026-12-22",
        "status": "Backlog",
        "resolution": "",
        "subtasks": [
            {"title": "Document LMS & Commercial Portal API payloads", "done": False},
            {"title": "Design idempotent webhook handler", "done": False},
            {"title": "Pilot with Enterprise Sales team", "done": False},
        ],
        "comments": [],
        "assigned_history": [
            {"from_status": "Created", "to_status": "Backlog", "assigned_to": "Unassigned", "by": "Arun Kumar", "timestamp": "2026-11-13 17:00", "note": "Added to product backlog for Sprint 2 grooming"},
        ],
        "timestamp": "2026-11-13 17:00",
    },
    {
        "id": "EI-1007",
        "summary": "Automate Verifiable Open Badges Dispatch for October Math Workshop Attendees",
        "issue_type": "Task",
        "name": "Priya Sharma",
        "email": "priya.sharma@ei.study",
        "type": "WhatsApp Campaign & Automation",
        "priority": 4,
        "priority_str": "Low",
        "url": "https://badge-self-mu.vercel.app/",
        "requirements": "Upload 210 verified educator emails, set Mastery proficiency badge template, and archive delivery confirmation log.",
        "description": "Issue digital credentials to educators who completed the October Misconception-Mastery Math workshop.",
        "assigned_to": "Vijeta",
        "story_points": 2,
        "estimated_hours": 4.0,
        "logged_hours": 3.5,
        "work_logs": [
            {"author": "Vijeta", "hours": 3.5, "date": "2026-11-14 15:30", "description": "Validated 210 attendees and dispatched verifiable badges via Automated Badge E-mailer"},
        ],
        "blocked_by": "",
        "sprint": "Sprint 1 - Q4 Launch",
        "epic": "General Operational Support",
        "team": "Core Engineering & Platform Team",
        "component": "Badge E-mailer",
        "labels": ["badges", "webinar", "automation"],
        "due_date": "2026-11-15",
        "status": "Done",
        "resolution": "Done / Completed",
        "subtasks": [
            {"title": "Verify attendance sheet & emails", "done": True},
            {"title": "Dispatch 210 open badges & verify bounce rate < 1%", "done": True},
        ],
        "comments": [
            {"author": "Vijeta", "timestamp": "2026-11-14 15:45", "text": "All 210 badges delivered with 99.5% delivery success."},
        ],
        "assigned_history": [
            {"from_status": "Created", "to_status": "To Do", "assigned_to": "Vijeta", "by": "Priya Sharma", "timestamp": "2026-11-12 11:00", "note": "Post-webinar badge dispatch"},
            {"from_status": "To Do", "to_status": "Done", "assigned_to": "Vijeta", "by": "Vijeta", "timestamp": "2026-11-14 15:45", "note": "Completed & verified"},
        ],
        "timestamp": "2026-11-12 11:00",
    },
    {
        "id": "EI-1008",
        "summary": "School Dashboards Directory: Add Copy-Link toast & State quick filter",
        "issue_type": "Story",
        "name": "Neha Patel",
        "email": "neha.patel@ei.study",
        "type": "Existing Dashboard Modification",
        "priority": 3,
        "priority_str": "Medium",
        "url": "https://ats-schools.ei-lab.study/directory",
        "requirements": "Add visual confirmation toast on Copy Link click and allow filtering 337 partner schools by State.",
        "description": "Improves daily efficiency for School Relationship Managers sharing school-specific dashboard URLs.",
        "assigned_to": "Vijeta",
        "story_points": 3,
        "estimated_hours": 6.0,
        "logged_hours": 0.0,
        "work_logs": [],
        "blocked_by": "",
        "sprint": "Sprint 2 - Scale & Enhancements",
        "epic": "ASSET Talent Search 2026 Scale",
        "team": "Frontend & UI/UX Design Team",
        "component": "School Dashboards Directory",
        "labels": ["ux", "directory", "quick-win"],
        "due_date": "2026-12-14",
        "status": "To Do",
        "resolution": "",
        "subtasks": [
            {"title": "Add State dropdown to directory search bar", "done": False},
            {"title": "Add clipboard confirmation toast notification", "done": False},
        ],
        "comments": [],
        "assigned_history": [
            {"from_status": "Created", "to_status": "To Do", "assigned_to": "Vijeta", "by": "Neha Patel", "timestamp": "2026-11-16 09:00", "note": "Added to Sprint 2"},
        ],
        "timestamp": "2026-11-16 09:00",
    },
]

# --- DEFAULT USERS SEED ---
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
        "status": "Active",
    },
    {
        "id": "USR-1001",
        "name": "Vijeta",
        "email": "vijeta@ei.study",
        "role": "Administrator",
        "department": "Technology & Product Engineering",
        "team": "Core Engineering & Platform Team",
        "portal_password": "user123",
        "email_password": "",
        "status": "Active",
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
        "status": "Active",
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
        "status": "Active",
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
        "status": "Active",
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
        "status": "Active",
    },
]
