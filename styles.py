"""
Ei Workspace — Vibrant, Warm & Breathable One Ei Design System CSS.
"""
import streamlit as st


def inject_global_styles():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;600;700&family=Lexend:wght@500;600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        :root {
            --ei-crimson: #910d1a;
            --ei-teal: #0d9488;
            --ei-teal-dark: #0f766e;
            --ei-teal-soft: #ccfbf1;
            --ei-indigo: #4f46e5;
            --ei-indigo-soft: #eef2ff;
            --ei-coral: #f97316;
            --ei-coral-soft: #fff7ed;
            --ei-amber: #f59e0b;
            --ei-amber-soft: #fffbeb;
            --ei-violet: #7c3aed;
            --ei-violet-soft: #f5f3ff;
            --ei-emerald: #10b981;
            --ei-emerald-soft: #ecfdf5;
            --ei-rose: #e11d48;
            --ei-rose-soft: #fff1f2;

            --ei-canvas: #f6f8fc;
            --ei-card: #ffffff;
            --ei-subtle: #f1f5f9;
            --ei-border: #e2e8f0;
            --ei-border-strong: #cbd5e1;
            --ei-ink: #18181b;
            --ei-ink-mid: #475569;
            --ei-ink-light: #64748b;

            --font-heading: 'Lexend', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            --font-body: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            --font-mono: 'JetBrains Mono', ui-monospace, monospace;
        }

        /* Luminous Soft Canvas with Subtle Ambient Color Wash */
        .stApp {
            background:
                radial-gradient(circle at 8% 0%, rgba(13, 148, 136, 0.06) 0%, transparent 42%),
                radial-gradient(circle at 92% 4%, rgba(79, 70, 229, 0.06) 0%, transparent 42%),
                radial-gradient(circle at 50% 100%, rgba(245, 158, 11, 0.04) 0%, transparent 45%),
                var(--ei-canvas) !important;
            color: var(--ei-ink) !important;
            font-family: var(--font-body) !important;
        }

        /* Vibrant Brand Ribbon at Top */
        .ei-top-accent {
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 4px;
            background: linear-gradient(90deg, #910d1a 0%, #f97316 24%, #f59e0b 46%, #0d9488 72%, #4f46e5 100%);
            z-index: 999999;
        }

        .main .block-container {
            padding-top: 1.4rem !important;
            padding-bottom: 3.5rem !important;
            max-width: 1380px;
        }

        /* Typography */
        h1, h2, h3, h4, h5, h6 {
            font-family: var(--font-heading) !important;
            color: var(--ei-ink) !important;
            letter-spacing: -0.02em;
        }
        p, label, li, span {
            font-family: var(--font-body);
        }

        /* Sidebar Shell */
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%) !important;
            border-right: 1px solid var(--ei-border) !important;
        }
        section[data-testid="stSidebar"] .block-container {
            padding-top: 1rem !important;
            padding-left: 0.9rem !important;
            padding-right: 0.9rem !important;
        }
        .ei-sb-section {
            font-family: var(--font-heading);
            font-size: 0.68rem;
            font-weight: 700;
            color: var(--ei-ink-light);
            text-transform: uppercase;
            letter-spacing: 0.09em;
            margin: 16px 0 6px 4px;
        }
        .ei-sb-brand-card {
            border-radius: 14px;
            padding: 12px 14px;
            margin-bottom: 12px;
            color: #ffffff;
            box-shadow: 0 6px 18px rgba(15, 23, 42, 0.09);
        }
        .ei-sb-brand-ajwine {
            background: linear-gradient(135deg, #0f766e 0%, #0d9488 55%, #4f46e5 100%);
        }
        .ei-sb-brand-apps {
            background: linear-gradient(135deg, #3730a3 0%, #4f46e5 55%, #f59e0b 125%);
        }

        /* Sidebar Navigation Buttons */
        section[data-testid="stSidebar"] [class*="st-key-nav_"] button {
            justify-content: flex-start !important;
            text-align: left !important;
            height: 38px !important;
            min-height: 38px !important;
            padding: 0 12px !important;
            border-radius: 10px !important;
            font-size: 0.87rem !important;
            box-shadow: none !important;
            transition: all 0.15s ease !important;
        }
        section[data-testid="stSidebar"] [class*="st-key-nav_"] button[kind="secondary"] {
            background: transparent !important;
            border: 1px solid transparent !important;
            color: var(--ei-ink-mid) !important;
            font-weight: 600 !important;
        }
        section[data-testid="stSidebar"] [class*="st-key-nav_"] button[kind="secondary"]:hover {
            background: #eef2ff !important;
            color: #3730a3 !important;
            transform: translateX(2px);
        }
        section[data-testid="stSidebar"] [class*="st-key-nav_"] button[kind="primary"] {
            background: linear-gradient(90deg, #ccfbf1 0%, #e0f2fe 100%) !important;
            border: 1px solid #5eead4 !important;
            border-left: 4px solid #0d9488 !important;
            color: #0f766e !important;
            font-weight: 700 !important;
        }
        section[data-testid="stSidebar"] [class*="st-key-nav_"] button[kind="primary"] * {
            color: #0f766e !important;
        }
        /* Apps Sidebar Active Nav Accent (Indigo) */
        section[data-testid="stSidebar"] [class*="st-key-nav_apps_"] button[kind="primary"] {
            background: linear-gradient(90deg, #e0e7ff 0%, #f5f3ff 100%) !important;
            border: 1px solid #a5b4fc !important;
            border-left: 4px solid #4f46e5 !important;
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
            border-radius: 10px !important;
            height: 40px !important;
            min-height: 40px !important;
            box-shadow: 0 3px 10px rgba(13, 148, 136, 0.22) !important;
            transition: all 0.16s ease !important;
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
            box-shadow: 0 6px 16px rgba(13, 148, 136, 0.30) !important;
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
            border-radius: 10px !important;
            height: 40px !important;
            min-height: 40px !important;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04) !important;
            transition: all 0.15s ease !important;
        }
        div.stButton > button[kind="secondary"]:hover,
        div[data-testid="stPopover"] > button:hover,
        div[data-testid="stLinkButton"] > a:not([kind="primary"]):hover,
        div[data-testid="stDownloadButton"] > button:hover {
            border-color: var(--ei-indigo) !important;
            color: var(--ei-indigo) !important;
            background-color: #f8fafc !important;
            transform: translateY(-1px);
        }

        /* Compact Card Action Buttons */
        [class*="st-key-k_adv_"] button,
        [class*="st-key-k_open_"] button,
        [class*="st-key-dir_pin_"] button,
        [class*="st-key-dir_qv_"] button,
        [class*="st-key-dir_man_"] button,
        [class*="st-key-dir_hlp_"] button {
            height: 34px !important;
            min-height: 34px !important;
            padding: 0 10px !important;
            font-size: 0.81rem !important;
            border-radius: 9px !important;
        }

        /* Clean Elevated Containers */
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background-color: var(--ei-card) !important;
            border: 1px solid var(--ei-border) !important;
            border-radius: 16px !important;
            box-shadow: 0 3px 12px rgba(15, 23, 42, 0.04) !important;
            transition: box-shadow 0.18s ease, border-color 0.18s ease !important;
        }
        div[data-testid="stVerticalBlockBorderWrapper"]:hover {
            box-shadow: 0 8px 22px rgba(15, 23, 42, 0.07) !important;
        }

        /* Clean Inputs & Selectboxes */
        div[data-baseweb="input"] input,
        div[data-baseweb="textarea"] textarea,
        div[data-baseweb="select"] > div {
            border-radius: 10px !important;
            border-color: var(--ei-border-strong) !important;
            font-family: var(--font-body) !important;
            background-color: #ffffff !important;
        }
        div[data-baseweb="input"] input:focus,
        div[data-baseweb="textarea"] textarea:focus {
            border-color: var(--ei-teal) !important;
            box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.15) !important;
        }

        /* Tabs */
        button[data-baseweb="tab"] {
            font-family: var(--font-heading) !important;
            font-weight: 600 !important;
            font-size: 0.9rem !important;
            color: var(--ei-ink-mid) !important;
            padding: 10px 18px !important;
            border-radius: 10px 10px 0 0 !important;
        }
        button[data-baseweb="tab"]:hover {
            background-color: rgba(79, 70, 229, 0.05) !important;
            color: var(--ei-indigo) !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            color: var(--ei-teal-dark) !important;
            font-weight: 700 !important;
        }
        div[data-baseweb="tab-highlight"] {
            background: linear-gradient(90deg, #0d9488, #4f46e5) !important;
            height: 3px !important;
            border-radius: 3px !important;
        }

        /* Pills & Segmented Controls */
        div[data-testid="stSegmentedControl"] {
            background-color: #eef2f7 !important;
            border: 1px solid var(--ei-border) !important;
            border-radius: 12px !important;
            padding: 4px !important;
        }
        div[data-testid="stSegmentedControl"] button {
            font-family: var(--font-body) !important;
            font-weight: 600 !important;
            font-size: 0.85rem !important;
            border-radius: 9px !important;
            color: var(--ei-ink-mid) !important;
        }
        div[data-testid="stSegmentedControl"] button[aria-selected="true"] {
            background-color: #ffffff !important;
            color: var(--ei-indigo) !important;
            font-weight: 700 !important;
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.08) !important;
        }

        /* Vibrant Hero Banners */
        .ei-hero {
            border-radius: 18px;
            padding: 22px 26px;
            margin-bottom: 20px;
            color: #ffffff;
            position: relative;
            overflow: hidden;
            box-shadow: 0 10px 28px rgba(15, 23, 42, 0.10);
        }
        .ei-hero-ajwine {
            background:
                radial-gradient(circle at 92% 18%, rgba(255, 255, 255, 0.18) 0%, transparent 45%),
                linear-gradient(125deg, #0f766e 0%, #0d9488 45%, #4f46e5 100%);
        }
        .ei-hero-apps {
            background:
                radial-gradient(circle at 88% 20%, rgba(251, 191, 36, 0.25) 0%, transparent 45%),
                linear-gradient(125deg, #312e81 0%, #4f46e5 48%, #0d9488 100%);
        }
        .ei-hero-warm {
            background:
                radial-gradient(circle at 90% 15%, rgba(255, 255, 255, 0.22) 0%, transparent 45%),
                linear-gradient(125deg, #c2410c 0%, #ea580c 46%, #f59e0b 100%);
        }
        .ei-hero-violet {
            background:
                radial-gradient(circle at 88% 20%, rgba(255, 255, 255, 0.18) 0%, transparent 45%),
                linear-gradient(125deg, #4c1d95 0%, #6d28d9 52%, #0d9488 100%);
        }
        .ei-hero-badge {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            background: rgba(255, 255, 255, 0.18);
            border: 1px solid rgba(255, 255, 255, 0.30);
            color: #ffffff;
            padding: 4px 12px;
            border-radius: 9999px;
            font-size: 0.74rem;
            font-weight: 700;
            letter-spacing: 0.03em;
            backdrop-filter: blur(6px);
        }
        .ei-hero-title {
            font-family: var(--font-heading);
            font-size: 1.65rem;
            font-weight: 800;
            color: #ffffff;
            margin: 8px 0 4px 0;
            line-height: 1.2;
            letter-spacing: -0.02em;
        }
        .ei-hero-sub {
            font-family: var(--font-body);
            font-size: 0.93rem;
            color: rgba(255, 255, 255, 0.88);
            margin: 0;
            max-width: 760px;
            line-height: 1.45;
        }

        /* Pills & Badges */
        .ei-pill {
            display: inline-flex;
            align-items: center;
            gap: 5px;
            padding: 3px 10px;
            border-radius: 9999px;
            font-size: 0.73rem;
            font-weight: 700;
            font-family: var(--font-body);
            letter-spacing: 0.01em;
            white-space: nowrap;
        }

        /* Vibrant Tinted KPI Cards */
        .ei-kpi-card {
            background: #ffffff;
            border: 1px solid var(--ei-border);
            border-radius: 16px;
            padding: 16px 18px;
            box-shadow: 0 3px 10px rgba(15, 23, 42, 0.04);
            position: relative;
            overflow: hidden;
        }
        .ei-kpi-top {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
        }
        .ei-kpi-icon {
            width: 34px;
            height: 34px;
            border-radius: 10px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 1.05rem;
            flex-shrink: 0;
        }
        .ei-kpi-label {
            font-family: var(--font-body);
            font-size: 0.74rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: var(--ei-ink-light);
        }
        .ei-kpi-value {
            font-family: var(--font-heading);
            font-size: 1.85rem;
            font-weight: 800;
            color: var(--ei-ink);
            line-height: 1.15;
            margin: 8px 0 3px 0;
        }
        .ei-kpi-sub {
            font-family: var(--font-body);
            font-size: 0.79rem;
            color: var(--ei-ink-mid);
        }

        /* Quick Action Feature Tiles */
        .ei-action-tile {
            border-radius: 16px;
            padding: 16px 18px;
            border: 1px solid var(--ei-border);
            margin-bottom: 8px;
        }

        /* Kanban Column Headers & Clean Cards */
        .ei-col-header {
            padding: 10px 14px;
            border-radius: 12px;
            font-family: var(--font-heading);
            font-weight: 700;
            font-size: 0.86rem;
            margin-bottom: 12px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
        }
        .ei-key-badge {
            font-family: var(--font-mono);
            font-size: 0.73rem;
            font-weight: 700;
            padding: 3px 8px;
            border-radius: 7px;
            display: inline-flex;
            align-items: center;
            gap: 4px;
        }
        .ei-meta-chip {
            font-family: var(--font-mono);
            font-size: 0.71rem;
            font-weight: 600;
            padding: 2px 7px;
            border-radius: 6px;
            background: var(--ei-subtle);
            color: var(--ei-ink-mid);
            border: 1px solid var(--ei-border);
            display: inline-block;
        }
        .ei-blocker-chip {
            background: #fff1f2;
            color: #be123c;
            border: 1px solid #fecdd3;
            border-radius: 8px;
            padding: 4px 10px;
            font-size: 0.74rem;
            font-weight: 700;
            display: inline-block;
            margin-bottom: 8px;
        }
        .ei-blocker-banner {
            background: linear-gradient(90deg, #fff1f2 0%, #fff7ed 100%);
            border: 1px solid #fda4af;
            border-left: 5px solid #e11d48;
            border-radius: 14px;
            padding: 12px 16px;
            margin: 8px 0 14px 0;
        }
        .ei-swimlane {
            background: linear-gradient(90deg, #eef2ff 0%, #ffffff 100%);
            border: 1px solid #c7d2fe;
            border-left: 4px solid #4f46e5;
            border-radius: 10px;
            padding: 9px 14px;
            font-family: var(--font-heading);
            font-weight: 700;
            font-size: 0.92rem;
            color: #1e1b4b;
            margin: 18px 0 10px 0;
        }
        .ei-comment {
            background: #f8fafc;
            border: 1px solid var(--ei-border);
            border-left: 4px solid var(--ei-teal);
            border-radius: 10px;
            padding: 12px 14px;
            margin-bottom: 10px;
            font-size: 0.89rem;
        }
        .ei-avatar {
            width: 24px;
            height: 24px;
            border-radius: 9999px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-family: var(--font-heading);
            font-size: 0.68rem;
            font-weight: 800;
            color: #ffffff;
            flex-shrink: 0;
        }

        /* Status Tracker Stepper */
        .ei-stepper {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
            padding: 16px 18px;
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
            font-size: 0.84rem;
            font-weight: 600;
        }
        .ei-step-dot {
            width: 28px;
            height: 28px;
            border-radius: 9999px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 0.76rem;
            font-weight: 800;
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.12);
        }

        /* Apps & Guides Cards & Step Cards */
        .ei-tool-icon {
            width: 46px;
            height: 46px;
            border-radius: 14px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 1.35rem;
            flex-shrink: 0;
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.08);
        }
        .ei-card-stripe {
            height: 5px;
            border-radius: 10px;
            margin: -4px 0 12px 0;
        }
        .ei-step-card {
            background: #ffffff;
            border: 1px solid var(--ei-border);
            border-left: 4px solid #4f46e5;
            border-radius: 12px;
            padding: 14px 16px;
            margin-bottom: 12px;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
        }
        .ei-step-num {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 26px;
            height: 26px;
            border-radius: 9999px;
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
            border-left: 5px solid #f59e0b;
            border-radius: 14px;
            padding: 12px 16px;
            margin-bottom: 14px;
        }

        /* Responsive Mobile Polish */
        @media (max-width: 768px) {
            .main .block-container {
                padding-left: 0.75rem !important;
                padding-right: 0.75rem !important;
            }
            .ei-hero-title {
                font-size: 1.3rem;
            }
        }
        </style>
        <div class="ei-top-accent"></div>
        """,
        unsafe_allow_html=True,
    )
