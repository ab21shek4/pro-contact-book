"""Custom CSS and HTML helper components for Pro Contact Book.

Applies a clean, modern blue-and-white theme with crisp cards, soft shadows,
responsive spacing, and a styled sidebar navigation menu.
"""

from __future__ import annotations

import html
import streamlit as st

# Category badge styling: (background_color, text_color, avatar_gradient)
CATEGORY_STYLES: dict[str, tuple[str, str, str]] = {
    "Work": ("#DBEAFE", "#1D4ED8", "linear-gradient(135deg, #2563EB, #1D4ED8)"),
    "Client": ("#E0E7FF", "#4338CA", "linear-gradient(135deg, #4F46E5, #3730A3)"),
    "Family": ("#DCFCE7", "#15803D", "linear-gradient(135deg, #059669, #047857)"),
    "Friends": ("#E0F2FE", "#0369A1", "linear-gradient(135deg, #0284C7, #0369A1)"),
    "Personal": ("#F1F5F9", "#334155", "linear-gradient(135deg, #3B82F6, #1E40AF)"),
    "Other": ("#FEF3C7", "#B45309", "linear-gradient(135deg, #64748B, #475569)"),
}


def get_initials(first_name: str, last_name: str) -> str:
    """Return up to two uppercase initials for a contact avatar."""
    first = first_name.strip()[:1]
    last = last_name.strip()[:1]
    initials = (first + last).upper()
    return initials or "?"


def category_badge_html(category: str) -> str:
    """Return an HTML pill badge for the given contact category."""
    bg, fg, _ = CATEGORY_STYLES.get(category, CATEGORY_STYLES["Other"])
    safe_cat = html.escape(category)
    return (
        f'<span class="pcb-badge" style="background:{bg};color:{fg};">'
        f"{safe_cat}</span>"
    )


def inject_custom_css() -> None:
    """Inject the Pro Contact Book blue-and-white CSS stylesheet."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

        /* Global typography and clean canvas */
        html, body, [class*="css"] {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }

        .stApp {
            background-color: #F4F7FC;
        }

        .block-container {
            padding-top: 2rem;
            padding-bottom: 3rem;
            max-width: 1220px;
        }

        /* Hide extra Streamlit chrome while preserving sidebar toggle */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        .stAppDeployButton {display: none !important;}
        header[data-testid="stHeader"] {
            background: rgba(244, 247, 252, 0.85);
            backdrop-filter: blur(8px);
        }

        /* Sidebar: deep royal blue gradient */
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0B2454 0%, #133B84 55%, #1D4ED8 100%);
            border-right: none;
        }
        section[data-testid="stSidebar"] * {
            color: #F8FAFC;
        }
        section[data-testid="stSidebar"] hr {
            border-color: rgba(255, 255, 255, 0.16);
            margin: 1rem 0;
        }

        /* Brand block in sidebar */
        .pcb-brand {
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 8px 4px 14px 4px;
            margin-bottom: 6px;
        }
        .pcb-brand-icon {
            width: 44px;
            height: 44px;
            border-radius: 12px;
            background: rgba(255, 255, 255, 0.18);
            border: 1px solid rgba(255, 255, 255, 0.28);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 20px;
            font-weight: 800;
            color: #FFFFFF;
            flex-shrink: 0;
        }
        .pcb-brand-title {
            font-size: 1.08rem;
            font-weight: 800;
            line-height: 1.2;
            color: #FFFFFF;
            letter-spacing: -0.02em;
        }
        .pcb-brand-sub {
            font-size: 0.72rem;
            color: rgba(226, 232, 240, 0.82);
            margin-top: 2px;
        }

        /* Sidebar radio styled as crisp navigation pills (Streamlit 1.68 React Aria + legacy fallback) */
        section[data-testid="stSidebar"] div[data-testid="stRadio"],
        section[data-testid="stSidebar"] div[data-testid="stElementContainer"]:has(div[data-testid="stRadio"]) {
            width: 100% !important;
            align-self: stretch !important;
        }
        section[data-testid="stSidebar"] div[role="radiogroup"] {
            display: flex !important;
            flex-direction: column;
            gap: 6px;
            width: 100% !important;
        }
        section[data-testid="stSidebar"] div[role="radiogroup"] > div {
            width: 100% !important;
        }
        section[data-testid="stSidebar"] div[role="radiogroup"] label[data-testid="stRadioOption"],
        section[data-testid="stSidebar"] div[role="radiogroup"] > label {
            display: flex !important;
            align-items: center;
            background: rgba(255, 255, 255, 0.08);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 10px;
            padding: 10px 14px !important;
            cursor: pointer;
            transition: all 0.18s ease;
            margin: 0 !important;
            width: 100% !important;
            box-sizing: border-box;
        }
        section[data-testid="stSidebar"] div[role="radiogroup"] label[data-testid="stRadioOption"]:hover,
        section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {
            background: rgba(255, 255, 255, 0.16);
        }
        /* Hide radio circle indicator in Streamlit 1.68 React Aria DOM without hiding text wrapper */
        section[data-testid="stSidebar"] div[role="radiogroup"] label[data-testid="stRadioOption"] > div > div:first-child {
            display: none !important;
        }
        section[data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-child:not(:has(p)) {
            display: none !important;
        }
        /* Selected pill highlight (modern React Aria data-selected / aria-checked + legacy :has(input:checked)) */
        section[data-testid="stSidebar"] div[role="radiogroup"] div[data-selected="true"] > label,
        section[data-testid="stSidebar"] div[role="radiogroup"] label[data-selected="true"],
        section[data-testid="stSidebar"] div[role="radiogroup"] label[aria-checked="true"],
        section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {
            background: #FFFFFF !important;
            border-color: #FFFFFF !important;
            box-shadow: 0 6px 18px rgba(8, 22, 54, 0.28) !important;
        }
        section[data-testid="stSidebar"] div[role="radiogroup"] div[data-selected="true"] > label *,
        section[data-testid="stSidebar"] div[role="radiogroup"] label[data-selected="true"] *,
        section[data-testid="stSidebar"] div[role="radiogroup"] label[aria-checked="true"] *,
        section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) p,
        section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) div {
            color: #133B84 !important;
            font-weight: 700 !important;
        }
        section[data-testid="stSidebar"] div[role="radiogroup"] label p {
            font-size: 0.92rem;
            font-weight: 500;
            margin: 0;
        }

        /* Ensure inline code pill in sidebar stays clearly readable */
        section[data-testid="stSidebar"] code {
            background: rgba(255, 255, 255, 0.16) !important;
            color: #FFFFFF !important;
            border: 1px solid rgba(255, 255, 255, 0.22);
            border-radius: 6px;
            padding: 1px 6px;
            font-size: 0.80rem;
        }

        /* Sidebar quick stat box */
        .pcb-side-stat {
            background: rgba(255, 255, 255, 0.10);
            border: 1px solid rgba(255, 255, 255, 0.16);
            border-radius: 12px;
            padding: 12px 14px;
            margin-top: 8px;
        }
        .pcb-side-stat-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 0.82rem;
            color: rgba(241, 245, 249, 0.88);
            padding: 3px 0;
        }
        .pcb-side-stat-val {
            font-weight: 700;
            color: #FFFFFF;
        }

        /* Sidebar buttons */
        section[data-testid="stSidebar"] .stButton > button {
            background: rgba(255, 255, 255, 0.14);
            border: 1px solid rgba(255, 255, 255, 0.28);
            color: #FFFFFF;
            border-radius: 10px;
            font-weight: 600;
            transition: all 0.18s ease;
        }
        section[data-testid="stSidebar"] .stButton > button:hover {
            background: #FFFFFF;
            color: #133B84;
            border-color: #FFFFFF;
        }

        /* Page header banner */
        .pcb-hero {
            background: linear-gradient(125deg, #0F2A5F 0%, #1D4ED8 60%, #3B82F6 100%);
            border-radius: 18px;
            padding: 26px 30px;
            color: #FFFFFF;
            box-shadow: 0 10px 28px rgba(29, 78, 216, 0.18);
            margin-bottom: 22px;
        }
        .pcb-hero-title {
            font-size: 1.75rem;
            font-weight: 800;
            letter-spacing: -0.025em;
            margin: 0 0 6px 0;
            color: #FFFFFF;
        }
        .pcb-hero-sub {
            font-size: 0.96rem;
            color: rgba(239, 246, 255, 0.90);
            margin: 0;
        }

        .pcb-page-title {
            font-size: 1.6rem;
            font-weight: 800;
            color: #0F172A;
            letter-spacing: -0.02em;
            margin: 0 0 4px 0;
        }
        .pcb-page-sub {
            font-size: 0.92rem;
            color: #64748B;
            margin: 0 0 18px 0;
        }

        /* KPI cards */
        .pcb-kpi {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 16px;
            padding: 20px 20px 18px 20px;
            box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
            position: relative;
            overflow: hidden;
            min-height: 148px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }
        .pcb-kpi::before {
            content: "";
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 4px;
            background: var(--kpi-accent, #2563EB);
        }
        .pcb-kpi-top {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 8px;
            margin-bottom: 10px;
        }
        .pcb-kpi-label {
            font-size: 0.78rem;
            font-weight: 700;
            color: #64748B;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            white-space: nowrap;
            min-width: 0;
        }
        .pcb-kpi-icon {
            width: 36px;
            height: 36px;
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 17px;
            background: var(--kpi-icon-bg, #EFF6FF);
            color: var(--kpi-accent, #2563EB);
            flex-shrink: 0;
        }
        .pcb-kpi-value {
            font-size: 2rem;
            font-weight: 800;
            color: #0F172A;
            line-height: 1.1;
            margin-bottom: 4px;
        }
        .pcb-kpi-note {
            font-size: 0.80rem;
            color: #64748B;
        }

        /* Crisp white bordered Streamlit containers and forms (used as cards) */
        div[data-testid="stVerticalBlockBorderWrapper"],
        div[data-testid="stForm"] {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0 !important;
            border-radius: 16px !important;
            box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
            padding: 18px 20px !important;
            transition: box-shadow 0.2s ease, border-color 0.2s ease;
        }
        div[data-testid="stVerticalBlockBorderWrapper"]:hover,
        div[data-testid="stForm"]:hover {
            border-color: #BFDBFE !important;
            box-shadow: 0 8px 24px rgba(37, 99, 235, 0.09);
        }

        /* Section headers inside white cards */
        .pcb-section-title {
            font-size: 1.05rem;
            font-weight: 700;
            color: #0F172A;
            margin: 0 0 12px 0;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        /* Contact card layout */
        .pcb-card-header {
            display: flex;
            align-items: center;
            gap: 13px;
            margin-bottom: 12px;
        }
        .pcb-avatar {
            width: 48px;
            height: 48px;
            border-radius: 14px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #FFFFFF;
            font-weight: 700;
            font-size: 1.02rem;
            letter-spacing: 0.02em;
            flex-shrink: 0;
            box-shadow: 0 4px 10px rgba(29, 78, 216, 0.18);
        }
        .pcb-avatar-lg {
            width: 72px;
            height: 72px;
            border-radius: 20px;
            font-size: 1.55rem;
        }
        .pcb-card-name {
            font-size: 1.06rem;
            font-weight: 700;
            color: #0F172A;
            line-height: 1.25;
            margin: 0;
        }
        .pcb-card-role {
            font-size: 0.83rem;
            color: #64748B;
            margin: 2px 0 0 0;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            max-width: 240px;
        }
        .pcb-badge {
            display: inline-block;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.02em;
        }
        .pcb-fav-pill {
            display: inline-block;
            padding: 3px 9px;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 700;
            background: #FEF3C7;
            color: #B45309;
            margin-left: 6px;
        }
        .pcb-meta-list {
            border-top: 1px solid #F1F5F9;
            margin-top: 10px;
            padding-top: 10px;
            margin-bottom: 12px;
        }
        .pcb-meta-item {
            font-size: 0.86rem;
            color: #334155;
            padding: 3px 0;
            display: flex;
            align-items: center;
            gap: 8px;
            word-break: break-word;
        }
        .pcb-meta-muted {
            color: #94A3B8;
            font-style: italic;
        }

        /* Compact list rows on dashboard */
        .pcb-mini-row {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            padding: 10px 4px;
            border-bottom: 1px solid #F1F5F9;
        }
        .pcb-mini-row:last-child {
            border-bottom: none;
        }
        .pcb-mini-left {
            display: flex;
            align-items: center;
            gap: 11px;
            min-width: 0;
        }
        .pcb-avatar-sm {
            width: 36px;
            height: 36px;
            border-radius: 10px;
            font-size: 0.82rem;
        }
        .pcb-mini-name {
            font-size: 0.90rem;
            font-weight: 600;
            color: #0F172A;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .pcb-mini-sub {
            font-size: 0.78rem;
            color: #64748B;
        }

        /* Detail view rows: clean balanced 2x2 grid */
        .pcb-detail-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 14px;
            margin-top: 14px;
        }
        .pcb-detail-box {
            background: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 12px 15px;
        }
        .pcb-detail-label {
            font-size: 0.72rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: #64748B;
            margin-bottom: 4px;
        }
        .pcb-detail-val {
            font-size: 0.92rem;
            font-weight: 500;
            color: #0F172A;
            word-break: break-word;
        }
        .pcb-detail-val a {
            color: #2563EB;
            text-decoration: none;
            font-weight: 600;
        }
        .pcb-detail-val a:hover {
            text-decoration: underline;
        }

        /* Buttons inside main workspace */
        .stButton > button {
            border-radius: 10px;
            font-weight: 600;
            font-size: 0.84rem;
            transition: all 0.16s ease;
        }
        .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #2563EB, #1D4ED8);
            border: none;
            color: #FFFFFF;
            box-shadow: 0 4px 12px rgba(37, 99, 235, 0.25);
        }
        .stButton > button[kind="primary"]:hover {
            background: linear-gradient(135deg, #1D4ED8, #1E40AF);
            box-shadow: 0 6px 16px rgba(29, 78, 216, 0.34);
        }
        .stButton > button[kind="secondary"] {
            background-color: #FFFFFF;
            border: 1px solid #CBD5E1;
            color: #1E293B;
        }
        .stButton > button[kind="secondary"]:hover {
            border-color: #2563EB;
            color: #1D4ED8;
            background-color: #EFF6FF;
        }

        /* Inputs */
        .stTextInput input, .stTextArea textarea, div[data-baseweb="select"] > div {
            border-radius: 10px !important;
            border-color: #CBD5E1 !important;
            background-color: #FFFFFF !important;
        }
        .stTextInput input:focus, .stTextArea textarea:focus {
            border-color: #2563EB !important;
            box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.15) !important;
        }

        /* Empty state box */
        .pcb-empty {
            background: #FFFFFF;
            border: 1.5px dashed #CBD5E1;
            border-radius: 16px;
            padding: 40px 24px;
            text-align: center;
            color: #475569;
            margin: 12px 0;
        }
        .pcb-empty-icon {
            font-size: 2.3rem;
            margin-bottom: 8px;
        }
        .pcb-empty-title {
            font-size: 1.1rem;
            font-weight: 700;
            color: #0F172A;
            margin-bottom: 4px;
        }

        /* Login screen branding */
        .pcb-login-brand {
            text-align: center;
            margin-bottom: 22px;
        }
        .pcb-login-icon {
            width: 58px;
            height: 58px;
            border-radius: 16px;
            background: linear-gradient(135deg, #0F2A5F 0%, #1D4ED8 100%);
            color: #FFFFFF;
            font-size: 1.4rem;
            font-weight: 800;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 10px 24px rgba(29, 78, 216, 0.25);
            margin-bottom: 12px;
        }
        .pcb-login-title {
            font-size: 1.7rem;
            font-weight: 800;
            color: #0F172A;
            letter-spacing: -0.025em;
            line-height: 1.2;
        }
        .pcb-login-sub {
            font-size: 0.92rem;
            color: #64748B;
            margin-top: 4px;
        }

        /* Responsive adjustments for smaller screens */
        @media (max-width: 1120px) {
            .pcb-kpi-label {
                white-space: normal;
                line-height: 1.25;
            }
        }
        @media (max-width: 768px) {
            .block-container {
                padding-left: 1rem;
                padding-right: 1rem;
                padding-top: 1.25rem;
            }
            .pcb-hero {
                padding: 20px;
            }
            .pcb-hero-title {
                font-size: 1.38rem;
            }
            .pcb-kpi-value {
                font-size: 1.65rem;
            }
            .pcb-card-role {
                max-width: 170px;
            }
            .pcb-detail-grid {
                grid-template-columns: 1fr;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str) -> None:
    """Render a consistent modern page title and subtitle."""
    st.markdown(
        f"""
        <div class="pcb-page-title">{html.escape(title)}</div>
        <div class="pcb-page-sub">{html.escape(subtitle)}</div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str | int,
    note: str,
    icon: str,
    accent: str = "#2563EB",
    icon_bg: str = "#EFF6FF",
) -> None:
    """Render a styled KPI metric card."""
    st.markdown(
        f"""
        <div class="pcb-kpi" style="--kpi-accent:{accent};--kpi-icon-bg:{icon_bg};">
            <div class="pcb-kpi-top">
                <span class="pcb-kpi-label">{html.escape(label)}</span>
                <span class="pcb-kpi-icon">{icon}</span>
            </div>
            <div>
                <div class="pcb-kpi-value">{html.escape(str(value))}</div>
                <div class="pcb-kpi-note">{html.escape(note)}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
