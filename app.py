"""
Ei Workspace — Two-Product Architecture:
  1. Ei Ajwine Workspace (/)           — Agile Delivery, Request Intake, Planning, Tracking & Insights
  2. Ei Apps & Guides    (/app&guide)  — Vibrant Enterprise Tool Catalog, Step-by-Step Guides & Tool Finder
"""
import os
from datetime import datetime

import streamlit as st

from config import (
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
from views_intake import render_create_request_or_issue, render_track_request  # noqa: E402
from views_portal import render_user_portal  # noqa: E402

# Inject vibrant One Ei CSS system
inject_global_styles()

# --- INITIALIZE SESSION STATE ---
st.session_state.setdefault("admin_auth", False)
st.session_state.setdefault("user_auth", None)
st.session_state.setdefault("active_page", "Home")
st.session_state.setdefault("dir_subview", DIR_VIEWS[0])
st.session_state.setdefault("open_ticket_id", None)
st.session_state.setdefault("show_quick_create", False)

# Forward references for multi-page routes
page_workspace = None
page_apps_route = None


def _render_ajwine_sidebar(tickets, directory):
    """Vibrant, uncluttered sidebar for Product 1: Ei Ajwine Workspace."""
    with st.sidebar:
        st.markdown(
            """
            <div class="ei-sb-brand-card ei-sb-brand-ajwine">
                <div style="font-size:0.68rem; text-transform:uppercase; letter-spacing:0.08em; opacity:0.85; font-weight:700;">Product 1 · Ticketing</div>
                <div style="font-family:'Lexend',sans-serif; font-weight:800; font-size:1.05rem; margin-top:2px;">Ei Ajwine Workspace</div>
                <div style="font-size:0.75rem; opacity:0.88; margin-top:2px;">Requests, Sprints &amp; Delivery</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Primary CTA always 1 click away
        if st.button("✨ + New Request", type="primary", use_container_width=True, key="sb_cta_create"):
            st.session_state.active_page = "Create Request"
            st.rerun()

        st.markdown('<div class="ei-sb-section">Workspace</div>', unsafe_allow_html=True)
        workspace_nav = [
            ("Home", "🏠  Home"),
            ("Sprint Board", "📋  Sprint Board"),
            ("Planning & Roadmap", "🗓️  Planning & Roadmap"),
            ("Track Request", "🔍  Track Status"),
        ]
        for page_key, label in workspace_nav:
            is_active = st.session_state.active_page == page_key
            if st.button(
                label,
                key=f"nav_{page_key.lower().replace(' ', '_').replace('&', 'and')}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                if not is_active:
                    st.session_state.active_page = page_key
                    st.rerun()

        st.markdown('<div class="ei-sb-section">Team & Governance</div>', unsafe_allow_html=True)
        team_nav = [
            ("Insights & Standup", "📊  Insights & Standup"),
            ("My Workspace", "👤  My Workspace"),
            ("Admin Console", "🛡️  Admin Console"),
        ]
        for page_key, label in team_nav:
            is_active = st.session_state.active_page == page_key
            if st.button(
                label,
                key=f"nav_{page_key.lower().replace(' ', '_').replace('&', 'and')}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                if not is_active:
                    st.session_state.active_page = page_key
                    st.rerun()

        st.markdown('<div class="ei-sb-section">Switch Product</div>', unsafe_allow_html=True)
        st.markdown(
            f"""
            <div style="background:linear-gradient(135deg,#eef2ff 0%,#fffbeb 100%); border:1px solid #c7d2fe; border-radius:12px; padding:10px 12px; margin-bottom:6px;">
                <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.84rem; color:#3730a3;">🚀 Ei Apps &amp; Guides</div>
                <div style="font-size:0.73rem; color:#475569; margin-top:2px;">{len(directory)} live tools &amp; step-by-step manuals</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Open Apps & Guides ↗", key="sb_switch_to_apps", use_container_width=True):
            st.switch_page(page_apps_route)

        st.markdown("---")

        # Account Card / Sign In
        u_auth = st.session_state.get("user_auth")
        if isinstance(u_auth, dict):
            u_name = u_auth.get("name", "User")
            u_role = u_auth.get("role", "Member")
            st.markdown(
                f"""
                <div style="background:#f8fafc; border:1px solid #e2e8f0; border-left:4px solid #0d9488; border-radius:10px; padding:10px 12px; margin-bottom:8px;">
                    <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.86rem; color:#18181b;">{u_name}</div>
                    <div style="font-size:0.74rem; color:#64748b;">{u_role}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button("Sign Out", use_container_width=True, key="sb_signout"):
                end_session()
                st.session_state.active_page = "Home"
                st.rerun()
        else:
            if st.button("🔐 Sign In to Workspace", use_container_width=True, key="sb_signin"):
                st.session_state.active_page = "My Workspace"
                st.rerun()

        mongo_ok = is_mongo_available()
        dot_c = "#10b981" if mongo_ok else "#0d9488"
        mode_txt = "MongoDB Live" if mongo_ok else "Local JSON Sync"
        st.markdown(
            f"""
            <div style="font-size:0.73rem; color:#64748b; display:flex; align-items:center; justify-content:space-between; margin-top:10px;">
                <span style="display:inline-flex; align-items:center; gap:6px;">
                    <span style="width:7px; height:7px; border-radius:50%; background:{dot_c}; display:inline-block;"></span>
                    {mode_txt}
                </span>
                <span>{len(tickets)} tickets</span>
            </div>
            <div style="font-size:0.7rem; color:#94a3b8; margin-top:4px;">
                <strong style="color:#910d1a;">Ei</strong> Workspace &copy; {datetime.now().year}
            </div>
            """,
            unsafe_allow_html=True,
        )


def _render_apps_product_sidebar(directory):
    """Vibrant, uncluttered sidebar for Product 2: Ei Apps & Guides (/app&guide)."""
    with st.sidebar:
        st.markdown(
            """
            <div class="ei-sb-brand-card ei-sb-brand-apps">
                <div style="font-size:0.68rem; text-transform:uppercase; letter-spacing:0.08em; opacity:0.88; font-weight:700;">Product 2 · Yellow Pages</div>
                <div style="font-family:'Lexend',sans-serif; font-weight:800; font-size:1.05rem; margin-top:2px;">Ei Apps &amp; Guides</div>
                <div style="font-size:0.75rem; opacity:0.9; margin-top:2px;">Live Tools &amp; Operating Manuals</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown('<div class="ei-sb-section">Discover</div>', unsafe_allow_html=True)
        nav_defs = [
            ("Explore Apps", f"✨  Explore Apps ({len(directory)})"),
            ("Step-by-Step Guides", "📖  Step-by-Step Guides"),
            ("Tool Finder", "🧭  Which Tool Do I Need?"),
            ("Playbook & Export", "📘  Playbook & Export"),
        ]
        for view_key, label in nav_defs:
            is_active = st.session_state.get("dir_subview", DIR_VIEWS[0]) == view_key
            if st.button(
                label,
                key=f"nav_apps_{view_key.lower().replace(' ', '_').replace('&', 'and').replace('-', '_')}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                if not is_active:
                    st.session_state.dir_subview = view_key
                    st.rerun()

        pins = st.session_state.get("pinned_tools", set())
        if pins:
            pinned_docs = [d for d in directory if d.get("title") in pins]
            if pinned_docs:
                st.markdown('<div class="ei-sb-section">⭐ Pinned Favorites</div>', unsafe_allow_html=True)
                for p_doc in pinned_docs[:5]:
                    if p_doc.get("url"):
                        st.link_button(f"★ {p_doc['title'][:22]} ↗", p_doc["url"], use_container_width=True)

        st.markdown('<div class="ei-sb-section">Switch Product</div>', unsafe_allow_html=True)
        st.markdown(
            """
            <div style="background:linear-gradient(135deg,#f0fdfa 0%,#eef2ff 100%); border:1px solid #99f6e4; border-radius:12px; padding:10px 12px; margin-bottom:6px;">
                <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.84rem; color:#0f766e;">📋 Ei Ajwine Ticketing</div>
                <div style="font-size:0.73rem; color:#475569; margin-top:2px;">Raise requests, sprint board &amp; tracking</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("← Open Ajwine Ticketing ↗", type="primary", use_container_width=True, key="apps_sb_to_ajwine"):
            st.switch_page(page_workspace)
        if st.button("🛠️ Request Tool Support", use_container_width=True, key="apps_sb_req_help"):
            st.session_state.active_page = "Create Request"
            st.switch_page(page_workspace)

        st.markdown("---")
        mongo_ok = is_mongo_available()
        dot_c = "#10b981" if mongo_ok else "#0d9488"
        mode_txt = "MongoDB Live" if mongo_ok else "Local JSON Sync"
        st.markdown(
            f"""
            <div style="font-size:0.73rem; color:#64748b; display:flex; align-items:center; gap:6px;">
                <span style="width:7px; height:7px; border-radius:50%; background:{dot_c}; display:inline-block;"></span>
                {mode_txt}
            </div>
            <div style="font-size:0.7rem; color:#94a3b8; margin-top:4px;">
                <strong style="color:#910d1a;">Ei</strong> Apps &amp; Guides &copy; {datetime.now().year}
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
    elif qp_tab in ("track", "status"):
        st.session_state.active_page = "Track Request"
    elif qp_tab in ("portal", "my", "myportal"):
        st.session_state.active_page = "My Workspace"
    elif qp_tab in ("admin", "adminportal", "users"):
        st.session_state.active_page = "Admin Console"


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

    # Global Dialog Triggers (pop-before-open prevents ghost reopening on X close)
    dlg_tid = st.session_state.pop("open_ticket_id", None)
    if dlg_tid:
        open_ticket_dialog(dlg_tid)
    elif st.session_state.pop("show_quick_create", False):
        open_quick_create_dialog()

    page = st.session_state.get("active_page", "Home")
    # Graceful alias if any state still has old "Agile Board" name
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
    elif page == "Create Request":
        render_create_request_or_issue(tickets, users, user_names)
    elif page == "Track Request":
        render_track_request(tickets, users)
    elif page == "My Workspace":
        render_user_portal(tickets, users, user_names)
    elif page == "Admin Console":
        render_admin_portal(tickets, users, user_names, directory)
    else:
        render_home_overview(tickets, users, directory, on_open_apps=lambda: st.switch_page(page_apps_route))


def render_apps_standalone_route():
    """Product 2: Standalone Ei Apps & Guides (/app&guide)."""
    directory = load_data(DIRECTORY_JSON)
    _render_apps_product_sidebar(directory)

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
