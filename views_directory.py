"""
Ei Apps & Guides (/app&guide) — Standalone Enterprise Tool Catalog,
Structured Operating Manuals Reader, Pinned Dock, & 'Which Tool?' Quick Finder.
"""
import html
from urllib.parse import urlparse

import pandas as pd
import streamlit as st

from components import render_kpi_row, render_story_point_help_box
from storage import search_directory_engine

DIR_VIEWS = ["Browse Tools", "Operating Manuals", "Quick Finder & Playbook"]

CATEGORY_THEME = {
    "Application": {"bg": "#eff6ff", "fg": "#1d4ed8", "border": "#bfdbfe", "icon_bg": "#dbeafe"},
    "Internal Dashboard": {"bg": "#f0fdfa", "fg": "#0f766e", "border": "#99f6e4", "icon_bg": "#ccfbf1"},
    "Dashboard for School": {"bg": "#f0fdf4", "fg": "#15803d", "border": "#bbf7d0", "icon_bg": "#dcfce7"},
    "Content & Campaign": {"bg": "#fffbeb", "fg": "#b45309", "border": "#fde68a", "icon_bg": "#fef3c7"},
    "Other": {"bg": "#f1f5f9", "fg": "#475569", "border": "#cbd5e1", "icon_bg": "#e2e8f0"},
}

# Real-world scenario -> tool lookup for the "Which Tool Should I Use?" Finder
TOOL_USE_CASES = [
    {
        "scenario": "Monitor Skill Book revenue, headroom & school adoption",
        "audience": "Leadership & Sales",
        "tool_match": "Skill book dashboard",
    },
    {
        "scenario": "Track ATS India qualifiers, live registrations & conversion %",
        "audience": "ATS & Regional Managers",
        "tool_match": "Ei ASSET Talent Search · India Dashboard",
    },
    {
        "scenario": "Let a student check their ASSET Talent Search qualification status",
        "audience": "Students & Parents",
        "tool_match": "ASSET Talent Search Portal",
    },
    {
        "scenario": "Audit & cross-reference ASSET PAN lists before a campaign",
        "audience": "Campaign & Ops Admins",
        "tool_match": "Master Data Campaign Checker",
    },
    {
        "scenario": "Find or copy a partner school's unique ATS dashboard link",
        "audience": "School Relationship Managers",
        "tool_match": "School Dashboards Directory for Ei ASSET Talent Search",
    },
    {
        "scenario": "Discover, schedule, or bookmark Ei educator webinars & workshops",
        "audience": "Educators & Pedagogy Teams",
        "tool_match": "Webinar Calendar",
    },
    {
        "scenario": "Generate & email verifiable Open Badges to workshop attendees",
        "audience": "Academy & Events Teams",
        "tool_match": "Automated Badge E-mailer",
    },
    {
        "scenario": "Send automated bulk institutional or campaign email batches",
        "audience": "Marketing & Broadcast Teams",
        "tool_match": "Streamlit Mail Automation App",
    },
    {
        "scenario": "Initiate B2B Skill Book school proposals & commercial checkout",
        "audience": "Commercial & Partner Agents",
        "tool_match": "Skill Book Sales Commercial Portal",
    },
    {
        "scenario": "Capture, assign, and track prospective school leads in pipeline",
        "audience": "Enterprise Sales Teams",
        "tool_match": "Lead Management System",
    },
]


def _esc(val):
    return html.escape(str(val or ""))


def _extract_host(url):
    if not url:
        return "Internal"
    try:
        parsed = urlparse(url)
        host = parsed.netloc or url
        path = parsed.path.rstrip("/")
        return f"{host}{path}" if path and len(path) <= 18 else host
    except Exception:
        return url


def _tool_monogram(title):
    words = [w for w in str(title or "Ei").replace("·", " ").replace("-", " ").split() if w and w[0].isalnum()]
    if not words:
        return "EI"
    if len(words) == 1:
        return words[0][:2].upper()
    # Skip leading "Ei" for more distinctive initials
    if words[0].lower() == "ei" and len(words) >= 3:
        return (words[1][0] + words[2][0]).upper()
    return (words[0][0] + words[1][0]).upper()


def _infer_tags(item):
    blob = f"{item.get('title', '')} {item.get('type', '')} {item.get('description', '')}".lower()
    tags = []
    if any(k in blob for k in ["ats", "talent search", "pan"]):
        tags.append("ATS")
    if "skill book" in blob or "skillbook" in blob:
        tags.append("Skill Book")
    if any(k in blob for k in ["school", "student"]):
        tags.append("Schools")
    if any(k in blob for k in ["sales", "commercial", "lead", "revenue"]):
        tags.append("Sales & CRM")
    if any(k in blob for k in ["mail", "email", "badge", "campaign"]):
        tags.append("Automation")
    if any(k in blob for k in ["webinar", "calendar", "workshop"]):
        tags.append("Academy")
    if not tags:
        tags.append("Operations")
    return tags[:3]


def _parse_usage_steps(usage_text):
    """
    Converts raw usage text into structured (heading, body) steps for crisp card rendering.
    """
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
        # Skip generic intro lines like "To use and navigate..."
        if first.lower().startswith(("to use", "to navigate", "to check", "to perform", "usage instructions")) and len(lines) == 1:
            continue

        # Detect standalone section heading ending with ":"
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


@st.dialog("Tool Quick Overview", width="large")
def _open_tool_quick_view(tool, on_report_issue=None):
    """Sleek modal to inspect a tool, copy its URL, skim steps, or launch without leaving the grid."""
    title = tool.get("title", "Untitled")
    cat = tool.get("type", "Other")
    url = tool.get("url", "")
    desc = tool.get("description", "No overview provided.")
    usage = tool.get("usage", "")
    theme = CATEGORY_THEME.get(cat, CATEGORY_THEME["Other"])
    tags = _infer_tags(tool)

    st.markdown(
        f"""
        <div style="display:flex; align-items:center; gap:12px; margin-bottom:10px;">
            <div class="ei-tool-icon" style="background:{theme['icon_bg']}; color:{theme['fg']}; border:1px solid {theme['border']};">
                {_esc(_tool_monogram(title))}
            </div>
            <div>
                <div style="font-family:'Lexend',sans-serif; font-size:1.25rem; font-weight:700; color:#18181c;">{_esc(title)}</div>
                <div style="display:flex; gap:6px; align-items:center; flex-wrap:wrap; margin-top:3px;">
                    <span class="ei-pill" style="background:{theme['bg']}; color:{theme['fg']}; border:1px solid {theme['border']};">{_esc(cat)}</span>
                    {"".join(f'<span class="ei-meta-chip">{_esc(tg)}</span>' for tg in tags)}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if url:
        st.markdown("**Direct Live URL** *(click copy icon on right)*")
        st.code(url, language=None)

    st.markdown("**Overview**")
    st.write(desc)

    steps = _parse_usage_steps(usage)
    if steps:
        st.markdown("**Quick-Start Highlights**")
        for i, (sh, sb) in enumerate(steps[:4], 1):
            st.markdown(
                f"""
                <div class="ei-step-card">
                    <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.86rem; color:#18181c; margin-bottom:4px;">
                        <span class="ei-step-num">{i}</span>{_esc(sh)}
                    </div>
                    <div style="font-size:0.84rem; color:#475569; padding-left:30px; line-height:1.45;">{_esc(sb)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    c1, c2, c3 = st.columns(3)
    with c1:
        if url:
            st.link_button("Launch Live Tool ↗", url, type="primary", use_container_width=True)
    with c2:
        if st.button("Open Full Manual", use_container_width=True, key="qv_to_manual"):
            st.session_state.selected_guide_title = title
            st.session_state.dir_subview = "Operating Manuals"
            st.rerun()
    with c3:
        if st.button("Request Help / Issue", use_container_width=True, key="qv_to_help"):
            if on_report_issue:
                on_report_issue(tool)
            else:
                st.session_state.prefill_tool_context = tool
                st.session_state.active_page = "Create Request"
                st.rerun()


def render_apps_and_guides(directory, on_report_issue=None, on_open_ajwine=None):
    """
    Standalone Product Page: Ei Apps & Operating Guides (/app&guide).
    Driven cleanly by its own dedicated product sidebar.
    """
    if st.session_state.get("dir_subview") not in DIR_VIEWS:
        st.session_state.dir_subview = DIR_VIEWS[0]

    # Trigger Quick View Modal cleanly (pop-before-open prevents ghost reopening)
    qv_title = st.session_state.pop("dir_quick_view_title", None)
    if qv_title:
        qv_tool = next((d for d in directory if d.get("title") == qv_title), None)
        if qv_tool:
            _open_tool_quick_view(qv_tool, on_report_issue=on_report_issue)

    active_sub = st.session_state.dir_subview

    if active_sub == "Browse Tools":
        _render_browse_tools(directory, on_report_issue, on_open_ajwine)
    elif active_sub == "Operating Manuals":
        _render_operating_manuals(directory, on_report_issue, on_open_ajwine)
    elif active_sub == "Quick Finder & Playbook":
        _render_quick_finder_and_playbook(directory, on_report_issue, on_open_ajwine)


def _render_product_hero(title, subtitle, badge_text, on_open_ajwine=None, right_cta=None):
    st.markdown(
        f"""
        <div class="ei-apps-hero">
            <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:12px;">
                <div>
                    <div style="display:flex; align-items:center; gap:8px; margin-bottom:4px;">
                        <span class="ei-pill" style="background:#0e9289; color:#ffffff;">Ei Apps & Guides</span>
                        <span class="ei-pill" style="background:#ffffff; color:#0369a1; border:1px solid #bae6fd;">{_esc(badge_text)}</span>
                    </div>
                    <div style="font-family:'Lexend',sans-serif; font-size:1.55rem; font-weight:700; color:#18181c; letter-spacing:-0.02em; margin-top:4px;">
                        {_esc(title)}
                    </div>
                    <div style="font-size:0.9rem; color:#475569; margin-top:3px; max-width:760px;">
                        {_esc(subtitle)}
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_browse_tools(directory, on_report_issue, on_open_ajwine):
    _render_product_hero(
        "Enterprise Apps & Dashboards Catalog",
        "Your central launchpad for live Ei web applications, executive analytics dashboards, and partner school portals — complete with step-by-step operating manuals.",
        f"{len(directory)} Live Production Assets",
        on_open_ajwine=on_open_ajwine,
    )

    if not directory:
        st.info("No tools published in the directory yet.")
        return

    pins = _get_pinned_set()

    # Pinned Quick-Launch Dock (appears automatically when user pins any tool)
    pinned_items = [d for d in directory if d.get("title") in pins]
    if pinned_items:
        st.markdown(
            '<div class="ei-dock-bar"><span style="font-family:\'Lexend\',sans-serif; font-weight:700; font-size:0.86rem; color:#0f766e;">★ Pinned Quick-Launch Dock</span> '
            '<span style="font-size:0.78rem; color:#64748b; margin-left:6px;">Your bookmarked daily tools</span></div>',
            unsafe_allow_html=True,
        )
        p_cols = st.columns(min(4, len(pinned_items)))
        for i, p_item in enumerate(pinned_items[:4]):
            with p_cols[i]:
                if p_item.get("url"):
                    st.link_button(f"★ {p_item['title'][:26]} ↗", p_item["url"], use_container_width=True)
        st.write("")

    # Compact Asset Breakdown KPIs
    app_cnt = sum(1 for d in directory if d.get("type") == "Application")
    int_dash = sum(1 for d in directory if d.get("type") == "Internal Dashboard")
    sch_dash = sum(1 for d in directory if d.get("type") == "Dashboard for School")

    render_kpi_row(
        [
            {"label": "Total Live Tools", "value": len(directory), "sub": "Verified Ei platforms", "color": "#0e9289"},
            {"label": "Web Applications", "value": app_cnt, "sub": "Operations & automation", "color": "#0284c7"},
            {"label": "Internal Dashboards", "value": int_dash, "sub": "Leadership analytics", "color": "#0f766e"},
            {"label": "School Portals", "value": sch_dash, "sub": "Partner & student hubs", "color": "#16a34a"},
        ]
    )

    st.write("")

    # Spotlight Search + Category + Layout Toolbar
    if "dir_search_val" not in st.session_state:
        st.session_state.dir_search_val = ""

    tb1, tb2, tb3 = st.columns([2.6, 1.3, 0.9])
    with tb1:
        q = st.text_input(
            "Spotlight Search",
            value=st.session_state.dir_search_val,
            placeholder="Search tools, acronyms (ATS, CRM, PAN), domains, or features...",
            key="dir_q_in",
            label_visibility="collapsed",
        ).strip()
        st.session_state.dir_search_val = q
    with tb2:
        known = ["All", "Pinned ★", "Application", "Internal Dashboard", "Dashboard for School", "Content & Campaign", "Other"]
        found = sorted({d.get("type", "Other") for d in directory})
        cat_opts = ["All", "Pinned ★"] + [c for c in known[2:] if c in found] + [c for c in found if c not in known]
        sel_cat = st.selectbox("Category", cat_opts, key="dir_cat_in", label_visibility="collapsed")
    with tb3:
        view_mode = st.selectbox("Layout", ["Cards Grid", "Compact Table"], key="dir_layout_mode", label_visibility="collapsed")

    # Quick Topic Filter Chips
    chips = [
        ("All Tools", ""),
        ("ATS", "ATS"),
        ("Skill Book", "Skill Book"),
        ("Schools", "School"),
        ("Badges & Mail", "Badge"),
        ("Leads & CRM", "Lead"),
        ("Webinars", "Webinar"),
    ]
    ch_cols = st.columns(len(chips))
    for i, (lbl, kw) in enumerate(chips):
        is_chip_active = q.lower() == kw.lower() and (kw != "" or q == "")
        with ch_cols[i]:
            if st.button(
                lbl,
                key=f"dir_chip_{i}",
                type="primary" if (is_chip_active and kw != "") else "secondary",
                use_container_width=True,
            ):
                st.session_state.dir_search_val = kw
                st.rerun()

    # Apply Pinned filter or Category filter + Smart Search
    if sel_cat == "Pinned ★":
        base_pool = [d for d in directory if d.get("title") in pins]
        scored = search_directory_engine(base_pool, q, "All")
    else:
        scored = search_directory_engine(directory, q, sel_cat)

    rc1, rc2 = st.columns([3.8, 1])
    with rc1:
        st.caption(
            f"Showing **{len(scored)}** of **{len(directory)}** tools"
            + (f" matching `{q}` (ranked by relevance)" if q else "")
            + (f" · **{len(pins)}** pinned" if pins else "")
        )
    with rc2:
        if q:
            if st.button("Clear Search", use_container_width=True, key="dir_clr_q"):
                st.session_state.dir_search_val = ""
                st.rerun()

    if not scored:
        if sel_cat == "Pinned ★":
            st.info("You haven't pinned any tools yet. Click **☆** on your favorite tools to pin them to your Quick-Launch Dock.")
        else:
            st.warning(f"No tools matched `{q}`. Try acronyms like `ATS`, `CRM`, `badge`, or switch to **Quick Finder** in the sidebar.")
        return

    # --- LAYOUT 1: COMPACT TABLE ---
    if view_mode == "Compact Table":
        rows = [
            {
                "Pinned": "★" if item.get("title") in pins else "",
                "Tool Name": item.get("title", ""),
                "Category": item.get("type", "Other"),
                "Tags": ", ".join(_infer_tags(item)),
                "Live URL": item.get("url", ""),
                "Summary": item.get("description", "").split("\n")[0][:120],
            }
            for item, _, _ in scored
        ]
        st.dataframe(
            pd.DataFrame(rows),
            width="stretch",
            hide_index=True,
            column_config={"Live URL": st.column_config.LinkColumn("Live URL", display_text="Open ↗")},
        )
        return

    # --- LAYOUT 2: CLEAN POLISHED 2-COLUMN CARDS GRID ---
    cols = st.columns(2)
    for idx, (item, _, matched_fields) in enumerate(scored):
        with cols[idx % 2]:
            title = item.get("title", "Untitled Tool")
            cat = item.get("type", "Other")
            desc = item.get("description", "No overview provided.")
            url = item.get("url", "")
            theme = CATEGORY_THEME.get(cat, CATEGORY_THEME["Other"])
            host = _extract_host(url)
            tags = _infer_tags(item)
            is_pinned = title in pins

            short_desc = desc.split("\n\n")[0]
            if len(short_desc) > 195:
                short_desc = short_desc[:192].rstrip() + "..."

            with st.container(border=True):
                # Top Row: Monogram Icon + Title + Category + Pin toggle
                h_l, h_r = st.columns([5.2, 0.9])
                with h_l:
                    st.markdown(
                        f"""
                        <div style="display:flex; align-items:flex-start; gap:11px;">
                            <div class="ei-tool-icon" style="background:{theme['icon_bg']}; color:{theme['fg']}; border:1px solid {theme['border']};">
                                {_esc(_tool_monogram(title))}
                            </div>
                            <div style="min-width:0;">
                                <div style="font-family:'Lexend',sans-serif; font-size:1.02rem; font-weight:700; color:#18181c; line-height:1.25;">
                                    {_esc(title)}
                                </div>
                                <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap; margin-top:4px;">
                                    <span class="ei-pill" style="background:{theme['bg']}; color:{theme['fg']}; border:1px solid {theme['border']};">{_esc(cat)}</span>
                                    <span class="ei-host-pill">{_esc(host)}</span>
                                </div>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                with h_r:
                    if st.button("★" if is_pinned else "☆", key=f"dir_pin_{idx}_{title}", help="Pin / Unpin to Quick-Launch Dock", use_container_width=True):
                        _toggle_pin(title)
                        st.rerun()

                # Matched fields / Audience Tags
                tag_html = "".join(f'<span class="ei-meta-chip" style="margin-right:4px;">{_esc(tg)}</span>' for tg in tags)
                match_html = (
                    f'<span class="ei-pill" style="background:#e6f6f4; color:#0f766e; margin-left:4px;">Matched: {_esc(" · ".join(matched_fields))}</span>'
                    if (q and matched_fields)
                    else ""
                )
                st.markdown(f'<div style="margin:8px 0 6px 0;">{tag_html}{match_html}</div>', unsafe_allow_html=True)

                # Clean summary
                st.markdown(
                    f'<p style="color:#475569; font-size:0.87rem; line-height:1.5; min-height:52px; margin:0 0 12px 0;">{_esc(short_desc)}</p>',
                    unsafe_allow_html=True,
                )

                # Crisp 4-action bar
                a1, a2, a3, a4 = st.columns([1.35, 1.0, 1.05, 1.0])
                with a1:
                    if url:
                        st.link_button("Launch ↗", url, type="primary", use_container_width=True)
                    else:
                        st.button("Internal", disabled=True, use_container_width=True, key=f"dir_int_{idx}")
                with a2:
                    if st.button("Manual", key=f"dir_man_{idx}_{title}", use_container_width=True):
                        st.session_state.selected_guide_title = title
                        st.session_state.dir_subview = "Operating Manuals"
                        st.rerun()
                with a3:
                    if st.button("Quick View", key=f"dir_qv_{idx}_{title}", use_container_width=True):
                        st.session_state.dir_quick_view_title = title
                        st.rerun()
                with a4:
                    if st.button("Get Help", key=f"dir_hlp_{idx}_{title}", use_container_width=True):
                        if on_report_issue:
                            on_report_issue(item)
                        else:
                            st.session_state.prefill_tool_context = item
                            st.session_state.active_page = "Create Request"
                            st.rerun()


def _render_operating_manuals(directory, on_report_issue, on_open_ajwine):
    _render_product_hero(
        "Structured Operating Manuals",
        "Step-by-step operating procedures, onboarding checklists, direct links, and support handoff for every Ei platform.",
        f"{len(directory)} Official Manuals",
        on_open_ajwine=on_open_ajwine,
    )

    if not directory:
        st.info("No operating manuals available yet.")
        return

    s1, s2 = st.columns([2.6, 1.4])
    with s1:
        g_q = st.text_input(
            "Search manuals",
            placeholder="Search operating steps e.g. filters, PAN, export, badges, revenue, calendar...",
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
        st.warning("No operating manuals matched your filter.")
        return

    pins = _get_pinned_set()
    all_titles = [d.get("title", "Untitled") for d in filtered]
    default_sel = st.session_state.get("selected_guide_title", all_titles[0])
    if default_sel not in all_titles:
        default_sel = all_titles[0]
    curr_idx = all_titles.index(default_sel)

    left_col, right_col = st.columns([1.15, 2.65])

    with left_col:
        with st.container(border=True):
            st.markdown(f"**Manuals ({len(all_titles)})**")
            sel_title = st.radio(
                "Choose manual",
                all_titles,
                index=curr_idx,
                format_func=lambda t: f"★ {t}" if t in pins else t,
                label_visibility="collapsed",
                key="man_radio",
            )
            st.session_state.selected_guide_title = sel_title
            curr_idx = all_titles.index(sel_title)

            st.divider()
            if st.button("← Back to Live Catalog", use_container_width=True, key="man_back"):
                st.session_state.dir_subview = "Browse Tools"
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
        tags = _infer_tags(tool)
        is_pinned = t_title in pins

        with st.container(border=True):
            # Manual Header
            mh1, mh2, mh3 = st.columns([3.2, 1.2, 0.65])
            with mh1:
                st.markdown(
                    f"""
                    <div style="display:flex; align-items:center; gap:12px;">
                        <div class="ei-tool-icon" style="background:{theme['icon_bg']}; color:{theme['fg']}; border:1px solid {theme['border']};">
                            {_esc(_tool_monogram(t_title))}
                        </div>
                        <div>
                            <div style="font-family:'Lexend',sans-serif; font-size:1.3rem; font-weight:700; color:#18181c;">{_esc(t_title)}</div>
                            <div style="display:flex; gap:6px; align-items:center; flex-wrap:wrap; margin-top:3px;">
                                <span class="ei-pill" style="background:{theme['bg']}; color:{theme['fg']}; border:1px solid {theme['border']};">{_esc(t_cat)}</span>
                                <span class="ei-pill" style="background:#f0fdf4; color:#15803d;">Live Production</span>
                                {"".join(f'<span class="ei-meta-chip">{_esc(tg)}</span>' for tg in tags)}
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with mh2:
                if t_url:
                    st.link_button("Launch App ↗", t_url, type="primary", use_container_width=True)
            with mh3:
                if st.button("★" if is_pinned else "☆", key=f"man_pin_{t_title}", help="Pin to Quick-Launch Dock", use_container_width=True):
                    _toggle_pin(t_title)
                    st.rerun()

            if t_url:
                st.write("")
                st.code(t_url, language=None)

            tab_steps, tab_overview, tab_checklist, tab_support = st.tabs(
                [
                    f"Step-by-Step Guide ({len(steps)})",
                    "Overview & Scope",
                    "Interactive Checklist",
                    "Support & Enhancements",
                ]
            )

            with tab_steps:
                for i, (sh, sb) in enumerate(steps, 1):
                    body_html = _esc(sb).replace("\n", "<br/>")
                    st.markdown(
                        f"""
                        <div class="ei-step-card">
                            <div style="font-family:'Lexend',sans-serif; font-weight:700; font-size:0.92rem; color:#18181c; margin-bottom:5px;">
                                <span class="ei-step-num">{i}</span>{_esc(sh)}
                            </div>
                            <div style="font-size:0.88rem; color:#334155; padding-left:30px; line-height:1.55;">
                                {body_html}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

            with tab_overview:
                st.markdown("#### Platform Purpose & Capabilities")
                for para in [p.strip() for p in t_desc.split("\n\n") if p.strip()]:
                    if ":" in para and para.index(":") < 45:
                        k, v = para.split(":", 1)
                        st.markdown(f"- **{k.strip()}:** {v.strip()}")
                    else:
                        st.write(para)

            with tab_checklist:
                st.markdown("#### Onboarding & Execution Checklist")
                st.caption("Check off each step as you walk through this tool for the first time.")
                done_count = 0
                for i, (sh, _) in enumerate(steps, 1):
                    if st.checkbox(f"Step {i}: {sh}", key=f"man_chk_{t_title}_{i}"):
                        done_count += 1
                if steps:
                    st.progress(done_count / len(steps), text=f"{done_count} of {len(steps)} steps verified")

            with tab_support:
                st.markdown(f"#### Need Help or New Features on {t_title}?")
                st.write(
                    "Found a data discrepancy, need a new filter/export, or want onboarding support? "
                    "Create a pre-filled request directly in **Ei Ajwine Ticketing** — we'll automatically attach this tool's name and URL."
                )
                sc1, sc2 = st.columns(2)
                with sc1:
                    if st.button("Request Enhancement / Support ↗", type="primary", use_container_width=True, key=f"man_sup_enh_{t_title}"):
                        if on_report_issue:
                            on_report_issue(tool)
                        else:
                            st.session_state.prefill_tool_context = tool
                            st.session_state.active_page = "Create Request"
                            st.rerun()
                with sc2:
                    if on_open_ajwine:
                        if st.button("View Existing Tickets in Ajwine ↗", use_container_width=True, key=f"man_sup_board_{t_title}"):
                            st.session_state.active_page = "Agile Board"
                            on_open_ajwine()

            # Prev / Next Manual Footer Navigation (Docs-style)
            st.divider()
            pn1, pn2, pn3 = st.columns([1.2, 1.6, 1.2])
            with pn1:
                if curr_idx > 0:
                    prev_t = all_titles[curr_idx - 1]
                    if st.button(f"← {prev_t[:20]}", key=f"man_prev_{curr_idx}", use_container_width=True):
                        st.session_state.selected_guide_title = prev_t
                        st.rerun()
            with pn2:
                st.markdown(
                    f'<div style="text-align:center; font-size:0.8rem; color:#64748b; padding-top:8px;">Manual {curr_idx + 1} of {len(all_titles)}</div>',
                    unsafe_allow_html=True,
                )
            with pn3:
                if curr_idx < len(all_titles) - 1:
                    next_t = all_titles[curr_idx + 1]
                    if st.button(f"{next_t[:20]} →", key=f"man_next_{curr_idx}", use_container_width=True):
                        st.session_state.selected_guide_title = next_t
                        st.rerun()

        # Related Tools Suggestions
        related = [
            d
            for d in directory
            if d.get("title") != t_title
            and (d.get("type") == t_cat or bool(set(_infer_tags(d)) & set(tags)))
        ][:3]
        if related:
            st.write("")
            st.markdown("##### Related Platforms")
            r_cols = st.columns(len(related))
            for col, rel in zip(r_cols, related):
                with col:
                    with st.container(border=True):
                        st.markdown(f"**{rel.get('title')}**")
                        st.caption(rel.get("type", "Other"))
                        if st.button("Read Manual", key=f"rel_go_{t_title}_{rel.get('title')}", use_container_width=True):
                            st.session_state.selected_guide_title = rel.get("title")
                            st.rerun()


def _render_quick_finder_and_playbook(directory, on_report_issue, on_open_ajwine):
    _render_product_hero(
        "Which Ei Tool Should I Use? & Playbook",
        "Match your daily task to the exact Ei platform in seconds, export the full tool directory, or review Ei Workspace standards.",
        "Task-to-Tool Decision Guide",
        on_open_ajwine=on_open_ajwine,
    )

    tab_finder, tab_playbook, tab_export = st.tabs(
        ["Which Tool Should I Use?", "Ei Workspace Playbook", "Export Directory"]
    )

    with tab_finder:
        qf_search = st.text_input(
            "Describe what you want to do...",
            placeholder="e.g. send badges, check PAN, school revenue, webinar, bulk email, leads...",
            key="qf_scenario_search",
        ).strip().lower()

        dir_by_title = {d.get("title", "").lower(): d for d in directory}
        shown = 0
        for idx, row in enumerate(TOOL_USE_CASES):
            blob = f"{row['scenario']} {row['audience']} {row['tool_match']}".lower()
            if qf_search and qf_search not in blob:
                continue
            shown += 1
            matched_tool = dir_by_title.get(row["tool_match"].lower())
            with st.container(border=True):
                c1, c2, c3 = st.columns([3.2, 1.1, 1.0])
                with c1:
                    st.markdown(
                        f"**{row['scenario']}**  \n"
                        f"<span style='font-size:0.82rem; color:#0f766e; font-weight:700;'>→ {row['tool_match']}</span> "
                        f"<span style='font-size:0.78rem; color:#64748b;'>· Best for: {row['audience']}</span>",
                        unsafe_allow_html=True,
                    )
                with c2:
                    if matched_tool and matched_tool.get("url"):
                        st.link_button("Launch ↗", matched_tool["url"], type="primary", use_container_width=True)
                with c3:
                    if matched_tool:
                        if st.button("Manual", key=f"qf_man_{idx}", use_container_width=True):
                            st.session_state.selected_guide_title = matched_tool["title"]
                            st.session_state.dir_subview = "Operating Manuals"
                            st.rerun()

        if shown == 0:
            st.info(f"No matching scenario for `{qf_search}`. Try **Browse Tools** for full-text search across all manuals.")

    with tab_playbook:
        c1, c2 = st.columns(2)
        with c1:
            with st.container(border=True):
                st.markdown("#### 1. Two-Product Ei Suite")
                st.markdown(
                    f"""
                    - **Ei Apps & Guides (`/app&guide`)**: Standalone catalog, structured operating manuals, pinned quick-launch dock, and task-to-tool finder for all **{len(directory)}** live platforms.
                    - **Ei Ajwine Ticketing (`/`)**: Agile delivery board (`Backlog → To Do → In Progress → In Review → Blocked → Done`), 8 clean request templates, self-service ticket tracking, Leadership Workload Rebalancer, and Admin Console.
                    """
                )
            render_story_point_help_box("2. Story Point Fibonacci Scale", expanded=True)

        with c2:
            with st.container(border=True):
                st.markdown("#### 3. How to Get Support for Any Tool")
                st.markdown(
                    """
                    1. Click **Get Help** on any tool card or **Request Enhancement / Support** inside its Operating Manual.
                    2. Ei Ajwine opens **Create Request** automatically pre-filled with that tool's name and live URL.
                    3. Submit to receive an instant tracking ID (`EI-XXXX`) and monitor progress anytime in **Track Request**.
                    """
                )
            with st.container(border=True):
                st.markdown("#### 4. Adding or Updating Directory Entries")
                st.markdown(
                    """
                    Workspace Administrators can publish new live tools, update URLs, or revise step-by-step manuals under **Ajwine Ticketing → Admin Console → Directory CMS**. Changes sync immediately across MongoDB, local JSON, and GitHub.
                    """
                )

    with tab_export:
        st.markdown("#### Export Enterprise Tool Directory")
        st.caption("Download the complete catalog for onboarding decks, Confluence/Notion wikis, or stakeholder emails.")
        if directory:
            df_exp = pd.DataFrame(
                [
                    {
                        "Title": d.get("title", ""),
                        "Category": d.get("type", ""),
                        "URL": d.get("url", ""),
                        "Tags": ", ".join(_infer_tags(d)),
                        "Overview": d.get("description", "").split("\n")[0],
                    }
                    for d in directory
                ]
            )
            md_lines = ["# Ei Enterprise Apps & Dashboards Directory\n"]
            for d in directory:
                md_lines.append(f"- **[{d.get('title')}]({d.get('url', '')})** *({d.get('type')})* — {d.get('description', '').split(chr(10))[0]}")
            md_blob = "\n".join(md_lines)

            e1, e2 = st.columns(2)
            with e1:
                st.download_button(
                    "Download Catalog CSV",
                    data=df_exp.to_csv(index=False).encode("utf-8"),
                    file_name="ei_apps_directory.csv",
                    mime="text/csv",
                    type="primary",
                    use_container_width=True,
                )
            with e2:
                st.download_button(
                    "Download Directory Markdown (.md)",
                    data=md_blob.encode("utf-8"),
                    file_name="ei_apps_directory.md",
                    mime="text/markdown",
                    use_container_width=True,
                )
            st.dataframe(df_exp, width="stretch", hide_index=True)
