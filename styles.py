"""
Ei Workspace — Executive Flagship SaaS Design System CSS.
Built for working professionals: crisp typography, disciplined multi-hue color hierarchy,
layered elevation, architectural hero banners, and zero visual clutter.
"""
import streamlit as st


def inject_global_styles():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;600;700&family=Lexend:wght@500;600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        :root {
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
            --ei-subtle: #f1f5f9;
            --ei-border: rgba(15, 23, 42, 0.085);
            --ei-border-strong: rgba(15, 23, 42, 0.16);
            --ei-ink: #0f172a;
            --ei-ink-mid: #475569;
            --ei-ink-light: #64748b;

            --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.04), 0 1px 3px rgba(15, 23, 42, 0.03);
            --shadow-md: 0 4px 12px -2px rgba(15, 23, 42, 0.06), 0 2px 6px -2px rgba(15, 23, 42, 0.04);
            --shadow-lg: 0 14px 32px -6px rgba(15, 23, 42, 0.10), 0 4px 12px -4px rgba(15, 23, 42, 0.05);

            --font-heading: 'Lexend', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            --font-body: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            --font-mono: 'JetBrains Mono', ui-monospace, monospace;
        }

        /* Clean Executive Chrome — Remove Default Streamlit Clutter */
        #MainMenu { visibility: hidden; }
        footer { visibility: hidden; }
        div[data-testid="stDecoration"] { display: none; }
        header[data-testid="stHeader"] {
            background: transparent !important;
            backdrop-filter: none !important;
        }

        /* Airy Executive Canvas with Subtle Ambient Depth */
        .stApp {
            background:
                radial-gradient(ellipse 60% 38% at 10% 0%, rgba(13, 148, 136, 0.055) 0%, transparent 70%),
                radial-gradient(ellipse 55% 35% at 92% 0%, rgba(79, 70, 229, 0.06) 0%, transparent 70%),
                var(--ei-canvas) !important;
            color: var(--ei-ink) !important;
            font-family: var(--font-body) !important;
        }

        /* Precision Top Brand Accent Bar */
        .ei-top-accent {
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 3.5px;
            background: linear-gradient(90deg, #910d1a 0%, #ea580c 26%, #d97706 48%, #0d9488 74%, #4f46e5 100%);
            z-index: 999999;
        }

        .main .block-container {
            padding-top: 1.25rem !important;
            padding-bottom: 3.5rem !important;
            max-width: 1380px;
        }

        /* Executive Typography */
        h1, h2, h3, h4, h5, h6 {
            font-family: var(--font-heading) !important;
            color: var(--ei-ink) !important;
            letter-spacing: -0.025em;
        }
        p, label, li, span {
            font-family: var(--font-body);
        }

        /* Refined Executive Sidebar */
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%) !important;
            border-right: 1px solid var(--ei-border) !important;
            box-shadow: 2px 0 18px rgba(15, 23, 42, 0.03) !important;
        }
        section[data-testid="stSidebar"] .block-container {
            padding-top: 0.9rem !important;
            padding-left: 0.85rem !important;
            padding-right: 0.85rem !important;
        }
        .ei-sb-section {
            font-family: var(--font-heading);
            font-size: 0.67rem;
            font-weight: 700;
            color: var(--ei-slate-400);
            text-transform: uppercase;
            letter-spacing: 0.1em;
            margin: 16px 0 6px 6px;
        }
        .ei-sb-brand-card {
            border-radius: 14px;
            padding: 13px 14px;
            margin-bottom: 12px;
            color: #ffffff;
            display: flex;
            align-items: center;
            gap: 11px;
            box-shadow: 0 8px 20px -4px rgba(15, 23, 42, 0.22);
        }
        .ei-sb-brand-ajwine {
            background: linear-gradient(135deg, #0f172a 0%, #0f766e 62%, #0d9488 100%);
        }
        .ei-sb-brand-apps {
            background: linear-gradient(135deg, #0f172a 0%, #3730a3 58%, #4f46e5 100%);
        }
        .ei-sb-brand-icon {
            width: 38px;
            height: 38px;
            border-radius: 10px;
            background: rgba(255, 255, 255, 0.14);
            border: 1px solid rgba(255, 255, 255, 0.22);
            display: inline-flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }

        /* Sidebar Navigation Buttons */
        section[data-testid="stSidebar"] [class*="st-key-nav_"] button {
            justify-content: flex-start !important;
            text-align: left !important;
            height: 38px !important;
            min-height: 38px !important;
            padding: 0 12px !important;
            border-radius: 10px !important;
            font-size: 0.86rem !important;
            box-shadow: none !important;
            gap: 8px !important;
            transition: all 0.16s cubic-bezier(0.22, 1, 0.36, 1) !important;
        }
        section[data-testid="stSidebar"] [class*="st-key-nav_"] button[kind="secondary"] {
            background: transparent !important;
            border: 1px solid transparent !important;
            color: var(--ei-slate-700) !important;
            font-weight: 600 !important;
        }
        section[data-testid="stSidebar"] [class*="st-key-nav_"] button[kind="secondary"]:hover {
            background: #f1f5f9 !important;
            color: var(--ei-slate-900) !important;
            transform: translateX(2px);
        }
        section[data-testid="stSidebar"] [class*="st-key-nav_"] button[kind="primary"] {
            background: linear-gradient(90deg, rgba(13, 148, 136, 0.14) 0%, rgba(13, 148, 136, 0.05) 100%) !important;
            border: 1px solid rgba(13, 148, 136, 0.30) !important;
            border-left: 3.5px solid #0d9488 !important;
            color: #0f766e !important;
            font-weight: 700 !important;
        }
        section[data-testid="stSidebar"] [class*="st-key-nav_"] button[kind="primary"] * {
            color: #0f766e !important;
        }
        section[data-testid="stSidebar"] [class*="st-key-nav_apps_"] button[kind="primary"] {
            background: linear-gradient(90deg, rgba(79, 70, 229, 0.14) 0%, rgba(79, 70, 229, 0.04) 100%) !important;
            border: 1px solid rgba(79, 70, 229, 0.30) !important;
            border-left: 3.5px solid #4f46e5 !important;
            color: #3730a3 !important;
            font-weight: 700 !important;
        }
        section[data-testid="stSidebar"] [class*="st-key-nav_apps_"] button[kind="primary"] * {
            color: #3730a3 !important;
        }

        /* Primary CTA Buttons */
        div.stButton > button[kind="primary"],
        div[data-testid="stFormSubmitButton"] > button[kind="primary"],
        div[data-testid="stFormSubmitButton"] > button,
        div[data-testid="stLinkButton"] > a[kind="primary"] {
            background: linear-gradient(135deg, #0d9488 0%, #0f766e 100%) !important;
            border: 1px solid #0f766e !important;
            color: #ffffff !important;
            font-family: var(--font-body) !important;
            font-weight: 700 !important;
            font-size: 0.86rem !important;
            border-radius: 10px !important;
            height: 40px !important;
            min-height: 40px !important;
            box-shadow: 0 2px 6px rgba(13, 148, 136, 0.24), inset 0 1px 0 rgba(255, 255, 255, 0.16) !important;
            transition: all 0.18s cubic-bezier(0.22, 1, 0.36, 1) !important;
        }
        div.stButton > button[kind="primary"] *,
        div[data-testid="stFormSubmitButton"] > button *,
        div[data-testid="stLinkButton"] > a[kind="primary"] * {
            color: #ffffff !important;
        }
        div.stButton > button[kind="primary"]:hover,
        div[data-testid="stFormSubmitButton"] > button:hover,
        div[data-testid="stLinkButton"] > a[kind="primary"]:hover {
            background: linear-gradient(135deg, #0f766e 0%, #115e59 100%) !important;
            transform: translateY(-1px);
            box-shadow: 0 6px 16px rgba(13, 148, 136, 0.32) !important;
        }

        /* Secondary Clean Buttons */
        div.stButton > button[kind="secondary"],
        div[data-testid="stPopover"] > button,
        div[data-testid="stLinkButton"] > a:not([kind="primary"]),
        div[data-testid="stDownloadButton"] > button {
            background-color: var(--ei-card) !important;
            border: 1px solid var(--ei-border-strong) !important;
            color: var(--ei-ink) !important;
            font-family: var(--font-body) !important;
            font-weight: 600 !important;
            font-size: 0.85rem !important;
            border-radius: 10px !important;
            height: 40px !important;
            min-height: 40px !important;
            box-shadow: var(--shadow-sm) !important;
            transition: all 0.16s cubic-bezier(0.22, 1, 0.36, 1) !important;
        }
        div.stButton > button[kind="secondary"]:hover,
        div[data-testid="stPopover"] > button:hover,
        div[data-testid="stLinkButton"] > a:not([kind="primary"]):hover,
        div[data-testid="stDownloadButton"] > button:hover {
            border-color: var(--ei-indigo) !important;
            color: var(--ei-indigo) !important;
            background-color: #f8fafc !important;
            transform: translateY(-1px);
            box-shadow: var(--shadow-md) !important;
        }

        /* Compact Card Action Buttons */
        [class*="st-key-k_adv_"] button,
        [class*="st-key-k_open_"] button,
        [class*="st-key-dir_pin_"] button,
        [class*="st-key-dir_qv_"] button,
        [class*="st-key-dir_man_"] button,
        [class*="st-key-dir_hlp_"] button,
        [class*="st-key-dir_int_"] button {
            height: 35px !important;
            min-height: 35px !important;
            padding: 0 10px !important;
            font-size: 0.81rem !important;
            border-radius: 9px !important;
        }

        /* Elevated Tactile Cards */
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background-color: var(--ei-card) !important;
            border: 1px solid var(--ei-border) !important;
            border-radius: 16px !important;
            box-shadow: var(--shadow-sm) !important;
            transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.18s ease, border-color 0.18s ease !important;
        }
        div[data-testid="stVerticalBlockBorderWrapper"]:hover {
            border-color: rgba(79, 70, 229, 0.22) !important;
            box-shadow: var(--shadow-md) !important;
        }

        /* Executive Search & Form Inputs */
        div[data-baseweb="input"] input,
        div[data-baseweb="textarea"] textarea,
        div[data-baseweb="select"] > div {
            border-radius: 10px !important;
            border: 1px solid var(--ei-border-strong) !important;
            font-family: var(--font-body) !important;
            background-color: #ffffff !important;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03) !important;
            transition: border-color 0.15s ease, box-shadow 0.15s ease !important;
        }
        div[data-baseweb="input"] input:focus,
        div[data-baseweb="textarea"] textarea:focus {
            border-color: var(--ei-teal) !important;
            box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.14) !important;
        }

        /* Refined Tabs */
        button[data-baseweb="tab"] {
            font-family: var(--font-heading) !important;
            font-weight: 600 !important;
            font-size: 0.88rem !important;
            color: var(--ei-ink-mid) !important;
            padding: 10px 18px !important;
            border-radius: 10px 10px 0 0 !important;
        }
        button[data-baseweb="tab"]:hover {
            background-color: rgba(79, 70, 229, 0.05) !important;
            color: var(--ei-indigo) !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            color: var(--ei-slate-900) !important;
            font-weight: 700 !important;
        }
        div[data-baseweb="tab-highlight"] {
            background: linear-gradient(90deg, #0d9488, #4f46e5) !important;
            height: 3px !important;
            border-radius: 3px !important;
        }

        /* Refined Pills & Segmented Controls */
        div[data-testid="stSegmentedControl"] {
            background-color: #e9eef6 !important;
            border: 1px solid var(--ei-border) !important;
            border-radius: 12px !important;
            padding: 4px !important;
        }
        div[data-testid="stSegmentedControl"] button {
            font-family: var(--font-body) !important;
            font-weight: 600 !important;
            font-size: 0.84rem !important;
            border-radius: 9px !important;
            color: var(--ei-slate-700) !important;
        }
        div[data-testid="stSegmentedControl"] button[aria-selected="true"] {
            background-color: #ffffff !important;
            color: var(--ei-indigo-dark) !important;
            font-weight: 700 !important;
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.09) !important;
        }

        /* Modal Dialog Polish */
        div[role="dialog"] {
            border-radius: 18px !important;
            box-shadow: 0 24px 60px rgba(15, 23, 42, 0.22) !important;
        }

        /* Executive Architectural Hero Banners */
        .ei-hero {
            border-radius: 18px;
            padding: 24px 28px;
            margin-bottom: 20px;
            color: #ffffff;
            position: relative;
            overflow: hidden;
            box-shadow: 0 14px 34px -8px rgba(15, 23, 42, 0.22);
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 18px;
        }
        .ei-hero::after {
            content: "";
            position: absolute;
            inset: 0;
            background-image: radial-gradient(rgba(255, 255, 255, 0.14) 1px, transparent 1px);
            background-size: 22px 22px;
            opacity: 0.35;
            pointer-events: none;
        }
        .ei-hero > * {
            position: relative;
            z-index: 1;
        }
        .ei-hero-ajwine {
            background:
                radial-gradient(circle at 86% 18%, rgba(45, 212, 191, 0.26) 0%, transparent 48%),
                linear-gradient(125deg, #0f172a 0%, #0f4c5c 48%, #0d9488 100%);
        }
        .ei-hero-apps {
            background:
                radial-gradient(circle at 88% 20%, rgba(129, 140, 248, 0.32) 0%, transparent 48%),
                linear-gradient(125deg, #0f172a 0%, #312e81 50%, #4f46e5 100%);
        }
        .ei-hero-warm {
            background:
                radial-gradient(circle at 88% 18%, rgba(251, 191, 36, 0.26) 0%, transparent 46%),
                linear-gradient(125deg, #1e1b4b 0%, #9a3412 56%, #ea580c 100%);
        }
        .ei-hero-violet {
            background:
                radial-gradient(circle at 86% 20%, rgba(167, 139, 250, 0.28) 0%, transparent 48%),
                linear-gradient(125deg, #0f172a 0%, #4c1d95 52%, #7c3aed 100%);
        }
        .ei-hero-badge {
            display: inline-flex;
            align-items: center;
            gap: 7px;
            background: rgba(255, 255, 255, 0.13);
            border: 1px solid rgba(255, 255, 255, 0.22);
            color: #ffffff;
            padding: 4px 12px;
            border-radius: 9999px;
            font-size: 0.73rem;
            font-weight: 700;
            letter-spacing: 0.03em;
            text-transform: uppercase;
            backdrop-filter: blur(8px);
        }
        .ei-hero-title {
            font-family: var(--font-heading);
            font-size: 1.72rem;
            font-weight: 800;
            color: #ffffff;
            margin: 10px 0 4px 0;
            line-height: 1.18;
            letter-spacing: -0.025em;
        }
        .ei-hero-sub {
            font-family: var(--font-body);
            font-size: 0.92rem;
            color: rgba(255, 255, 255, 0.84);
            margin: 0;
            max-width: 680px;
            line-height: 1.5;
        }
        .ei-hero-stats {
            display: flex;
            gap: 10px;
            flex-wrap: wrap;
        }
        .ei-hero-stat {
            background: rgba(255, 255, 255, 0.11);
            border: 1px solid rgba(255, 255, 255, 0.18);
            border-radius: 12px;
            padding: 10px 15px;
            min-width: 96px;
            backdrop-filter: blur(8px);
        }
        .ei-hero-stat-val {
            font-family: var(--font-heading);
            font-size: 1.35rem;
            font-weight: 800;
            color: #ffffff;
            line-height: 1.1;
        }
        .ei-hero-stat-lbl {
            font-size: 0.7rem;
            font-weight: 600;
            color: rgba(255, 255, 255, 0.76);
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-top: 3px;
        }

        /* Pills & Badges */
        .ei-pill {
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
        }
        .ei-host-pill {
            font-family: var(--font-mono);
            font-size: 0.69rem;
            color: #475569;
            background: #f8fafc;
            border: 1px solid rgba(15, 23, 42, 0.09);
            padding: 2px 8px;
            border-radius: 6px;
            display: inline-flex;
            align-items: center;
            gap: 5px;
            max-width: 100%;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }

        /* Executive KPI Cards */
        .ei-kpi-card {
            background: #ffffff;
            border: 1px solid var(--ei-border);
            border-radius: 16px;
            padding: 16px 18px;
            box-shadow: var(--shadow-sm);
            position: relative;
            overflow: hidden;
            transition: transform 0.16s ease, box-shadow 0.16s ease;
        }
        .ei-kpi-card:hover {
            transform: translateY(-2px);
            box-shadow: var(--shadow-md);
        }
        .ei-kpi-top {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
        }
        .ei-kpi-label {
            font-family: var(--font-body);
            font-size: 0.72rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.07em;
            color: var(--ei-slate-500);
        }
        .ei-kpi-value {
            font-family: var(--font-heading);
            font-size: 1.85rem;
            font-weight: 800;
            color: var(--ei-slate-900);
            line-height: 1.15;
            margin: 8px 0 3px 0;
        }
        .ei-kpi-sub {
            font-family: var(--font-body);
            font-size: 0.78rem;
            color: var(--ei-ink-mid);
        }

        /* Quick Action Launch Tiles */
        .ei-action-tile {
            border-radius: 15px;
            padding: 16px 18px;
            border: 1px solid var(--ei-border);
            margin-bottom: 8px;
            box-shadow: var(--shadow-sm);
        }

        /* Kanban Column Headers & Cards */
        .ei-col-header {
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
        }
        .ei-key-badge {
            font-family: var(--font-mono);
            font-size: 0.72rem;
            font-weight: 700;
            padding: 3px 8px;
            border-radius: 7px;
            display: inline-flex;
            align-items: center;
            gap: 5px;
        }
        .ei-meta-chip {
            font-family: var(--font-mono);
            font-size: 0.7rem;
            font-weight: 600;
            padding: 2px 7px;
            border-radius: 6px;
            background: var(--ei-subtle);
            color: var(--ei-ink-mid);
            border: 1px solid var(--ei-border);
            display: inline-flex;
            align-items: center;
            gap: 4px;
        }
        .ei-blocker-chip {
            background: #fff1f2;
            color: #be123c;
            border: 1px solid #fecdd3;
            border-radius: 8px;
            padding: 4px 10px;
            font-size: 0.73rem;
            font-weight: 700;
            display: inline-flex;
            align-items: center;
            gap: 6px;
            margin-bottom: 8px;
        }
        .ei-blocker-banner {
            background: linear-gradient(90deg, #fff1f2 0%, #fff7ed 100%);
            border: 1px solid #fda4af;
            border-left: 4px solid #e11d48;
            border-radius: 14px;
            padding: 13px 16px;
            margin: 8px 0 14px 0;
            display: flex;
            align-items: center;
            gap: 12px;
        }
        .ei-swimlane {
            background: linear-gradient(90deg, #eef2ff 0%, #ffffff 100%);
            border: 1px solid #c7d2fe;
            border-left: 4px solid #4f46e5;
            border-radius: 10px;
            padding: 9px 14px;
            font-family: var(--font-heading);
            font-weight: 700;
            font-size: 0.9rem;
            color: #1e1b4b;
            margin: 18px 0 10px 0;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .ei-comment {
            background: #f8fafc;
            border: 1px solid var(--ei-border);
            border-left: 3.5px solid var(--ei-teal);
            border-radius: 10px;
            padding: 12px 14px;
            margin-bottom: 10px;
            font-size: 0.88rem;
        }
        .ei-avatar {
            width: 24px;
            height: 24px;
            border-radius: 9999px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-family: var(--font-heading);
            font-size: 0.67rem;
            font-weight: 800;
            color: #ffffff;
            flex-shrink: 0;
            box-shadow: 0 1px 4px rgba(15, 23, 42, 0.16);
        }

        /* Status Tracker Stepper */
        .ei-stepper {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
            padding: 16px 20px;
            background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
            border: 1px solid var(--ei-border);
            border-radius: 14px;
            margin: 12px 0 16px 0;
            flex-wrap: wrap;
        }
        .ei-step {
            display: flex;
            align-items: center;
            gap: 8px;
            font-family: var(--font-heading);
            font-size: 0.83rem;
            font-weight: 600;
        }
        .ei-step-dot {
            width: 28px;
            height: 28px;
            border-radius: 9999px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 0.75rem;
            font-weight: 800;
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.12);
        }

        /* Card Accent Stripe & Step Cards */
        .ei-card-stripe {
            height: 4px;
            border-radius: 9999px;
            margin: -4px 0 12px 0;
        }
        .ei-step-card {
            background: #ffffff;
            border: 1px solid var(--ei-border);
            border-left: 4px solid #4f46e5;
            border-radius: 12px;
            padding: 14px 16px;
            margin-bottom: 12px;
            box-shadow: var(--shadow-sm);
        }
        .ei-step-num {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 26px;
            height: 26px;
            border-radius: 8px;
            background: linear-gradient(135deg, #4f46e5 0%, #0d9488 100%);
            color: #ffffff;
            font-family: var(--font-heading);
            font-size: 0.76rem;
            font-weight: 800;
            margin-right: 10px;
        }
        .ei-dock-bar {
            background: linear-gradient(90deg, #fffbeb 0%, #eef2ff 100%);
            border: 1px solid #fde68a;
            border-left: 4px solid #d97706;
            border-radius: 14px;
            padding: 11px 16px;
            margin-bottom: 14px;
            display: flex;
            align-items: center;
            gap: 10px;
        }

        /* Responsive Polish */
        @media (max-width: 768px) {
            .main .block-container {
                padding-left: 0.75rem !important;
                padding-right: 0.75rem !important;
            }
            .ei-hero {
                padding: 18px 20px;
            }
            .ei-hero-title {
                font-size: 1.32rem;
            }
        }
        </style>
        <div class="ei-top-accent"></div>
        """,
        unsafe_allow_html=True,
    )
