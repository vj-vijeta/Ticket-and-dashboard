"""
Ei Workspace — Interactive Guided Tour, Section-by-Section Manual,
Role Permissions ("Who Can Do What"), Operational Playbooks (Creating Teams, Onboarding, CMS),
and Complete Functions & Metrics Glossary. (100% Flat Vector Icons, Zero Emojis.)
"""
import html

import pandas as pd
import streamlit as st

from components import render_page_header, render_story_point_help_box
from config import AJWINE_PRIORITIES
from icons import icon_tile, svg_icon


def _esc(val):
    return html.escape(str(val or ""))


# ============================================================
# CANONICAL SECTION GUIDE DATA (USED BY TOUR, HELP DRAWER & HUB)
# ============================================================
SECTION_GUIDES = {
    "Home": {
        "product": "Ei Ajwine",
        "title": "Home Command Center",
        "svg": "home",
        "color": "#0d9488",
        "access": "Everyone (personalized when signed in)",
        "significance": "Gives leaders and team members an instant 5-second operational pulse without digging through boards or spreadsheets.",
        "how_to": [
            "Use the 3 top launch cards to immediately raise a request, open the active Sprint Board, or jump to Ei Apps & Guides.",
            "Scan the 4 KPI cards (Active Issues, In Progress, Needs Attention, Sprint Velocity) to spot delivery bottlenecks.",
            "Click 'Open' on any item in the Priority & Blocker Queue to resolve escalations directly inside the Issue Command Center.",
        ],
        "functions": "Live KPI aggregation, Priority/Blocker auto-sorting, personalized Next-Up queue, 1-click product switcher.",
    },
    "Sprint Board": {
        "product": "Ei Ajwine",
        "title": "Sprint Board (Kanban & List)",
        "svg": "kanban",
        "color": "#4f46e5",
        "access": "Everyone can view & advance; signed-in actions are audit-logged under your name",
        "significance": "Visualizes real-time execution across workflow stages so teams eliminate hidden work, expose blockers immediately, and maintain delivery flow.",
        "how_to": [
            "Click any Quick Focus pill (Critical / High, Bugs, In Progress, Blocked, My Assigned) to slice the board in 1 click.",
            "Click the primary stage button on any card (Start, Review, Complete, Unblock) to advance workflow with automatic audit logging.",
            "Click 'Details' on any card to open the full Issue Command Center modal (checklists, time logs, comments, blockers, edit fields).",
            "Switch between '4 Active Columns', 'All 6 Stages' (adds Backlog & Blocked columns), or 'Compact List' table view.",
        ],
        "functions": "1-click stage transitions, Blocker Alert strip, multi-token synonym search, Swimlane grouping (Team/Assignee/Priority/Component), Quick Add modal.",
    },
    "Create Request": {
        "product": "Ei Ajwine",
        "title": "New Request & Issue Intake",
        "svg": "plus",
        "color": "#ea580c",
        "access": "Everyone (no login required to submit)",
        "significance": "Standardizes incoming requests across Analytics, Engineering, Campaigns, and School Ops so nothing arrives via scattered chats without requirements.",
        "how_to": [
            "Optionally click a Template Pill (New Dashboard, Bug / Data Issue, SQL Extract, Poster & Creative, etc.) to pre-fill best-practice fields and starter subtasks.",
            "Choose 'Quick Support Request' for fast 6-field intake, or 'Detailed Agile Issue' when setting Story Points, Sprint, Epic, Due Date, and Blockers.",
            "Expand 'Reference Link & Email Notification Preferences' to choose who receives automatic email confirmations.",
        ],
        "functions": "8 built-in operational templates, auto-team routing by support category, automatic starter checklists, selective multi-recipient email alerts.",
    },
    "Planning & Roadmap": {
        "product": "Ei Ajwine",
        "title": "Planning & Strategic Roadmap",
        "svg": "calendar",
        "color": "#7c3aed",
        "access": "Team Members, Leads & Admins",
        "significance": "Bridges day-to-day ticket execution with quarterly strategic Epics, keeping sprint commitments realistic through Fibonacci estimation.",
        "how_to": [
            "In 'Backlog & Sprint Planner', select an unstarted ticket, assign its Target Sprint, Story Points, Estimated Hours, and Owner, then save.",
            "In 'Epics & Milestones', review completion percentages and health badges (Completed, In Flight, At Risk, Planned) across all strategic initiatives.",
            "Expand any Epic to inspect and open its linked issues directly.",
        ],
        "functions": "Backlog grooming queue, inline Sprint Planner, Epic completion & blocker-risk rollup.",
    },
    "Track Request": {
        "product": "Ei Ajwine",
        "title": "Track Request Status",
        "svg": "search",
        "color": "#7c3aed",
        "access": "Everyone (self-service lookup)",
        "significance": "Eliminates repetitive status-check emails by giving any requester transparent real-time milestone visibility using just a Ticket Key or work email.",
        "how_to": [
            "Enter a Ticket ID (e.g., EI-1001) or corporate email address, or click a Quick Jump ticket pill.",
            "Review the visual horizontal progress stepper, owner, checklist completion bar, and any blocker alerts.",
            "Expand Comments & Audit Timeline to post a follow-up question or review every status change.",
        ],
        "functions": "Self-service search by Key/Email/Name, visual 5-stage progress stepper, inline follow-up commenting.",
    },
    "Insights & Standup": {
        "product": "Ei Ajwine",
        "title": "Insights, Standup & Workflow SLA",
        "svg": "chart_bar",
        "color": "#0d9488",
        "access": "Everyone (Leadership & PMs use daily)",
        "significance": "Converts live board activity into executive velocity metrics, zero-effort daily standup summaries, and transparent SLA expectations.",
        "how_to": [
            "In 'Team Analytics', filter by Team to inspect Story Points by Status, Member Workload charts, and the Cross-Team Delivery Matrix (CSV exportable).",
            "In 'Standup Generator', pick a Sprint scope and copy or download the auto-formatted Markdown update for Slack, Zoho Cliq, or email.",
            "In 'Workflow & SLA', reference the official state transition rules and Priority response/resolution targets (P1 through P4).",
        ],
        "functions": "Velocity & workload bar charts, cross-team delivery matrix, Markdown standup generator, CSV/MD exporters, SVG state diagram.",
    },
    "Team Capacity": {
        "product": "Ei Ajwine",
        "title": "Team Capacity & Workload Rebalancer",
        "svg": "users",
        "color": "#7c3aed",
        "access": "View: Everyone | Rebalance Actions: Team Lead, Manager, Dept Head & Admin",
        "significance": "Prevents burnout and stalled queues by visualizing real-time story-point load per person and automatically shifting backlog work to teammates with bandwidth.",
        "how_to": [
            "Filter by Department or Team to inspect each member's active points, logged hours, and health badge (Available <=5p, Balanced 6-10p, Overloaded >10p).",
            "If signed in with Leadership or Admin privileges, click 'Execute Smart Workload Rebalance' to auto-assign unassigned tasks and relieve overloaded queues.",
            "Review 'Active Blockers & Critical Escalations' at the bottom to unblock dependencies immediately.",
        ],
        "functions": "Department/Team capacity filtering, visual load progress cards, automated Smart Workload Rebalancer, escalation list.",
    },
    "My Workspace": {
        "product": "Ei Ajwine",
        "title": "My Personal Workspace",
        "svg": "user",
        "color": "#0d9488",
        "access": "Signed-in Users (all roles)",
        "significance": "Provides every working professional a distraction-free personal workbench for assigned tasks, submitted requests, smooth task handovers, and personal work email setup.",
        "how_to": [
            "Use 'My Assigned Tasks' to move your own tickets across workflow stages without team noise.",
            "Check 'My Requests' to monitor every ticket you reported to other teams.",
            "In 'Handover & Profile', formally transfer tasks to a colleague with handover notes & email alerts, or link your Zoho Mail App Password and click 'Send Test Email'.",
        ],
        "functions": "Personal task board, submitted request tracker, structured handover workflow with emails, work email setup & verification.",
    },
    "Admin Console": {
        "product": "Ei Ajwine",
        "title": "Admin Console & Org Governance",
        "svg": "shield",
        "color": "#7c3aed",
        "access": "Administrators Only",
        "significance": "Central governance hub for ticket triage, requester/team leaderboards, onboarding team members, creating new Teams & Departments, publishing platforms to Ei Apps & Guides, and downloading workspace backups.",
        "how_to": [
            "Issue Triage: Filter, review, reassign, set resolution, notify stakeholders, or safely remove tickets.",
            "Users: Add or edit accounts with automatic Department -> Team selection.",
            "Teams & Departments: Create new Departments, add new Teams under any Department, or rename/remove teams live across the entire workspace.",
            "Apps & Guides Manager: Publish new tools or update descriptions and how-to guides in Ei Apps & Guides.",
        ],
        "functions": "Full ticket triage & safe removal, Top Requesters & Workload leaderboard, Team Member management, Dynamic Team & Department builder, Apps & Guides publishing, Starter Cases & Workspace Backup.",
    },
    "Explore Apps": {
        "product": "Ei Apps & Guides",
        "title": "Explore Enterprise Platforms",
        "svg": "grid",
        "color": "#4f46e5",
        "access": "Everyone (no login required)",
        "significance": "Eliminates lost bookmarks and 'where is that dashboard link?' messages by unifying all 17 live Ei platforms into one searchable, categorized enterprise catalog.",
        "how_to": [
            "Search by platform name, domain, or acronym (ATS, CRM, PAN, CEP, KLE) or click a category pill (Web Apps, Dashboards, School Portals, Campaigns).",
            "Click 'Launch' to open any live platform directly, or 'Guide' to preview its steps, copy its direct URL, or raise a pre-filled support ticket.",
            "Click the Star icon on any card to pin your daily platforms into the Quick-Launch Dock and Pinned Favorites page.",
        ],
        "functions": "Synonym-powered search engine, dynamic category pills, 3-column & table views, star pinning, Quick View modal, safe handling of Upcoming releases.",
    },
    "Operating Guides": {
        "product": "Ei Apps & Guides",
        "title": "Step-by-Step Operating Guides",
        "svg": "book_open",
        "color": "#4f46e5",
        "access": "Everyone",
        "significance": "Accelerates new-hire onboarding and reduces repeat support questions by pairing every live Ei tool with structured procedures and interactive verification checklists.",
        "how_to": [
            "Choose any platform from the left navigator or search keywords across all usage manuals.",
            "Follow numbered step cards in 'How to Use', check off completed steps in 'Interactive Checklist', or copy the direct live URL.",
            "Click 'Request Support / Enhancement' in 'Overview & Support' to jump directly to Ajwine with the tool pre-filled.",
        ],
        "functions": "Structured step parser, interactive onboarding progress checklist, Prev/Next manual pagination, 1-click Ajwine escalation.",
    },
    "Tool Finder": {
        "product": "Ei Apps & Guides",
        "title": "Which Tool Do I Need?",
        "svg": "compass",
        "color": "#ea580c",
        "access": "Everyone",
        "significance": "Helps employees who know their business goal (e.g., 'check PAN list' or 'send badges') find the exact Ei tool immediately even if they do not know its name.",
        "how_to": [
            "Type your task in plain language or select your team pill (Leadership & Sales, ATS & Schools, Marketing & Events, Students & Educators).",
            "Click 'Launch' to open the recommended platform or 'Read Guide' to open its step-by-step manual.",
        ],
        "functions": "Task-to-platform decision matrix covering 15 common Ei operational scenarios.",
    },
}


TOUR_STEPS = [
    {
        "title": "Welcome to Ei Workspace",
        "subtitle": "Two focused products unified under one clean roof",
        "svg": "sparkles",
        "color": "#0d9488",
        "target_product": "ajwine",
        "target_page": "Home",
        "why": "Separating daily delivery (Ajwine Ticketing) from tool discovery (Ei Apps & Guides) keeps every screen clutter-free while letting you switch between them in 1 click.",
        "bullets": [
            "Product 1 - Ei Ajwine Workspace (/): Raise requests, run sprints, track status, monitor team capacity, and govern users & teams.",
            "Product 2 - Ei Apps & Guides (/app&guide): Launch all 17 live Ei platforms, read step-by-step operating manuals, pin favorites, and match tasks to tools.",
            "Use the Theme toggle in the sidebar anytime to switch between Executive Light and Obsidian Dark Mode.",
        ],
    },
    {
        "title": "Home Command Center",
        "subtitle": "Your 5-second executive briefing",
        "svg": "home",
        "color": "#0d9488",
        "target_product": "ajwine",
        "target_page": "Home",
        "why": "Gives you immediate clarity on active delivery volume, sprint velocity, blocked escalations, and your next priority task.",
        "bullets": [
            "Top 3 Launch Tiles take you straight to New Request, Sprint Board, or Ei Apps & Guides.",
            "Priority & Blocker Queue automatically bubbles Blocked, Critical, and High issues to the top.",
            "Sign in via the sidebar to personalize Home with your own 'Next Up' queue.",
        ],
    },
    {
        "title": "Raising Requests & 1-Click Templates",
        "subtitle": "Structured intake without back-and-forth",
        "svg": "plus",
        "color": "#ea580c",
        "target_product": "ajwine",
        "target_page": "Create Request",
        "why": "Captures clear requirements, auto-routes to the right Ei team, attaches starter checklists, and sends instant email confirmations.",
        "bullets": [
            "Click any Template Pill (New Dashboard, Bug, SQL Extract, Poster & Creative, School/ATS Support) to pre-fill fields automatically.",
            "Use Quick Support Request for everyday asks, or switch to Detailed Agile Issue for Sprint, Story Points, Epic, and Due Date fields.",
            "Every submission generates a unique tracking key (e.g., EI-1042) usable immediately in Track Status.",
        ],
    },
    {
        "title": "Sprint Board & Issue Command Center",
        "subtitle": "Spacious delivery flow with 1-click stage transitions",
        "svg": "kanban",
        "color": "#4f46e5",
        "target_product": "ajwine",
        "target_page": "Sprint Board",
        "why": "Keeps columns wide and readable while surfacing blockers prominently so teams keep velocity high.",
        "bullets": [
            "Defaults to 4 wide active columns (To Do, In Progress, In Review, Done) with a high-visibility Blocker Alert strip whenever a ticket is blocked.",
            "Use 1-click Quick Focus pills or switch to 'All 6 Stages' or 'Compact List' table view.",
            "Click 'Details' on any card to manage checklists, log hours, post comments, inspect audit history, or edit all fields.",
        ],
    },
    {
        "title": "Planning, Tracking & Insights",
        "subtitle": "From backlog grooming to copy-ready standups",
        "svg": "chart_bar",
        "color": "#7c3aed",
        "target_product": "ajwine",
        "target_page": "Insights & Standup",
        "why": "Connects tactical sprint cards to quarterly Epics, self-service requester tracking, and automated reporting.",
        "bullets": [
            "Planning & Roadmap: Groom backlog tickets into sprints, calibrate Fibonacci story points, and monitor Epic progress.",
            "Track Status: Anyone can check live progress using a Ticket Key or work email - zero login needed.",
            "Insights & Standup: View Team Velocity charts, generate copy-ready Markdown standups, and check Priority SLAs.",
        ],
    },
    {
        "title": "Team Capacity, Roles & Creating New Teams",
        "subtitle": "Balanced workloads and flexible organization structure",
        "svg": "users",
        "color": "#059669",
        "target_product": "ajwine",
        "target_page": "Team Capacity",
        "why": "Prevents team overload and lets Administrators adapt Departments and Teams as Ei grows - without touching code.",
        "bullets": [
            "Team Capacity highlights Available (<=5 pts), Balanced (6-10 pts), and Overloaded (>10 pts) members.",
            "Leads, Managers, Dept Heads, and Admins unlock 1-click Smart Workload Rebalancer.",
            "Administrators can create new Teams & Departments anytime under Admin Console -> Teams & Departments.",
        ],
    },
    {
        "title": "Ei Apps & Guides (17 Live Platforms)",
        "subtitle": "Your enterprise Yellow Pages & interactive manuals",
        "svg": "grid",
        "color": "#4f46e5",
        "target_product": "apps",
        "target_page": "Explore Apps",
        "why": "Gives every employee instant access to all 17 Ei dashboards, school portals, and tools paired with step-by-step operating manuals.",
        "bullets": [
            "Explore Apps: Search by name, domain, or acronym (ATS, CRM, PAN, CEP), filter by category pill, and star your daily favorites.",
            "Operating Guides: Follow numbered step cards, check off onboarding checklists, and escalate issues directly to Ajwine.",
            "Tool Finder & Pinned Favorites: Match tasks to the right platform in seconds and keep personal shortcuts 1 click away.",
        ],
    },
]


# ============================================================
# CONTEXTUAL "HOW TO USE THIS SECTION" HELP DRAWER
# ============================================================
def render_section_help(page_key):
    """Non-intrusive collapsible contextual guide shown on any page."""
    info = SECTION_GUIDES.get(page_key)
    if not info:
        return
    with st.expander(f"How to use {info['title']} & why it matters", expanded=False, icon=":material/help_outline:"):
        c1, c2 = st.columns([1.3, 1])
        with c1:
            st.markdown(f"**Significance:** {info['significance']}")
            st.markdown("**How to use:**")
            for idx, step in enumerate(info["how_to"], 1):
                st.markdown(f"{idx}. {step}")
        with c2:
            st.markdown(f"**Who can use this:** {info['access']}")
            st.markdown(f"**Key functions:** {info['functions']}")
            if st.button("Launch Interactive Tour", icon=":material/tour:", key=f"ctx_tour_{page_key}", use_container_width=True):
                st.session_state.show_guided_tour = True
                st.session_state.tour_step = 0
                st.rerun()


# ============================================================
# INTERACTIVE 7-STEP GUIDED TOUR DIALOG
# ============================================================
@st.dialog("Interactive Workspace Tour", width="large")
def open_guided_tour_dialog(on_open_apps=None, on_open_ajwine=None):
    """Executive interactive walkthrough modal across both Ei products."""
    total = len(TOUR_STEPS)
    step_idx = int(st.session_state.get("tour_step", 0))
    step_idx = max(0, min(total - 1, step_idx))
    step = TOUR_STEPS[step_idx]

    st.progress((step_idx + 1) / total, text=f"Step {step_idx + 1} of {total}")

    ic = svg_icon(step["svg"], size=24, color="#ffffff", stroke_width=2.1)
    st.markdown(
        f"""
        <div class="ei-tour-banner">
            <div style="display:flex; align-items:center; gap:13px;">
                <div style="width:46px; height:46px; border-radius:12px; background:rgba(255,255,255,0.16); border:1px solid rgba(255,255,255,0.25); display:flex; align-items:center; justify-content:center; flex-shrink:0;">
                    {ic}
                </div>
                <div>
                    <div style="font-size:0.7rem; text-transform:uppercase; letter-spacing:0.08em; opacity:0.8; font-weight:700; color:#ffffff;">
                        Guided Tour · Step {step_idx + 1} / {total}
                    </div>
                    <div style="font-family:'Lexend',sans-serif; font-size:1.3rem; font-weight:800; color:#ffffff; margin-top:2px;">
                        {_esc(step['title'])}
                    </div>
                    <div style="font-size:0.85rem; color:rgba(255,255,255,0.85); margin-top:2px;">
                        {_esc(step['subtitle'])}
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("**Why this matters**")
    st.info(step["why"])

    st.markdown("**How to use it**")
    for i, bullet in enumerate(step["bullets"], 1):
        st.markdown(
            f"""
            <div class="ei-step-card">
                <div style="display:flex; align-items:flex-start; gap:4px;">
                    <span class="ei-step-num">{i}</span>
                    <span style="font-size:0.86rem; line-height:1.5;">{_esc(bullet)}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    b1, b2, b3, b4 = st.columns([1, 1.35, 1, 0.9])
    with b1:
        if st.button("Previous", icon=":material/arrow_back:", disabled=(step_idx == 0), use_container_width=True, key="tour_prev"):
            st.session_state.tour_step = step_idx - 1
            st.session_state.show_guided_tour = True
            st.rerun()
    with b2:
        if st.button(f"Go to {step['target_page']}", icon=":material/open_in_new:", use_container_width=True, key="tour_jump"):
            st.session_state.show_guided_tour = False
            if step["target_product"] == "apps":
                st.session_state.dir_subview = step["target_page"]
                if on_open_apps:
                    on_open_apps()
                else:
                    st.rerun()
            else:
                st.session_state.active_page = step["target_page"]
                if on_open_ajwine:
                    on_open_ajwine()
                else:
                    st.rerun()
    with b3:
        if step_idx < total - 1:
            if st.button("Next Step", type="primary", icon=":material/arrow_forward:", icon_position="right", use_container_width=True, key="tour_next"):
                st.session_state.tour_step = step_idx + 1
                st.session_state.show_guided_tour = True
                st.rerun()
        else:
            if st.button("Finish Tour", type="primary", icon=":material/check_circle:", use_container_width=True, key="tour_finish"):
                st.session_state.show_guided_tour = False
                st.session_state.tour_step = 0
                st.toast("Tour completed - explore any section from the sidebar.")
                st.rerun()
    with b4:
        if st.button("Close", icon=":material/close:", use_container_width=True, key="tour_close"):
            st.session_state.show_guided_tour = False
            st.rerun()


# ============================================================
# DEDICATED PAGE: WORKSPACE GUIDE, TOUR & ACCESS MATRIX
# ============================================================
def render_workspace_guide_page(on_open_apps=None):
    """Comprehensive, crystal-clear Help Center, Interactive Tour, RBAC Matrix & Playbooks."""
    render_page_header(
        "Workspace Guide, Tour & Permissions",
        "Complete walkthrough of every section, feature significance, role permissions ('who can do what'), team creation playbooks, and calculation formulas.",
        badge_text="Help & Onboarding Hub",
        badge_icon="book_open",
        variant="ajwine",
        stats=[("7", "Tour Steps"), ("12", "Section Guides"), ("4", "Role Tiers")],
    )

    # Quick launch interactive tour banner
    tb1, tb2, tb3 = st.columns([2.2, 1.1, 1.1])
    with tb1:
        st.caption("New to Ei Workspace? Launch the 7-step interactive walkthrough or explore the tabs below.")
    with tb2:
        if st.button("Start Interactive Tour", type="primary", icon=":material/tour:", use_container_width=True, key="guide_start_tour"):
            st.session_state.tour_step = 0
            st.session_state.show_guided_tour = True
            st.rerun()
    with tb3:
        cur_theme = st.session_state.get("theme_mode", "light")
        next_lbl = "Switch to Dark Mode" if cur_theme == "light" else "Switch to Light Mode"
        next_ic = ":material/dark_mode:" if cur_theme == "light" else ":material/light_mode:"
        if st.button(next_lbl, icon=next_ic, use_container_width=True, key="guide_toggle_theme"):
            st.session_state.theme_mode = "dark" if cur_theme == "light" else "light"
            st.rerun()

    st.write("")

    tab_overview, tab_sections, tab_rbac, tab_playbooks, tab_glossary = st.tabs(
        [
            ":material/tour: Quick Start & Tour",
            ":material/auto_stories: Every Section & Significance",
            ":material/verified_user: Who Can Do What (Roles)",
            ":material/checklist: How-To Playbooks & Teams",
            ":material/functions: Functions & Metrics",
        ]
    )

    # ----------------------------------------------------------
    # TAB 1: QUICK START & PERSONA CHECKLISTS
    # ----------------------------------------------------------
    with tab_overview:
        c1, c2 = st.columns(2)
        with c1:
            t1 = icon_tile("kanban", color="#0d9488", bg="#ccfbf1", border="#5eead4", size=40, icon_size=20, radius=11)
            with st.container(border=True):
                st.markdown(
                    f'<div style="display:flex; align-items:center; gap:11px; margin-bottom:8px;">{t1}'
                    f'<div><div style="font-family:\'Lexend\',sans-serif; font-weight:700; font-size:1.02rem;">Product 1: Ei Ajwine Workspace (/)</div>'
                    f'<div style="font-size:0.79rem;" class="ei-text-muted">Agile Delivery, Ticketing, Capacity &amp; Governance</div></div></div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    """
                    - **Raise & Track Requests** with 8 pre-built operational templates and instant ticket keys.
                    - **Manage Active Sprints** on a clean 4-column Kanban board with Blocker Alert monitoring.
                    - **Plan & Analyze** backlogs, strategic Epics, velocity metrics, and Markdown standups.
                    - **Govern & Scale** team capacity, users, custom Teams/Departments, and platform publishing.
                    """
                )
        with c2:
            t2 = icon_tile("grid", color="#4f46e5", bg="#eef2ff", border="#c7d2fe", size=40, icon_size=20, radius=11)
            with st.container(border=True):
                st.markdown(
                    f'<div style="display:flex; align-items:center; gap:11px; margin-bottom:8px;">{t2}'
                    f'<div><div style="font-family:\'Lexend\',sans-serif; font-weight:700; font-size:1.02rem;">Product 2: Ei Apps &amp; Guides (/app&amp;guide)</div>'
                    f'<div style="font-size:0.79rem;" class="ei-text-muted">Enterprise Yellow Pages &amp; Operating Manuals</div></div></div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    """
                    - **Explore All 17 Platforms** across Web Apps, Internal Dashboards, School Portals &amp; Campaigns.
                    - **Read Operating Guides** with structured numbered steps and interactive onboarding checklists.
                    - **Use Tool Finder** to match any operational task to the right platform in seconds.
                    - **Pin Daily Favorites** into your personal Quick-Launch dock and sidebar.
                    """
                )

        st.write("")
        st.markdown("#### Recommended First 5 Minutes by Role")
        p1, p2, p3 = st.columns(3)
        with p1:
            with st.container(border=True):
                st.markdown("##### New Team Member")
                st.markdown(
                    """
                    1. Open **Ei Apps & Guides** and star the 3-4 tools you use daily.
                    2. Sign in to **My Workspace** using your `@ei.study` email.
                    3. Link your **Zoho Mail App Password** in Profile & click *Send Test Email* so updates send from your own inbox.
                    4. Try raising a test request or checking your tasks on **Sprint Board**.
                    """
                )
        with p2:
            with st.container(border=True):
                st.markdown("##### Team Lead / Manager")
                st.markdown(
                    """
                    1. Open **Team Capacity** and filter by your Department or Team.
                    2. Check for Overloaded (>10 pts) or Unassigned tickets and run **Smart Workload Rebalancer**.
                    3. Review **Planning & Roadmap** to confirm Epic progress & sprint scope.
                    4. Export daily team updates from **Insights & Standup**.
                    """
                )
        with p3:
            with st.container(border=True):
                st.markdown("##### Workspace Administrator")
                st.markdown(
                    """
                    1. Sign in as Admin (`admin` or an Administrator account).
                    2. Open **Admin Console -> Teams & Departments** to create or organize teams.
                    3. Onboard team members in **Users** and publish new apps in **Apps & Guides**.
                    4. Download regular workspace JSON snapshots in **Starter Cases & Backup**.
                    """
                )

    # ----------------------------------------------------------
    # TAB 2: EVERY SECTION & FEATURE SIGNIFICANCE
    # ----------------------------------------------------------
    with tab_sections:
        scope_filter = st.pills(
            "Filter by Product",
            [":material/apps: All Sections", ":material/view_kanban: Ei Ajwine Workspace", ":material/grid_view: Ei Apps & Guides"],
            default=":material/apps: All Sections",
            selection_mode="single",
            label_visibility="collapsed",
            key="guide_sec_filter",
        ) or ":material/apps: All Sections"

        items = list(SECTION_GUIDES.items())
        if "Ajwine" in scope_filter:
            items = [(k, v) for k, v in items if v["product"] == "Ei Ajwine"]
        elif "Apps" in scope_filter:
            items = [(k, v) for k, v in items if v["product"] == "Ei Apps & Guides"]

        cols = st.columns(2)
        for idx, (sec_key, info) in enumerate(items):
            tile = icon_tile(info["svg"], color=info["color"], bg=f"{info['color']}18", border=f"{info['color']}38", size=40, icon_size=19, radius=11)
            with cols[idx % 2]:
                with st.container(border=True):
                    st.markdown(f'<div class="ei-card-stripe" style="background:{info["color"]};"></div>', unsafe_allow_html=True)
                    st.markdown(
                        f"""
                        <div style="display:flex; align-items:center; justify-content:space-between; gap:10px; margin-bottom:8px;">
                            <div style="display:flex; align-items:center; gap:10px;">
                                {tile}
                                <div>
                                    <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.98rem;" class="ei-text-main">{_esc(info['title'])}</div>
                                    <span class="ei-pill" style="background:{info['color']}1a; color:{info['color']}; margin-top:3px;">{_esc(info['product'])}</span>
                                </div>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    st.markdown(f"**Significance:** {info['significance']}")
                    st.markdown("**How to Use:**")
                    for s_i, stp in enumerate(info["how_to"], 1):
                        st.markdown(f"{s_i}. {stp}")
                    st.markdown(f"**Key Functions:** {info['functions']}")
                    st.caption(f"Access: {info['access']}")

                    if st.button(f"Open {info['title']}", icon=":material/arrow_forward:", key=f"guide_open_{sec_key}", use_container_width=True):
                        if info["product"] == "Ei Apps & Guides":
                            st.session_state.dir_subview = sec_key
                            if on_open_apps:
                                on_open_apps()
                        else:
                            st.session_state.active_page = sec_key
                            st.rerun()

    # ----------------------------------------------------------
    # TAB 3: WHO CAN DO WHAT (ROLE PERMISSIONS MATRIX)
    # ----------------------------------------------------------
    with tab_rbac:
        st.markdown("#### Role Tiers at a Glance")
        r1, r2, r3, r4 = st.columns(4)
        role_cards = [
            ("Guest", "No Sign-In Required", "#64748b", "eye", "Browse all 17 Ei Apps & Guides, submit new requests, track any ticket status, and view public boards/analytics."),
            ("Team Member", "Developer / Analyst / Support / Viewer", "#0d9488", "user", "Full personal workspace, move assigned cards, log hours, check off subtasks, hand over tasks, and link personal work email."),
            ("Leadership", "Team Lead / Manager / Dept Head", "#4f46e5", "users", "Everything Team Members can do PLUS full Leadership Team Capacity controls and 1-click Smart Workload Rebalancer."),
            ("Administrator", "Administrator", "#7c3aed", "shield", "Unrestricted workspace governance: Ticket Triage, Managing Team Members, Creating Teams & Departments, Apps & Guides publishing, and Backups."),
        ]
        for col, (r_title, r_sub, r_col, r_svg, r_desc) in zip([r1, r2, r3, r4], role_cards):
            tile = icon_tile(r_svg, color=r_col, bg=f"{r_col}18", border=f"{r_col}38", size=38, icon_size=19, radius=10)
            with col:
                with st.container(border=True):
                    st.markdown(f'<div class="ei-card-stripe" style="background:{r_col};"></div>', unsafe_allow_html=True)
                    st.markdown(
                        f'<div style="display:flex; align-items:center; gap:9px; margin-bottom:8px;">{tile}'
                        f'<div><div style="font-family:\'Lexend\',sans-serif; font-weight:700; font-size:0.94rem;" class="ei-text-main">{r_title}</div>'
                        f'<div style="font-size:0.72rem;" class="ei-text-muted">{r_sub}</div></div></div>',
                        unsafe_allow_html=True,
                    )
                    st.markdown(f'<div style="font-size:0.81rem; line-height:1.5;" class="ei-text-mid">{r_desc}</div>', unsafe_allow_html=True)

        st.write("")
        st.markdown("#### Detailed Capability Matrix (Who Can Do What)")
        rbac_rows = [
            {"Capability / Action": "Browse & launch all 17 Ei Apps & Guides", "Guest": "Yes", "Team Member": "Yes", "Lead / Manager / Head": "Yes", "Administrator": "Yes"},
            {"Capability / Action": "Pin favorite platforms & read Operating Guides", "Guest": "Yes", "Team Member": "Yes", "Lead / Manager / Head": "Yes", "Administrator": "Yes"},
            {"Capability / Action": "Submit new requests (Quick or Agile + Templates)", "Guest": "Yes", "Team Member": "Yes", "Lead / Manager / Head": "Yes", "Administrator": "Yes"},
            {"Capability / Action": "Track live ticket status & post follow-up comments", "Guest": "Yes", "Team Member": "Yes", "Lead / Manager / Head": "Yes", "Administrator": "Yes"},
            {"Capability / Action": "View Sprint Board, Backlog, Epics & Velocity charts", "Guest": "Yes", "Team Member": "Yes", "Lead / Manager / Head": "Yes", "Administrator": "Yes"},
            {"Capability / Action": "Access personal My Workspace & Handover tasks", "Guest": "Sign-in", "Team Member": "Yes", "Lead / Manager / Head": "Yes", "Administrator": "Yes"},
            {"Capability / Action": "Log work hours & link personal Zoho work email", "Guest": "Sign-in", "Team Member": "Yes", "Lead / Manager / Head": "Yes", "Administrator": "Yes"},
            {"Capability / Action": "View Team Capacity load & escalation queue", "Guest": "Read-Only", "Team Member": "Read-Only", "Lead / Manager / Head": "Full", "Administrator": "Full"},
            {"Capability / Action": "Execute Smart Workload Rebalancer", "Guest": "No", "Team Member": "No", "Lead / Manager / Head": "Yes", "Administrator": "Yes"},
            {"Capability / Action": "Admin Ticket Triage & Safe Ticket Removal", "Guest": "No", "Team Member": "No", "Lead / Manager / Head": "No", "Administrator": "Yes"},
            {"Capability / Action": "Add, Edit, or Remove Team Members", "Guest": "No", "Team Member": "No", "Lead / Manager / Head": "No", "Administrator": "Yes"},
            {"Capability / Action": "Create, Rename, or Remove Teams & Departments", "Guest": "No", "Team Member": "No", "Lead / Manager / Head": "No", "Administrator": "Yes"},
            {"Capability / Action": "Publish / Edit / Remove Platforms in Ei Apps & Guides", "Guest": "No", "Team Member": "No", "Lead / Manager / Head": "No", "Administrator": "Yes"},
            {"Capability / Action": "Load Starter Sample Requests & Download Full Backup", "Guest": "No", "Team Member": "No", "Lead / Manager / Head": "No", "Administrator": "Yes"},
        ]
        st.dataframe(pd.DataFrame(rbac_rows), width="stretch", hide_index=True)

    # ----------------------------------------------------------
    # TAB 4: STEP-BY-STEP HOW-TO PLAYBOOKS (CREATE TEAM, ONBOARD, CMS)
    # ----------------------------------------------------------
    with tab_playbooks:
        st.markdown("#### Operational Step-by-Step Playbooks")

        pb_col1, pb_col2 = st.columns(2)

        with pb_col1:
            with st.container(border=True):
                st.markdown("##### 1. How to Create a New Team (or Department)")
                st.caption("Requires Administrator access. New teams sync immediately across all forms, boards, filters, and user profiles.")
                steps_team = [
                    ("Sign in as Administrator", "Click 'Sign In' in the sidebar and authenticate with an Administrator account (e.g., admin or vijeta@ei.study)."),
                    ("Open Admin Console -> Teams & Departments", "Navigate to Admin Console in the Governance section of the sidebar, then select the 'Teams & Departments' tab."),
                    ("Create a Team under an Existing Department", "Select the parent Department, enter the new Team Name (e.g., 'AI & Automation Team'), and click 'Add Team'."),
                    ("Or Create a Brand-New Department", "Use 'Create New Department' to add both a new Department and its first starter Team in one action."),
                    ("Assign Users & Route Tickets", "The new team immediately appears in User Management, New Request intake, Sprint Board filters, and Team Capacity."),
                ]
                for i, (sh, sb) in enumerate(steps_team, 1):
                    st.markdown(
                        f'<div class="ei-step-card"><div style="font-family:\'Lexend\',sans-serif; font-weight:700; font-size:0.86rem;"><span class="ei-step-num">{i}</span>{_esc(sh)}</div>'
                        f'<div style="font-size:0.82rem; padding-left:36px; margin-top:3px; line-height:1.45;" class="ei-text-mid">{_esc(sb)}</div></div>',
                        unsafe_allow_html=True,
                    )
                if st.button("Go to Admin Console -> Teams", type="primary", icon=":material/admin_panel_settings:", use_container_width=True, key="pb_go_teams"):
                    st.session_state.active_page = "Admin Console"
                    st.rerun()

            st.write("")
            with st.container(border=True):
                st.markdown("##### 3. How to Publish a New Platform in Ei Apps & Guides")
                steps_cms = [
                    ("Open Admin Console -> Apps & Guides", "Switch to the 'Publish New Tool' sub-tab."),
                    ("Enter Metadata & Live URL", "Provide Platform Name, Category (Application, Internal Dashboard, Dashboard for School, Content & Campaign), and full https:// URL."),
                    ("Write Structured Usage Steps", "Format usage instructions with clear headings ending in ':' (e.g., 'Filter Data:') so Operating Guides automatically render numbered step cards and checklists."),
                    ("Publish Live", "Click 'Publish to Directory' — the new platform becomes visible immediately across Ei Apps & Guides for everyone."),
                ]
                for i, (sh, sb) in enumerate(steps_cms, 1):
                    st.markdown(
                        f'<div class="ei-step-card"><div style="font-family:\'Lexend\',sans-serif; font-weight:700; font-size:0.86rem;"><span class="ei-step-num">{i}</span>{_esc(sh)}</div>'
                        f'<div style="font-size:0.82rem; padding-left:36px; margin-top:3px; line-height:1.45;" class="ei-text-mid">{_esc(sb)}</div></div>',
                        unsafe_allow_html=True,
                    )

        with pb_col2:
            with st.container(border=True):
                st.markdown("##### 2. How to Onboard a New User & Enable Personal Emails")
                steps_usr = [
                    ("Open Admin Console -> Users -> Add New User", "Pick their Department first - the Team dropdown automatically updates to show teams in that department."),
                    ("Assign Role & Credentials", "Select the appropriate role (Member, Team Lead, Manager, Department Head, or Administrator) and set an initial portal password."),
                    ("Create Account", "Click 'Create User' - a welcome email is sent automatically with login credentials."),
                    ("Link Personal Work Email", "The user can sign in to My Workspace -> Handover & Profile, enter their Zoho Mail App Password, and click 'Send Test Email' so ticket updates send directly from their own work email."),
                ]
                for i, (sh, sb) in enumerate(steps_usr, 1):
                    st.markdown(
                        f'<div class="ei-step-card"><div style="font-family:\'Lexend\',sans-serif; font-weight:700; font-size:0.86rem;"><span class="ei-step-num">{i}</span>{_esc(sh)}</div>'
                        f'<div style="font-size:0.82rem; padding-left:36px; margin-top:3px; line-height:1.45;" class="ei-text-mid">{_esc(sb)}</div></div>',
                        unsafe_allow_html=True,
                    )

            st.write("")
            with st.container(border=True):
                st.markdown("##### 4. How to Run a Weekly Sprint & Rebalance Capacity")
                steps_sp = [
                    ("Groom the Backlog", "In Planning & Roadmap, estimate Story Points (Fibonacci 1-13) and commit priority tickets into the active Sprint."),
                    ("Check Team Capacity", "Open Team Capacity to spot any member over 10 active points (Overloaded) or unassigned tickets."),
                    ("Execute Smart Rebalancer", "Leads/Managers click 'Execute Smart Workload Rebalance' to redistribute To Do/Backlog items to teammates with <=5 points."),
                    ("Generate Weekly Standup", "Open Insights & Standup -> Standup Generator to copy Markdown release notes for Slack, Zoho Cliq, or leadership emails."),
                ]
                for i, (sh, sb) in enumerate(steps_sp, 1):
                    st.markdown(
                        f'<div class="ei-step-card"><div style="font-family:\'Lexend\',sans-serif; font-weight:700; font-size:0.86rem;"><span class="ei-step-num">{i}</span>{_esc(sh)}</div>'
                        f'<div style="font-size:0.82rem; padding-left:36px; margin-top:3px; line-height:1.45;" class="ei-text-mid">{_esc(sb)}</div></div>',
                        unsafe_allow_html=True,
                    )

    # ----------------------------------------------------------
    # TAB 5: COMPLETE FUNCTIONS, METRICS & FORMULAS GLOSSARY
    # ----------------------------------------------------------
    with tab_glossary:
        render_story_point_help_box("Fibonacci Story Point Scale & Effort Formula", expanded=True)
        st.write("")

        g1, g2 = st.columns(2)
        with g1:
            with st.container(border=True):
                st.markdown("##### Core Metrics & Formulas")
                metrics_df = pd.DataFrame(
                    [
                        {"Metric / Function": "Estimated Hours", "Definition / Formula": "Story Points x 2 hours (editable per ticket)"},
                        {"Metric / Function": "Sprint Velocity %", "Definition / Formula": "(Done Story Points / Total Scoped Story Points) x 100"},
                        {"Metric / Function": "Capacity: Available", "Definition / Formula": "Active (non-Done) assigned points <= 5 pts"},
                        {"Metric / Function": "Capacity: Balanced", "Definition / Formula": "Active assigned points between 6 and 10 pts"},
                        {"Metric / Function": "Capacity: Overloaded", "Definition / Formula": "Active assigned points > 10 pts (triggers Rebalancer)"},
                        {"Metric / Function": "Smart Rebalancer", "Definition / Formula": "Moves Unassigned & excess To Do/Backlog items to lowest-load member"},
                    ]
                )
                st.dataframe(metrics_df, width="stretch", hide_index=True)

        with g2:
            with st.container(border=True):
                st.markdown("##### Priority SLA Targets")
                sla_df = pd.DataFrame(
                    [
                        {"Priority": f"P{v['level']} - {k}", "First Response": v["sla_response"], "Target Resolution": v["sla_resolve"]}
                        for k, v in AJWINE_PRIORITIES.items()
                    ]
                )
                st.dataframe(sla_df, width="stretch", hide_index=True)

        st.write("")
        with st.container(border=True):
            st.markdown("##### System Functions & Smart Shortcuts")
            sys_df = pd.DataFrame(
                [
                    {"Feature": "Smart Synonym Search", "How It Works": "Searching acronyms like 'ATS', 'CRM', 'PAN', 'P1', 'WIP', 'badge', or 'skillbook' automatically expands to related titles, descriptions, and tickets."},
                    {"Feature": "Blocker Dependencies", "How It Works": "Adding a Ticket Key or reason in 'Blocked By' flags the card with a red Blocker chip and surfaces it in the Sprint Board Blocker Alert banner."},
                    {"Feature": "Direct Ticket Shortcuts", "How It Works": "Every request gets a unique Ticket ID (like EI-1001) so anyone can instantly look up progress or open full details in 1 click."},
                    {"Feature": "Automatic Save & Backup", "How It Works": "Every request, comment, checklist update, and status change is automatically saved and synced in real time across the team."},
                    {"Feature": "Light & Dark Theme Toggle", "How It Works": "1-click Light/Dark button in the sidebar adapts the entire workspace instantly without losing your place."},
                    {"Feature": "Clean Platform Catalog", "How It Works": "Ei Apps & Guides automatically keeps all live dashboards, school portals, and tools organized without duplicates."},
                ]
            )
            st.dataframe(sys_df, width="stretch", hide_index=True)
