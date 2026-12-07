"""
Ei Apps & Guides (/app&guide) — Executive Enterprise Platform Catalog & Operating Guides.
100% Flat Vector Icons (Zero Emojis), Preserves All Local Platforms Verbatim.
"""
import html
import json
from urllib.parse import urlparse

import pandas as pd
import streamlit as st

from components import render_page_header, render_story_point_help_box
from icons import icon_tile, svg_icon
from storage import search_directory_engine
from views_guide import render_section_help

DIR_VIEWS = ["Explore Apps", "Operating Guides", "Tool Finder", "Pinned Favorites", "Playbook & Export"]

CATEGORY_THEME = {
    "Application": {
        "svg": "rocket",
        "mat": ":material/rocket_launch:",
        "short": "Web App",
        "color": "#4f46e5",
        "bg": "#eef2ff",
        "fg": "#3730a3",
        "border": "#c7d2fe",
        "stripe": "linear-gradient(90deg, #4f46e5, #06b6d4)",
        "icon_bg": "linear-gradient(135deg, #eef2ff 0%, #e0e7ff 100%)",
    },
    "Internal Dashboard": {
        "svg": "chart_bar",
        "mat": ":material/bar_chart:",
        "short": "Internal Dashboard",
        "color": "#0d9488",
        "bg": "#ccfbf1",
        "fg": "#0f766e",
        "border": "#5eead4",
        "stripe": "linear-gradient(90deg, #0d9488, #10b981)",
        "icon_bg": "linear-gradient(135deg, #f0fdfa 0%, #ccfbf1 100%)",
    },
    "Dashboard for School": {
        "svg": "building",
        "mat": ":material/school:",
        "short": "School Portal",
        "color": "#059669",
        "bg": "#d1fae5",
        "fg": "#047857",
        "border": "#6ee7b7",
        "stripe": "linear-gradient(90deg, #059669, #0d9488)",
        "icon_bg": "linear-gradient(135deg, #ecfdf5 0%, #d1fae5 100%)",
    },
    "Content & Campaign": {
        "svg": "megaphone",
        "mat": ":material/campaign:",
        "short": "Campaign",
        "color": "#ea580c",
        "bg": "#ffedd5",
        "fg": "#c2410c",
        "border": "#fdba74",
        "stripe": "linear-gradient(90deg, #ea580c, #d97706)",
        "icon_bg": "linear-gradient(135deg, #fff7ed 0%, #ffedd5 100%)",
    },
    "Other": {
        "svg": "grid",
        "mat": ":material/widgets:",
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
        "svg": "trending_up",
        "scenario": "Monitor Skill Book revenue, headroom & school adoption",
        "audience": "Leadership & Sales",
        "tool_match": "Skill book dashboard",
    },
    {
        "svg": "globe",
        "scenario": "Track ATS India qualifiers, live registrations & conversion rates",
        "audience": "ATS & Schools",
        "tool_match": "Ei ASSET Talent Search · India Dashboard",
    },
    {
        "svg": "graduation_cap",
        "scenario": "Allow students to check ASSET Talent Search qualification status",
        "audience": "Students & Educators",
        "tool_match": "ASSET Talent Search Portal",
    },
    {
        "svg": "shield",
        "scenario": "Audit & cross-reference ASSET PAN lists before a campaign",
        "audience": "ATS & Schools",
        "tool_match": "Master Data Campaign Checker",
    },
    {
        "svg": "building",
        "scenario": "Find or copy a partner school's unique ATS dashboard link",
        "audience": "ATS & Schools",
        "tool_match": "School Dashboards Directory for Ei ASSET Talent Search",
    },
    {
        "svg": "trophy",
        "scenario": "Review ATS student qualifiers & percentiles across KLE Society branches",
        "audience": "ATS & Schools",
        "tool_match": "ATS-KLE Society Schools Dashboard",
    },
    {
        "svg": "calendar",
        "scenario": "Discover, schedule, or bookmark Ei educator webinars & workshops",
        "audience": "Students & Educators",
        "tool_match": "Webinar Calendar",
    },
    {
        "svg": "book_open",
        "scenario": "Access curated learning trails, educator courses & parent workshops",
        "audience": "Students & Educators",
        "tool_match": "Customer education platform",
    },
    {
        "svg": "clipboard_check",
        "scenario": "Prepare students for CBSE/ICSE board exams with structured practice",
        "audience": "Students & Educators",
        "tool_match": "BoardPrep",
    },
    {
        "svg": "award",
        "scenario": "Generate & email verifiable Open Badges to workshop attendees",
        "audience": "Marketing & Events",
        "tool_match": "Automated Badge E-mailer",
    },
    {
        "svg": "mail",
        "scenario": "Send automated bulk institutional or campaign email batches",
        "audience": "Marketing & Events",
        "tool_match": "Streamlit Mail Automation App",
    },
    {
        "svg": "id_card",
        "scenario": "Generate & manage Ei ATS Contender identity cards for campaigns",
        "audience": "Marketing & Events",
        "tool_match": "Ei ATS Contender identity",
    },
    {
        "svg": "briefcase",
        "scenario": "Initiate B2B Skill Book school proposals & commercial checkout",
        "audience": "Leadership & Sales",
        "tool_match": "Skill Book Sales Commercial Portal",
    },
    {
        "svg": "users",
        "scenario": "Capture, assign, and track prospective school leads in pipeline",
        "audience": "Leadership & Sales",
        "tool_match": "Lead Management System",
    },
    {
        "svg": "map_pin",
        "scenario": "Track and review school field visit intelligence & outcomes",
        "audience": "Leadership & Sales",
        "tool_match": "EI Field Visit Intelligence",
    },
]


def _esc(val):
    return html.escape(str(val or ""))


def _is_valid_url(url):
    return isinstance(url, str) and url.strip().lower().startswith(("http://", "https://"))


def _extract_host(url):
    if not _is_valid_url(url):
        return str(url).strip() if url else "Internal"
    try:
        parsed = urlparse(url.strip())
        host = parsed.netloc or url
        path = parsed.path.rstrip("/")
        return f"{host}{path}" if path and len(path) <= 18 else host
    except Exception:
        return url


def _tool_svg_name(item):
    """Maps each Ei platform to a crisp, purposeful flat vector icon."""
    title = str(item.get("title", "")).lower()
    if "skill book" in title and "commercial" in title:
        return "briefcase"
    if "skill book" in title:
        return "trending_up"
    if "india dashboard" in title:
        return "globe"
    if "school dashboards directory" in title:
        return "building"
    if "kle" in title:
        return "trophy"
    if "talent search portal" in title:
        return "graduation_cap"
    if "campaign checker" in title:
        return "shield"
    if "webinar" in title or "calendar" in title:
        return "calendar"
    if "customer education" in title or "cep" in title:
        return "book_open"
    if "badge" in title:
        return "award"
    if "lead" in title:
        return "users"
    if "ajwine" in title or "ticket" in title:
        return "ticket"
    if "mail" in title:
        return "mail"
    if "field visit" in title or "visit" in title:
        return "map_pin"
    if "contender" in title or "identity" in title:
        return "id_card"
    if "boardprep" in title or "board" in title:
        return "clipboard_check"
    if "gp" in title:
        return "activity"
    cat = item.get("type", "Other")
    return CATEGORY_THEME.get(cat, CATEGORY_THEME["Other"])["svg"]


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


@st.dialog("Platform Guide & Overview", width="large")
def _open_tool_quick_view(tool, on_report_issue=None):
    """Executive modal to inspect a platform, copy its URL, review steps, open full guide, or request support."""
    title = tool.get("title", "Untitled")
    cat = tool.get("type", "Other")
    url = str(tool.get("url", "")).strip()
    valid_url = _is_valid_url(url)
    desc = tool.get("description", "No overview provided.")
    usage = tool.get("usage", "")
    theme = CATEGORY_THEME.get(cat, CATEGORY_THEME["Other"])
    tile = icon_tile(_tool_svg_name(tool), color=theme["color"], bg=theme["icon_bg"], border=theme["border"], size=48, icon_size=22, radius=13)
    cat_ic = svg_icon(theme["svg"], size=12, color=theme["fg"], stroke_width=2.2)

    st.markdown(
        f"""
        <div style="display:flex; align-items:center; gap:14px; margin-bottom:14px;">
            {tile}
            <div>
                <div style="font-family:'Lexend',sans-serif; font-size:1.25rem; font-weight:800; color:var(--ei-ink);">{_esc(title)}</div>
                <div style="display:flex; gap:6px; align-items:center; flex-wrap:wrap; margin-top:4px;">
                    <span class="ei-pill" style="background:{theme['bg']}; color:{theme['fg']}; border:1px solid {theme['border']};">
                        {cat_ic}<span>{_esc(cat)}</span>
                    </span>
                    <span class="ei-pill" style="background:{'#ecfdf5' if valid_url else '#fef3c7'}; color:{'#047857' if valid_url else '#b45309'};">
                        {'Live Production' if valid_url else 'Upcoming Release'}
                    </span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if valid_url:
        st.caption("Direct Live URL (click the copy icon on the right):")
        st.code(url, language=None)
    elif url:
        st.info(f"Release Status: **{url}** — live link will be published once deployed.")

    st.markdown("**Platform Overview**")
    st.write(desc)

    steps = _parse_usage_steps(usage)
    if steps:
        st.markdown("**Quick-Start Operating Steps**")
        for i, (sh, sb) in enumerate(steps[:4], 1):
            st.markdown(
                f"""
                <div class="ei-step-card">
                    <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.88rem; color:var(--ei-ink); margin-bottom:4px;">
                        <span class="ei-step-num">{i}</span>{_esc(sh)}
                    </div>
                    <div style="font-size:0.84rem; color:var(--ei-ink-mid); padding-left:36px; line-height:1.52;">{_esc(sb)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    c1, c2, c3 = st.columns(3)
    with c1:
        if valid_url:
            st.link_button("Launch Platform", url, type="primary", icon=":material/open_in_new:", use_container_width=True)
        else:
            st.button("Upcoming", disabled=True, icon=":material/schedule:", use_container_width=True, key="qv_upcoming_btn")
    with c2:
        if st.button("Full Guide & Checklist", icon=":material/menu_book:", use_container_width=True, key="qv_to_manual"):
            st.session_state.selected_guide_title = title
            st.session_state.dir_subview = "Operating Guides"
            st.rerun()
    with c3:
        if st.button("Request Support", icon=":material/support_agent:", use_container_width=True, key="qv_to_help"):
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

    qv_title = st.session_state.pop("dir_quick_view_title", None)
    if qv_title:
        qv_tool = next((d for d in directory if d.get("title") == qv_title), None)
        if qv_tool:
            _open_tool_quick_view(qv_tool, on_report_issue=on_report_issue)

    active_sub = st.session_state.dir_subview

    if active_sub == "Explore Apps":
        _render_explore_apps(directory, on_report_issue)
    elif active_sub == "Operating Guides":
        _render_operating_manuals(directory, on_report_issue, on_open_ajwine)
    elif active_sub == "Tool Finder":
        _render_tool_finder(directory)
    elif active_sub == "Pinned Favorites":
        _render_pinned_favorites(directory, on_report_issue)
    elif active_sub == "Playbook & Export":
        _render_playbook_and_export(directory, on_open_ajwine)


# ============================================================
# PAGE 1: EXPLORE APPS (EXECUTIVE PLATFORM LAUNCHPAD)
# ============================================================
def _render_explore_apps(directory, on_report_issue):
    app_cnt = sum(1 for d in directory if d.get("type") == "Application")
    int_cnt = sum(1 for d in directory if d.get("type") == "Internal Dashboard")
    sch_cnt = sum(1 for d in directory if d.get("type") == "Dashboard for School")

    render_page_header(
        "Ei Apps & Guides",
        "Central enterprise directory for live Ei applications, executive analytics dashboards, and partner school portals.",
        badge_text=f"{len(directory)} Registered Platforms",
        badge_icon="grid",
        variant="apps",
        stats=[
            (len(directory), "Platforms"),
            (app_cnt, "Web Apps"),
            (int_cnt, "Dashboards"),
            (sch_cnt, "School Portals"),
        ],
    )
    render_section_help("Explore Apps")

    if not directory:
        st.info("No platforms published in the directory yet.")
        return

    pins = _get_pinned_set()

    # Pinned Favorites Quick-Launch Dock (only appears when user stars tools)
    pinned_items = [d for d in directory if d.get("title") in pins]
    if pinned_items:
        star_ic = svg_icon("star", size=16, color="#d97706", filled=True)
        st.markdown(
            f'<div class="ei-dock-bar">{star_ic}'
            f'<span style="font-family:\'Lexend\',sans-serif; font-weight:700; font-size:0.86rem; color:var(--ei-dock-fg);">Pinned Quick-Launch</span>'
            f'<span style="font-size:0.79rem; color:var(--ei-ink-light);">Your bookmarked daily platforms</span></div>',
            unsafe_allow_html=True,
        )
        p_cols = st.columns(min(4, len(pinned_items)))
        for i, p_item in enumerate(pinned_items[:4]):
            with p_cols[i]:
                if _is_valid_url(p_item.get("url", "")):
                    st.link_button(p_item["title"][:24], p_item["url"], icon=":material/open_in_new:", use_container_width=True)
                else:
                    st.button(p_item["title"][:24], disabled=True, icon=":material/schedule:", use_container_width=True, key=f"pin_up_{i}")
        st.write("")

    # Clean Search + Layout Toolbar
    if "dir_search_val" not in st.session_state:
        st.session_state.dir_search_val = ""

    tb1, tb2 = st.columns([3.8, 1.0])
    with tb1:
        q = st.text_input(
            "Search platforms",
            value=st.session_state.dir_search_val,
            placeholder="Search by platform name, domain, acronym (ATS, CRM, PAN, CEP), or capability...",
            key="dir_q_in",
            label_visibility="collapsed",
        ).strip()
        st.session_state.dir_search_val = q
    with tb2:
        view_mode = st.selectbox(
            "Layout",
            ["Cards Grid", "Compact Table"],
            key="dir_layout_mode",
            label_visibility="collapsed",
        )

    # Dynamic Flat-Icon Category Pills
    pill_map = {f":material/apps: All ({len(directory)})": "All"}
    ordered_cats = [
        ("Application", ":material/rocket_launch: Web Apps"),
        ("Internal Dashboard", ":material/bar_chart: Dashboards"),
        ("Dashboard for School", ":material/school: School Portals"),
        ("Content & Campaign", ":material/campaign: Campaigns"),
        ("Other", ":material/widgets: Other"),
    ]
    for cat_key, cat_lbl in ordered_cats:
        cnt = sum(1 for d in directory if d.get("type") == cat_key)
        if cnt > 0:
            pill_map[f"{cat_lbl} ({cnt})"] = cat_key
    pill_map[f":material/star: Pinned ({len(pinned_items)})"] = "Pinned"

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
            st.info("No platforms pinned yet. Click the star icon on any platform card to pin it to your Quick-Launch bar.")
        else:
            st.warning(f"No platforms matched `{q}`. Try another keyword or open **Tool Finder** in the sidebar.")
        return

    # --- TABLE VIEW ---
    if view_mode == "Compact Table":
        rows = [
            {
                "Platform": item.get("title", ""),
                "Category": item.get("type", "Other"),
                "Summary": item.get("description", "").split("\n")[0][:120],
                "Live Link": item.get("url", "") if _is_valid_url(item.get("url", "")) else "",
                "Status": "Live" if _is_valid_url(item.get("url", "")) else (item.get("url") or "Internal"),
            }
            for item, _, _ in scored
        ]
        st.dataframe(
            pd.DataFrame(rows),
            width="stretch",
            hide_index=True,
            column_config={"Live Link": st.column_config.LinkColumn("Live Link", display_text="Open")},
        )
        return

    # --- EXECUTIVE 3-COLUMN PLATFORM CARDS ---
    st.write("")
    cols = st.columns(3)
    for idx, (item, _, _) in enumerate(scored):
        with cols[idx % 3]:
            title = item.get("title", "Untitled Platform")
            cat = item.get("type", "Other")
            desc = item.get("description", "No overview provided.")
            url = str(item.get("url", "")).strip()
            valid_url = _is_valid_url(url)
            theme = CATEGORY_THEME.get(cat, CATEGORY_THEME["Other"])
            tile = icon_tile(_tool_svg_name(item), color=theme["color"], bg=theme["icon_bg"], border=theme["border"], size=44, icon_size=21, radius=12)
            host = _extract_host(url)
            is_pinned = title in pins

            first_para = desc.split("\n\n")[0].strip()
            short_desc = first_para[:122].rstrip() + "..." if len(first_para) > 125 else first_para

            host_dot = "#10b981" if valid_url else "#d97706"

            with st.container(border=True):
                st.markdown(f'<div class="ei-card-stripe" style="background:{theme["stripe"]};"></div>', unsafe_allow_html=True)

                top_l, top_r = st.columns([4.4, 0.95])
                with top_l:
                    st.markdown(
                        f"""
                        <div style="display:flex; align-items:flex-start; gap:11px; margin-bottom:6px;">
                            {tile}
                            <div style="min-width:0; flex:1;">
                                <div style="font-family:'Lexend',sans-serif; font-size:0.95rem; font-weight:700; color:var(--ei-ink); line-height:1.28;">
                                    {_esc(title)}
                                </div>
                                <div style="margin-top:5px;">
                                    <span class="ei-pill" style="background:{theme['bg']}; color:{theme['fg']};">
                                        {_esc(theme['short'])}
                                    </span>
                                </div>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                with top_r:
                    if st.button(
                        "",
                        icon=":material/star:" if is_pinned else ":material/star_outline:",
                        key=f"dir_pin_{idx}_{title}",
                        help="Pin / Unpin to Quick-Launch",
                        use_container_width=True,
                    ):
                        _toggle_pin(title)
                        st.rerun()

                st.markdown(
                    f"""
                    <div style="margin:2px 0 8px 0;">
                        <span class="ei-host-pill">
                            <span style="width:6px; height:6px; border-radius:50%; background:{host_dot}; flex-shrink:0;"></span>
                            <span>{_esc(host)}</span>
                        </span>
                    </div>
                    <p style="color:var(--ei-ink-mid); font-size:0.83rem; line-height:1.52; min-height:62px; margin:0 0 12px 0;">{_esc(short_desc)}</p>
                    """,
                    unsafe_allow_html=True,
                )

                b1, b2 = st.columns([1.2, 1.0])
                with b1:
                    if valid_url:
                        st.link_button("Launch", url, type="primary", icon=":material/open_in_new:", use_container_width=True)
                    else:
                        st.button("Upcoming", disabled=True, icon=":material/schedule:", use_container_width=True, key=f"dir_int_{idx}")
                with b2:
                    if st.button("Guide", key=f"dir_qv_{idx}_{title}", icon=":material/menu_book:", use_container_width=True):
                        st.session_state.dir_quick_view_title = title
                        st.rerun()


# ============================================================
# PAGE 2: OPERATING GUIDES (EXECUTIVE DOC READER)
# ============================================================
def _render_operating_manuals(directory, on_report_issue, on_open_ajwine):
    render_page_header(
        "Operating Guides",
        "Structured step-by-step procedures, interactive onboarding checklists, and direct support handoff for every platform.",
        badge_text=f"{len(directory)} Official Guides",
        badge_icon="book_open",
        variant="apps",
    )
    render_section_help("Operating Guides")

    if not directory:
        st.info("No operating guides available yet.")
        return

    s1, s2 = st.columns([2.6, 1.4])
    with s1:
        g_q = st.text_input(
            "Search guides",
            placeholder="Search operating procedures (e.g., filters, PAN, export, badges, revenue, calendar)...",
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
                format_func=lambda t: f"[Pinned] {t}" if t in pins else t,
                label_visibility="collapsed",
                key="man_radio",
            )
            st.session_state.selected_guide_title = sel_title
            curr_idx = all_titles.index(sel_title)

            st.divider()
            if st.button("Back to Explore Apps", icon=":material/arrow_back:", use_container_width=True, key="man_back"):
                st.session_state.dir_subview = "Explore Apps"
                st.rerun()

    with right_col:
        tool = filtered[curr_idx]
        t_title = tool.get("title", "Untitled")
        t_cat = tool.get("type", "Application")
        t_url = str(tool.get("url", "")).strip()
        valid_url = _is_valid_url(t_url)
        t_desc = tool.get("description", "No overview provided.")
        t_usage = tool.get("usage", "")
        theme = CATEGORY_THEME.get(t_cat, CATEGORY_THEME["Other"])
        steps = _parse_usage_steps(t_usage)
        tile = icon_tile(_tool_svg_name(tool), color=theme["color"], bg=theme["icon_bg"], border=theme["border"], size=48, icon_size=22, radius=13)
        is_pinned = t_title in pins

        with st.container(border=True):
            st.markdown(f'<div class="ei-card-stripe" style="background:{theme["stripe"]};"></div>', unsafe_allow_html=True)

            mh1, mh2, mh3 = st.columns([3.2, 1.25, 0.55])
            with mh1:
                st.markdown(
                    f"""
                    <div style="display:flex; align-items:center; gap:13px;">
                        {tile}
                        <div>
                            <div style="font-family:'Lexend',sans-serif; font-size:1.28rem; font-weight:800; color:var(--ei-ink);">{_esc(t_title)}</div>
                            <div style="display:flex; gap:6px; align-items:center; flex-wrap:wrap; margin-top:4px;">
                                <span class="ei-pill" style="background:{theme['bg']}; color:{theme['fg']};">{_esc(t_cat)}</span>
                                <span class="ei-pill" style="background:{'#ecfdf5' if valid_url else '#fef3c7'}; color:{'#047857' if valid_url else '#b45309'};">
                                    {'Live Production' if valid_url else 'Upcoming'}
                                </span>
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with mh2:
                if valid_url:
                    st.link_button("Launch", t_url, type="primary", icon=":material/open_in_new:", use_container_width=True)
                else:
                    st.button("Upcoming", disabled=True, icon=":material/schedule:", use_container_width=True, key=f"man_up_{curr_idx}")
            with mh3:
                if st.button(
                    "",
                    icon=":material/star:" if is_pinned else ":material/star_outline:",
                    key=f"man_pin_{t_title}",
                    help="Pin / Unpin",
                    use_container_width=True,
                ):
                    _toggle_pin(t_title)
                    st.rerun()

            if valid_url:
                st.write("")
                st.code(t_url, language=None)

            tab_steps, tab_checklist, tab_overview = st.tabs(
                [
                    f":material/format_list_numbered: How to Use ({len(steps)} Steps)",
                    ":material/checklist: Interactive Checklist",
                    ":material/info: Overview & Support",
                ]
            )

            with tab_steps:
                for i, (sh, sb) in enumerate(steps, 1):
                    body_html = _esc(sb).replace("\n", "<br/>")
                    st.markdown(
                        f"""
                        <div class="ei-step-card">
                            <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.92rem; color:var(--ei-ink); margin-bottom:5px;">
                                <span class="ei-step-num">{i}</span>{_esc(sh)}
                            </div>
                            <div style="font-size:0.87rem; color:var(--ei-ink-mid); padding-left:36px; line-height:1.58;">
                                {body_html}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

            with tab_checklist:
                st.caption("Verify each operating step as you onboard onto this platform.")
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
                st.markdown(f"##### Need Support or an Enhancement for {t_title}?")
                st.caption("Creates a pre-filled request in Ei Ajwine with this platform's name and URL attached.")
                sc1, sc2 = st.columns(2)
                with sc1:
                    if st.button("Request Support / Enhancement", type="primary", icon=":material/support_agent:", use_container_width=True, key=f"man_sup_enh_{t_title}"):
                        if on_report_issue:
                            on_report_issue(tool)
                        else:
                            st.session_state.prefill_tool_context = tool
                            st.session_state.active_page = "Create Request"
                            st.rerun()
                with sc2:
                    if on_open_ajwine:
                        if st.button("View Tickets in Ajwine", icon=":material/view_kanban:", use_container_width=True, key=f"man_sup_board_{t_title}"):
                            st.session_state.active_page = "Sprint Board"
                            on_open_ajwine()

            st.divider()
            pn1, pn2, pn3 = st.columns([1.3, 1.4, 1.3])
            with pn1:
                if curr_idx > 0:
                    prev_t = all_titles[curr_idx - 1]
                    if st.button(prev_t[:20], icon=":material/arrow_back:", key=f"man_prev_{curr_idx}", use_container_width=True):
                        st.session_state.selected_guide_title = prev_t
                        st.rerun()
            with pn2:
                st.markdown(
                    f'<div style="text-align:center; font-size:0.81rem; color:#64748b; padding-top:9px; font-weight:600;">Guide {curr_idx + 1} of {len(all_titles)}</div>',
                    unsafe_allow_html=True,
                )
            with pn3:
                if curr_idx < len(all_titles) - 1:
                    next_t = all_titles[curr_idx + 1]
                    if st.button(next_t[:20], icon=":material/arrow_forward:", icon_position="right", key=f"man_next_{curr_idx}", use_container_width=True):
                        st.session_state.selected_guide_title = next_t
                        st.rerun()


# ============================================================
# PAGE 3: TOOL FINDER (TASK-TO-PLATFORM ROUTER)
# ============================================================
def _render_tool_finder(directory):
    render_page_header(
        "Which Ei Tool Do I Need?",
        "Match any operational task to the exact Ei platform and its operating guide in seconds.",
        badge_text="Decision Finder",
        badge_icon="compass",
        variant="warm",
    )
    render_section_help("Tool Finder")

    qf_search = st.text_input(
        "Describe your task",
        placeholder="Describe your goal (e.g., send badges, check PAN, school revenue, field visits, webinars, leads)...",
        key="qf_scenario_search",
        label_visibility="collapsed",
    ).strip().lower()

    aud_map = {
        ":material/apps: All Teams": "All",
        ":material/business_center: Leadership & Sales": "Leadership & Sales",
        ":material/school: ATS & Schools": "ATS & Schools",
        ":material/campaign: Marketing & Events": "Marketing & Events",
        ":material/menu_book: Students & Educators": "Students & Educators",
    }
    aud_opts = list(aud_map.keys())
    picked_aud = st.pills("Audience", aud_opts, default=aud_opts[0], selection_mode="single", label_visibility="collapsed", key="qf_aud_pills")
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
        st.info(f"No matching scenario for `{qf_search}`. Switch to **Explore Apps** for full-text search across all guides.")
        return

    st.write("")
    cols = st.columns(2)
    for idx, row in enumerate(matched_rows):
        matched_tool = dir_by_title.get(row["tool_match"].lower())
        tile = icon_tile(row.get("svg", "compass"), color="#ea580c", bg="#fff7ed", border="#fed7aa", size=42, icon_size=20, radius=11)
        arr_ic = svg_icon("arrow_right", size=12, color="#0f766e", stroke_width=2.3)

        with cols[idx % 2]:
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div style="display:flex; align-items:flex-start; gap:12px; margin-bottom:10px;">
                        {tile}
                        <div style="flex:1;">
                            <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.93rem; color:var(--ei-ink); line-height:1.36;">
                                {_esc(row['scenario'])}
                            </div>
                            <div style="margin-top:7px; display:flex; flex-wrap:wrap; gap:6px; align-items:center;">
                                <span class="ei-pill" style="background:#ccfbf1; color:#0f766e;">{arr_ic}<span>{_esc(row['tool_match'])}</span></span>
                                <span class="ei-pill" style="background:#f1f5f9; color:#475569;">{_esc(row['audience'])}</span>
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                b1, b2 = st.columns([1.2, 1])
                with b1:
                    if matched_tool and _is_valid_url(matched_tool.get("url", "")):
                        st.link_button("Launch", matched_tool["url"], type="primary", icon=":material/open_in_new:", use_container_width=True)
                    else:
                        st.button("Upcoming", disabled=True, icon=":material/schedule:", use_container_width=True, key=f"qf_up_{idx}")
                with b2:
                    if matched_tool:
                        if st.button("Read Guide", icon=":material/menu_book:", key=f"qf_man_{idx}", use_container_width=True):
                            st.session_state.selected_guide_title = matched_tool["title"]
                            st.session_state.dir_subview = "Operating Guides"
                            st.rerun()


# ============================================================
# PAGE 4: PINNED FAVORITES (PERSONAL DAILY LAUNCHPAD)
# ============================================================
def _render_pinned_favorites(directory, on_report_issue):
    pins = _get_pinned_set()
    pinned_items = [d for d in directory if d.get("title") in pins]

    render_page_header(
        "Pinned Favorites",
        "Your personal quick-launch deck for the Ei platforms and dashboards you open every day.",
        badge_text=f"{len(pinned_items)} Pinned",
        badge_icon="star",
        variant="apps",
        stats=[(len(pinned_items), "Pinned"), (len(directory), "Total Catalog")],
    )

    if not pinned_items:
        with st.container(border=True):
            st.markdown("#### Build Your Daily Launchpad")
            st.write(
                "You have not pinned any platforms yet. Select platforms below or click the star icon on any card in **Explore Apps** to add them here."
            )
            quick_picks = directory[:6]
            q_cols = st.columns(3)
            for idx, item in enumerate(quick_picks):
                t = item.get("title", "Untitled")
                with q_cols[idx % 3]:
                    if st.button(f"Pin {t[:24]}", icon=":material/star_outline:", key=f"pin_empty_add_{idx}", use_container_width=True):
                        _toggle_pin(t)
                        st.rerun()
            st.write("")
            if st.button("Browse All Platforms", type="primary", icon=":material/apps:", key="pin_go_explore"):
                st.session_state.dir_subview = "Explore Apps"
                st.rerun()
        return

    cols = st.columns(3)
    for idx, item in enumerate(pinned_items):
        with cols[idx % 3]:
            title = item.get("title", "Untitled")
            cat = item.get("type", "Other")
            url = str(item.get("url", "")).strip()
            valid_url = _is_valid_url(url)
            theme = CATEGORY_THEME.get(cat, CATEGORY_THEME["Other"])
            tile = icon_tile(_tool_svg_name(item), color=theme["color"], bg=theme["icon_bg"], border=theme["border"], size=44, icon_size=21, radius=12)
            host = _extract_host(url)
            desc = item.get("description", "").split("\n\n")[0].strip()
            short_desc = desc[:115].rstrip() + "..." if len(desc) > 118 else desc

            with st.container(border=True):
                st.markdown(f'<div class="ei-card-stripe" style="background:{theme["stripe"]};"></div>', unsafe_allow_html=True)
                hl, hr = st.columns([4.4, 0.95])
                with hl:
                    st.markdown(
                        f"""
                        <div style="display:flex; align-items:flex-start; gap:11px; margin-bottom:6px;">
                            {tile}
                            <div style="min-width:0; flex:1;">
                                <div style="font-family:'Lexend',sans-serif; font-size:0.95rem; font-weight:700; color:var(--ei-ink); line-height:1.28;">
                                    {_esc(title)}
                                </div>
                                <div style="margin-top:4px;">
                                    <span class="ei-host-pill">{_esc(host)}</span>
                                </div>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                with hr:
                    if st.button("", icon=":material/star:", key=f"pin_rm_{idx}_{title}", help="Remove from Favorites", use_container_width=True):
                        _toggle_pin(title)
                        st.rerun()

                st.markdown(
                    f'<p style="color:var(--ei-ink-mid); font-size:0.83rem; line-height:1.5; min-height:58px; margin:4px 0 12px 0;">{_esc(short_desc)}</p>',
                    unsafe_allow_html=True,
                )
                b1, b2 = st.columns([1.2, 1.0])
                with b1:
                    if valid_url:
                        st.link_button("Launch", url, type="primary", icon=":material/open_in_new:", use_container_width=True)
                    else:
                        st.button("Upcoming", disabled=True, icon=":material/schedule:", use_container_width=True, key=f"pin_up_card_{idx}")
                with b2:
                    if st.button("Guide", icon=":material/menu_book:", key=f"pin_qv_{idx}_{title}", use_container_width=True):
                        st.session_state.dir_quick_view_title = title
                        st.rerun()


# ============================================================
# PAGE 5: PLAYBOOK & DIRECTORY EXPORT
# ============================================================
def _render_playbook_and_export(directory, on_open_ajwine):
    render_page_header(
        "Ei Playbook & Directory Export",
        "Operational architecture guide, story-point standards, and clean exports of the live platform catalog.",
        badge_text="Standards & Export",
        badge_icon="file_text",
        variant="violet",
    )

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown("#### 1. Two-Product Workspace Architecture")
            st.markdown(
                """
                - **Ei Apps & Guides (`/app&guide`)**: Enterprise launchpad for live Ei web applications, internal analytics dashboards, school portals, and step-by-step operating manuals.
                - **Ei Ajwine Workspace (`/`)**: Agile delivery and ticketing suite for intake requests, sprint boards, roadmap planning, live tracking, and team capacity balancing.
                - **Direct Escalation**: Open any platform's **Guide -> Request Support** to raise a pre-filled Ajwine ticket with the platform name and URL attached automatically.
                """
            )
            if on_open_ajwine:
                if st.button("Open Ajwine Workspace", type="primary", icon=":material/view_kanban:", use_container_width=True, key="pb_to_ajwine"):
                    on_open_ajwine()

    with c2:
        with st.container(border=True):
            st.markdown("#### 2. Export Live Platform Catalog")
            st.write(f"Download all **{len(directory)}** registered Ei platforms, live URLs, and usage guides for onboarding decks or governance archives.")
            if directory:
                df_exp = pd.DataFrame(directory)
                st.download_button(
                    "Download Catalog CSV",
                    data=df_exp.to_csv(index=False).encode("utf-8"),
                    file_name="ei_apps_and_guides_directory.csv",
                    mime="text/csv",
                    type="primary",
                    icon=":material/download:",
                    use_container_width=True,
                )
                st.download_button(
                    "Download Catalog JSON",
                    data=json.dumps(directory, indent=2).encode("utf-8"),
                    file_name="ei_apps_and_guides_directory.json",
                    mime="application/json",
                    icon=":material/code:",
                    use_container_width=True,
                )

    st.write("")
    render_story_point_help_box("Story Point Estimation Guide (Fibonacci Scale)", expanded=True)
