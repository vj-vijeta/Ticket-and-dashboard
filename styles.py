"""
Ei Workspace — Clean One Ei SaaS Design System CSS Template.
"""
import streamlit as st


def inject_global_styles():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;600;700&family=Lexend:wght@500;600;700;800&family=Nunito:wght@400;500;600;700;800&display=swap');

        :root {
            --ei-logo: #910d1a;
            --ei-brand: #0e9289;
            --ei-brand-hover: #0b7a72;
            --ei-brand-light: #e6f6f4;
            --ei-brand-border: #99e2db;
            --ei-canvas: #f8fafc;
            --ei-card: #ffffff;
            --ei-subtle: #f1f5f9;
            --ei-border: #e2e8f0;
            --ei-border-strong: #cbd5e1;
            --ei-ink: #18181c;
            --ei-ink-mid: #475569;
            --ei-ink-light: #64748b;
            --font-heading: 'Lexend', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            --font-body: 'Nunito', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            --font-mono: 'JetBrains Mono', ui-monospace, monospace;
        }

        /* Global Canvas */
        .stApp {
            background-color: var(--ei-canvas) !important;
            color: var(--ei-ink) !important;
            font-family: var(--font-body) !important;
        }

        /* Subtle Top Brand Accent Strip */
        .ei-top-accent {
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 3px;
            background: linear-gradient(90deg, #910d1a 0%, #0e9289 55%, #0284c7 100%);
            z-index: 999999;
        }

        .main .block-container {
            padding-top: 1.5rem !important;
            padding-bottom: 3rem !important;
            max-width: 1420px;
        }

        /* Typography */
        h1, h2, h3, h4, h5, h6 {
            font-family: var(--font-heading) !important;
            color: var(--ei-ink) !important;
            letter-spacing: -0.02em;
        }
        p, label, li {
            font-family: var(--font-body);
        }

        /* Sidebar Shell */
        section[data-testid="stSidebar"] {
            background-color: var(--ei-card) !important;
            border-right: 1px solid var(--ei-border) !important;
        }
        section[data-testid="stSidebar"] .block-container {
            padding-top: 1rem !important;
        }
        .ei-sb-section {
            font-family: var(--font-heading);
            font-size: 0.7rem;
            font-weight: 700;
            color: var(--ei-ink-light);
            text-transform: uppercase;
            letter-spacing: 0.08em;
            margin: 14px 0 6px 2px;
        }

        /* Sidebar Navigation Buttons (Clean Linear/Jira Style) */
        section[data-testid="stSidebar"] [class*="st-key-nav_"] button {
            justify-content: flex-start !important;
            text-align: left !important;
            height: 36px !important;
            min-height: 36px !important;
            padding: 0 12px !important;
            border-radius: 8px !important;
            font-size: 0.88rem !important;
            box-shadow: none !important;
        }
        section[data-testid="stSidebar"] [class*="st-key-nav_"] button[kind="secondary"] {
            background: transparent !important;
            border: 1px solid transparent !important;
            color: var(--ei-ink-mid) !important;
            font-weight: 600 !important;
        }
        section[data-testid="stSidebar"] [class*="st-key-nav_"] button[kind="secondary"]:hover {
            background: var(--ei-subtle) !important;
            color: var(--ei-ink) !important;
        }
        section[data-testid="stSidebar"] [class*="st-key-nav_"] button[kind="primary"] {
            background: var(--ei-brand-light) !important;
            border: 1px solid var(--ei-brand-border) !important;
            color: #0b6e67 !important;
            font-weight: 700 !important;
        }
        section[data-testid="stSidebar"] [class*="st-key-nav_"] button[kind="primary"] * {
            color: #0b6e67 !important;
        }

        /* Primary CTA Button (Universal Ei Teal) */
        div.stButton > button[kind="primary"],
        div[data-testid="stFormSubmitButton"] > button[kind="primary"],
        div[data-testid="stFormSubmitButton"] > button {
            background-color: var(--ei-brand) !important;
            border: 1px solid #0b7a72 !important;
            color: #ffffff !important;
            font-family: var(--font-body) !important;
            font-weight: 700 !important;
            border-radius: 8px !important;
            height: 38px !important;
            min-height: 38px !important;
            box-shadow: 0 1px 2px rgba(14, 146, 137, 0.18) !important;
            transition: all 0.15s ease !important;
        }
        div.stButton > button[kind="primary"] *,
        div[data-testid="stFormSubmitButton"] > button * {
            color: #ffffff !important;
        }
        div.stButton > button[kind="primary"]:hover,
        div[data-testid="stFormSubmitButton"] > button:hover {
            background-color: var(--ei-brand-hover) !important;
            transform: translateY(-1px);
            box-shadow: 0 4px 10px rgba(14, 146, 137, 0.25) !important;
        }

        /* Secondary Neutral Buttons */
        div.stButton > button[kind="secondary"],
        div[data-testid="stPopover"] > button,
        div[data-testid="stLinkButton"] > a,
        div[data-testid="stDownloadButton"] > button {
            background-color: var(--ei-card) !important;
            border: 1px solid var(--ei-border-strong) !important;
            color: var(--ei-ink) !important;
            font-family: var(--font-body) !important;
            font-weight: 600 !important;
            border-radius: 8px !important;
            height: 38px !important;
            min-height: 38px !important;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03) !important;
            transition: all 0.15s ease !important;
        }
        div.stButton > button[kind="secondary"]:hover,
        div[data-testid="stPopover"] > button:hover,
        div[data-testid="stLinkButton"] > a:hover,
        div[data-testid="stDownloadButton"] > button:hover {
            border-color: var(--ei-brand) !important;
            color: var(--ei-brand) !important;
            background-color: #f8fafc !important;
        }

        /* Compact Buttons inside Kanban / Ticket Cards */
        [class*="st-key-k_adv_"] button,
        [class*="st-key-k_open_"] button,
        [class*="st-key-k_unblk_"] button,
        [class*="st-key-tpl_use_"] button {
            height: 30px !important;
            min-height: 30px !important;
            padding: 0 10px !important;
            font-size: 0.78rem !important;
            border-radius: 6px !important;
        }

        /* Containers with border=True */
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background-color: var(--ei-card) !important;
            border: 1px solid var(--ei-border) !important;
            border-radius: 12px !important;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03) !important;
        }

        /* Clean Inputs */
        div[data-baseweb="input"] input,
        div[data-baseweb="textarea"] textarea,
        div[data-baseweb="select"] > div {
            border-radius: 8px !important;
            border-color: var(--ei-border-strong) !important;
            font-family: var(--font-body) !important;
        }
        div[data-baseweb="input"] input:focus,
        div[data-baseweb="textarea"] textarea:focus {
            border-color: var(--ei-brand) !important;
            box-shadow: 0 0 0 3px var(--ei-brand-light) !important;
        }

        /* Tabs */
        button[data-baseweb="tab"] {
            font-family: var(--font-heading) !important;
            font-weight: 500 !important;
            font-size: 0.9rem !important;
            color: var(--ei-ink-mid) !important;
            padding: 8px 16px !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            color: var(--ei-brand) !important;
            font-weight: 700 !important;
        }
        div[data-baseweb="tab-highlight"] {
            background-color: var(--ei-brand) !important;
        }

        /* Segmented Control */
        div[data-testid="stSegmentedControl"] {
            background-color: var(--ei-subtle) !important;
            border: 1px solid var(--ei-border) !important;
            border-radius: 10px !important;
            padding: 3px !important;
        }
        div[data-testid="stSegmentedControl"] button {
            font-family: var(--font-body) !important;
            font-weight: 600 !important;
            font-size: 0.84rem !important;
            border-radius: 7px !important;
            color: var(--ei-ink-mid) !important;
        }
        div[data-testid="stSegmentedControl"] button[aria-selected="true"] {
            background-color: var(--ei-card) !important;
            color: var(--ei-brand) !important;
            font-weight: 700 !important;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.08) !important;
        }

        /* Page Header */
        .ei-page-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 12px;
            padding-bottom: 14px;
            margin-bottom: 16px;
            border-bottom: 1px solid var(--ei-border);
        }
        .ei-page-title {
            font-family: var(--font-heading);
            font-size: 1.5rem;
            font-weight: 700;
            color: var(--ei-ink);
            margin: 0;
            line-height: 1.25;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .ei-page-subtitle {
            font-family: var(--font-body);
            font-size: 0.9rem;
            color: var(--ei-ink-light);
            margin: 3px 0 0 0;
        }
        .ei-pill {
            display: inline-flex;
            align-items: center;
            gap: 5px;
            padding: 2px 9px;
            border-radius: 9999px;
            font-size: 0.72rem;
            font-weight: 700;
            font-family: var(--font-body);
            letter-spacing: 0.02em;
            white-space: nowrap;
        }

        /* KPI Cards */
        .ei-kpi-card {
            background: var(--ei-card);
            border: 1px solid var(--ei-border);
            border-top: 3px solid var(--ei-brand);
            border-radius: 12px;
            padding: 14px 16px;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03);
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
            font-size: 1.75rem;
            font-weight: 700;
            color: var(--ei-ink);
            line-height: 1.2;
            margin: 4px 0 2px 0;
        }
        .ei-kpi-sub {
            font-family: var(--font-body);
            font-size: 0.78rem;
            color: var(--ei-ink-light);
        }

        /* Kanban Column Headers & Badges */
        .ei-col-header {
            padding: 9px 12px;
            border-radius: 9px;
            font-family: var(--font-heading);
            font-weight: 700;
            font-size: 0.82rem;
            margin-bottom: 10px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .ei-key-badge {
            font-family: var(--font-mono);
            font-size: 0.72rem;
            font-weight: 700;
            padding: 2px 7px;
            border-radius: 5px;
            display: inline-block;
        }
        .ei-meta-chip {
            font-family: var(--font-mono);
            font-size: 0.7rem;
            font-weight: 600;
            padding: 2px 6px;
            border-radius: 5px;
            background: var(--ei-subtle);
            color: var(--ei-ink-mid);
            border: 1px solid var(--ei-border);
            display: inline-block;
        }
        .ei-blocker-chip {
            background: #fef2f2;
            color: #b91c1c;
            border: 1px solid #fecaca;
            border-radius: 6px;
            padding: 2px 8px;
            font-size: 0.72rem;
            font-weight: 700;
            display: inline-block;
            margin-bottom: 6px;
        }
        .ei-swimlane {
            background: var(--ei-card);
            border: 1px solid var(--ei-border);
            border-left: 4px solid var(--ei-brand);
            border-radius: 8px;
            padding: 8px 14px;
            font-family: var(--font-heading);
            font-weight: 700;
            font-size: 0.92rem;
            color: var(--ei-ink);
            margin: 16px 0 10px 0;
        }
        .ei-comment {
            background: var(--ei-canvas);
            border: 1px solid var(--ei-border);
            border-left: 3px solid var(--ei-brand);
            border-radius: 8px;
            padding: 10px 12px;
            margin-bottom: 8px;
            font-size: 0.88rem;
        }

        /* Status Tracker Stepper */
        .ei-stepper {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 6px;
            padding: 14px 16px;
            background: var(--ei-card);
            border: 1px solid var(--ei-border);
            border-radius: 12px;
            margin: 10px 0 14px 0;
            flex-wrap: wrap;
        }
        .ei-step {
            display: flex;
            align-items: center;
            gap: 8px;
            font-family: var(--font-heading);
            font-size: 0.82rem;
            font-weight: 600;
        }
        .ei-step-dot {
            width: 24px;
            height: 24px;
            border-radius: 9999px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 0.74rem;
            font-weight: 700;
        }

        /* Apps & Guides Standalone Product Polish */
        .ei-apps-hero {
            background: linear-gradient(135deg, #ffffff 0%, #f0fdfa 58%, #f0f9ff 100%);
            border: 1px solid #cbd5e1;
            border-radius: 14px;
            padding: 20px 24px;
            margin-bottom: 16px;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
        }
        .ei-tool-icon {
            width: 38px;
            height: 38px;
            border-radius: 10px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-family: var(--font-heading);
            font-weight: 800;
            font-size: 0.9rem;
            letter-spacing: -0.02em;
            flex-shrink: 0;
        }
        .ei-host-pill {
            font-family: var(--font-mono);
            font-size: 0.7rem;
            color: #475569;
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            padding: 2px 7px;
            border-radius: 6px;
            display: inline-block;
        }
        .ei-step-card {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-left: 3px solid #0e9289;
            border-radius: 9px;
            padding: 12px 14px;
            margin-bottom: 10px;
        }
        .ei-step-num {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 22px;
            height: 22px;
            border-radius: 9999px;
            background: #0e9289;
            color: #ffffff;
            font-family: var(--font-heading);
            font-size: 0.72rem;
            font-weight: 700;
            margin-right: 8px;
        }
        .ei-dock-bar {
            background: #ffffff;
            border: 1px solid #99e2db;
            border-left: 4px solid #0e9289;
            border-radius: 10px;
            padding: 10px 14px;
            margin-bottom: 14px;
        }

        /* Compact Pin / Action Buttons in Directory */
        [class*="st-key-dir_pin_"] button,
        [class*="st-key-dir_man_"] button,
        [class*="st-key-dir_qv_"] button,
        [class*="st-key-dir_hlp_"] button {
            height: 32px !important;
            min-height: 32px !important;
            padding: 0 10px !important;
            font-size: 0.8rem !important;
            border-radius: 7px !important;
        }

        /* Responsive Mobile Polish */
        @media (max-width: 768px) {
            .main .block-container {
                padding-left: 0.75rem !important;
                padding-right: 0.75rem !important;
            }
            .ei-page-title {
                font-size: 1.25rem;
            }
        }
        </style>
        <div class="ei-top-accent"></div>
        """,
        unsafe_allow_html=True,
    )
