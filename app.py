"""
Ei Workspace — Two-Product Executive Architecture (100% Flat Vector Icons, Light & Dark Themes):
  1. Ei Ajwine Workspace (/)           — Home, Sprint Board, Planning, Tracking, Insights, Team Capacity, My Workspace, Admin & Guide
  2. Ei Apps & Guides    (/app&guide)  — Explore Apps, Operating Guides, Tool Finder, Pinned Favorites & Playbook
"""
import importlib
import os
import sys
from datetime import datetime

import streamlit as st

_LOCAL_MODULE_ORDER = (
    "config",
    "icons",
    "styles",
    "storage",
    "components",
    "views_guide",
    "views_board",
    "views_directory",
    "views_intake",
    "views_portal",
    "views_admin",
)


def _sync_local_modules():
    """Reloads stale cached local modules in dependency order during Streamlit hot-reloads."""
    cascade = False
    for name in _LOCAL_MODULE_ORDER:
        mod = sys.modules.get(name)
        if mod is None:
            continue
        mod_file = getattr(mod, "__file__", None)
        if not mod_file or not os.path.exists(mod_file):
            continue
        mtime = os.path.getmtime(mod_file)
        if cascade or getattr(mod, "_ei_mtime", None) != mtime:
            mod = importlib.reload(mod)
            mod._ei_mtime = mtime
            cascade = True


_sync_local_modules()

from config import (  # noqa: E402
    DIRECTORY_JSON,
    FAVICON_PATH,
    LOGO_HORIZ_PATH,
    LOGO_ICON_PATH,
    TICKET_JSON,
    USERS_JSON,
)

# --- PAGE CONFIG (MUST BE FIRST STREAMLIT CALL) ---
st.set_page_config(
    page_title="Ei Workspace",
    page_icon=FAVICON_PATH if os.path.exists(FAVICON_PATH) else "Ei",
    layout="wide",
    initial_sidebar_state="expanded",
)

if os.path.exists(LOGO_HORIZ_PATH) and os.path.exists(LOGO_ICON_PATH):
    st.logo(LOGO_HORIZ_PATH, icon_image=LOGO_ICON_PATH, size="medium")

from components import (  # noqa: E402
    end_session,
    open_quick_create_dialog,
    open_ticket_dialog,
)
from icons import svg_icon  # noqa: E402
from storage import is_mongo_available, load_data, merge_required_cases  # noqa: E402
from styles import inject_global_styles  # noqa: E402
from views_admin import render_admin_portal  # noqa: E402
from views_board import (  # noqa: E402
    render_home_overview,
    render_insights_and_standup,
    render_planning_and_roadmap,
    render_sprint_board,
)
from views_directory import DIR_VIEWS, render_apps_and_guides  # noqa: E402
from views_guide import open_guided_tour_dialog, render_workspace_guide_page  # noqa: E402
from views_intake import render_create_request_or_issue, render_track_request  # noqa: E402
from views_portal import render_team_capacity_page, render_user_portal  # noqa: E402

# Stamp mtimes on freshly imported local modules so normal reruns skip reloads
for _mname in _LOCAL_MODULE_ORDER:
    _mod = sys.modules.get(_mname)
    if _mod is not None and getattr(_mod, "_ei_mtime", None) is None:
        _mf = getattr(_mod, "__file__", None)
        if _mf and os.path.exists(_mf):
            _mod._ei_mtime = os.path.getmtime(_mf)

# --- INITIALIZE SESSION STATE ---
st.session_state.setdefault("admin_auth", False)
st.session_state.setdefault("user_auth", None)
st.session_state.setdefault("active_page", "Home")
st.session_state.setdefault("dir_subview", DIR_VIEWS[0])
st.session_state.setdefault("open_ticket_id", None)
st.session_state.setdefault("show_quick_create", False)
st.session_state.setdefault("theme_mode", "light")
st.session_state.setdefault("show_guided_tour", False)
st.session_state.setdefault("tour_step", 0)

# Inject dual-theme One Ei CSS system (Light or Obsidian Dark)
inject_global_styles(theme=st.session_state.get("theme_mode", "light"))

# Forward references for multi-page routes
page_workspace = None
page_apps_route = None


def _is_valid_http(url):
    return isinstance(url, str) and url.strip().lower().startswith(("http://", "https://"))


def _render_sidebar_utility_controls(key_suffix):
    """Compact 2-button utility bar: Interactive Tour + Light/Dark Theme toggle."""
    cur_theme = st.session_state.get("theme_mode", "light")
    is_dark = cur_theme == "dark"
    u1, u2 = st.columns(2)
    with u1:
        if st.button("Tour", icon=":material/tour:", key=f"sb_tour_{key_suffix}", use_container_width=True, help="Start 7-step interactive tour"):
            st.session_state.tour_step = 0
            st.session_state.show_guided_tour = True
            st.rerun()
    with u2:
        if st.button(
            "Light" if is_dark else "Dark",
            icon=":material/light_mode:" if is_dark else ":material/dark_mode:",
            key=f"sb_theme_{key_suffix}",
            use_container_width=True,
            help="Toggle Light / Dark theme",
        ):
            st.session_state.theme_mode = "light" if is_dark else "dark"
            st.rerun()


def _render_ajwine_sidebar(tickets, directory):
    """Executive, de-cluttered sidebar for Product 1: Ei Ajwine Workspace."""
    with st.sidebar:
        brand_ic = svg_icon("kanban", size=20, color="#ffffff", stroke_width=2.1)
        st.markdown(
            f"""
            <div class="ei-sb-brand-card ei-sb-brand-ajwine">
                <div class="ei-sb-brand-icon">{brand_ic}</div>
                <div>
                    <div style="font-size:0.64rem; text-transform:uppercase; letter-spacing:0.09em; opacity:0.78; font-weight:700; color:#ffffff;">Product 1 · Ticketing</div>
                    <div style="font-family:'Lexend',sans-serif; font-weight:800; font-size:0.98rem; line-height:1.2; color:#ffffff;">Ei Ajwine</div>
                    <div style="font-size:0.72rem; opacity:0.84; color:#ffffff;">Delivery &amp; Operations</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.button("New Request", type="primary", icon=":material/add_circle:", use_container_width=True, key="sb_cta_create"):
            st.session_state.active_page = "Create Request"
            st.rerun()

        _render_sidebar_utility_controls("aj")

        st.markdown('<div class="ei-sb-section">Workspace</div>', unsafe_allow_html=True)
        workspace_nav = [
            ("Home", "Home", ":material/home:"),
            ("Sprint Board", "Sprint Board", ":material/view_kanban:"),
            ("Planning & Roadmap", "Planning & Roadmap", ":material/event_note:"),
            ("Track Request", "Track Status", ":material/track_changes:"),
        ]
        for page_key, label, mat_icon in workspace_nav:
            is_active = st.session_state.active_page == page_key
            if st.button(
                label,
                icon=mat_icon,
                key=f"nav_{page_key.lower().replace(' ', '_').replace('&', 'and')}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                if not is_active:
                    st.session_state.active_page = page_key
                    st.rerun()

        st.markdown('<div class="ei-sb-section">Team & Insights</div>', unsafe_allow_html=True)
        team_nav = [
            ("Insights & Standup", "Insights & Standup", ":material/insights:"),
            ("Team Capacity", "Team Capacity", ":material/groups:"),
            ("My Workspace", "My Workspace", ":material/person:"),
        ]
        for page_key, label, mat_icon in team_nav:
            is_active = st.session_state.active_page == page_key
            if st.button(
                label,
                icon=mat_icon,
                key=f"nav_{page_key.lower().replace(' ', '_').replace('&', 'and')}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                if not is_active:
                    st.session_state.active_page = page_key
                    st.rerun()

        st.markdown('<div class="ei-sb-section">Governance & Help</div>', unsafe_allow_html=True)
        gov_nav = [
            ("Admin Console", "Admin Console", ":material/admin_panel_settings:"),
            ("Guide & Roles", "Guide, Tour & Roles", ":material/school:"),
        ]
        for page_key, label, mat_icon in gov_nav:
            is_active = st.session_state.active_page == page_key
            if st.button(
                label,
                icon=mat_icon,
                key=f"nav_{page_key.lower().replace(' ', '_').replace('&', 'and')}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                if not is_active:
                    st.session_state.active_page = page_key
                    st.rerun()

        st.markdown('<div class="ei-sb-section">Switch Product</div>', unsafe_allow_html=True)
        apps_ic = svg_icon("grid", size=16, color="#6366f1", stroke_width=2.1)
        st.markdown(
            f"""
            <div class="ei-surface-soft" style="border-left:3.5px solid #4f46e5; padding:10px 12px; margin-bottom:6px; display:flex; align-items:center; gap:9px;">
                <div style="width:30px; height:30px; border-radius:8px; background:rgba(99,102,241,0.16); display:inline-flex; align-items:center; justify-content:center; flex-shrink:0;">{apps_ic}</div>
                <div>
                    <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.82rem; color:var(--ei-ink);">Ei Apps &amp; Guides</div>
                    <div style="font-size:0.71rem; color:var(--ei-ink-light);">{len(directory)} platforms &amp; manuals</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Open Apps & Guides", icon=":material/open_in_new:", key="sb_switch_to_apps", use_container_width=True):
            st.switch_page(page_apps_route)

        st.markdown("---")

        u_auth = st.session_state.get("user_auth")
        if isinstance(u_auth, dict):
            u_name = u_auth.get("name", "User")
            u_role = u_auth.get("role", "Member")
            st.markdown(
                f"""
                <div class="ei-surface-soft" style="border-left:3.5px solid #0d9488; padding:10px 12px; margin-bottom:8px;">
                    <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.85rem; color:var(--ei-ink);">{u_name}</div>
                    <div style="font-size:0.73rem; color:var(--ei-ink-light);">{u_role}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button("Sign Out", icon=":material/logout:", use_container_width=True, key="sb_signout"):
                end_session()
                st.session_state.active_page = "Home"
                st.rerun()
        else:
            if st.button("Sign In", icon=":material/login:", use_container_width=True, key="sb_signin"):
                st.session_state.active_page = "My Workspace"
                st.rerun()

        mongo_ok = is_mongo_available()
        dot_c = "#10b981" if mongo_ok else "#0d9488"
        mode_txt = "MongoDB Live" if mongo_ok else "Local JSON Sync"
        st.markdown(
            f"""
            <div style="font-size:0.72rem; color:var(--ei-ink-light); display:flex; align-items:center; justify-content:space-between; margin-top:10px;">
                <span style="display:inline-flex; align-items:center; gap:6px;">
                    <span style="width:7px; height:7px; border-radius:50%; background:{dot_c}; display:inline-block;"></span>
                    {mode_txt}
                </span>
                <span>{len(tickets)} tickets</span>
            </div>
            <div style="font-size:0.69rem; color:var(--ei-ink-light); margin-top:4px;">
                <strong style="color:#c81e30;">Ei</strong> Workspace &copy; {datetime.now().year}
            </div>
            """,
            unsafe_allow_html=True,
        )


def _render_apps_product_sidebar(directory):
    """Executive, de-cluttered sidebar for Product 2: Ei Apps & Guides (/app&guide)."""
    with st.sidebar:
        brand_ic = svg_icon("grid", size=20, color="#ffffff", stroke_width=2.1)
        st.markdown(
            f"""
            <div class="ei-sb-brand-card ei-sb-brand-apps">
                <div class="ei-sb-brand-icon">{brand_ic}</div>
                <div>
                    <div style="font-size:0.64rem; text-transform:uppercase; letter-spacing:0.09em; opacity:0.8; font-weight:700; color:#ffffff;">Product 2 · Directory</div>
                    <div style="font-family:'Lexend',sans-serif; font-weight:800; font-size:0.98rem; line-height:1.2; color:#ffffff;">Ei Apps &amp; Guides</div>
                    <div style="font-size:0.72rem; opacity:0.86; color:#ffffff;">{len(directory)} Live Platforms</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        _render_sidebar_utility_controls("apps")

        pins = st.session_state.get("pinned_tools", set())

        st.markdown('<div class="ei-sb-section">Platform Hub</div>', unsafe_allow_html=True)
        nav_defs = [
            ("Explore Apps", f"Explore Apps ({len(directory)})", ":material/apps:"),
            ("Operating Guides", "Operating Guides", ":material/menu_book:"),
            ("Tool Finder", "Tool Finder", ":material/explore:"),
            ("Pinned Favorites", f"Pinned Favorites ({len(pins)})", ":material/star:"),
            ("Playbook & Export", "Playbook & Export", ":material/library_books:"),
        ]
        for view_key, label, mat_icon in nav_defs:
            is_active = st.session_state.get("dir_subview", DIR_VIEWS[0]) == view_key
            if st.button(
                label,
                icon=mat_icon,
                key=f"nav_apps_{view_key.lower().replace(' ', '_').replace('&', 'and').replace('-', '_')}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                if not is_active:
                    st.session_state.dir_subview = view_key
                    st.rerun()

        if pins:
            pinned_docs = [d for d in directory if d.get("title") in pins and _is_valid_http(d.get("url", ""))]
            if pinned_docs:
                st.markdown('<div class="ei-sb-section">Quick Launch</div>', unsafe_allow_html=True)
                for p_doc in pinned_docs[:5]:
                    st.link_button(p_doc["title"][:22], p_doc["url"], icon=":material/open_in_new:", use_container_width=True)

        st.markdown('<div class="ei-sb-section">Switch Product</div>', unsafe_allow_html=True)
        aj_ic = svg_icon("kanban", size=16, color="#14b8a6", stroke_width=2.1)
        st.markdown(
            f"""
            <div class="ei-surface-soft" style="border-left:3.5px solid #0d9488; padding:10px 12px; margin-bottom:6px; display:flex; align-items:center; gap:9px;">
                <div style="width:30px; height:30px; border-radius:8px; background:rgba(20,184,166,0.16); display:inline-flex; align-items:center; justify-content:center; flex-shrink:0;">{aj_ic}</div>
                <div>
                    <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.82rem; color:var(--ei-ink);">Ei Ajwine</div>
                    <div style="font-size:0.71rem; color:var(--ei-ink-light);">Ticketing &amp; sprint board</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Open Ajwine Workspace", type="primary", icon=":material/view_kanban:", use_container_width=True, key="apps_sb_to_ajwine"):
            st.switch_page(page_workspace)
        if st.button("Guide, Tour & Roles", icon=":material/school:", use_container_width=True, key="apps_sb_guide"):
            st.session_state.active_page = "Guide & Roles"
            st.switch_page(page_workspace)
        if st.button("Request Tool Support", icon=":material/support_agent:", use_container_width=True, key="apps_sb_req_help"):
            st.session_state.active_page = "Create Request"
            st.switch_page(page_workspace)

        st.markdown("---")
        mongo_ok = is_mongo_available()
        dot_c = "#10b981" if mongo_ok else "#0d9488"
        mode_txt = "MongoDB Live" if mongo_ok else "Local JSON Sync"
        st.markdown(
            f"""
            <div style="font-size:0.72rem; color:var(--ei-ink-light); display:flex; align-items:center; gap:6px;">
                <span style="width:7px; height:7px; border-radius:50%; background:{dot_c}; display:inline-block;"></span>
                {mode_txt}
            </div>
            <div style="font-size:0.69rem; color:var(--ei-ink-light); margin-top:4px;">
                <strong style="color:#c81e30;">Ei</strong> Apps &amp; Guides &copy; {datetime.now().year}
            </div>
            """,
            unsafe_allow_html=True,
        )


def _handle_deep_links_once(tickets):
    if st.session_state.get("_deep_link_done"):
        return
    st.session_state._deep_link_done = True

    qp_ticket = str(st.query_params.get("ticket", "")).strip()
    if qp_ticket and any(t.get("id", "").lower() == qp_ticket.lower() for t in tickets):
        matched_id = next(t["id"] for t in tickets if t.get("id", "").lower() == qp_ticket.lower())
        st.session_state.open_ticket_id = matched_id

    qp_theme = str(st.query_params.get("theme", "")).strip().lower()
    if qp_theme in ("dark", "light"):
        st.session_state.theme_mode = qp_theme

    qp_tab = str(st.query_params.get("tab", "") or st.query_params.get("page", "") or st.query_params.get("route", "")).lower()
    if qp_tab in ("app&guide", "app_guide", "apps", "directory", "manual"):
        st.switch_page(page_apps_route)
    elif qp_tab in ("create", "request", "issue"):
        st.session_state.active_page = "Create Request"
    elif qp_tab in ("board", "kanban", "agile", "sprint"):
        st.session_state.active_page = "Sprint Board"
    elif qp_tab in ("plan", "backlog", "roadmap", "epics"):
        st.session_state.active_page = "Planning & Roadmap"
    elif qp_tab in ("insights", "analytics", "standup", "workflow"):
        st.session_state.active_page = "Insights & Standup"
    elif qp_tab in ("capacity", "team", "workload"):
        st.session_state.active_page = "Team Capacity"
    elif qp_tab in ("track", "status"):
        st.session_state.active_page = "Track Request"
    elif qp_tab in ("portal", "my", "myportal"):
        st.session_state.active_page = "My Workspace"
    elif qp_tab in ("admin", "adminportal", "users", "teams"):
        st.session_state.active_page = "Admin Console"
    elif qp_tab in ("guide", "help", "roles", "tour"):
        st.session_state.active_page = "Guide & Roles"
        if qp_tab == "tour":
            st.session_state.show_guided_tour = True


def render_workspace_route():
    """Product 1: Ei Ajwine Workspace (/)."""
    tickets = load_data(TICKET_JSON)
    users = load_data(USERS_JSON)
    directory = load_data(DIRECTORY_JSON)
    user_names = [u["name"] for u in users if u.get("status", "Active") == "Active"]

    if len(tickets) <= 1 and not st.session_state.get("_cases_bootstrapped"):
        st.session_state._cases_bootstrapped = True
        tickets, _ = merge_required_cases(tickets)

    _handle_deep_links_once(tickets)
    _render_ajwine_sidebar(tickets, directory)

    # Global Dialog Triggers
    dlg_tid = st.session_state.pop("open_ticket_id", None)
    if dlg_tid:
        open_ticket_dialog(dlg_tid)
    elif st.session_state.pop("show_quick_create", False):
        open_quick_create_dialog()
    elif st.session_state.pop("show_guided_tour", False):
        open_guided_tour_dialog(on_open_apps=lambda: st.switch_page(page_apps_route))

    page = st.session_state.get("active_page", "Home")
    if page == "Agile Board":
        page = "Sprint Board"

    if page == "Home":
        render_home_overview(tickets, users, directory, on_open_apps=lambda: st.switch_page(page_apps_route))
    elif page == "Sprint Board":
        render_sprint_board(tickets, users, user_names)
    elif page == "Planning & Roadmap":
        render_planning_and_roadmap(tickets, user_names)
    elif page == "Insights & Standup":
        render_insights_and_standup(tickets)
    elif page == "Team Capacity":
        render_team_capacity_page(tickets, users)
    elif page == "Create Request":
        render_create_request_or_issue(tickets, users, user_names)
    elif page == "Track Request":
        render_track_request(tickets, users)
    elif page == "My Workspace":
        render_user_portal(tickets, users, user_names)
    elif page == "Admin Console":
        render_admin_portal(tickets, users, user_names, directory)
    elif page == "Guide & Roles":
        render_workspace_guide_page(on_open_apps=lambda: st.switch_page(page_apps_route))
    else:
        render_home_overview(tickets, users, directory, on_open_apps=lambda: st.switch_page(page_apps_route))


def render_apps_standalone_route():
    """Product 2: Standalone Ei Apps & Guides (/app&guide)."""
    directory = load_data(DIRECTORY_JSON)
    _render_apps_product_sidebar(directory)

    if st.session_state.pop("show_guided_tour", False):
        open_guided_tour_dialog(
            on_open_apps=lambda: st.rerun(),
            on_open_ajwine=lambda: st.switch_page(page_workspace),
        )

    def _jump_to_create(tool_item):
        st.session_state.prefill_tool_context = tool_item
        st.session_state.active_page = "Create Request"
        st.switch_page(page_workspace)

    render_apps_and_guides(
        directory,
        on_report_issue=_jump_to_create,
        on_open_ajwine=lambda: st.switch_page(page_workspace),
    )


# --- TWO-PRODUCT MULTI-PAGE ROUTER (/ AND /app&guide) ---
page_workspace = st.Page(render_workspace_route, title="Ei Ajwine Workspace", url_path="", default=True)
page_apps_route = st.Page(render_apps_standalone_route, title="Ei Apps & Guides", url_path="app&guide")

nav = st.navigation([page_workspace, page_apps_route], position="hidden")
nav.run()
