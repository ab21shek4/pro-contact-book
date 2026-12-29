"""Dashboard view showing KPIs, category chart, favourites, and recent contacts."""

from __future__ import annotations

import html
from typing import Callable

import altair as alt
import pandas as pd
import streamlit as st

from database import get_dashboard_stats
from styles import CATEGORY_STYLES, category_badge_html, get_initials, render_kpi_card


def _mini_contact_row_html(contact: dict) -> str:
    """Build safe HTML for a compact contact row used on the dashboard."""
    full_name = f"{contact['first_name']} {contact['last_name']}".strip()
    initials = get_initials(contact["first_name"], contact["last_name"])
    _, _, avatar_bg = CATEGORY_STYLES.get(contact["category"], CATEGORY_STYLES["Other"])
    sub_parts = [p for p in [contact.get("company"), contact.get("phone")] if p]
    subtitle = " · ".join(sub_parts)
    star = " ⭐" if contact.get("is_favourite") else ""

    return f"""
    <div class="pcb-mini-row">
        <div class="pcb-mini-left">
            <div class="pcb-avatar pcb-avatar-sm" style="background:{avatar_bg};">
                {html.escape(initials)}
            </div>
            <div style="min-width:0;">
                <div class="pcb-mini-name">{html.escape(full_name)}{star}</div>
                <div class="pcb-mini-sub">{html.escape(subtitle)}</div>
            </div>
        </div>
        <div>{category_badge_html(contact['category'])}</div>
    </div>
    """


def render_dashboard(navigate_to: Callable[..., None]) -> None:
    """Render the Pro Contact Book overview dashboard."""
    stats = get_dashboard_stats()
    total = stats["total"]
    favourites = stats["favourites"]
    with_email = stats["with_email"]
    active_categories = stats["categories_active"]

    # Welcome hero banner
    st.markdown(
        """
        <div class="pcb-hero">
            <div class="pcb-hero-title">Welcome to Pro Contact Book</div>
            <p class="pcb-hero-sub">
                Organize your personal, work, and client connections in one fast, private cloud workspace.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Quick actions row
    qa_col1, qa_col2, qa_col3, qa_spacer = st.columns([1.2, 1.2, 1.2, 3.0])
    with qa_col1:
        if st.button("＋ Add Contact", type="primary", width="stretch"):
            navigate_to("Add Contact")
    with qa_col2:
        if st.button("👥 Browse All", width="stretch"):
            navigate_to("All Contacts")
    with qa_col3:
        if st.button("⭐ Favourites", width="stretch"):
            navigate_to("Favourites")

    st.write("")

    # KPI Metric Cards
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card(
            label="Total Contacts",
            value=total,
            note="Saved in cloud database",
            icon="👥",
            accent="#2563EB",
            icon_bg="#EFF6FF",
        )
    with c2:
        fav_pct = f"{round((favourites / total) * 100)}% of total" if total else "No contacts yet"
        render_kpi_card(
            label="Favourites",
            value=favourites,
            note=fav_pct,
            icon="⭐",
            accent="#D97706",
            icon_bg="#FEF3C7",
        )
    with c3:
        email_pct = (
            f"{round((with_email / total) * 100)}% reachable by email"
            if total
            else "Add an email anytime"
        )
        render_kpi_card(
            label="With Email",
            value=with_email,
            note=email_pct,
            icon="✉️",
            accent="#0284C7",
            icon_bg="#E0F2FE",
        )
    with c4:
        render_kpi_card(
            label="Categories",
            value=active_categories,
            note="Across 6 standard groups",
            icon="🏷️",
            accent="#4F46E5",
            icon_bg="#E0E7FF",
        )

    st.write("")

    # Middle row: Category chart + Quick Favourites
    left_col, right_col = st.columns([1.35, 1.0])

    with left_col:
        with st.container(border=True):
            st.markdown(
                '<div class="pcb-section-title">📊 Contacts by Category</div>',
                unsafe_allow_html=True,
            )
            breakdown = stats["category_breakdown"]
            if breakdown:
                df_cat = pd.DataFrame(breakdown)
                max_count = int(df_cat["Contacts"].max()) if not df_cat.empty else 1
                chart = (
                    alt.Chart(df_cat)
                    .mark_bar(cornerRadiusTopLeft=8, cornerRadiusTopRight=8, size=40)
                    .encode(
                        x=alt.X(
                            "Category:N",
                            sort="-y",
                            title=None,
                            axis=alt.Axis(labelAngle=0, labelFontSize=12, labelColor="#334155"),
                        ),
                        y=alt.Y(
                            "Contacts:Q",
                            title="Contacts",
                            scale=alt.Scale(domain=[0, max_count + 1]),
                            axis=alt.Axis(tickMinStep=1, gridColor="#E2E8F0", labelColor="#64748B"),
                        ),
                        color=alt.Color(
                            "Category:N",
                            legend=None,
                            scale=alt.Scale(
                                domain=["Work", "Client", "Family", "Friends", "Personal", "Other"],
                                range=["#2563EB", "#4F46E5", "#059669", "#0284C7", "#3B82F6", "#64748B"],
                            ),
                        ),
                        tooltip=["Category", "Contacts"],
                    )
                    .properties(height=320)
                    .configure_view(strokeWidth=0)
                )
                st.altair_chart(chart, width="stretch")
            else:
                st.info("Add your first contact to see category analytics here.")

    with right_col:
        with st.container(border=True):
            st.markdown(
                '<div class="pcb-section-title">⭐ Favourite Contacts</div>',
                unsafe_allow_html=True,
            )
            favs = stats["top_favourites"]
            if favs:
                rows_html = "".join(_mini_contact_row_html(c) for c in favs)
                st.markdown(rows_html, unsafe_allow_html=True)
                st.write("")
                if st.button("Manage Favourites →", key="dash_fav_btn", width="stretch"):
                    navigate_to("Favourites")
            else:
                st.info("Star your important contacts to pin them here for quick access.")

    st.write("")

    # Recent activity card
    with st.container(border=True):
        st.markdown(
            '<div class="pcb-section-title">🕒 Recently Updated Contacts</div>',
            unsafe_allow_html=True,
        )
        recent = stats["recent_contacts"]
        if recent:
            for contact in recent:
                rc1, rc2 = st.columns([5.2, 1.0])
                with rc1:
                    st.markdown(_mini_contact_row_html(contact), unsafe_allow_html=True)
                with rc2:
                    st.write("")
                    if st.button(
                        "View",
                        key=f"dash_view_{contact['id']}",
                        width="stretch",
                    ):
                        navigate_to("All Contacts", detail_id=contact["id"])
        else:
            st.info("No contacts yet. Click 'Add Contact' above to create your first entry.")
