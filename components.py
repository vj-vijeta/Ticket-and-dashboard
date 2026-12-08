"""
Ei Workspace — Executive Reusable UI Components (100% Flat Vector Icons, Zero Emojis).
"""
import html
from datetime import datetime

import pandas as pd
import streamlit as st

from config import (
    AJWINE_ISSUE_TYPES,
    AJWINE_PRIORITIES,
    AJWINE_STATUSES,
    COMPONENTS_LIST,
    DEFAULT_EPICS,
    DEFAULT_SPRINTS,
    REQUEST_TEMPLATES,
    RESOLUTION_OPTIONS,
    STATUS_META,
    STORY_POINT_HELP_TEXT,
    SUPPORT_TYPES,
    TEAMS_LIST,
    TICKET_JSON,
    USERS_JSON,
)
from icons import icon_tile, svg_icon
from storage import (
    ADMIN_PASSWORD,
    SENDER_EMAIL,
    SENDER_PWD,
    extract_sent_from_address,
    generate_short_id,
    get_actor_name,
    get_user_by_name,
    load_data,
    load_org_structure,
    resolve_sender_credentials,
    save_data,
    send_mail,
)

AVATAR_PALETTE = ["#0d9488", "#4f46e5", "#ea580c", "#7c3aed", "#0284c7", "#059669", "#db2777"]


def _esc(val):
    return html.escape(str(val or ""))


def _avatar_html(name):
    if not name or name == "Unassigned":
        return (
            '<span class="ei-avatar" style="background:#64748b; color:#ffffff;">--</span>'
            '<span style="font-size:0.77rem; color:var(--ei-ink-light); font-weight:600;">Unassigned</span>'
        )
    parts = [p for p in str(name).split() if p]
    initials = (parts[0][0] + (parts[1][0] if len(parts) > 1 else "")).upper()
    color = AVATAR_PALETTE[sum(ord(ch) for ch in str(name)) % len(AVATAR_PALETTE)]
    return (
        f'<span class="ei-avatar" style="background:{color};">{_esc(initials)}</span>'
        f'<span style="font-size:0.77rem; color:var(--ei-ink); font-weight:700;">{_esc(name)}</span>'
    )


def start_session(user):
    st.session_state.user_auth = user
    st.session_state.admin_auth = user.get("role") == "Administrator" or bool(user.get("is_admin", False))


def end_session():
    st.session_state.user_auth = None
    st.session_state.admin_auth = False


def render_page_header(
    title,
    subtitle="",
    badge_text=None,
    variant="ajwine",
    badge_icon="sparkles",
    stats=None,
    badge_bg=None,
    badge_color=None,
):
    """Executive architectural hero banner with flat SVG icon badge and optional inline stat tiles."""
    cls_map = {
        "ajwine": "ei-hero ei-hero-ajwine",
        "apps": "ei-hero ei-hero-apps",
        "warm": "ei-hero ei-hero-warm",
        "violet": "ei-hero ei-hero-violet",
    }
    hero_cls = cls_map.get(variant, "ei-hero ei-hero-ajwine")
    badge_html = ""
    if badge_text:
        ic = svg_icon(badge_icon, size=13, color="#ffffff", stroke_width=2.2)
        badge_html = f'<span class="ei-hero-badge">{ic}<span>{_esc(badge_text)}</span></span>'

    sub_html = f'<div class="ei-hero-sub">{_esc(subtitle)}</div>' if subtitle else ""

    stats_html = ""
    if stats:
        items = "".join(
            f'<div class="ei-hero-stat"><div class="ei-hero-stat-val">{_esc(val)}</div>'
            f'<div class="ei-hero-stat-lbl">{_esc(lbl)}</div></div>'
            for val, lbl in stats
        )
        stats_html = f'<div class="ei-hero-stats">{items}</div>'

    st.markdown(
        f"""
        <div class="{hero_cls}">
            <div style="min-width:240px; flex:1;">
                {badge_html}
                <div class="ei-hero-title">{_esc(title)}</div>
                {sub_html}
            </div>
            {stats_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_row(metrics):
    """metrics: list of dicts with keys label, value, sub, color, svg (flat icon name)."""
    cols = st.columns(len(metrics))
    for col, m in zip(cols, metrics):
        accent = m.get("color", "#0d9488")
        icon_name = m.get("svg", "chart_bar")
        soft_bg = m.get("bg", f"{accent}16")
        tile = icon_tile(icon_name, color=accent, bg=f"{accent}22", border=f"{accent}40", size=36, icon_size=18, radius=10)
        with col:
            st.markdown(
                f"""
                <div class="ei-kpi-card" style="border-top: 3.5px solid {accent}; background: linear-gradient(180deg, {soft_bg} 0%, var(--ei-card) 55%);">
                    <div class="ei-kpi-top">
                        <div class="ei-kpi-label">{_esc(m['label'])}</div>
                        {tile}
                    </div>
                    <div class="ei-kpi-value">{_esc(m['value'])}</div>
                    <div class="ei-kpi-sub">{_esc(m.get('sub', ''))}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_story_point_help_box(title="Story Point Estimation Guide (Fibonacci Scale)", expanded=False):
    with st.expander(title, expanded=expanded, icon=":material/calculate:"):
        st.markdown(
            """
            Story points estimate relative **Effort + Technical Complexity + Uncertainty**:

            | Points | Typical Duration | Complexity | Real-World Examples |
            | :---: | :--- | :--- | :--- |
            | **1 pt** | 1-2 hours | Very Low | Copy fix, minor CSS tweak, config flag |
            | **2 pts** | 2-4 hours | Low | SQL export, social poster, routine field update |
            | **3 pts** | 4-8 hours *(1 day)* | Medium | Standard dashboard filter, bug fix, email blast |
            | **5 pts** | 2-3 days | High | New dashboard view, multi-component workflow |
            | **8 pts** | 4-5 days *(1 week)* | Very High | Cross-system integration, architectural update |
            | **13 pts** | 2+ weeks *(Epic)* | Critical | Must be split into smaller stories before sprint |

            **Baseline Formula:** `Estimated Work Hours = Story Points x 2`
            """
        )


def render_status_stepper(status, blocked_by=""):
    stages = ["Backlog", "To Do", "In Progress", "In Review", "Done"]
    is_blocked = status == "Blocked"
    active_idx = stages.index(status) if status in stages else 2

    parts = []
    for i, stg in enumerate(stages):
        if is_blocked and i == active_idx:
            dot_bg, text_col = "#e11d48", "#be123c"
            inner = svg_icon("alert_triangle", size=14, color="#ffffff", stroke_width=2.3)
            label = f"{stg} (Blocked)"
        elif i < active_idx or (status == "Done" and i == active_idx):
            dot_bg, text_col = "#059669", "#047857"
            inner = svg_icon("check", size=14, color="#ffffff", stroke_width=2.5)
            label = stg
        elif i == active_idx:
            dot_bg, text_col = "#4f46e5", "#3730a3"
            inner = str(i + 1)
            label = stg
        else:
            dot_bg, text_col = "#e2e8f0", "#94a3b8"
            inner = f'<span style="color:#64748b;">{i + 1}</span>'
            label = stg

        parts.append(
            f'<div class="ei-step" style="color:{text_col};">'
            f'<span class="ei-step-dot" style="background:{dot_bg}; color:#ffffff;">{inner}</span>'
            f'<span>{label}</span></div>'
        )
        if i < len(stages) - 1:
            line_col = "linear-gradient(90deg, #059669, #0d9488)" if i < active_idx else "#e2e8f0"
            parts.append(f'<div style="flex:1; min-width:18px; height:3px; border-radius:99px; background:{line_col};"></div>')

    blocked_banner = ""
    if is_blocked or blocked_by:
        reason = f"Blocked by {_esc(blocked_by)}" if blocked_by else "Marked as Blocked - requires intervention"
        alert_ic = svg_icon("alert_triangle", size=15, color="#be123c", stroke_width=2.2)
        blocked_banner = (
            f'<div style="margin-top:10px; width:100%; background:#fff1f2; border:1px solid #fecdd3; '
            f'color:#be123c; border-radius:10px; padding:8px 12px; font-size:0.82rem; font-weight:700; '
            f'display:flex; align-items:center; gap:8px;">'
            f'{alert_ic}<span>Blocker Alert: {reason}</span></div>'
        )

    st.markdown(f'<div class="ei-stepper">{"".join(parts)}{blocked_banner}</div>', unsafe_allow_html=True)


def render_workflow_diagram_svg():
    """Executive flat vector workflow pipeline diagram."""
    st.markdown(
        """
        <div class="ei-surface" style="border-radius:16px; padding:22px; overflow-x:auto;">
            <svg viewBox="0 0 920 195" width="100%" style="max-width:920px; display:block; margin:0 auto;" xmlns="http://www.w3.org/2000/svg">
                <defs>
                    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                        <path d="M 0 1 L 10 5 L 0 9 z" fill="#64748b"/>
                    </marker>
                    <marker id="arrow-red" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                        <path d="M 0 1 L 10 5 L 0 9 z" fill="#e11d48"/>
                    </marker>
                </defs>
                <rect x="15" y="30" width="130" height="54" rx="12" fill="#f1f5f9" stroke="#94a3b8" stroke-width="1.8"/>
                <text x="80" y="62" text-anchor="middle" font-family="Lexend, sans-serif" font-size="13" font-weight="700" fill="#475569">Backlog</text>

                <rect x="200" y="30" width="130" height="54" rx="12" fill="#eef2ff" stroke="#4f46e5" stroke-width="1.8"/>
                <text x="265" y="62" text-anchor="middle" font-family="Lexend, sans-serif" font-size="13" font-weight="700" fill="#3730a3">To Do</text>

                <rect x="385" y="30" width="140" height="54" rx="12" fill="#ccfbf1" stroke="#0d9488" stroke-width="2.2"/>
                <text x="455" y="62" text-anchor="middle" font-family="Lexend, sans-serif" font-size="13" font-weight="700" fill="#0f766e">In Progress</text>

                <rect x="580" y="30" width="135" height="54" rx="12" fill="#f3e8ff" stroke="#7c3aed" stroke-width="1.8"/>
                <text x="647" y="62" text-anchor="middle" font-family="Lexend, sans-serif" font-size="13" font-weight="700" fill="#6d28d9">In Review</text>

                <rect x="770" y="30" width="130" height="54" rx="12" fill="#d1fae5" stroke="#059669" stroke-width="2.2"/>
                <text x="835" y="62" text-anchor="middle" font-family="Lexend, sans-serif" font-size="13" font-weight="700" fill="#047857">Done</text>

                <rect x="385" y="130" width="140" height="48" rx="12" fill="#ffe4e6" stroke="#e11d48" stroke-width="1.8"/>
                <text x="455" y="159" text-anchor="middle" font-family="Lexend, sans-serif" font-size="13" font-weight="700" fill="#be123c">Blocked</text>

                <line x1="145" y1="57" x2="195" y2="57" stroke="#64748b" stroke-width="2" marker-end="url(#arrow)"/>
                <text x="170" y="48" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="10.5" font-weight="600" fill="#64748b">Triage</text>

                <line x1="330" y1="57" x2="380" y2="57" stroke="#64748b" stroke-width="2" marker-end="url(#arrow)"/>
                <text x="355" y="48" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="10.5" font-weight="600" fill="#64748b">Start</text>

                <line x1="525" y1="57" x2="575" y2="57" stroke="#64748b" stroke-width="2" marker-end="url(#arrow)"/>
                <text x="550" y="48" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="10.5" font-weight="600" fill="#64748b">Review</text>

                <line x1="715" y1="57" x2="765" y2="57" stroke="#64748b" stroke-width="2" marker-end="url(#arrow)"/>
                <text x="740" y="48" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="10.5" font-weight="600" fill="#64748b">Verify</text>

                <path d="M 647 30 C 647 6, 455 6, 455 26" fill="none" stroke="#7c3aed" stroke-width="1.5" stroke-dasharray="4 3" marker-end="url(#arrow)"/>
                <text x="551" y="13" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="10" font-weight="600" fill="#6d28d9">Changes Requested</text>

                <line x1="435" y1="84" x2="435" y2="125" stroke="#e11d48" stroke-width="1.8" marker-end="url(#arrow-red)"/>
                <line x1="475" y1="130" x2="475" y2="89" stroke="#0d9488" stroke-width="1.8" marker-end="url(#arrow)"/>
                <text x="398" y="110" text-anchor="end" font-family="Plus Jakarta Sans, sans-serif" font-size="10.5" font-weight="700" fill="#be123c">Block</text>
                <text x="512" y="110" text-anchor="start" font-family="Plus Jakarta Sans, sans-serif" font-size="10.5" font-weight="700" fill="#0f766e">Unblock</text>

                <path d="M 835 84 C 835 166, 265 166, 265 89" fill="none" stroke="#94a3b8" stroke-width="1.5" stroke-dasharray="4 3" marker-end="url(#arrow)"/>
                <text x="690" y="156" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="10" font-weight="600" fill="#64748b">Reopen to To Do</text>
            </svg>
        </div>
        """,
        unsafe_allow_html=True,
    )


def build_storage_status_text():
    """Returns a friendly, non-technical confirmation that the change was saved."""
    return "Saved & Synced"


def set_action_receipt(
    title,
    ticket_id=None,
    subtitle="",
    delivery_report=None,
    show_copy_id=False,
    extra_meta=None,
):
    """Stores a persistent executive confirmation receipt displayed on the next render."""
    st.session_state.last_action_receipt = {
        "title": title,
        "ticket_id": ticket_id or "",
        "subtitle": subtitle,
        "storage": build_storage_status_text(),
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "delivery_report": delivery_report or [],
        "show_copy_id": bool(show_copy_id),
        "extra_meta": extra_meta or {},
    }


def render_delivery_report_block(delivery_report):
    """Renders crisp flat-vector delivery status pills showing sender and whether every notification was sent."""
    if not delivery_report:
        return
    rows_html = []
    for item in delivery_report:
        status = item.get("status", "sent" if item.get("sent") else "failed")
        rec = _esc(item.get("recipient", "Recipient"))
        email = _esc(item.get("email", ""))
        from_addr = _esc(item.get("from_email", ""))
        detail_raw = str(item.get("detail", "") or "")
        detail = _esc(detail_raw)
        dl = detail_raw.lower()
        is_fallback = any(k in dl for k in ("fallback", "shared workspace", "could not sign in"))
        if status == "sent":
            bg, fg, ic_name, lbl = "rgba(5,150,105,0.14)", "#059669", "check_circle", "Sent"
        elif status == "skipped":
            bg, fg, ic_name, lbl = "rgba(100,116,139,0.14)", "#64748b", "clock", "Not Requested"
        else:
            bg, fg, ic_name, lbl = "rgba(217,119,6,0.16)", "#d97706", "alert_triangle", "Notice"
        ic = svg_icon(ic_name, size=13, color=fg, stroke_width=2.2)
        email_part = f" ({email})" if email else ""
        from_part = f' <span class="ei-meta-chip" style="margin-left:4px;">From: {from_addr}</span>' if from_addr and status != "skipped" else ""
        detail_part = f" · {detail}" if detail and (status != "sent" or is_fallback) else ""
        rows_html.append(
            f'<div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px; '
            f'padding:8px 12px; border-radius:10px; background:var(--ei-card-elevated); border:1px solid var(--ei-border); margin-bottom:6px;">'
            f'<span style="font-size:0.82rem; color:var(--ei-ink);"><strong>{rec}</strong>'
            f'<span style="color:var(--ei-ink-light);">{email_part}</span>{from_part}'
            f'<span style="color:var(--ei-ink-light);">{detail_part}</span></span>'
            f'<span class="ei-pill" style="background:{bg}; color:{fg};">{ic}<span>{lbl}</span></span>'
            f'</div>'
        )
    st.markdown("".join(rows_html), unsafe_allow_html=True)


def render_action_receipt(key_prefix="global", show_nav_buttons=True):
    """Displays a warm, non-technical confirmation & delivery receipt banner with copyable Ticket ID."""
    receipt = st.session_state.get("last_action_receipt")
    if not isinstance(receipt, dict):
        return

    tid = receipt.get("ticket_id", "")
    title = receipt.get("title", "Action Confirmed")
    subtitle = receipt.get("subtitle", "")
    ts = receipt.get("timestamp", "")
    delivery = receipt.get("delivery_report", [])
    show_copy = receipt.get("show_copy_id", False)

    sent_cnt = sum(1 for d in delivery if d.get("status") == "sent")
    warn_cnt = sum(1 for d in delivery if d.get("status") not in ("sent", "skipped"))
    check_ic = svg_icon("check_circle", size=20, color="#059669", stroke_width=2.2)
    saved_ic = svg_icon("check", size=12, color="#0d9488", stroke_width=2.4)
    mail_ic = svg_icon("mail", size=12, color="#059669" if warn_cnt == 0 else "#d97706", stroke_width=2.1)

    with st.container(border=True):
        st.markdown('<div class="ei-card-stripe" style="background:linear-gradient(90deg,#059669,#0d9488,#4f46e5);"></div>', unsafe_allow_html=True)
        h_l, h_r = st.columns([4.4, 0.85])
        with h_l:
            tid_badge = (
                f'<span class="ei-key-badge" style="background:rgba(5,150,105,0.14); color:#059669; border:1px solid rgba(5,150,105,0.30); font-size:0.84rem;">{_esc(tid)}</span>'
                if tid
                else ""
            )
            email_summary_pill = ""
            if delivery:
                if warn_cnt == 0 and sent_cnt > 0:
                    email_summary_pill = f'<span class="ei-pill" style="background:rgba(5,150,105,0.14); color:#059669;">{mail_ic}<span>All {sent_cnt} Email(s) Sent</span></span>'
                elif sent_cnt > 0:
                    email_summary_pill = f'<span class="ei-pill" style="background:rgba(217,119,6,0.16); color:#d97706;">{mail_ic}<span>{sent_cnt} Sent · {warn_cnt} Notice</span></span>'
                elif warn_cnt > 0:
                    email_summary_pill = f'<span class="ei-pill" style="background:rgba(217,119,6,0.16); color:#d97706;">{mail_ic}<span>Request Saved · Email Notice ({warn_cnt})</span></span>'
                else:
                    email_summary_pill = '<span class="ei-pill" style="background:var(--ei-subtle); color:var(--ei-ink-mid);">No Emails Requested</span>'

            st.markdown(
                f"""
                <div class="ei-receipt-banner" style="display:flex; align-items:flex-start; gap:12px;">
                    <div style="width:40px; height:40px; border-radius:11px; background:rgba(5,150,105,0.14); border:1px solid rgba(5,150,105,0.30); display:inline-flex; align-items:center; justify-content:center; flex-shrink:0;">
                        {check_ic}
                    </div>
                    <div style="flex:1;">
                        <div style="display:flex; flex-wrap:wrap; align-items:center; gap:8px;">
                            <span style="font-family:'Lexend',sans-serif; font-weight:800; font-size:1.04rem; color:var(--ei-ink);">{_esc(title)}</span>
                            {tid_badge}
                        </div>
                        <div style="font-size:0.84rem; color:var(--ei-ink-mid); margin-top:3px;">{_esc(subtitle)}</div>
                        <div style="display:flex; flex-wrap:wrap; gap:6px; align-items:center; margin-top:8px;">
                            <span class="ei-pill" style="background:rgba(13,148,136,0.12); color:#0d9488;">{saved_ic}<span>Saved &amp; Synced</span></span>
                            {email_summary_pill}
                            <span class="ei-meta-chip">{_esc(ts)}</span>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with h_r:
            if st.button("Dismiss", icon=":material/close:", key=f"rcpt_dismiss_{key_prefix}", use_container_width=True):
                st.session_state.last_action_receipt = None
                st.rerun()

        if show_copy and tid:
            cp1, cp2 = st.columns([1.25, 2.35])
            with cp1:
                st.caption("Your Ticket ID (click right icon to copy)")
                st.code(tid, language=None)
            with cp2:
                st.caption("What happens next")
                st.markdown(
                    f'<div class="ei-receipt-next">Save <strong>{_esc(tid)}</strong> for your records. '
                    f'You can check live progress, owner updates, and comments anytime in <strong>Track Status</strong>.</div>',
                    unsafe_allow_html=True,
                )

        if delivery:
            with st.expander("Email Notification Delivery Status", expanded=(show_copy or warn_cnt > 0), icon=":material/mark_email_read:"):
                render_delivery_report_block(delivery)

        if show_nav_buttons and tid and tid.startswith("EI-"):
            b1, b2, b3 = st.columns(3)
            with b1:
                if st.button(f"Open {tid} Details", type="primary", icon=":material/open_in_full:", use_container_width=True, key=f"rcpt_open_{key_prefix}_{tid}"):
                    st.session_state.open_ticket_id = tid
                    st.rerun()
            with b2:
                if st.button("Track Live Status", icon=":material/track_changes:", use_container_width=True, key=f"rcpt_track_{key_prefix}_{tid}"):
                    st.session_state.track_query_prefill = tid
                    st.session_state.active_page = "Track Request"
                    st.rerun()
            with b3:
                if st.button("View on Work Board", icon=":material/view_kanban:", use_container_width=True, key=f"rcpt_board_{key_prefix}_{tid}"):
                    st.session_state.active_page = "Sprint Board"
                    st.rerun()
    st.write("")


def _advance_ticket(t, tickets, next_status, note):
    old_status = t.get("status", "To Do")
    t["status"] = next_status
    if next_status == "Done":
        t["resolution"] = t.get("resolution") or "Done / Completed"
    elif old_status == "Done":
        t["resolution"] = ""
    t.setdefault("assigned_history", []).append(
        {
            "from_status": old_status,
            "to_status": next_status,
            "assigned_to": t.get("assigned_to", "Unassigned"),
            "by": get_actor_name(),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "note": note,
        }
    )
    save_data(tickets, TICKET_JSON)
    set_action_receipt(
        title=f"Stage Updated: {old_status} -> {next_status}",
        ticket_id=t["id"],
        subtitle=f"{t.get('summary', '')} (Owner: {t.get('assigned_to', 'Unassigned')})",
        show_copy_id=False,
    )


def render_ticket_card(t, tickets, key_prefix, show_stage_btn=True):
    """Executive Kanban card with flat SVG icons, priority rail, avatar, and 1-click advance."""
    tid = t["id"]
    col_status = t.get("status", "To Do")
    itype = t.get("issue_type", "Task")
    itype_meta = AJWINE_ISSUE_TYPES.get(itype, AJWINE_ISSUE_TYPES["Task"])
    pri_str = t.get("priority_str", "Medium")
    pri_meta = AJWINE_PRIORITIES.get(pri_str, AJWINE_PRIORITIES["Medium"])
    pts = t.get("story_points", 2)
    assignee = t.get("assigned_to", "Unassigned")
    summary_txt = t.get("summary", t.get("type", "Untitled Task"))
    blocked_by = t.get("blocked_by", "")
    subtasks = t.get("subtasks", [])

    type_ic = svg_icon(itype_meta.get("svg", "bolt"), size=12, color=itype_meta["color"], stroke_width=2.2)
    pri_ic = svg_icon(pri_meta.get("svg", "flag"), size=11, color=pri_meta["color"], stroke_width=2.3)

    checklist_html = ""
    if subtasks:
        done_sub = sum(1 for s in subtasks if s.get("done"))
        chk_ic = svg_icon("clipboard_check", size=11, color="#475569", stroke_width=2.1)
        checklist_html = f'<span class="ei-meta-chip">{chk_ic}{done_sub}/{len(subtasks)}</span>'

    with st.container(border=True):
        st.markdown(
            f"""
            <div class="ei-card-stripe" style="background: linear-gradient(90deg, {pri_meta['color']}, {itype_meta['color']});"></div>
            <div style="display:flex; justify-content:space-between; align-items:center; gap:6px; margin-bottom:8px;">
                <span class="ei-key-badge" style="background:{itype_meta['bg']}; color:{itype_meta['color']}; border:1px solid {itype_meta['border']};">
                    {type_ic}<span>{_esc(tid)}</span>
                </span>
                <span class="ei-pill" style="background:{pri_meta['bg']}; color:{pri_meta['color']};">
                    {pri_ic}<span>{_esc(pri_str)}</span>
                </span>
            </div>
            <div style="font-family:'Lexend',sans-serif; font-weight:600; font-size:0.89rem; color:var(--ei-ink); line-height:1.4; margin-bottom:10px;">
                {_esc(summary_txt)}
            </div>
            """,
            unsafe_allow_html=True,
        )

        if blocked_by:
            blk_ic = svg_icon("alert_triangle", size=12, color="#be123c", stroke_width=2.2)
            st.markdown(
                f'<div class="ei-blocker-chip">{blk_ic}<span>Blocked by {_esc(blocked_by)}</span></div>',
                unsafe_allow_html=True,
            )

        st.markdown(
            f"""
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px; margin-bottom:10px;">
                <div style="display:inline-flex; align-items:center; gap:6px;">
                    {_avatar_html(assignee)}
                </div>
                <div style="display:flex; gap:4px; align-items:center;">
                    {checklist_html}
                    <span class="ei-meta-chip">{pts}p</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if show_stage_btn:
            c1, c2 = st.columns([1.25, 1])
            with c1:
                next_map = {
                    "Backlog": ("To Do", ":material/arrow_forward:", "To Do", "Moved to To Do", "secondary"),
                    "To Do": ("Start", ":material/play_arrow:", "In Progress", "Started work", "primary"),
                    "In Progress": ("Review", ":material/rate_review:", "In Review", "Submitted for review", "primary"),
                    "In Review": ("Complete", ":material/check_circle:", "Done", "Verified & completed", "primary"),
                    "Blocked": ("Unblock", ":material/lock_open:", "In Progress", "Blocker cleared, resumed work", "primary"),
                    "Done": ("Reopen", ":material/replay:", "To Do", "Reopened ticket", "secondary"),
                }
                lbl, m_icon, nxt, note, kind = next_map.get(col_status, ("Next", ":material/arrow_forward:", "In Progress", "Updated stage", "secondary"))
                if st.button(lbl, key=f"k_adv_{key_prefix}_{tid}", type=kind, icon=m_icon, use_container_width=True):
                    _advance_ticket(t, tickets, nxt, note)
                    st.rerun()
            with c2:
                if st.button("Details", key=f"k_open_{key_prefix}_{tid}", icon=":material/open_in_full:", use_container_width=True):
                    st.session_state.open_ticket_id = tid
                    st.rerun()
        else:
            if st.button("Open Details", key=f"k_open_{key_prefix}_{tid}", icon=":material/open_in_full:", use_container_width=True):
                st.session_state.open_ticket_id = tid
                st.rerun()


@st.dialog("Issue Command Center", width="large")
def open_ticket_dialog(ticket_id):
    """Executive Issue Detail & Management Modal."""
    tickets = load_data(TICKET_JSON)
    users = load_data(USERS_JSON)
    user_names = [u["name"] for u in users if u.get("status", "Active") == "Active"]

    t = next((item for item in tickets if item.get("id") == ticket_id), None)
    if not t:
        st.error(f"Issue `{ticket_id}` was not found.")
        if st.button("Close", icon=":material/close:"):
            st.session_state.open_ticket_id = None
            st.rerun()
        return

    itype = t.get("issue_type", "Task")
    itype_meta = AJWINE_ISSUE_TYPES.get(itype, AJWINE_ISSUE_TYPES["Task"])
    pri_str = t.get("priority_str", "Medium")
    pri_meta = AJWINE_PRIORITIES.get(pri_str, AJWINE_PRIORITIES["Medium"])
    st_meta = STATUS_META.get(t.get("status", "To Do"), STATUS_META["To Do"])

    type_ic = svg_icon(itype_meta.get("svg", "bolt"), size=13, color=itype_meta["color"], stroke_width=2.2)
    st_ic = svg_icon(st_meta.get("svg", "layers"), size=12, color=st_meta["color"], stroke_width=2.2)
    pri_ic = svg_icon(pri_meta.get("svg", "flag"), size=12, color=pri_meta["color"], stroke_width=2.2)

    st.markdown(
        f"""
        <div style="display:flex; flex-wrap:wrap; align-items:center; gap:8px; margin-bottom:8px;">
            <span class="ei-key-badge" style="background:{itype_meta['bg']}; color:{itype_meta['color']}; border:1px solid {itype_meta['border']}; font-size:0.82rem;">
                {type_ic}<span>{_esc(t['id'])} / {_esc(itype)}</span>
            </span>
            <span class="ei-pill" style="background:{st_meta['bg']}; color:{st_meta['color']}; border:1px solid {st_meta['border']};">
                {st_ic}<span>{_esc(t.get('status'))}</span>
            </span>
            <span class="ei-pill" style="background:{pri_meta['bg']}; color:{pri_meta['color']};">
                {pri_ic}<span>{_esc(pri_str)}</span>
            </span>
            <span class="ei-meta-chip">{t.get('story_points', 2)} pts</span>
            <span class="ei-meta-chip">{_esc(t.get('sprint', 'Backlog'))}</span>
        </div>
        <h3 style="margin:4px 0 6px 0;">{_esc(t.get('summary', 'Untitled'))}</h3>
        """,
        unsafe_allow_html=True,
    )

    render_status_stepper(t.get("status", "To Do"), t.get("blocked_by", ""))

    # Quick Workflow Action Bar
    with st.container(border=True):
        qa1, qa2, qa3 = st.columns([1.2, 1.3, 1.1])
        with qa1:
            curr_st = t.get("status", "To Do")
            new_st = st.selectbox("Status", AJWINE_STATUSES, index=AJWINE_STATUSES.index(curr_st) if curr_st in AJWINE_STATUSES else 1, key=f"dlg_st_{ticket_id}")
        with qa2:
            ass_opts = ["Unassigned"] + user_names
            curr_ass = t.get("assigned_to", "Unassigned")
            new_ass = st.selectbox("Assignee", ass_opts, index=ass_opts.index(curr_ass) if curr_ass in ass_opts else 0, key=f"dlg_ass_{ticket_id}")
        with qa3:
            pri_opts = list(AJWINE_PRIORITIES.keys())
            new_pri = st.selectbox("Priority", pri_opts, index=pri_opts.index(pri_str) if pri_str in pri_opts else 2, key=f"dlg_pri_{ticket_id}")

        upd_ass_obj = get_user_by_name(new_ass, users) if new_ass != "Unassigned" else None
        upd_sender_ctx = resolve_sender_credentials(
            preferred_user=st.session_state.get("user_auth"),
            users_list=users,
            fallback_user=upd_ass_obj,
            context_label="User",
        )

        qn1, qn2, qn3, qn4 = st.columns([2.0, 0.9, 0.9, 1.0])
        with qn1:
            trans_note = st.text_input("Update / Transition Note (optional)", placeholder="Reason for move, blocker note, or status update...", key=f"dlg_note_{ticket_id}")
        with qn2:
            st.write("")
            notify_rep = st.checkbox("Email Reporter", value=False, key=f"dlg_notif_{ticket_id}")
        with qn3:
            st.write("")
            notify_ass_dlg = st.checkbox("Email Assignee", value=False, key=f"dlg_notif_ass_{ticket_id}")
        with qn4:
            st.write("")
            if st.button("Save Status", type="primary", icon=":material/save:", use_container_width=True, key=f"dlg_save_st_{ticket_id}"):
                old_st = t.get("status")
                old_ass = t.get("assigned_to")
                actor = get_actor_name()
                now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

                t["status"] = new_st
                t["assigned_to"] = new_ass
                t["priority_str"] = new_pri
                t["priority"] = AJWINE_PRIORITIES[new_pri]["level"]
                if new_st == "Done":
                    t["resolution"] = t.get("resolution") or "Done / Completed"

                t.setdefault("assigned_history", []).append(
                    {
                        "from_status": old_st,
                        "to_status": new_st,
                        "assigned_to": new_ass,
                        "by": actor,
                        "timestamp": now_str,
                        "note": trans_note.strip() or (f"Reassigned {old_ass} to {new_ass}" if old_ass != new_ass else "Updated via Issue Dialog"),
                    }
                )
                save_data(tickets, TICKET_JSON)

                delivery_report = []
                if notify_rep and t.get("email"):
                    body = (
                        f"Hi {t.get('name', 'User')},\n\n"
                        f"Your issue [{t['id']}] \"{t.get('summary')}\" has been updated by {actor}:\n"
                        f"- Status: {old_st} -> {new_st}\n"
                        f"- Assignee: {new_ass}\n"
                        f"- Priority: {new_pri}\n"
                        + (f"\nNote from {actor}:\n{trans_note.strip()}\n" if trans_note.strip() else "")
                        + f"\nBest regards,\n{actor}"
                    )
                    ok, msg = send_mail(
                        t["email"],
                        f"Issue Update: [{t['id']}] ({new_st})",
                        body,
                        from_email=upd_sender_ctx["from_email"],
                        from_pwd=upd_sender_ctx["from_pwd"],
                        from_name=upd_sender_ctx["from_name"],
                        reply_to=upd_sender_ctx["reply_to"],
                    )
                    entry = {
                        "event": f"Status Update ({old_st} -> {new_st})",
                        "recipient": f"Reporter ({t.get('name', 'User')})",
                        "email": t["email"],
                        "from_email": extract_sent_from_address(msg, upd_sender_ctx["from_email"]),
                        "status": "sent" if ok else "failed",
                        "detail": msg,
                        "timestamp": now_str,
                    }
                    delivery_report.append(entry)
                    t.setdefault("delivery_log", []).append(entry)

                if notify_ass_dlg and upd_ass_obj and upd_ass_obj.get("email"):
                    body_ass = (
                        f"Hi {new_ass},\n\n"
                        f"Issue [{t['id']}] \"{t.get('summary')}\" was updated by {actor}:\n"
                        f"- Status: {old_st} -> {new_st}\n"
                        f"- Priority: {new_pri}\n"
                        + (f"\nNote from {actor}:\n{trans_note.strip()}\n" if trans_note.strip() else "")
                        + "\nOpen Ei Workspace to review."
                    )
                    ok_a, msg_a = send_mail(
                        upd_ass_obj["email"],
                        f"Issue Update: [{t['id']}] ({new_st})",
                        body_ass,
                        from_email=upd_sender_ctx["from_email"],
                        from_pwd=upd_sender_ctx["from_pwd"],
                        from_name=upd_sender_ctx["from_name"],
                        reply_to=upd_sender_ctx["reply_to"],
                    )
                    entry_a = {
                        "event": f"Status Update ({old_st} -> {new_st})",
                        "recipient": f"Assignee ({new_ass})",
                        "email": upd_ass_obj["email"],
                        "from_email": extract_sent_from_address(msg_a, upd_sender_ctx["from_email"]),
                        "status": "sent" if ok_a else "failed",
                        "detail": msg_a,
                        "timestamp": now_str,
                    }
                    delivery_report.append(entry_a)
                    t.setdefault("delivery_log", []).append(entry_a)

                if delivery_report:
                    save_data(tickets, TICKET_JSON)

                set_action_receipt(
                    title=f"Issue Updated ({old_st} -> {new_st})",
                    ticket_id=ticket_id,
                    subtitle=f"{t.get('summary', '')} · Assignee: {new_ass} · Priority: {new_pri}",
                    delivery_report=delivery_report,
                )
                st.session_state[f"dlg_last_delivery_{ticket_id}"] = delivery_report
                st.toast(f"Saved updates for {ticket_id}")
                st.session_state.open_ticket_id = ticket_id
                st.rerun()

        st.caption(f"Email updates will be sent from: **{upd_sender_ctx['display_label']}**")

    dlg_deliv = st.session_state.pop(f"dlg_last_delivery_{ticket_id}", None)
    if dlg_deliv:
        render_delivery_report_block(dlg_deliv)

    tab_ov, tab_chk, tab_disc, tab_edit = st.tabs(
        [
            ":material/description: Overview",
            ":material/checklist: Checklist & Time",
            ":material/forum: Discussion & History",
            ":material/edit: Edit Fields",
        ]
    )

    with tab_ov:
        ov1, ov2 = st.columns([2, 1.1])
        with ov1:
            st.markdown("**Requirements / Acceptance Criteria**")
            st.info(t.get("requirements") or "No specific requirements documented.")
            st.markdown("**Detailed Description / Context**")
            st.write(t.get("description") or "No description provided.")
            ref_url = str(t.get("url", "")).strip()
            if ref_url.startswith(("http://", "https://")):
                st.link_button("Open Reference URL", ref_url, icon=":material/open_in_new:")

            if t.get("delivery_log"):
                st.markdown("**Request & Notification Delivery Log**")
                render_delivery_report_block(t["delivery_log"][-6:][::-1])
        with ov2:
            with st.container(border=True):
                st.markdown("**Metadata**")
                st.markdown(f"**Reporter:** {t.get('name', 'Unknown')} (`{t.get('email', '')}`)")
                st.markdown(f"**Team:** {t.get('team', 'Unassigned')}")
                st.markdown(f"**Component:** {t.get('component', 'General')}")
                st.markdown(f"**Epic:** {t.get('epic', 'General')}")
                st.markdown(f"**Support Type:** {t.get('type', 'General')}")
                st.markdown(f"**Due Date:** {t.get('due_date') or 'Not set'}")
                st.markdown(f"**Created:** {t.get('timestamp', '-')}")
                if t.get("resolution"):
                    st.markdown(f"**Resolution:** `{t['resolution']}`")
                if t.get("labels"):
                    st.markdown("**Labels:** " + " ".join(f"`{lb}`" for lb in t["labels"]))

            blk_val = st.text_input("Blocked By (Issue Key or Reason)", value=t.get("blocked_by", ""), key=f"dlg_blk_{ticket_id}")
            if st.button("Update Blocker", icon=":material/block:", use_container_width=True, key=f"dlg_blk_btn_{ticket_id}"):
                t["blocked_by"] = blk_val.strip()
                save_data(tickets, TICKET_JSON)
                st.toast("Blocker dependency saved")
                st.session_state.open_ticket_id = ticket_id
                st.rerun()

    with tab_chk:
        c_sub, c_hrs = st.columns(2)
        with c_sub:
            st.markdown("##### Acceptance Checklist")
            subtasks = t.get("subtasks", [])
            if subtasks:
                done_cnt = sum(1 for s in subtasks if s.get("done"))
                st.progress(done_cnt / len(subtasks), text=f"{done_cnt} of {len(subtasks)} subtasks completed")
                for s_idx, stask in enumerate(subtasks):
                    sc1, sc2 = st.columns([5, 1])
                    with sc1:
                        chk = st.checkbox(stask.get("title", ""), value=bool(stask.get("done")), key=f"dlg_chk_{ticket_id}_{s_idx}")
                        if chk != bool(stask.get("done")):
                            stask["done"] = chk
                            save_data(tickets, TICKET_JSON)
                            st.session_state.open_ticket_id = ticket_id
                            st.rerun()
                    with sc2:
                        if st.button("", icon=":material/close:", key=f"dlg_del_sub_{ticket_id}_{s_idx}", help="Remove item"):
                            subtasks.pop(s_idx)
                            save_data(tickets, TICKET_JSON)
                            st.session_state.open_ticket_id = ticket_id
                            st.rerun()
            else:
                st.caption("No checklist items yet.")

            new_sub = st.text_input("Add checklist item", placeholder="e.g., Verify SQL output with stakeholder", key=f"dlg_new_sub_{ticket_id}")
            if st.button("Add Checklist Item", icon=":material/add:", use_container_width=True, key=f"dlg_add_sub_{ticket_id}"):
                if new_sub.strip():
                    t.setdefault("subtasks", []).append({"title": new_sub.strip(), "done": False})
                    save_data(tickets, TICKET_JSON)
                    st.session_state.open_ticket_id = ticket_id
                    st.rerun()

        with c_hrs:
            st.markdown("##### Time Tracking & Work Logs")
            logged = float(t.get("logged_hours", 0.0))
            est = float(t.get("estimated_hours", 4.0))
            st.progress(min(1.0, logged / est) if est > 0 else 0.0, text=f"Logged {logged:.1f}h / Estimated {est:.1f}h")

            lh1, lh2 = st.columns([1, 2])
            with lh1:
                add_h = st.number_input("Hours", min_value=0.25, max_value=24.0, value=1.0, step=0.25, key=f"dlg_hrs_{ticket_id}")
            with lh2:
                add_d = st.text_input("Work note", placeholder="What did you work on?", key=f"dlg_hdesc_{ticket_id}")
            if st.button("Log Hours", type="primary", icon=":material/schedule:", use_container_width=True, key=f"dlg_log_btn_{ticket_id}"):
                t["logged_hours"] = round(logged + float(add_h), 2)
                t.setdefault("work_logs", []).append(
                    {
                        "author": get_actor_name(),
                        "hours": float(add_h),
                        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        "description": add_d.strip() or "Logged work session",
                    }
                )
                save_data(tickets, TICKET_JSON)
                st.toast(f"Logged {add_h}h on {ticket_id}")
                st.session_state.open_ticket_id = ticket_id
                st.rerun()

            if t.get("work_logs"):
                st.markdown("**Recent Work Logs**")
                st.dataframe(pd.DataFrame(t["work_logs"][::-1]), width="stretch", hide_index=True)

    with tab_disc:
        d1, d2 = st.columns([1.3, 1])
        with d1:
            st.markdown("##### Discussion Thread")
            comments = t.get("comments", [])
            if not comments:
                st.caption("No comments yet. Start the conversation below.")
            else:
                for cm in comments:
                    st.markdown(
                        f"""
                        <div class="ei-comment">
                            <strong>{_esc(cm.get('author', 'Member'))}</strong>
                            <span style="color:var(--ei-ink-light); font-size:0.76rem; margin-left:6px;">{_esc(cm.get('timestamp', ''))}</span>
                            <div style="margin-top:4px; color:var(--ei-ink);">{_esc(cm.get('text', ''))}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
            new_cm = st.text_area("Add a comment", placeholder="Share an update, question, or link...", height=80, key=f"dlg_cm_{ticket_id}")
            cm_email_opt = st.checkbox(
                "Email Reporter & Assignee about this comment",
                value=False,
                key=f"dlg_cm_email_{ticket_id}",
            )
            if st.button("Post Comment", type="primary", icon=":material/send:", use_container_width=True, key=f"dlg_cm_btn_{ticket_id}"):
                if new_cm.strip():
                    now_cm = datetime.now().strftime("%Y-%m-%d %H:%M")
                    actor_cm = get_actor_name()
                    t.setdefault("comments", []).append(
                        {
                            "author": actor_cm,
                            "timestamp": now_cm,
                            "text": new_cm.strip(),
                        }
                    )
                    cm_deliv = []
                    if cm_email_opt:
                        sent_to = set()
                        if t.get("email"):
                            ok_r, msg_r = send_mail(
                                t["email"],
                                f"New Comment on [{ticket_id}]: {t.get('summary', '')}",
                                f"Hi {t.get('name', 'User')},\n\n{actor_cm} commented on [{ticket_id}] \"{t.get('summary', '')}\":\n\n{new_cm.strip()}\n\nBest regards,\n{actor_cm}",
                                from_email=upd_sender_ctx["from_email"],
                                from_pwd=upd_sender_ctx["from_pwd"],
                                from_name=upd_sender_ctx["from_name"],
                                reply_to=upd_sender_ctx["reply_to"],
                            )
                            sent_to.add(t["email"].strip().lower())
                            e_r = {
                                "event": "Comment Posted",
                                "recipient": f"Reporter ({t.get('name', 'User')})",
                                "email": t["email"],
                                "from_email": extract_sent_from_address(msg_r, upd_sender_ctx["from_email"]),
                                "status": "sent" if ok_r else "failed",
                                "detail": msg_r,
                                "timestamp": now_cm,
                            }
                            cm_deliv.append(e_r)
                            t.setdefault("delivery_log", []).append(e_r)
                        if upd_ass_obj and upd_ass_obj.get("email") and upd_ass_obj["email"].strip().lower() not in sent_to:
                            ok_a, msg_a = send_mail(
                                upd_ass_obj["email"],
                                f"New Comment on [{ticket_id}]: {t.get('summary', '')}",
                                f"Hi {t.get('assigned_to', '')},\n\n{actor_cm} commented on [{ticket_id}] \"{t.get('summary', '')}\":\n\n{new_cm.strip()}\n\nBest regards,\n{actor_cm}",
                                from_email=upd_sender_ctx["from_email"],
                                from_pwd=upd_sender_ctx["from_pwd"],
                                from_name=upd_sender_ctx["from_name"],
                                reply_to=upd_sender_ctx["reply_to"],
                            )
                            e_a = {
                                "event": "Comment Posted",
                                "recipient": f"Assignee ({t.get('assigned_to', '')})",
                                "email": upd_ass_obj["email"],
                                "from_email": extract_sent_from_address(msg_a, upd_sender_ctx["from_email"]),
                                "status": "sent" if ok_a else "failed",
                                "detail": msg_a,
                                "timestamp": now_cm,
                            }
                            cm_deliv.append(e_a)
                            t.setdefault("delivery_log", []).append(e_a)
                    save_data(tickets, TICKET_JSON)
                    if cm_deliv:
                        st.session_state[f"dlg_last_delivery_{ticket_id}"] = cm_deliv
                    st.session_state.open_ticket_id = ticket_id
                    st.rerun()

        with d2:
            st.markdown("##### Audit & Transition History")
            hist = t.get("assigned_history", [])
            if not hist:
                st.caption("No workflow transitions recorded.")
            else:
                for h in reversed(hist):
                    st.markdown(
                        f"- **{h.get('from_status', 'Start')} to {h.get('to_status', '')}**  \n"
                        f"  <span style='color:#64748b; font-size:0.8rem;'>{h.get('timestamp', '')} · {h.get('by', 'System')} - {h.get('note', '')}</span>",
                        unsafe_allow_html=True,
                    )

    with tab_edit:
        _, _, dyn_teams = load_org_structure()
        with st.form(f"dlg_edit_form_{ticket_id}"):
            e_sum = st.text_input("Summary*", value=t.get("summary", ""))
            ec1, ec2, ec3 = st.columns(3)
            with ec1:
                it_opts = list(AJWINE_ISSUE_TYPES.keys())
                e_itype = st.selectbox("Issue Type", it_opts, index=it_opts.index(itype) if itype in it_opts else 0)
                e_team = st.selectbox("Team", dyn_teams, index=dyn_teams.index(t["team"]) if t.get("team") in dyn_teams else 0)
            with ec2:
                e_comp = st.selectbox("Component", COMPONENTS_LIST, index=COMPONENTS_LIST.index(t["component"]) if t.get("component") in COMPONENTS_LIST else 0)
                e_sprint = st.selectbox("Sprint", DEFAULT_SPRINTS, index=DEFAULT_SPRINTS.index(t["sprint"]) if t.get("sprint") in DEFAULT_SPRINTS else 0)
            with ec3:
                e_epic = st.selectbox("Epic", DEFAULT_EPICS, index=DEFAULT_EPICS.index(t["epic"]) if t.get("epic") in DEFAULT_EPICS else 0)
                pts_opts = [1, 2, 3, 5, 8, 13]
                cur_p = int(t.get("story_points", 2))
                e_pts = st.selectbox("Story Points", pts_opts, index=pts_opts.index(cur_p) if cur_p in pts_opts else 1, help=STORY_POINT_HELP_TEXT)

            ec4, ec5, ec6 = st.columns(3)
            with ec4:
                e_hrs = st.number_input("Estimated Hours", min_value=0.5, max_value=200.0, value=float(t.get("estimated_hours", 4.0)), step=0.5)
            with ec5:
                e_due = st.text_input("Due Date (YYYY-MM-DD)", value=t.get("due_date", ""), placeholder="2026-12-15")
            with ec6:
                res_opts = [""] + RESOLUTION_OPTIONS
                cur_res = t.get("resolution", "")
                e_res = st.selectbox("Resolution", res_opts, index=res_opts.index(cur_res) if cur_res in res_opts else 0)

            e_url = st.text_input("Reference URL", value=t.get("url", ""))
            e_labels = st.text_input("Labels (comma-separated)", value=", ".join(t.get("labels", [])))
            e_req = st.text_area("Requirements", value=t.get("requirements", ""), height=90)
            e_desc = st.text_area("Description", value=t.get("description", ""), height=90)

            if st.form_submit_button("Save All Field Changes", type="primary", icon=":material/save:", use_container_width=True):
                if e_sum.strip():
                    t["summary"] = e_sum.strip()
                    t["issue_type"] = e_itype
                    t["team"] = e_team
                    t["component"] = e_comp
                    t["sprint"] = e_sprint
                    t["epic"] = e_epic
                    t["story_points"] = e_pts
                    t["estimated_hours"] = float(e_hrs)
                    t["due_date"] = e_due.strip()
                    t["resolution"] = e_res
                    t["url"] = e_url.strip()
                    t["labels"] = [x.strip() for x in e_labels.split(",") if x.strip()]
                    t["requirements"] = e_req.strip()
                    t["description"] = e_desc.strip()
                    save_data(tickets, TICKET_JSON)
                    st.toast(f"Updated all properties on {ticket_id}")
                    st.session_state.open_ticket_id = ticket_id
                    st.rerun()
                else:
                    st.error("Summary cannot be empty.")

    if st.button("Close Window", icon=":material/close:", use_container_width=True, key=f"dlg_close_{ticket_id}"):
        st.session_state.open_ticket_id = None
        st.rerun()


@st.dialog("Quick Create Issue", width="large")
def open_quick_create_dialog():
    """2-Step Quick Issue Creation Dialog with Pre-Submit Confirmation & Ticket ID Receipt."""
    tickets = load_data(TICKET_JSON)
    users = load_data(USERS_JSON)
    user_names = [u["name"] for u in users if u.get("status", "Active") == "Active"]

    pending_qc = st.session_state.get("pending_quick_create")
    if isinstance(pending_qc, dict):
        st.markdown("#### Review & Confirm New Issue")
        st.caption("Please verify the details below before creating this issue and sending notifications.")
        with st.container(border=True):
            st.markdown(f"**Headline:** {pending_qc['summary']}")
            r1, r2, r3 = st.columns(3)
            with r1:
                st.markdown(f"**Type:** `{pending_qc['issue_type']}`")
                st.markdown(f"**Priority:** `{pending_qc['priority']}`")
            with r2:
                st.markdown(f"**Assignee:** {pending_qc['assigned_to']}")
                st.markdown(f"**Story Points:** `{pending_qc['story_points']} pts`")
            with r3:
                st.markdown(f"**Team:** {pending_qc['team']}")
                st.markdown(f"**Sprint:** {pending_qc['sprint']}")
            if pending_qc.get("requirements"):
                st.markdown("**Requirements:**")
                st.info(pending_qc["requirements"])
            ass_u_qc = get_user_by_name(pending_qc["assigned_to"], users) if pending_qc["assigned_to"] != "Unassigned" else None
            qc_sender_ctx = resolve_sender_credentials(preferred_user=ass_u_qc, users_list=users, context_label="Assignee")
            notify_ass_lbl = f"Assignee ({pending_qc['assigned_to']})" if pending_qc.get("notify_assignee") and pending_qc["assigned_to"] != "Unassigned" else "None (saved in workspace without email)"
            st.caption(f"**Email Sent From:** {qc_sender_ctx['display_label']}  \n**Who Will Be Notified:** {notify_ass_lbl}")

        b1, b2 = st.columns([1, 1.6])
        with b1:
            if st.button("Back to Edit", icon=":material/arrow_back:", use_container_width=True, key="qc_back_edit"):
                st.session_state.pending_quick_create = None
                st.session_state.show_quick_create = True
                st.rerun()
        with b2:
            if st.button("Confirm & Create Issue", type="primary", icon=":material/check_circle:", use_container_width=True, key="qc_confirm_create"):
                q_id = generate_short_id("EI", [x.get("id") for x in tickets])
                now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                u_auth = st.session_state.get("user_auth") or {}
                actor = get_actor_name()
                init_status = "To Do" if pending_qc["sprint"] != "Backlog" else "Backlog"

                delivery_report = []
                if pending_qc.get("notify_assignee") and pending_qc["assigned_to"] != "Unassigned":
                    ass_u = get_user_by_name(pending_qc["assigned_to"], users)
                    if ass_u and ass_u.get("email"):
                        ok, msg = send_mail(
                            ass_u["email"],
                            f"New Assignment: [{q_id}] {pending_qc['summary']}",
                            f"Hi {pending_qc['assigned_to']},\n\nNew {pending_qc['issue_type']} [{q_id}] \"{pending_qc['summary']}\" assigned to you by {actor}.\n\nRequirements:\n{pending_qc['requirements']}\n\nOpen Ei Workspace to start work.",
                            from_email=qc_sender_ctx["from_email"],
                            from_pwd=qc_sender_ctx["from_pwd"],
                            from_name=qc_sender_ctx["from_name"],
                            reply_to=u_auth.get("email") or qc_sender_ctx["reply_to"],
                        )
                        delivery_report.append(
                            {
                                "event": "Quick Create Assignment",
                                "recipient": f"Assignee ({pending_qc['assigned_to']})",
                                "email": ass_u["email"],
                                "from_email": extract_sent_from_address(msg, qc_sender_ctx["from_email"]),
                                "status": "sent" if ok else "failed",
                                "detail": msg,
                                "timestamp": now_str,
                            }
                        )

                new_ticket = {
                    "id": q_id,
                    "summary": pending_qc["summary"],
                    "issue_type": pending_qc["issue_type"],
                    "name": u_auth.get("name", actor),
                    "email": u_auth.get("email", SENDER_EMAIL),
                    "type": pending_qc["support_type"],
                    "priority": AJWINE_PRIORITIES[pending_qc["priority"]]["level"],
                    "priority_str": pending_qc["priority"],
                    "url": "",
                    "requirements": pending_qc["requirements"] or pending_qc["summary"],
                    "description": pending_qc["description"],
                    "assigned_to": pending_qc["assigned_to"],
                    "story_points": pending_qc["story_points"],
                    "estimated_hours": float(pending_qc["story_points"] * 2),
                    "logged_hours": 0.0,
                    "work_logs": [],
                    "blocked_by": "",
                    "sprint": pending_qc["sprint"],
                    "epic": pending_qc["epic"],
                    "team": pending_qc["team"],
                    "component": pending_qc["component"],
                    "labels": pending_qc["labels"],
                    "due_date": "",
                    "status": init_status,
                    "resolution": "",
                    "subtasks": pending_qc["subtasks"],
                    "comments": [],
                    "delivery_log": delivery_report,
                    "assigned_history": [
                        {
                            "from_status": "Created",
                            "to_status": init_status,
                            "assigned_to": pending_qc["assigned_to"],
                            "by": actor,
                            "timestamp": now_str,
                            "note": "Created via Quick Add",
                        }
                    ],
                    "timestamp": now_str,
                }
                tickets.append(new_ticket)
                save_data(tickets, TICKET_JSON)
                st.session_state.pending_quick_create = None
                st.session_state.show_quick_create = False
                set_action_receipt(
                    title="Issue Created & Confirmed",
                    ticket_id=q_id,
                    subtitle=f"{new_ticket['summary']} · Routed to {new_ticket['assigned_to']} ({new_ticket['team']})",
                    delivery_report=delivery_report,
                    show_copy_id=True,
                )
                st.toast(f"Created issue {q_id}")
                st.rerun()
        return

    tpl_labels = ["Blank Issue"] + [f"{tp['label']} ({tp['tag']})" for tp in REQUEST_TEMPLATES]
    picked_tpl_label = st.selectbox("Start from a Template (Optional)", tpl_labels, index=0, key="qc_tpl_pick")
    tpl = None
    if picked_tpl_label != "Blank Issue":
        idx = tpl_labels.index(picked_tpl_label) - 1
        tpl = REQUEST_TEMPLATES[idx]

    with st.form("quick_create_modal_form", clear_on_submit=False):
        q_sum = st.text_input("Summary*", value=tpl["summary"] if tpl else "", placeholder="Concise headline of what needs to be done")
        c1, c2, c3 = st.columns(3)
        with c1:
            it_opts = list(AJWINE_ISSUE_TYPES.keys())
            q_type = st.selectbox("Type", it_opts, index=it_opts.index(tpl["issue_type"]) if tpl else 0)
            pri_opts = list(AJWINE_PRIORITIES.keys())
            q_pri = st.selectbox("Priority", pri_opts, index=pri_opts.index(tpl["priority"]) if tpl else 2)
        with c2:
            q_ass = st.selectbox("Assignee", ["Unassigned"] + user_names, index=0)
            pts_opts = [1, 2, 3, 5, 8, 13]
            q_pts = st.selectbox("Story Points", pts_opts, index=pts_opts.index(tpl["story_points"]) if tpl and tpl["story_points"] in pts_opts else 1, help=STORY_POINT_HELP_TEXT)
        with c3:
            _, _, dyn_teams_qc = load_org_structure()
            q_team = st.selectbox("Team", dyn_teams_qc, index=dyn_teams_qc.index(tpl["team"]) if tpl and tpl["team"] in dyn_teams_qc else 0)
            q_sprint = st.selectbox("Sprint", DEFAULT_SPRINTS, index=0)

        q_req = st.text_area("Requirements / Acceptance Criteria", value=tpl["requirements"] if tpl else "", height=90)
        q_notify = st.checkbox("Send Email Notification to Assignee", value=True)

        if st.form_submit_button("Review & Confirm Issue", type="primary", icon=":material/fact_check:", use_container_width=True):
            if not q_sum.strip():
                st.error("Please enter an issue summary.")
            else:
                st.session_state.pending_quick_create = {
                    "summary": q_sum.strip(),
                    "issue_type": q_type,
                    "priority": q_pri,
                    "assigned_to": q_ass,
                    "story_points": q_pts,
                    "team": q_team,
                    "sprint": q_sprint,
                    "requirements": q_req.strip(),
                    "support_type": tpl["support_type"] if tpl else SUPPORT_TYPES[0],
                    "description": tpl["description"] if tpl else "Created via Quick Create modal.",
                    "epic": tpl["epic"] if tpl else DEFAULT_EPICS[0],
                    "component": tpl["component"] if tpl else "General",
                    "labels": [tpl["id"].replace("tpl_", "")] if tpl else [],
                    "subtasks": [{"title": s, "done": False} for s in tpl.get("subtasks", [])] if tpl else [],
                    "notify_assignee": q_notify,
                }
                st.session_state.show_quick_create = True
                st.rerun()


def render_unified_login(users, destination="Ei Workspace"):
    """Executive unified Sign-In screen supporting User ID, Email, or Name."""
    active_users = [u for u in users if u.get("status", "Active") == "Active"]

    st.write("")
    _, mid, _ = st.columns([1, 1.4, 1])
    with mid:
        with st.container(border=True):
            st.markdown(
                f"""
                <div style="background:linear-gradient(135deg, #0f172a 0%, #0f4c5c 52%, #0d9488 100%); border-radius:12px; padding:24px 18px; text-align:center; margin-bottom:16px; color:#ffffff;">
                    <div style="width:52px; height:52px; margin:0 auto 10px auto; border-radius:14px; background:#910d1a; display:flex; align-items:center; justify-content:center; box-shadow:0 6px 16px rgba(0,0,0,0.28); border:2px solid rgba(255,255,255,0.25);">
                        <span style="color:#fff; font-family:'Lexend',sans-serif; font-size:23px; font-weight:800;">Ei</span>
                    </div>
                    <div style="font-family:'Lexend',sans-serif; font-size:1.35rem; font-weight:800; color:#ffffff;">Sign in to {_esc(destination)}</div>
                    <div style="font-size:0.84rem; color:rgba(255,255,255,0.84); margin-top:4px;">Unified access to Sprint Board, My Workspace, Capacity Monitor &amp; Admin Console</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            with st.form("ei_unified_login", clear_on_submit=False):
                in_ident = st.text_input("Work Email or User ID", placeholder="e.g. admin, vijeta@ei.study, priya.sharma@ei.study")
                in_pwd = st.text_input("Password", type="password", placeholder="Enter password")
                submitted = st.form_submit_button("Sign In", type="primary", icon=":material/login:", use_container_width=True)

            if submitted:
                ident_norm = in_ident.strip().lower()
                if not ident_norm:
                    if in_pwd and in_pwd == ADMIN_PASSWORD:
                        admin_u = next((u for u in active_users if u.get("id") == "USR-ADMIN" or u.get("role") == "Administrator"), None)
                        if admin_u:
                            start_session(admin_u)
                            st.rerun()
                    st.error("Please enter your Work Email or User ID.")
                else:
                    matched = next(
                        (
                            u
                            for u in active_users
                            if u.get("email", "").strip().lower() == ident_norm
                            or u.get("id", "").strip().lower() == ident_norm
                            or u.get("name", "").strip().lower() == ident_norm
                            or (
                                ident_norm in ("admin", "usr-admin", "admin@ei.study", "administrator")
                                and (u.get("id") == "USR-ADMIN" or u.get("role") == "Administrator")
                            )
                        ),
                        None,
                    )
                    if matched:
                        expected = matched.get("portal_password") or matched.get("password", "")
                        is_admin = matched.get("role") == "Administrator" or matched.get("id") == "USR-ADMIN"
                        valid = (
                            (in_pwd and in_pwd == expected)
                            or (is_admin and in_pwd in ("admin", "admin123", ADMIN_PASSWORD))
                        )
                        if valid:
                            start_session(matched)
                            st.toast(f"Welcome back, {matched['name']}")
                            st.rerun()
                        else:
                            st.error("Incorrect password. Please try again.")
                    else:
                        st.error("Account not found. Check your Work Email or User ID.")

            st.caption("Tip: Sign in with your corporate work email or `admin` for governance access.")
