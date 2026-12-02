"""
Ei Workspace — Enterprise Apps & Dashboards Directory, Operating Manuals,
and Workspace Playbook.
"""
import html

import streamlit as st

from components import render_kpi_row, render_page_header, render_story_point_help_box
from storage import search_directory_engine


def _esc(val):
    return html.escape(str(val or ""))


DIR_VIEWS = ["Browse Tools", "Operating Manuals", "Workspace Playbook"]


def render_apps_and_guides(directory, on_report_issue=None, on_open_ajwine=None):
    """
    Standalone Product Page: Ei Apps & Operating Guides (/app&guide).
    Driven cleanly by its own dedicated product sidebar (zero ticketing clutter).
    """
    if st.session_state.get("dir_subview") not in DIR_VIEWS:
        st.session_state.dir_subview = DIR_VIEWS[0]

    active_sub = st.session_state.dir_subview

    h1, h2 = st.columns([4.1, 1.3])
    with h1:
        sub_titles = {
            "Browse Tools": ("Ei Apps & Dashboards Catalog", "Discover, search, and launch live Ei web applications, analytics dashboards, and school portals."),
            "Operating Manuals": ("Operating Manuals & Guides", "Step-by-step operating procedures, filter references, and support contacts for every Ei platform."),
            "Workspace Playbook": ("Ei Workspace Operating Playbook", "Reference guide covering workflows, templates, story point estimation, and data persistence."),
        }
        p_title, p_sub = sub_titles.get(active_sub, sub_titles["Browse Tools"])
        render_page_header(
            p_title,
            p_sub,
            badge_text=f"{len(directory)} Live Assets",
            badge_bg="#f0f9ff",
            badge_color="#0369a1",
        )
    with h2:
        st.write("")
        if on_open_ajwine:
            if st.button("← Ajwine Ticketing ↗", use_container_width=True, key="dir_hdr_to_ajwine"):
                on_open_ajwine()

    if active_sub == "Browse Tools":
        _render_browse_tools(directory, on_report_issue)
    elif active_sub == "Operating Manuals":
        _render_operating_manuals(directory, on_report_issue)
    elif active_sub == "Workspace Playbook":
        _render_workspace_playbook(len(directory))


def _render_browse_tools(directory, on_report_issue):
    if not directory:
        st.info("No tools published in the directory yet.")
        return

    total_items = len(directory)
    app_cnt = sum(1 for d in directory if d.get("type") == "Application")
    int_dash = sum(1 for d in directory if d.get("type") == "Internal Dashboard")
    sch_dash = sum(1 for d in directory if d.get("type") == "Dashboard for School")

    render_kpi_row(
        [
            {"label": "Total Live Assets", "value": total_items, "sub": "Verified Ei platforms", "color": "#0e9289"},
            {"label": "Web Applications", "value": app_cnt, "sub": "Operational & automation apps", "color": "#0284c7"},
            {"label": "Internal Dashboards", "value": int_dash, "sub": "Executive & analytics views", "color": "#ca8a04"},
            {"label": "School Portals", "value": sch_dash, "sub": "Partner & student portals", "color": "#ea580c"},
        ]
    )

    st.write("")

    if "dir_search_val" not in st.session_state:
        st.session_state.dir_search_val = ""

    sf1, sf2 = st.columns([2.6, 1.4])
    with sf1:
        q = st.text_input(
            "Search apps, dashboards, URLs, or acronyms",
            value=st.session_state.dir_search_val,
            placeholder="Try: ATS, skillbook, CRM, school, badges, calendar, revenue...",
            key="dir_q_in",
        ).strip()
        st.session_state.dir_search_val = q
    with sf2:
        known = ["All", "Application", "Dashboard for School", "Internal Dashboard", "Content & Campaign", "Other"]
        found = sorted({d.get("type", "Other") for d in directory})
        cat_opts = ["All"] + [c for c in known if c in found] + [c for c in found if c not in known]
        sel_cat = st.selectbox("Category", cat_opts, key="dir_cat_in")

    # Quick Topic Chips
    chips = [
        ("All", ""),
        ("ATS", "ATS"),
        ("Skill Book", "Skill Book"),
        ("Schools", "School"),
        ("Badges & Mail", "Badge"),
        ("Leads / CRM", "Lead"),
        ("Webinars", "Webinar"),
    ]
    q_cols = st.columns(len(chips))
    for i, (lbl, kw) in enumerate(chips):
        with q_cols[i]:
            if st.button(lbl, key=f"dir_chip_{i}", use_container_width=True):
                st.session_state.dir_search_val = kw
                st.rerun()

    scored = search_directory_engine(directory, q, sel_cat)

    rc1, rc2 = st.columns([3.5, 1])
    with rc1:
        st.caption(
            f"Showing **{len(scored)}** of **{total_items}** tools"
            + (f" matching `{q}` (ranked by relevance)" if q else "")
        )
    with rc2:
        if q:
            if st.button("Clear Search", use_container_width=True, key="dir_clr_q"):
                st.session_state.dir_search_val = ""
                st.rerun()

    if not scored:
        st.warning(f"No tools matched `{q}`. Try acronyms like `ATS`, `CRM`, `badge`, or clear the category filter.")
        return

    cat_styles = {
        "Application": ("#eff6ff", "#1d4ed8"),
        "Dashboard for School": ("#f0fdf4", "#15803d"),
        "Internal Dashboard": ("#faf5ff", "#7e22ce"),
        "Content & Campaign": ("#fffbeb", "#b45309"),
        "Other": ("#f1f5f9", "#475569"),
    }

    cols = st.columns(2)
    for idx, (item, _, matched_fields) in enumerate(scored):
        with cols[idx % 2]:
            title = item.get("title", "Untitled Tool")
            cat = item.get("type", "Other")
            desc = item.get("description", "No overview provided.")
            usage = item.get("usage", "No instructions provided.")
            url = item.get("url", "")
            bg_c, fg_c = cat_styles.get(cat, ("#f1f5f9", "#475569"))

            # Short clean snippet for card readability
            short_desc = desc.split("\n\n")[0]
            if len(short_desc) > 220:
                short_desc = short_desc[:217].rstrip() + "..."

            with st.container(border=True):
                st.markdown(
                    f"""
                    <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:8px; margin-bottom:6px;">
                        <div style="font-family:'Lexend',sans-serif; font-size:1.05rem; font-weight:700; color:#18181c;">{_esc(title)}</div>
                        <span class="ei-pill" style="background:{bg_c}; color:{fg_c};">{_esc(cat)}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if q and matched_fields:
                    st.markdown(
                        f'<div style="margin-bottom:6px;"><span class="ei-pill" style="background:#e6f6f4; color:#0f766e;">Matched: {_esc(" · ".join(matched_fields))}</span></div>',
                        unsafe_allow_html=True,
                    )
                st.markdown(
                    f'<p style="color:#475569; font-size:0.88rem; line-height:1.5; min-height:58px; margin-bottom:12px;">{_esc(short_desc)}</p>',
                    unsafe_allow_html=True,
                )

                b1, b2, b3 = st.columns([1.2, 1.1, 1.1])
                with b1:
                    if url:
                        st.link_button("Launch ↗", url, use_container_width=True)
                    else:
                        st.button("Internal", disabled=True, use_container_width=True, key=f"dir_int_{idx}")
                with b2:
                    if st.button("Manual", key=f"dir_man_{idx}_{title}", use_container_width=True):
                        st.session_state.selected_guide_title = title
                        st.session_state.dir_subview = "Operating Manuals"
                        st.rerun()
                with b3:
                    if st.button("Request Help", key=f"dir_hlp_{idx}_{title}", use_container_width=True):
                        if on_report_issue:
                            on_report_issue(item)
                        else:
                            st.session_state.prefill_tool_context = item
                            st.session_state.active_page = "Create Request"
                            st.rerun()

                with st.expander("Quick Start Steps"):
                    st.markdown(usage)


def _render_operating_manuals(directory, on_report_issue):
    if not directory:
        st.info("No manuals available yet.")
        return

    s1, s2 = st.columns([2.5, 1.5])
    with s1:
        g_q = st.text_input("Search operating manuals", placeholder="e.g. filters, PAN, export, badges, revenue...", key="man_q").strip()
    with s2:
        g_cat = st.selectbox(
            "Filter Category",
            ["All Categories", "Application", "Dashboard for School", "Internal Dashboard", "Content & Campaign", "Other"],
            key="man_cat",
        )

    filtered = directory if g_cat == "All Categories" else [d for d in directory if d.get("type") == g_cat]
    if g_q:
        filtered = [x[0] for x in search_directory_engine(filtered, g_q)]

    if not filtered:
        st.warning("No operating manuals matched your filter.")
        return

    all_titles = [d.get("title", "Untitled") for d in filtered]
    default_sel = st.session_state.get("selected_guide_title", all_titles[0])
    if default_sel not in all_titles:
        default_sel = all_titles[0]

    left_col, right_col = st.columns([1.1, 2.5])
    with left_col:
        with st.container(border=True):
            st.markdown("**Select Operating Manual**")
            sel_title = st.radio(
                "Manuals",
                all_titles,
                index=all_titles.index(default_sel),
                label_visibility="collapsed",
                key="man_radio",
            )
            st.session_state.selected_guide_title = sel_title
            st.write("")
            if st.button("← Back to All Tools", use_container_width=True, key="man_back"):
                st.session_state.dir_subview = "Browse Tools"
                st.rerun()

    with right_col:
        tool = next(d for d in filtered if d.get("title") == sel_title)
        with st.container(border=True):
            h1, h2 = st.columns([3, 1.3])
            with h1:
                st.markdown(f"### {tool.get('title')}")
                st.caption(f"Category: **{tool.get('type')}** · Status: **Live Production**")
            with h2:
                if tool.get("url"):
                    st.link_button("Open Live App ↗", tool["url"], use_container_width=True)

            st.divider()

            t1, t2, t3 = st.tabs(["Step-by-Step Instructions", "Overview & Purpose", "Support & Enhancements"])
            with t1:
                st.markdown(tool.get("usage", "No instructions documented."))
            with t2:
                st.markdown(tool.get("description", "No overview documented."))
            with t3:
                st.markdown(
                    f"Need a new chart, data export, or want to report an issue on **{tool.get('title')}**? "
                    "Launch a pre-filled request directly into the Ei Workspace ticketing queue."
                )
                if st.button("Report Issue / Request Enhancement", type="primary", key=f"man_sup_{sel_title}"):
                    if on_report_issue:
                        on_report_issue(tool)
                    else:
                        st.session_state.prefill_tool_context = tool
                        st.session_state.active_page = "Create Request"
                        st.rerun()


def _render_workspace_playbook(tool_count):
    st.subheader("Ei Workspace & Ajwine Operating Playbook")
    st.caption("Quick architectural guide to navigation, request templates, Kanban flows, leadership rebalancing, and persistence.")

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown("#### 1. Workspace Navigation & Modules")
            st.markdown(
                f"""
                - **Home Overview**: Real-time pulse of open issues, blockers, epic health, and your active queue.
                - **Agile Board**: 6-stage Kanban pipeline (`Backlog → To Do → In Progress → In Review → Blocked → Done`), Backlog Planner, Epics Roadmap, Velocity Analytics, Standup Generator, and Workflow SLA rules.
                - **Create Request**: 8 one-click clean templates + Simple Support Request & Full Agile Issue forms.
                - **Track Request**: Self-service status lookup by Ticket Key (`EI-XXXX`) or Work Email with live visual progress stepper.
                - **My Workspace**: Personal Kanban board, My Submitted Requests, Task Handover, Leadership Team Monitor (with Smart Workload Rebalancer), and Zoho SMTP setup.
                - **Apps & Guides**: Central catalog and operating manuals for all **{tool_count}** live Ei platforms.
                - **Admin Console**: Full issue triage, deletion, leaderboard, cascading User Management, and Directory CMS.
                """
            )
        render_story_point_help_box("2. Story Point Fibonacci Estimation Guide", expanded=True)

    with c2:
        with st.container(border=True):
            st.markdown("#### 3. Issue Command Center & Controls")
            st.markdown(
                """
                - **1-Click Stage Advance**: Advance cards cleanly across stages (`To Do →`, `Start →`, `Review →`, `Done ✓`, `Unblock →`) with automatic actor & timestamp audit logging.
                - **Open Modal (`Issue Command Center`)**: Click **Open** on any card to update status/assignee/priority, send reporter notifications, check off acceptance subtasks, log hours, post comments, or edit any property.
                - **Smart Workload Rebalancer**: Inside *My Workspace → Leadership Team Monitor*, leads & managers can automatically redistribute unassigned or overloaded (`>10 pts`) tasks to available teammates.
                - **Clean Templates**: Use the 8 built-in templates to pre-fill structured requirements, routing teams, story points, and starter acceptance checklists in one click.
                """
            )
        with st.container(border=True):
            st.markdown("#### 4. Resilient Persistence & Email Engine")
            st.markdown(
                """
                - **Storage**: MongoDB primary (`ei_workspace_db`) when connected, instant local JSON cache (`tickets_db.json`, `users_db.json`, `directory_db.json`), plus non-blocking background GitHub sync.
                - **Multi-User Email**: Sends task alerts via Zoho SMTP using each user's configured App Password with automatic system sender fallback.
                """
            )
