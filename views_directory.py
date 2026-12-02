"""
Ei Apps & Guides (/app&guide) — Vibrant, Uncluttered Enterprise App Store & Operating Guides:
  1. Explore Apps         — Clean 3-column App Store grid + Pinned Dock + Quick View Modal
  2. Step-by-Step Guides  — Distraction-free Operating Manuals & Interactive Checklists
  3. Tool Finder          — Friendly "Which Tool Do I Need?" Decision Helper
  4. Playbook & Export    — Ei Workspace Playbook, Story Points Guide & Directory Export
"""
import html
import json

import pandas as pd
import streamlit as st

from components import render_page_header, render_story_point_help_box
from storage import search_directory_engine

DIR_VIEWS = ["Explore Apps", "Step-by-Step Guides", "Tool Finder", "Playbook & Export"]

CATEGORY_THEME = {
    "Application": {
        "icon": "🚀",
        "short": "Web App",
        "color": "#4f46e5",
        "bg": "#eef2ff",
        "fg": "#3730a3",
        "border": "#c7d2fe",
        "stripe": "linear-gradient(90deg, #4f46e5, #06b6d4)",
        "icon_bg": "linear-gradient(135deg, #eef2ff 0%, #e0e7ff 100%)",
    },
    "Internal Dashboard": {
        "icon": "📊",
        "short": "Internal Dashboard",
        "color": "#0d9488",
        "bg": "#ccfbf1",
        "fg": "#0f766e",
        "border": "#5eead4",
        "stripe": "linear-gradient(90deg, #0d9488, #10b981)",
        "icon_bg": "linear-gradient(135deg, #f0fdfa 0%, #ccfbf1 100%)",
    },
    "Dashboard for School": {
        "icon": "🏫",
        "short": "School Portal",
        "color": "#059669",
        "bg": "#d1fae5",
        "fg": "#047857",
        "border": "#6ee7b7",
        "stripe": "linear-gradient(90deg, #10b981, #f59e0b)",
        "icon_bg": "linear-gradient(135deg, #ecfdf5 0%, #d1fae5 100%)",
    },
    "Content & Campaign": {
        "icon": "🎨",
        "short": "Campaign",
        "color": "#ea580c",
        "bg": "#ffedd5",
        "fg": "#c2410c",
        "border": "#fdba74",
        "stripe": "linear-gradient(90deg, #f97316, #ec4899)",
        "icon_bg": "linear-gradient(135deg, #fff7ed 0%, #ffedd5 100%)",
    },
    "Other": {
        "icon": "🧩",
        "short": "Platform",
        "color": "#7c3aed",
        "bg": "#f3e8ff",
        "fg": "#6d28d9",
        "border": "#d8b4fe",
        "stripe": "linear-gradient(90deg, #7c3aed, #4f46e5)",
        "icon_bg": "linear-gradient(135deg, #f5f3ff 0%, #ede9fe 100%)",
    },
}

TOOL_USE_CASES = [
    {
        "icon": "📈",
        "scenario": "Monitor Skill Book revenue, headroom & school adoption",
        "audience": "Leadership & Sales",
        "tool_match": "Skill Book Dashboard",
    },
    {
        "icon": "🎯",
        "scenario": "Track ATS India qualifiers, live registrations & conversion %",
        "audience": "ATS & Schools",
        "tool_match": "Ei ASSET Talent Search · India Dashboard",
    },
    {
        "icon": "🎓",
        "scenario": "Let a student check their ASSET Talent Search qualification status",
        "audience": "Students & Educators",
        "tool_match": "ASSET Talent Search Portal",
    },
    {
        "icon": "✅",
        "scenario": "Audit & cross-reference ASSET PAN lists before a campaign",
        "audience": "ATS & Schools",
        "tool_match": "Master Data Campaign Checker",
    },
    {
        "icon": "🏫",
        "scenario": "Find or copy a partner school's unique ATS dashboard link",
        "audience": "ATS & Schools",
        "tool_match": "School Dashboards Directory for Ei ASSET Talent Search",
    },
    {
        "icon": "🏆",
        "scenario": "View ATS student qualifiers & percentiles across KLE Society school branches",
        "audience": "ATS & Schools",
        "tool_match": "ATS-KLE Society Schools Dashboard",
    },
    {
        "icon": "📅",
        "scenario": "Discover, schedule, or bookmark Ei educator webinars & workshops",
        "audience": "Students & Educators",
        "tool_match": "Webinar Calendar",
    },
    {
        "icon": "🏅",
        "scenario": "Generate & email verifiable Open Badges to workshop attendees",
        "audience": "Marketing & Events",
        "tool_match": "Automated Badge E-mailer",
    },
    {
        "icon": "📧",
        "scenario": "Send automated bulk institutional or campaign email batches",
        "audience": "Marketing & Events",
        "tool_match": "Streamlit Mail Automation App",
    },
    {
        "icon": "💼",
        "scenario": "Initiate B2B Skill Book school proposals & commercial checkout",
        "audience": "Leadership & Sales",
        "tool_match": "Skill Book Sales Commercial Portal",
    },
    {
        "icon": "📚",
        "scenario": "Access curated learning trails, educator courses & parent workshops",
        "audience": "Students & Educators",
        "tool_match": "Customer Education Platform",
    },
    {
        "icon": "🤝",
        "scenario": "Capture, assign, and track prospective school leads in pipeline",
        "audience": "Leadership & Sales",
        "tool_match": "Lead Management System",
    },
]


def _esc(val):
    return html.escape(str(val or ""))


def _tool_emoji(item):
    """Picks an expressive, memorable emoji for each Ei tool."""
    title = str(item.get("title", "")).lower()
    if "skill book" in title and "commercial" in title:
        return "💼"
    if "skill book" in title:
        return "📈"
    if "india dashboard" in title:
        return "🇮🇳"
    if "school dashboards directory" in title:
        return "🗂️"
    if "kle" in title:
        return "🏆"
    if "talent search portal" in title:
        return "🎓"
    if "campaign checker" in title:
        return "🛡️"
    if "webinar" in title or "calendar" in title:
        return "📅"
    if "customer education" in title or "cep" in title:
        return "📚"
    if "badge" in title:
        return "🏅"
    if "lead" in title:
        return "🤝"
    if "ajwine" in title or "ticket" in title:
        return "🎫"
    if "mail" in title:
        return "📧"
    if "field visit" in title or "visit" in title:
        return "📍"
    if "contender" in title or "identity" in title:
        return "🪪"
    if "boardprep" in title or "board" in title:
        return "📝"
    cat = item.get("type", "Other")
    return CATEGORY_THEME.get(cat, CATEGORY_THEME["Other"])["icon"]


def _parse_usage_steps(usage_text):
    """Converts raw usage text into structured (heading, body) steps for crisp card rendering."""
    if not usage_text or not usage_text.strip():
        return [("Getting Started", "Open the live link to explore this platform.")]

    blocks = [b.strip() for b in usage_text.replace("\r\n", "\n").split("\n\n") if b.strip()]
    steps = []
    pending_heading = None

    for blk in blocks:
        lines = [ln.strip() for ln in blk.split("\n") if ln.strip()]
        if not lines:
            continue
        first = lines[0]
        if first.lower().startswith(("to use", "to navigate", "to check", "to perform", "usage instructions")) and len(lines) == 1:
            continue

        if len(lines) == 1 and first.endswith(":") and len(first) <= 65:
            pending_heading = first.rstrip(":")
            continue

        if len(lines) > 1 and lines[0].endswith(":") and len(lines[0]) <= 70:
            steps.append((lines[0].rstrip(":"), "\n".join(lines[1:])))
            pending_heading = None
        elif pending_heading:
            steps.append((pending_heading, "\n".join(lines)))
            pending_heading = None
        elif ":" in first and first.index(":") <= 40 and not first.lower().startswith("http"):
            idx = first.index(":")
            h = first[:idx].strip()
            rest = (first[idx + 1 :].strip() + ("\n" + "\n".join(lines[1:]) if len(lines) > 1 else "")).strip()
            steps.append((h, rest))
        else:
            steps.append((f"Step {len(steps) + 1}", "\n".join(lines)))

    return steps or [("Operating Steps", usage_text.strip())]


def _get_pinned_set():
    if "pinned_tools" not in st.session_state:
        st.session_state.pinned_tools = set()
    return st.session_state.pinned_tools


def _toggle_pin(title):
    pins = _get_pinned_set()
    if title in pins:
        pins.remove(title)
    else:
        pins.add(title)
    st.session_state.pinned_tools = pins


@st.dialog("Tool Guide & Quick Overview", width="large")
def _open_tool_quick_view(tool, on_report_issue=None):
    """Rich, uncluttered modal to preview a tool, copy URL, skim steps, open full guide, or get help."""
    title = tool.get("title", "Untitled")
    cat = tool.get("type", "Other")
    url = tool.get("url", "")
    desc = tool.get("description", "No overview provided.")
    usage = tool.get("usage", "")
    theme = CATEGORY_THEME.get(cat, CATEGORY_THEME["Other"])
    emoji = _tool_emoji(tool)

    st.markdown(
        f"""
        <div style="display:flex; align-items:center; gap:14px; margin-bottom:14px;">
            <div class="ei-tool-icon" style="background:{theme['icon_bg']}; border:1px solid {theme['border']};">
                {emoji}
            </div>
            <div>
                <div style="font-family:'Lexend',sans-serif; font-size:1.25rem; font-weight:800; color:#18181b;">{_esc(title)}</div>
                <span class="ei-pill" style="background:{theme['bg']}; color:{theme['fg']}; border:1px solid {theme['border']}; margin-top:4px;">
                    {theme['icon']} {_esc(cat)}
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if url:
        st.caption("Direct Live URL (click copy icon on the right):")
        st.code(url, language=None)

    st.markdown("**What this platform does**")
    st.write(desc)

    steps = _parse_usage_steps(usage)
    if steps:
        st.markdown("**Quick-Start Steps**")
        for i, (sh, sb) in enumerate(steps[:4], 1):
            st.markdown(
                f"""
                <div class="ei-step-card">
                    <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.88rem; color:#18181b; margin-bottom:4px;">
                        <span class="ei-step-num">{i}</span>{_esc(sh)}
                    </div>
                    <div style="font-size:0.84rem; color:#475569; padding-left:36px; line-height:1.5;">{_esc(sb)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    c1, c2, c3 = st.columns(3)
    with c1:
        if url:
            st.link_button("Open Live App ↗", url, type="primary", use_container_width=True)
    with c2:
        if st.button("📖 Full Guide & Checklist", use_container_width=True, key="qv_to_manual"):
            st.session_state.selected_guide_title = title
            st.session_state.dir_subview = "Step-by-Step Guides"
            st.rerun()
    with c3:
        if st.button("🛠️ Request Support", use_container_width=True, key="qv_to_help"):
            if on_report_issue:
                on_report_issue(tool)
            else:
                st.session_state.prefill_tool_context = tool
                st.session_state.active_page = "Create Request"
                st.rerun()


def render_apps_and_guides(directory, on_report_issue=None, on_open_ajwine=None):
    """Standalone Product 2 Router: Ei Apps & Guides (/app&guide)."""
    if st.session_state.get("dir_subview") not in DIR_VIEWS:
        st.session_state.dir_subview = DIR_VIEWS[0]

    # Quick View Dialog trigger (pop-before-open prevents ghost reopening)
    qv_title = st.session_state.pop("dir_quick_view_title", None)
    if qv_title:
        qv_tool = next((d for d in directory if d.get("title") == qv_title), None)
        if qv_tool:
            _open_tool_quick_view(qv_tool, on_report_issue=on_report_issue)

    active_sub = st.session_state.dir_subview

    if active_sub == "Explore Apps":
        _render_explore_apps(directory, on_report_issue)
    elif active_sub == "Step-by-Step Guides":
        _render_operating_manuals(directory, on_report_issue, on_open_ajwine)
    elif active_sub == "Tool Finder":
        _render_tool_finder(directory)
    elif active_sub == "Playbook & Export":
        _render_playbook_and_export(directory, on_open_ajwine)


# ============================================================
# PAGE 1: EXPLORE APPS (CLEAN APP STORE GRID)
# ============================================================
def _render_explore_apps(directory, on_report_issue):
    render_page_header(
        "Ei Apps & Guides",
        "Your colorful launchpad for live Ei web applications, analytics dashboards, and school portals.",
        badge_text=f"✨ {len(directory)} Live Platforms",
        variant="apps",
    )

    if not directory:
        st.info("No tools published in the directory yet.")
        return

    pins = _get_pinned_set()

    # Pinned Quick-Launch Dock (only appears when user stars tools)
    pinned_items = [d for d in directory if d.get("title") in pins]
    if pinned_items:
        st.markdown(
            '<div class="ei-dock-bar"><span style="font-family:\'Lexend\',sans-serif; font-weight:700; font-size:0.88rem; color:#92400e;">⭐ Your Pinned Favorites</span> '
            '<span style="font-size:0.8rem; color:#64748b; margin-left:6px;">One-click access to your daily tools</span></div>',
            unsafe_allow_html=True,
        )
        p_cols = st.columns(min(4, len(pinned_items)))
        for i, p_item in enumerate(pinned_items[:4]):
            with p_cols[i]:
                if p_item.get("url"):
                    st.link_button(f"{_tool_emoji(p_item)} {p_item['title'][:22]} ↗", p_item["url"], use_container_width=True)
        st.write("")

    # Single Clean Search + Layout Line
    if "dir_search_val" not in st.session_state:
        st.session_state.dir_search_val = ""

    tb1, tb2 = st.columns([3.8, 1.0])
    with tb1:
        q = st.text_input(
            "Search apps",
            value=st.session_state.dir_search_val,
            placeholder="🔍 Search any app, dashboard, or keyword (e.g., ATS, Skill Book, badges, webinar, CRM)...",
            key="dir_q_in",
            label_visibility="collapsed",
        ).strip()
        st.session_state.dir_search_val = q
    with tb2:
        view_mode = st.selectbox(
            "View",
            ["Cards Grid", "Compact Table"],
            key="dir_layout_mode",
            label_visibility="collapsed",
        )

    # Clean Colorful Category Pills (automatically includes any active category like Content & Campaign)
    pill_map = {f"✨ All ({len(directory)})": "All"}
    ordered_cats = [
        ("Application", "🚀 Web Apps"),
        ("Internal Dashboard", "📊 Dashboards"),
        ("Dashboard for School", "🏫 School Portals"),
        ("Content & Campaign", "🎨 Campaigns"),
        ("Other", "🧩 Other"),
    ]
    for cat_key, cat_lbl in ordered_cats:
        cnt = sum(1 for d in directory if d.get("type") == cat_key)
        if cnt > 0:
            pill_map[f"{cat_lbl} ({cnt})"] = cat_key
    pill_map[f"⭐ Pinned ({len(pinned_items)})"] = "Pinned"

    pill_opts = list(pill_map.keys())
    picked_cat_pill = st.pills(
        "Category",
        pill_opts,
        default=pill_opts[0],
        selection_mode="single",
        label_visibility="collapsed",
        key="dir_cat_pills",
    )
    sel_cat = pill_map.get(picked_cat_pill or pill_opts[0], "All")

    if sel_cat == "Pinned":
        base_pool = [d for d in directory if d.get("title") in pins]
        scored = search_directory_engine(base_pool, q, "All")
    else:
        scored = search_directory_engine(directory, q, sel_cat)

    if not scored:
        if sel_cat == "Pinned":
            st.info("You haven't pinned any apps yet — click **☆** on any card below to pin your favorites!")
        else:
            st.warning(f"No apps matched `{q}`. Try another keyword or open **🧭 Tool Finder** in the sidebar.")
        return

    # --- TABLE VIEW ---
    if view_mode == "Compact Table":
        rows = [
            {
                "Tool": f"{_tool_emoji(item)} {item.get('title', '')}",
                "Category": item.get("type", "Other"),
                "Summary": item.get("description", "").split("\n")[0][:120],
                "Live Link": item.get("url", ""),
            }
            for item, _, _ in scored
        ]
        st.dataframe(
            pd.DataFrame(rows),
            width="stretch",
            hide_index=True,
            column_config={"Live Link": st.column_config.LinkColumn("Live Link", display_text="Open App ↗")},
        )
        return

    # --- BREATHABLE 3-COLUMN APP STORE CARDS ---
    st.write("")
    cols = st.columns(3)
    for idx, (item, _, _) in enumerate(scored):
        with cols[idx % 3]:
            title = item.get("title", "Untitled Tool")
            cat = item.get("type", "Other")
            desc = item.get("description", "No overview provided.")
            url = item.get("url", "")
            theme = CATEGORY_THEME.get(cat, CATEGORY_THEME["Other"])
            emoji = _tool_emoji(item)
            is_pinned = title in pins

            # Crisp 2-line scannable summary
            first_para = desc.split("\n\n")[0].strip()
            short_desc = first_para[:125].rstrip() + "..." if len(first_para) > 128 else first_para

            with st.container(border=True):
                st.markdown(f'<div class="ei-card-stripe" style="background:{theme["stripe"]};"></div>', unsafe_allow_html=True)

                # Icon + Title + Star toggle
                top_l, top_r = st.columns([4.4, 1.0])
                with top_l:
                    st.markdown(
                        f"""
                        <div style="display:flex; align-items:center; gap:11px; margin-bottom:6px;">
                            <div class="ei-tool-icon" style="background:{theme['icon_bg']}; border:1px solid {theme['border']};">
                                {emoji}
                            </div>
                            <div style="min-width:0;">
                                <div style="font-family:'Lexend',sans-serif; font-size:0.96rem; font-weight:700; color:#18181b; line-height:1.25;">
                                    {_esc(title)}
                                </div>
                                <span class="ei-pill" style="background:{theme['bg']}; color:{theme['fg']}; margin-top:4px;">
                                    {_esc(theme['short'])}
                                </span>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                with top_r:
                    if st.button("★" if is_pinned else "☆", key=f"dir_pin_{idx}_{title}", help="Pin to Favorites", use_container_width=True):
                        _toggle_pin(title)
                        st.rerun()

                # Clean readable summary
                st.markdown(
                    f'<p style="color:#475569; font-size:0.84rem; line-height:1.5; min-height:60px; margin:6px 0 12px 0;">{_esc(short_desc)}</p>',
                    unsafe_allow_html=True,
                )

                # JUST 2 CLEAR, OBVIOUS ACTIONS (NO 4-BUTTON CLUTTER!)
                b1, b2 = st.columns([1.25, 1.0])
                with b1:
                    if url:
                        st.link_button("Open App ↗", url, type="primary", use_container_width=True)
                    else:
                        st.button("Internal", disabled=True, use_container_width=True, key=f"dir_int_{idx}")
                with b2:
                    if st.button("📖 Guide", key=f"dir_qv_{idx}_{title}", use_container_width=True):
                        st.session_state.dir_quick_view_title = title
                        st.rerun()


# ============================================================
# PAGE 2: STEP-BY-STEP GUIDES (CLEAN DOC READER)
# ============================================================
def _render_operating_manuals(directory, on_report_issue, on_open_ajwine):
    render_page_header(
        "Step-by-Step Operating Guides",
        "Clear, interactive how-to manuals and onboarding checklists for every Ei platform.",
        badge_text=f"📖 {len(directory)} Official Guides",
        variant="apps",
    )

    if not directory:
        st.info("No operating guides available yet.")
        return

    s1, s2 = st.columns([2.6, 1.4])
    with s1:
        g_q = st.text_input(
            "Search guides",
            placeholder="🔍 Search steps e.g. filters, PAN, export, badges, revenue, calendar...",
            key="man_q",
            label_visibility="collapsed",
        ).strip()
    with s2:
        g_cat = st.selectbox(
            "Category",
            ["All Categories", "Application", "Internal Dashboard", "Dashboard for School", "Content & Campaign", "Other"],
            key="man_cat",
            label_visibility="collapsed",
        )

    filtered = directory if g_cat == "All Categories" else [d for d in directory if d.get("type") == g_cat]
    if g_q:
        filtered = [x[0] for x in search_directory_engine(filtered, g_q)]

    if not filtered:
        st.warning("No operating guides matched your filter.")
        return

    pins = _get_pinned_set()
    all_titles = [d.get("title", "Untitled") for d in filtered]
    default_sel = st.session_state.get("selected_guide_title", all_titles[0])
    if default_sel not in all_titles:
        default_sel = all_titles[0]
    curr_idx = all_titles.index(default_sel)

    left_col, right_col = st.columns([1.15, 2.7])

    with left_col:
        with st.container(border=True):
            st.markdown(f"**Platforms ({len(all_titles)})**")
            sel_title = st.radio(
                "Choose guide",
                all_titles,
                index=curr_idx,
                format_func=lambda t: f"★ {t}" if t in pins else t,
                label_visibility="collapsed",
                key="man_radio",
            )
            st.session_state.selected_guide_title = sel_title
            curr_idx = all_titles.index(sel_title)

            st.divider()
            if st.button("← Back to Explore Apps", use_container_width=True, key="man_back"):
                st.session_state.dir_subview = "Explore Apps"
                st.rerun()

    with right_col:
        tool = filtered[curr_idx]
        t_title = tool.get("title", "Untitled")
        t_cat = tool.get("type", "Application")
        t_url = tool.get("url", "")
        t_desc = tool.get("description", "No overview provided.")
        t_usage = tool.get("usage", "")
        theme = CATEGORY_THEME.get(t_cat, CATEGORY_THEME["Other"])
        steps = _parse_usage_steps(t_usage)
        emoji = _tool_emoji(tool)
        is_pinned = t_title in pins

        with st.container(border=True):
            st.markdown(f'<div class="ei-card-stripe" style="background:{theme["stripe"]};"></div>', unsafe_allow_html=True)

            mh1, mh2, mh3 = st.columns([3.2, 1.2, 0.65])
            with mh1:
                st.markdown(
                    f"""
                    <div style="display:flex; align-items:center; gap:13px;">
                        <div class="ei-tool-icon" style="background:{theme['icon_bg']}; border:1px solid {theme['border']};">
                            {emoji}
                        </div>
                        <div>
                            <div style="font-family:'Lexend',sans-serif; font-size:1.3rem; font-weight:800; color:#18181b;">{_esc(t_title)}</div>
                            <div style="display:flex; gap:6px; align-items:center; flex-wrap:wrap; margin-top:4px;">
                                <span class="ei-pill" style="background:{theme['bg']}; color:{theme['fg']};">{theme['icon']} {_esc(t_cat)}</span>
                                <span class="ei-pill" style="background:#ecfdf5; color:#047857;">● Live</span>
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with mh2:
                if t_url:
                    st.link_button("Open App ↗", t_url, type="primary", use_container_width=True)
            with mh3:
                if st.button("★" if is_pinned else "☆", key=f"man_pin_{t_title}", help="Pin to Favorites", use_container_width=True):
                    _toggle_pin(t_title)
                    st.rerun()

            if t_url:
                st.write("")
                st.code(t_url, language=None)

            tab_steps, tab_checklist, tab_overview = st.tabs(
                [
                    f"🧭 How to Use ({len(steps)} Steps)",
                    "☑️ Interactive Checklist",
                    "ℹ️ Overview & Support",
                ]
            )

            with tab_steps:
                for i, (sh, sb) in enumerate(steps, 1):
                    body_html = _esc(sb).replace("\n", "<br/>")
                    st.markdown(
                        f"""
                        <div class="ei-step-card">
                            <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.93rem; color:#18181b; margin-bottom:5px;">
                                <span class="ei-step-num">{i}</span>{_esc(sh)}
                            </div>
                            <div style="font-size:0.88rem; color:#334155; padding-left:36px; line-height:1.58;">
                                {body_html}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

            with tab_checklist:
                st.caption("Check off each step as you walk through this platform for the first time.")
                done_count = 0
                for i, (sh, _) in enumerate(steps, 1):
                    if st.checkbox(f"Step {i}: {sh}", key=f"man_chk_{t_title}_{i}"):
                        done_count += 1
                if steps:
                    st.progress(done_count / len(steps), text=f"{done_count} of {len(steps)} steps verified")

            with tab_overview:
                st.markdown("##### Platform Capabilities")
                for para in [p.strip() for p in t_desc.split("\n\n") if p.strip()]:
                    if ":" in para and para.index(":") < 45:
                        k, v = para.split(":", 1)
                        st.markdown(f"- **{k.strip()}:** {v.strip()}")
                    else:
                        st.write(para)

                st.divider()
                st.markdown(f"##### Need Help or a New Feature on {t_title}?")
                st.caption("Creates a pre-filled request in Ei Ajwine with this tool's name and URL attached.")
                sc1, sc2 = st.columns(2)
                with sc1:
                    if st.button("🛠️ Request Support / Enhancement ↗", type="primary", use_container_width=True, key=f"man_sup_enh_{t_title}"):
                        if on_report_issue:
                            on_report_issue(tool)
                        else:
                            st.session_state.prefill_tool_context = tool
                            st.session_state.active_page = "Create Request"
                            st.rerun()
                with sc2:
                    if on_open_ajwine:
                        if st.button("📋 View Tickets in Ajwine ↗", use_container_width=True, key=f"man_sup_board_{t_title}"):
                            st.session_state.active_page = "Sprint Board"
                            on_open_ajwine()

            # Prev / Next Footer
            st.divider()
            pn1, pn2, pn3 = st.columns([1.3, 1.4, 1.3])
            with pn1:
                if curr_idx > 0:
                    prev_t = all_titles[curr_idx - 1]
                    if st.button(f"← {prev_t[:20]}", key=f"man_prev_{curr_idx}", use_container_width=True):
                        st.session_state.selected_guide_title = prev_t
                        st.rerun()
            with pn2:
                st.markdown(
                    f'<div style="text-align:center; font-size:0.82rem; color:#64748b; padding-top:8px;">Guide {curr_idx + 1} of {len(all_titles)}</div>',
                    unsafe_allow_html=True,
                )
            with pn3:
                if curr_idx < len(all_titles) - 1:
                    next_t = all_titles[curr_idx + 1]
                    if st.button(f"{next_t[:20]} →", key=f"man_next_{curr_idx}", use_container_width=True):
                        st.session_state.selected_guide_title = next_t
                        st.rerun()


# ============================================================
# PAGE 3: WHICH TOOL DO I NEED? (FRIENDLY DECISION HELPER)
# ============================================================
def _render_tool_finder(directory):
    render_page_header(
        "Which Ei Tool Do I Need?",
        "Tell us what you're trying to get done today — we'll point you straight to the right platform.",
        badge_text="🧭 Smart Tool Finder",
        variant="warm",
    )

    qf_search = st.text_input(
        "What do you want to do?",
        placeholder="🔍 e.g., send badges, check PAN, school revenue, webinar, bulk email, leads...",
        key="qf_scenario_search",
        label_visibility="collapsed",
    ).strip().lower()

    aud_opts = ["✨ Everyone", "💼 Leadership & Sales", "🏫 ATS & Schools", "📣 Marketing & Events", "🎓 Students & Educators"]
    aud_map = {
        "✨ Everyone": "All",
        "💼 Leadership & Sales": "Leadership & Sales",
        "🏫 ATS & Schools": "ATS & Schools",
        "📣 Marketing & Events": "Marketing & Events",
        "🎓 Students & Educators": "Students & Educators",
    }
    picked_aud = st.pills("Filter by team", aud_opts, default=aud_opts[0], selection_mode="single", label_visibility="collapsed", key="qf_aud_pills")
    sel_aud = aud_map.get(picked_aud or aud_opts[0], "All")

    dir_by_title = {d.get("title", "").lower(): d for d in directory}
    matched_rows = []
    for row in TOOL_USE_CASES:
        if sel_aud != "All" and row["audience"] != sel_aud:
            continue
        blob = f"{row['scenario']} {row['audience']} {row['tool_match']}".lower()
        if qf_search and qf_search not in blob:
            continue
        matched_rows.append(row)

    if not matched_rows:
        st.info(f"No matching scenario for `{qf_search}`. Try **✨ Explore Apps** for full-text search across all guides.")
        return

    st.write("")
    cols = st.columns(2)
    for idx, row in enumerate(matched_rows):
        matched_tool = dir_by_title.get(row["tool_match"].lower())
        with cols[idx % 2]:
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div style="display:flex; align-items:flex-start; gap:12px; margin-bottom:10px;">
                        <div style="width:42px; height:42px; border-radius:12px; background:#fff7ed; border:1px solid #fed7aa; display:flex; align-items:center; justify-content:center; font-size:1.25rem; flex-shrink:0;">
                            {row.get('icon', '🧭')}
                        </div>
                        <div>
                            <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.94rem; color:#18181b; line-height:1.35;">
                                {_esc(row['scenario'])}
                            </div>
                            <div style="margin-top:6px; display:flex; flex-wrap:wrap; gap:6px; align-items:center;">
                                <span class="ei-pill" style="background:#ccfbf1; color:#0f766e;">→ {_esc(row['tool_match'])}</span>
                                <span class="ei-pill" style="background:#f1f5f9; color:#475569;">{_esc(row['audience'])}</span>
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                b1, b2 = st.columns([1.2, 1])
                with b1:
                    if matched_tool and matched_tool.get("url"):
                        st.link_button("Open App ↗", matched_tool["url"], type="primary", use_container_width=True)
                with b2:
                    if matched_tool:
                        if st.button("📖 Read Guide", key=f"qf_man_{idx}", use_container_width=True):
                            st.session_state.selected_guide_title = matched_tool["title"]
                            st.session_state.dir_subview = "Step-by-Step Guides"
                            st.rerun()


# ============================================================
# PAGE 4: PLAYBOOK & DIRECTORY EXPORT
# ============================================================
def _render_playbook_and_export(directory, on_open_ajwine):
    render_page_header(
        "Ei Playbook & Directory Export",
        "Learn how Ei's two-product workspace works together, estimate story points, or export the live tool catalog.",
        badge_text="📘 Standards & Data Export",
        variant="violet",
    )

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown("#### 1. How the Two Ei Products Fit Together")
            st.markdown(
                """
                - **✨ Ei Apps & Guides (`/app&guide`)**: Your colorful launchpad for live Ei tools, executive dashboards, school portals, and step-by-step operating manuals.
                - **📋 Ei Ajwine Workspace (`/`)**: Your agile delivery and ticketing hub for raising requests, managing sprints, tracking status, and balancing team workloads.
                - **One-Click Handoff**: Found an issue or want a new feature on any tool? Open its **Guide → Request Support** to jump straight to Ajwine with the tool pre-filled!
                """
            )
            if on_open_ajwine:
                if st.button("Open Ajwine Ticketing ↗", type="primary", use_container_width=True, key="pb_to_ajwine"):
                    on_open_ajwine()

    with c2:
        with st.container(border=True):
            st.markdown("#### 2. Download the Live Tool Directory")
            st.write(f"Export all **{len(directory)}** verified Ei platforms, live URLs, and usage guides for onboarding decks or offline sharing.")
            if directory:
                df_exp = pd.DataFrame(directory)
                st.download_button(
                    "⬇️ Download Catalog CSV",
                    data=df_exp.to_csv(index=False).encode("utf-8"),
                    file_name="ei_apps_and_guides_directory.csv",
                    mime="text/csv",
                    type="primary",
                    use_container_width=True,
                )
                st.download_button(
                    "⬇️ Download Catalog JSON",
                    data=json.dumps(directory, indent=2).encode("utf-8"),
                    file_name="ei_apps_and_guides_directory.json",
                    mime="application/json",
                    use_container_width=True,
                )

    st.write("")
    render_story_point_help_box("Story Point Estimation Guide (Fibonacci Scale)", expanded=True)
