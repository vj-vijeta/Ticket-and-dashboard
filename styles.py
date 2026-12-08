"""
Ei Workspace — Dual-Theme Executive SaaS Design System CSS (Light & Obsidian Dark).
100% theme-aware CSS variables across cards, sidebar, inputs, dialogs, tables, and flat icons.
"""
import streamlit as st


def inject_global_styles(theme="light"):
    is_dark = str(theme).lower() == "dark"

    if is_dark:
        tokens = """
            --ei-crimson: #c81e30;
            --ei-slate-950: #020617;
            --ei-slate-900: #f8fafc;
            --ei-slate-800: #e2e8f0;
            --ei-slate-700: #cbd5e1;
            --ei-slate-500: #94a3b8;
            --ei-slate-400: #64748b;

            --ei-teal: #14b8a6;
            --ei-teal-dark: #0d9488;
            --ei-teal-soft: rgba(20, 184, 166, 0.16);
            --ei-indigo: #818cf8;
            --ei-indigo-dark: #6366f1;
            --ei-indigo-soft: rgba(99, 102, 241, 0.18);
            --ei-coral: #fb923c;
            --ei-amber: #fbbf24;
            --ei-violet: #a78bfa;
            --ei-emerald: #34d399;
            --ei-rose: #fb7185;

            --ei-canvas: #0b1120;
            --ei-card: #111827;
            --ei-card-elevated: #172033;
            --ei-subtle: #1e293b;
            --ei-border: rgba(148, 163, 184, 0.16);
            --ei-border-strong: rgba(148, 163, 184, 0.28);
            --ei-ink: #f1f5f9;
            --ei-ink-mid: #cbd5e1;
            --ei-ink-light: #94a3b8;

            --ei-sb-bg: linear-gradient(180deg, #0f172a 0%, #0b1120 100%);
            --ei-sb-hover: rgba(148, 163, 184, 0.10);
            --ei-sb-active-bg: linear-gradient(90deg, rgba(20, 184, 166, 0.20) 0%, rgba(20, 184, 166, 0.06) 100%);
            --ei-sb-active-border: rgba(20, 184, 166, 0.42);
            --ei-sb-active-fg: #5eead4;
            --ei-sb-apps-active-bg: linear-gradient(90deg, rgba(129, 140, 248, 0.22) 0%, rgba(129, 140, 248, 0.06) 100%);
            --ei-sb-apps-active-border: rgba(129, 140, 248, 0.45);
            --ei-sb-apps-active-fg: #c7d2fe;

            --ei-input-bg: #172033;
            --ei-seg-bg: #172033;
            --ei-seg-active-bg: #1e293b;
            --ei-seg-active-fg: #5eead4;
            --ei-step-bg: linear-gradient(180deg, #111827 0%, #172033 100%);
            --ei-swim-bg: linear-gradient(90deg, rgba(99, 102, 241, 0.20) 0%, #111827 100%);
            --ei-swim-fg: #e0e7ff;
            --ei-dock-bg: linear-gradient(90deg, rgba(217, 119, 6, 0.16) 0%, rgba(79, 70, 229, 0.14) 100%);
            --ei-dock-fg: #fde68a;
            --ei-blocker-bg: linear-gradient(90deg, rgba(225, 29, 72, 0.18) 0%, rgba(234, 88, 12, 0.12) 100%);
            --ei-blocker-title: #fda4af;
            --ei-blocker-sub: #fecdd3;
            --ei-canvas-glow-1: rgba(20, 184, 166, 0.08);
            --ei-canvas-glow-2: rgba(99, 102, 241, 0.10);
            --shadow-sm: 0 2px 6px rgba(0, 0, 0, 0.30);
            --shadow-md: 0 8px 22px -4px rgba(0, 0, 0, 0.45);
            --shadow-lg: 0 18px 40px -8px rgba(0, 0, 0, 0.60);
        """
        dark_overrides = """
            /* Native Streamlit Dark Mode Overrides */
            .stApp p, .stApp li, .stApp label, .stApp span,
            div[data-testid="stMarkdownContainer"] p,
            div[data-testid="stMarkdownContainer"] li,
            div[data-testid="stCaptionContainer"] {
                color: var(--ei-ink-mid) !important;
            }
            .stApp strong, .stApp b,
            div[data-testid="stMarkdownContainer"] strong {
                color: var(--ei-ink) !important;
            }
            div[data-testid="stAlert"] {
                background-color: #172033 !important;
                border: 1px solid rgba(148, 163, 184, 0.22) !important;
                color: var(--ei-ink) !important;
            }
            div[data-baseweb="input"],
            div[data-baseweb="input"] input,
            div[data-baseweb="textarea"] textarea,
            div[data-baseweb="select"] > div,
            div[data-baseweb="base-input"] {
                background-color: var(--ei-input-bg) !important;
                color: var(--ei-ink) !important;
                border-color: var(--ei-border-strong) !important;
            }
            div[data-baseweb="select"] span,
            div[data-baseweb="select"] input,
            div[data-baseweb="input"] input::placeholder,
            div[data-baseweb="textarea"] textarea::placeholder {
                color: var(--ei-ink-light) !important;
            }
            div[data-baseweb="popover"],
            ul[role="listbox"],
            div[data-baseweb="menu"] {
                background-color: #172033 !important;
                border: 1px solid var(--ei-border-strong) !important;
                color: var(--ei-ink) !important;
            }
            li[role="option"] {
                background-color: #172033 !important;
                color: var(--ei-ink) !important;
            }
            li[role="option"]:hover {
                background-color: #1e293b !important;
            }
            div[role="dialog"],
            div[data-testid="stDialog"] > div > div {
                background-color: #0f172a !important;
                color: var(--ei-ink) !important;
                border: 1px solid var(--ei-border-strong) !important;
            }
            details[data-testid="stExpander"] {
                background-color: #111827 !important;
                border: 1px solid var(--ei-border) !important;
                border-radius: 12px !important;
            }
            details[data-testid="stExpander"] summary {
                color: var(--ei-ink) !important;
            }
            div[data-testid="stCode"] pre,
            pre, code {
                background-color: #0f172a !important;
                color: #e2e8f0 !important;
                border-color: var(--ei-border) !important;
            }
            div[data-testid="stPills"] button,
            button[kind="pills"],
            button[kind="pillsActive"] {
                background-color: #172033 !important;
                color: #cbd5e1 !important;
                border-color: rgba(148, 163, 184, 0.25) !important;
            }
            button[kind="pillsActive"],
            div[data-testid="stPills"] button[aria-checked="true"],
            div[data-testid="stPills"] button[aria-pressed="true"] {
                background-color: rgba(20, 184, 166, 0.22) !important;
                color: #5eead4 !important;
                border-color: #14b8a6 !important;
            }
            table {
                color: var(--ei-ink) !important;
            }
            th {
                background-color: #172033 !important;
                color: var(--ei-ink) !important;
            }
            td {
                border-color: var(--ei-border) !important;
            }
            hr {
                border-color: var(--ei-border) !important;
            }
            button[data-testid="stBaseButton-headerNoPadding"] {
                color: #e2e8f0 !important;
            }
        """
    else:
        tokens = """
            --ei-crimson: #910d1a;
            --ei-slate-950: #090d16;
            --ei-slate-900: #0f172a;
            --ei-slate-800: #1e293b;
            --ei-slate-700: #334155;
            --ei-slate-500: #64748b;
            --ei-slate-400: #94a3b8;

            --ei-teal: #0d9488;
            --ei-teal-dark: #0f766e;
            --ei-teal-soft: #ccfbf1;
            --ei-indigo: #4f46e5;
            --ei-indigo-dark: #3730a3;
            --ei-indigo-soft: #eef2ff;
            --ei-coral: #ea580c;
            --ei-amber: #d97706;
            --ei-violet: #7c3aed;
            --ei-emerald: #059669;
            --ei-rose: #e11d48;

            --ei-canvas: #f4f6fb;
            --ei-card: #ffffff;
            --ei-card-elevated: #f8fafc;
            --ei-subtle: #f1f5f9;
            --ei-border: rgba(15, 23, 42, 0.085);
            --ei-border-strong: rgba(15, 23, 42, 0.16);
            --ei-ink: #0f172a;
            --ei-ink-mid: #475569;
            --ei-ink-light: #64748b;

            --ei-sb-bg: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
            --ei-sb-hover: #f1f5f9;
            --ei-sb-active-bg: linear-gradient(90deg, rgba(13, 148, 136, 0.14) 0%, rgba(13, 148, 136, 0.05) 100%);
            --ei-sb-active-border: rgba(13, 148, 136, 0.30);
            --ei-sb-active-fg: #0f766e;
            --ei-sb-apps-active-bg: linear-gradient(90deg, rgba(79, 70, 229, 0.14) 0%, rgba(79, 70, 229, 0.04) 100%);
            --ei-sb-apps-active-border: rgba(79, 70, 229, 0.30);
            --ei-sb-apps-active-fg: #3730a3;

            --ei-input-bg: #ffffff;
            --ei-seg-bg: #e9eef6;
            --ei-seg-active-bg: #ffffff;
            --ei-seg-active-fg: #3730a3;
            --ei-step-bg: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
            --ei-swim-bg: linear-gradient(90deg, #eef2ff 0%, #ffffff 100%);
            --ei-swim-fg: #1e1b4b;
            --ei-dock-bg: linear-gradient(90deg, #fffbeb 0%, #eef2ff 100%);
            --ei-dock-fg: #92400e;
            --ei-blocker-bg: linear-gradient(90deg, #fff1f2 0%, #fff7ed 100%);
            --ei-blocker-title: #be123c;
            --ei-blocker-sub: #7f1d1d;
            --ei-canvas-glow-1: rgba(13, 148, 136, 0.055);
            --ei-canvas-glow-2: rgba(79, 70, 229, 0.06);
            --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.04), 0 1px 3px rgba(15, 23, 42, 0.03);
            --shadow-md: 0 4px 12px -2px rgba(15, 23, 42, 0.06), 0 2px 6px -2px rgba(15, 23, 42, 0.04);
            --shadow-lg: 0 14px 32px -6px rgba(15, 23, 42, 0.10), 0 4px 12px -4px rgba(15, 23, 42, 0.05);
        """
        dark_overrides = ""

    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;600;700&family=Lexend:wght@500;600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        :root {{
            {tokens}
            --font-heading: 'Lexend', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            --font-body: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            --font-mono: 'JetBrains Mono', ui-monospace, monospace;
        }}

        /* Clean Executive Chrome */
        #MainMenu {{ visibility: hidden; }}
        footer {{ visibility: hidden; }}
        div[data-testid="stDecoration"] {{ display: none; }}
        header[data-testid="stHeader"] {{
            background: transparent !important;
            backdrop-filter: none !important;
        }}

        /* Canvas */
        .stApp {{
            background:
                radial-gradient(ellipse 60% 38% at 10% 0%, var(--ei-canvas-glow-1) 0%, transparent 70%),
                radial-gradient(ellipse 55% 35% at 92% 0%, var(--ei-canvas-glow-2) 0%, transparent 70%),
                var(--ei-canvas) !important;
            color: var(--ei-ink) !important;
            font-family: var(--font-body) !important;
        }}

        /* Precision Brand Accent Ribbon */
        .ei-top-accent {{
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 3.5px;
            background: linear-gradient(90deg, #910d1a 0%, #ea580c 26%, #d97706 48%, #0d9488 74%, #4f46e5 100%);
            z-index: 999999;
        }}

        .main .block-container {{
            padding-top: 1.25rem !important;
            padding-bottom: 3.5rem !important;
            max-width: 1380px;
        }}

        /* Typography */
        h1, h2, h3, h4, h5, h6 {{
            font-family: var(--font-heading) !important;
            color: var(--ei-ink) !important;
            letter-spacing: -0.025em;
        }}
        p, label, li, span {{
            font-family: var(--font-body);
        }}

        /* Sidebar */
        section[data-testid="stSidebar"] {{
            background: var(--ei-sb-bg) !important;
            border-right: 1px solid var(--ei-border) !important;
            box-shadow: 2px 0 18px rgba(15, 23, 42, 0.06) !important;
        }}
        section[data-testid="stSidebar"] .block-container {{
            padding-top: 0.9rem !important;
            padding-left: 0.85rem !important;
            padding-right: 0.85rem !important;
        }}
        .ei-sb-section {{
            font-family: var(--font-heading);
            font-size: 0.67rem;
            font-weight: 700;
            color: var(--ei-ink-light);
            text-transform: uppercase;
            letter-spacing: 0.1em;
            margin: 15px 0 6px 6px;
        }}
        .ei-sb-brand-card {{
            border-radius: 14px;
            padding: 13px 14px;
            margin-bottom: 12px;
            color: #ffffff;
            display: flex;
            align-items: center;
            gap: 11px;
            box-shadow: 0 8px 20px -4px rgba(15, 23, 42, 0.28);
        }}
        .ei-sb-brand-ajwine {{
            background: linear-gradient(135deg, #0f172a 0%, #0f766e 62%, #0d9488 100%);
        }}
        .ei-sb-brand-apps {{
            background: linear-gradient(135deg, #0f172a 0%, #3730a3 58%, #4f46e5 100%);
        }}
        .ei-sb-brand-icon {{
            width: 38px;
            height: 38px;
            border-radius: 10px;
            background: rgba(255, 255, 255, 0.14);
            border: 1px solid rgba(255, 255, 255, 0.22);
            display: inline-flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }}

        /* Sidebar Navigation Buttons */
        section[data-testid="stSidebar"] [class*="st-key-nav_"] button {{
            justify-content: flex-start !important;
            text-align: left !important;
            height: 37px !important;
            min-height: 37px !important;
            padding: 0 12px !important;
            border-radius: 10px !important;
            font-size: 0.85rem !important;
            box-shadow: none !important;
            gap: 8px !important;
            transition: all 0.16s cubic-bezier(0.22, 1, 0.36, 1) !important;
        }}
        section[data-testid="stSidebar"] [class*="st-key-nav_"] button[kind="secondary"] {{
            background: transparent !important;
            border: 1px solid transparent !important;
            color: var(--ei-ink-mid) !important;
            font-weight: 600 !important;
        }}
        section[data-testid="stSidebar"] [class*="st-key-nav_"] button[kind="secondary"]:hover {{
            background: var(--ei-sb-hover) !important;
            color: var(--ei-ink) !important;
            transform: translateX(2px);
        }}
        section[data-testid="stSidebar"] [class*="st-key-nav_"] button[kind="primary"] {{
            background: var(--ei-sb-active-bg) !important;
            border: 1px solid var(--ei-sb-active-border) !important;
            border-left: 3.5px solid var(--ei-teal) !important;
            color: var(--ei-sb-active-fg) !important;
            font-weight: 700 !important;
        }}
        section[data-testid="stSidebar"] [class*="st-key-nav_"] button[kind="primary"] * {{
            color: var(--ei-sb-active-fg) !important;
        }}
        section[data-testid="stSidebar"] [class*="st-key-nav_apps_"] button[kind="primary"] {{
            background: var(--ei-sb-apps-active-bg) !important;
            border: 1px solid var(--ei-sb-apps-active-border) !important;
            border-left: 3.5px solid var(--ei-indigo) !important;
            color: var(--ei-sb-apps-active-fg) !important;
            font-weight: 700 !important;
        }}
        section[data-testid="stSidebar"] [class*="st-key-nav_apps_"] button[kind="primary"] * {{
            color: var(--ei-sb-apps-active-fg) !important;
        }}

        /* Primary CTA Buttons */
        div.stButton > button[kind="primary"],
        div[data-testid="stFormSubmitButton"] > button[kind="primary"],
        div[data-testid="stFormSubmitButton"] > button,
        div[data-testid="stLinkButton"] > a[kind="primary"] {{
            background: linear-gradient(135deg, #0d9488 0%, #0f766e 100%) !important;
            border: 1px solid #0f766e !important;
            color: #ffffff !important;
            font-family: var(--font-body) !important;
            font-weight: 700 !important;
            font-size: 0.85rem !important;
            border-radius: 10px !important;
            height: 40px !important;
            min-height: 40px !important;
            box-shadow: 0 2px 8px rgba(13, 148, 136, 0.28), inset 0 1px 0 rgba(255, 255, 255, 0.16) !important;
            transition: all 0.18s cubic-bezier(0.22, 1, 0.36, 1) !important;
        }}
        div.stButton > button[kind="primary"] *,
        div[data-testid="stFormSubmitButton"] > button *,
        div[data-testid="stLinkButton"] > a[kind="primary"] * {{
            color: #ffffff !important;
        }}
        div.stButton > button[kind="primary"]:hover,
        div[data-testid="stFormSubmitButton"] > button:hover,
        div[data-testid="stLinkButton"] > a[kind="primary"]:hover {{
            background: linear-gradient(135deg, #0f766e 0%, #115e59 100%) !important;
            transform: translateY(-1px);
            box-shadow: 0 6px 16px rgba(13, 148, 136, 0.36) !important;
        }}

        /* Secondary Clean Buttons */
        div.stButton > button[kind="secondary"],
        div[data-testid="stPopover"] > button,
        div[data-testid="stLinkButton"] > a:not([kind="primary"]),
        div[data-testid="stDownloadButton"] > button {{
            background-color: var(--ei-card) !important;
            border: 1px solid var(--ei-border-strong) !important;
            color: var(--ei-ink) !important;
            font-family: var(--font-body) !important;
            font-weight: 600 !important;
            font-size: 0.84rem !important;
            border-radius: 10px !important;
            height: 40px !important;
            min-height: 40px !important;
            box-shadow: var(--shadow-sm) !important;
            transition: all 0.16s cubic-bezier(0.22, 1, 0.36, 1) !important;
        }}
        div.stButton > button[kind="secondary"] *,
        div[data-testid="stPopover"] > button *,
        div[data-testid="stLinkButton"] > a:not([kind="primary"]) *,
        div[data-testid="stDownloadButton"] > button * {{
            color: var(--ei-ink) !important;
        }}
        div.stButton > button[kind="secondary"]:hover,
        div[data-testid="stPopover"] > button:hover,
        div[data-testid="stLinkButton"] > a:not([kind="primary"]):hover,
        div[data-testid="stDownloadButton"] > button:hover {{
            border-color: var(--ei-teal) !important;
            background-color: var(--ei-card-elevated) !important;
            transform: translateY(-1px);
            box-shadow: var(--shadow-md) !important;
        }}

        /* Compact Card Action Buttons */
        [class*="st-key-k_adv_"] button,
        [class*="st-key-k_open_"] button,
        [class*="st-key-dir_pin_"] button,
        [class*="st-key-dir_qv_"] button,
        [class*="st-key-dir_man_"] button,
        [class*="st-key-dir_hlp_"] button,
        [class*="st-key-dir_int_"] button,
        [class*="st-key-sb_theme_"] button,
        [class*="st-key-sb_tour_"] button {{
            height: 35px !important;
            min-height: 35px !important;
            padding: 0 10px !important;
            font-size: 0.8rem !important;
            border-radius: 9px !important;
        }}

        /* Elevated Tactile Cards */
        div[data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: var(--ei-card) !important;
            border: 1px solid var(--ei-border) !important;
            border-radius: 16px !important;
            box-shadow: var(--shadow-sm) !important;
            transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.18s ease, border-color 0.18s ease !important;
        }}
        div[data-testid="stVerticalBlockBorderWrapper"]:hover {{
            border-color: rgba(79, 70, 229, 0.28) !important;
            box-shadow: var(--shadow-md) !important;
        }}

        /* Inputs & Selectboxes */
        div[data-baseweb="input"] input,
        div[data-baseweb="textarea"] textarea,
        div[data-baseweb="select"] > div {{
            border-radius: 10px !important;
            border: 1px solid var(--ei-border-strong) !important;
            font-family: var(--font-body) !important;
            background-color: var(--ei-input-bg) !important;
            color: var(--ei-ink) !important;
            transition: border-color 0.15s ease, box-shadow 0.15s ease !important;
        }}
        div[data-baseweb="input"] input:focus,
        div[data-baseweb="textarea"] textarea:focus {{
            border-color: var(--ei-teal) !important;
            box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.18) !important;
        }}

        /* Tabs */
        button[data-baseweb="tab"] {{
            font-family: var(--font-heading) !important;
            font-weight: 600 !important;
            font-size: 0.87rem !important;
            color: var(--ei-ink-mid) !important;
            padding: 10px 18px !important;
            border-radius: 10px 10px 0 0 !important;
        }}
        button[data-baseweb="tab"]:hover {{
            background-color: rgba(79, 70, 229, 0.08) !important;
            color: var(--ei-ink) !important;
        }}
        button[data-baseweb="tab"][aria-selected="true"] {{
            color: var(--ei-ink) !important;
            font-weight: 700 !important;
        }}
        div[data-baseweb="tab-highlight"] {{
            background: linear-gradient(90deg, #0d9488, #4f46e5) !important;
            height: 3px !important;
            border-radius: 3px !important;
        }}

        /* Segmented Controls */
        div[data-testid="stSegmentedControl"] {{
            background-color: var(--ei-seg-bg) !important;
            border: 1px solid var(--ei-border) !important;
            border-radius: 12px !important;
            padding: 4px !important;
        }}
        div[data-testid="stSegmentedControl"] button {{
            font-family: var(--font-body) !important;
            font-weight: 600 !important;
            font-size: 0.84rem !important;
            border-radius: 9px !important;
            color: var(--ei-ink-mid) !important;
        }}
        div[data-testid="stSegmentedControl"] button[aria-selected="true"] {{
            background-color: var(--ei-seg-active-bg) !important;
            color: var(--ei-seg-active-fg) !important;
            font-weight: 700 !important;
            box-shadow: var(--shadow-sm) !important;
        }}

        /* Modal Dialog */
        div[role="dialog"] {{
            border-radius: 18px !important;
            box-shadow: 0 24px 60px rgba(0, 0, 0, 0.32) !important;
        }}

        /* Executive Architectural Hero Banners */
        .ei-hero {{
            border-radius: 18px;
            padding: 24px 28px;
            margin-bottom: 18px;
            color: #ffffff;
            position: relative;
            overflow: hidden;
            box-shadow: 0 14px 34px -8px rgba(15, 23, 42, 0.28);
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 18px;
        }}
        .ei-hero::after {{
            content: "";
            position: absolute;
            inset: 0;
            background-image: radial-gradient(rgba(255, 255, 255, 0.14) 1px, transparent 1px);
            background-size: 22px 22px;
            opacity: 0.35;
            pointer-events: none;
        }}
        .ei-hero > * {{ position: relative; z-index: 1; }}
        .ei-hero-ajwine {{
            background:
                radial-gradient(circle at 86% 18%, rgba(45, 212, 191, 0.26) 0%, transparent 48%),
                linear-gradient(125deg, #0f172a 0%, #0f4c5c 48%, #0d9488 100%);
        }}
        .ei-hero-apps {{
            background:
                radial-gradient(circle at 88% 20%, rgba(129, 140, 248, 0.32) 0%, transparent 48%),
                linear-gradient(125deg, #0f172a 0%, #312e81 50%, #4f46e5 100%);
        }}
        .ei-hero-warm {{
            background:
                radial-gradient(circle at 88% 18%, rgba(251, 191, 36, 0.26) 0%, transparent 46%),
                linear-gradient(125deg, #1e1b4b 0%, #9a3412 56%, #ea580c 100%);
        }}
        .ei-hero-violet {{
            background:
                radial-gradient(circle at 86% 20%, rgba(167, 139, 250, 0.28) 0%, transparent 48%),
                linear-gradient(125deg, #0f172a 0%, #4c1d95 52%, #7c3aed 100%);
        }}
        .ei-hero-badge {{
            display: inline-flex;
            align-items: center;
            gap: 7px;
            background: rgba(255, 255, 255, 0.13);
            border: 1px solid rgba(255, 255, 255, 0.22);
            color: #ffffff !important;
            padding: 4px 12px;
            border-radius: 9999px;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.03em;
            text-transform: uppercase;
            backdrop-filter: blur(8px);
        }}
        .ei-hero-badge span {{ color: #ffffff !important; }}
        .ei-hero-title {{
            font-family: var(--font-heading);
            font-size: 1.7rem;
            font-weight: 800;
            color: #ffffff !important;
            margin: 10px 0 4px 0;
            line-height: 1.18;
            letter-spacing: -0.025em;
        }}
        .ei-hero-sub {{
            font-family: var(--font-body);
            font-size: 0.91rem;
            color: rgba(255, 255, 255, 0.86) !important;
            margin: 0;
            max-width: 680px;
            line-height: 1.5;
        }}
        .ei-hero-stats {{ display: flex; gap: 10px; flex-wrap: wrap; }}
        .ei-hero-stat {{
            background: rgba(255, 255, 255, 0.11);
            border: 1px solid rgba(255, 255, 255, 0.18);
            border-radius: 12px;
            padding: 10px 15px;
            min-width: 96px;
            backdrop-filter: blur(8px);
        }}
        .ei-hero-stat-val {{
            font-family: var(--font-heading);
            font-size: 1.35rem;
            font-weight: 800;
            color: #ffffff !important;
            line-height: 1.1;
        }}
        .ei-hero-stat-lbl {{
            font-size: 0.7rem;
            font-weight: 600;
            color: rgba(255, 255, 255, 0.78) !important;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-top: 3px;
        }}

        /* Reusable Theme-Aware Surface Helpers */
        .ei-surface {{
            background: var(--ei-card);
            border: 1px solid var(--ei-border);
            border-radius: 12px;
            color: var(--ei-ink);
        }}
        .ei-surface-soft {{
            background: var(--ei-card-elevated);
            border: 1px solid var(--ei-border);
            border-radius: 11px;
            color: var(--ei-ink);
        }}
        .ei-text-main {{ color: var(--ei-ink) !important; }}
        .ei-text-mid {{ color: var(--ei-ink-mid) !important; }}
        .ei-text-muted {{ color: var(--ei-ink-light) !important; }}

        /* Pills & Badges */
        .ei-pill {{
            display: inline-flex;
            align-items: center;
            gap: 5px;
            padding: 3px 10px;
            border-radius: 9999px;
            font-size: 0.72rem;
            font-weight: 700;
            font-family: var(--font-body);
            letter-spacing: 0.015em;
            white-space: nowrap;
        }}
        .ei-host-pill {{
            font-family: var(--font-mono);
            font-size: 0.69rem;
            color: var(--ei-ink-mid) !important;
            background: var(--ei-card-elevated);
            border: 1px solid var(--ei-border);
            padding: 2px 8px;
            border-radius: 6px;
            display: inline-flex;
            align-items: center;
            gap: 5px;
            max-width: 100%;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }}

        /* KPI Cards */
        .ei-kpi-card {{
            background: var(--ei-card);
            border: 1px solid var(--ei-border);
            border-radius: 16px;
            padding: 16px 18px;
            box-shadow: var(--shadow-sm);
            position: relative;
            overflow: hidden;
            transition: transform 0.16s ease, box-shadow 0.16s ease;
        }}
        .ei-kpi-card:hover {{
            transform: translateY(-2px);
            box-shadow: var(--shadow-md);
        }}
        .ei-kpi-top {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; }}
        .ei-kpi-label {{
            font-family: var(--font-body);
            font-size: 0.72rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.07em;
            color: var(--ei-ink-light) !important;
        }}
        .ei-kpi-value {{
            font-family: var(--font-heading);
            font-size: 1.85rem;
            font-weight: 800;
            color: var(--ei-ink) !important;
            line-height: 1.15;
            margin: 8px 0 3px 0;
        }}
        .ei-kpi-sub {{
            font-family: var(--font-body);
            font-size: 0.78rem;
            color: var(--ei-ink-mid) !important;
        }}

        /* Subtle SaaS Entrance Animation */
        @keyframes eiFadeUp {{
            from {{ opacity: 0; transform: translateY(6px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}

        /* Action Tiles */
        .ei-action-tile {{
            background: var(--ei-card);
            border-radius: 15px;
            padding: 16px 18px;
            border: 1px solid var(--ei-border);
            margin-bottom: 8px;
            box-shadow: var(--shadow-sm);
            transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.18s ease, border-color 0.18s ease;
        }}
        .ei-action-tile:hover {{
            transform: translateY(-2px);
            box-shadow: var(--shadow-md);
            border-color: var(--ei-border-strong);
        }}

        /* Guided 3-Step Flow Indicator */
        .ei-flow-steps {{
            display: flex;
            align-items: center;
            gap: 10px;
            flex-wrap: wrap;
            background: var(--ei-card);
            border: 1px solid var(--ei-border);
            border-radius: 14px;
            padding: 12px 16px;
            margin-bottom: 14px;
            box-shadow: var(--shadow-sm);
        }}
        .ei-flow-step {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
            font-size: 0.82rem;
            font-weight: 600;
            color: var(--ei-ink-mid);
        }}
        .ei-flow-step-active {{
            color: var(--ei-ink);
            font-weight: 700;
        }}
        .ei-flow-badge {{
            width: 24px;
            height: 24px;
            border-radius: 9999px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-family: var(--font-heading);
            font-size: 0.72rem;
            font-weight: 800;
            background: var(--ei-subtle);
            color: var(--ei-ink-mid);
            border: 1px solid var(--ei-border-strong);
        }}
        .ei-flow-badge-active {{
            background: linear-gradient(135deg, #0d9488 0%, #4f46e5 100%);
            color: #ffffff !important;
            border-color: transparent;
            box-shadow: 0 2px 8px rgba(13, 148, 136, 0.30);
        }}
        .ei-flow-div {{
            flex: 1;
            min-width: 16px;
            height: 2px;
            background: var(--ei-border-strong);
            border-radius: 99px;
        }}

        /* Confirmation Receipt Styling */
        .ei-receipt-banner {{
            animation: eiFadeUp 0.25s ease-out;
        }}
        .ei-receipt-next {{
            background: rgba(13, 148, 136, 0.08);
            border: 1px solid rgba(13, 148, 136, 0.24);
            border-radius: 10px;
            padding: 10px 14px;
            font-size: 0.83rem;
            color: var(--ei-ink-mid);
            line-height: 1.5;
        }}

        /* Kanban Headers & Chips */
        .ei-col-header {{
            padding: 10px 13px;
            border-radius: 12px;
            font-family: var(--font-heading);
            font-weight: 700;
            font-size: 0.84rem;
            margin-bottom: 12px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: var(--shadow-sm);
        }}
        .ei-key-badge {{
            font-family: var(--font-mono);
            font-size: 0.72rem;
            font-weight: 700;
            padding: 3px 8px;
            border-radius: 7px;
            display: inline-flex;
            align-items: center;
            gap: 5px;
        }}
        .ei-meta-chip {{
            font-family: var(--font-mono);
            font-size: 0.7rem;
            font-weight: 600;
            padding: 2px 7px;
            border-radius: 6px;
            background: var(--ei-subtle);
            color: var(--ei-ink-mid) !important;
            border: 1px solid var(--ei-border);
            display: inline-flex;
            align-items: center;
            gap: 4px;
        }}
        .ei-blocker-chip {{
            background: rgba(225, 29, 72, 0.12);
            color: #e11d48 !important;
            border: 1px solid rgba(225, 29, 72, 0.28);
            border-radius: 8px;
            padding: 4px 10px;
            font-size: 0.73rem;
            font-weight: 700;
            display: inline-flex;
            align-items: center;
            gap: 6px;
            margin-bottom: 8px;
        }}
        .ei-blocker-banner {{
            background: var(--ei-blocker-bg);
            border: 1px solid rgba(225, 29, 72, 0.35);
            border-left: 4px solid #e11d48;
            border-radius: 14px;
            padding: 13px 16px;
            margin: 8px 0 14px 0;
            display: flex;
            align-items: center;
            gap: 12px;
        }}
        .ei-swimlane {{
            background: var(--ei-swim-bg);
            border: 1px solid var(--ei-border-strong);
            border-left: 4px solid #4f46e5;
            border-radius: 10px;
            padding: 9px 14px;
            font-family: var(--font-heading);
            font-weight: 700;
            font-size: 0.9rem;
            color: var(--ei-swim-fg) !important;
            margin: 18px 0 10px 0;
            display: flex;
            align-items: center;
            gap: 8px;
        }}
        .ei-comment {{
            background: var(--ei-card-elevated);
            border: 1px solid var(--ei-border);
            border-left: 3.5px solid var(--ei-teal);
            border-radius: 10px;
            padding: 12px 14px;
            margin-bottom: 10px;
            font-size: 0.88rem;
            color: var(--ei-ink);
        }}
        .ei-avatar {{
            width: 24px;
            height: 24px;
            border-radius: 9999px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-family: var(--font-heading);
            font-size: 0.67rem;
            font-weight: 800;
            color: #ffffff !important;
            flex-shrink: 0;
            box-shadow: 0 1px 4px rgba(15, 23, 42, 0.22);
        }}

        /* Status Stepper */
        .ei-stepper {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
            padding: 16px 20px;
            background: var(--ei-step-bg);
            border: 1px solid var(--ei-border);
            border-radius: 14px;
            margin: 12px 0 16px 0;
            flex-wrap: wrap;
        }}
        .ei-step {{
            display: flex;
            align-items: center;
            gap: 8px;
            font-family: var(--font-heading);
            font-size: 0.83rem;
            font-weight: 600;
        }}
        .ei-step-dot {{
            width: 28px;
            height: 28px;
            border-radius: 9999px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 0.75rem;
            font-weight: 800;
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.14);
        }}

        /* Accent Stripe, Step Cards, Dock & Tour Cards */
        .ei-card-stripe {{
            height: 4px;
            border-radius: 9999px;
            margin: -4px 0 12px 0;
        }}
        .ei-step-card {{
            background: var(--ei-card-elevated);
            border: 1px solid var(--ei-border);
            border-left: 4px solid var(--ei-indigo);
            border-radius: 12px;
            padding: 14px 16px;
            margin-bottom: 12px;
            box-shadow: var(--shadow-sm);
            color: var(--ei-ink);
        }}
        .ei-step-num {{
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 26px;
            height: 26px;
            border-radius: 8px;
            background: linear-gradient(135deg, #4f46e5 0%, #0d9488 100%);
            color: #ffffff !important;
            font-family: var(--font-heading);
            font-size: 0.76rem;
            font-weight: 800;
            margin-right: 10px;
        }}
        .ei-dock-bar {{
            background: var(--ei-dock-bg);
            border: 1px solid rgba(217, 119, 6, 0.35);
            border-left: 4px solid #d97706;
            border-radius: 14px;
            padding: 11px 16px;
            margin-bottom: 14px;
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        .ei-tour-banner {{
            background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 52%, #0d9488 100%);
            border-radius: 14px;
            padding: 20px 22px;
            color: #ffffff;
            margin-bottom: 14px;
        }}
        .ei-rbac-yes {{
            display: inline-flex;
            align-items: center;
            gap: 4px;
            background: rgba(5, 150, 105, 0.14);
            color: #059669;
            padding: 2px 8px;
            border-radius: 9999px;
            font-size: 0.72rem;
            font-weight: 700;
        }}

        {dark_overrides}

        @media (max-width: 768px) {{
            .main .block-container {{
                padding-left: 0.75rem !important;
                padding-right: 0.75rem !important;
            }}
            .ei-hero {{ padding: 18px 20px; }}
            .ei-hero-title {{ font-size: 1.32rem; }}
        }}
        </style>
        <div class="ei-top-accent"></div>
        """,
        unsafe_allow_html=True,
    )
