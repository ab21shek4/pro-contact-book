"""Main entry point for Pro Contact Book.

Cloud-ready Streamlit app backed by a persistent PostgreSQL database
(`DATABASE_URL`) and protected by a private login screen.

Run locally with:
    streamlit run app.py
"""

from __future__ import annotations

import streamlit as st

from auth import get_current_user, is_logged_in, logout, render_login_page
from database import (
    get_dashboard_stats,
    init_db,
    is_database_configured,
    load_sample_contacts,
)
from styles import inject_custom_css
from views.contact_form import render_contact_form
from views.contacts import render_contacts_page
from views.dashboard import render_dashboard

# Sidebar navigation items
NAV_PAGES = ["Dashboard", "All Contacts", "Favourites", "Add Contact"]


def _init_session_state() -> None:
    """Set default navigation state on first load."""
    if "active_page" not in st.session_state:
        st.session_state["active_page"] = "Dashboard"
    if "selected_detail_id" not in st.session_state:
        st.session_state["selected_detail_id"] = None
    if "edit_contact_id" not in st.session_state:
        st.session_state["edit_contact_id"] = None


def navigate_to(
    page: str,
    detail_id: int | None = None,
    edit_id: int | None = None,
) -> None:
    """Navigate cleanly between pages and trigger a Streamlit rerun."""
    st.session_state["active_page"] = page
    st.session_state["selected_detail_id"] = detail_id
    st.session_state["edit_contact_id"] = edit_id
    st.session_state.pop("confirm_delete_id", None)
    st.rerun()


def _on_sidebar_nav_change() -> None:
    """Sync active page when the user clicks a sidebar navigation item."""
    chosen = st.session_state["sidebar_nav_radio"]
    st.session_state["active_page"] = chosen
    st.session_state["selected_detail_id"] = None
    st.session_state["edit_contact_id"] = None
    st.session_state.pop("confirm_delete_id", None)


def _render_db_setup_screen(error_message: str | None = None) -> None:
    """Display a friendly setup guide when the cloud database is missing or unreachable."""
    st.markdown(
        """
        <div class="pcb-login-brand">
            <div class="pcb-login-icon">PC</div>
            <div class="pcb-login-title">Pro Contact Book</div>
            <div class="pcb-login-sub">Cloud database connection required</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.container(border=True):
        if error_message:
            st.error(f"Could not connect to PostgreSQL: {error_message}")
        else:
            st.warning(
                "No cloud PostgreSQL `DATABASE_URL` was found. To keep your contacts "
                "safe and persistent online, add your Neon or Supabase connection string "
                "to **Streamlit Secrets**."
            )
            st.code(
                'DATABASE_URL = "postgresql://USER:PASSWORD@HOST:5432/DATABASE?sslmode=require"',
                language="toml",
            )
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Retry Connection", type="primary", width="stretch"):
                st.session_state.pop("db_initialized", None)
                st.rerun()
        with c2:
            if st.button("Sign Out", width="stretch"):
                logout()


def main() -> None:
    """Configure page, enforce login, connect to PostgreSQL, and render active view."""
    st.set_page_config(
        page_title="Pro Contact Book",
        page_icon="📇",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    _init_session_state()
    inject_custom_css()

    # Gate the entire app behind private login protection.
    if not is_logged_in():
        render_login_page()
        return

    # Require a persistent cloud PostgreSQL connection (no silent ephemeral fallback).
    if not is_database_configured():
        _render_db_setup_screen()
        return

    # Ensure database tables exist once per session.
    if not st.session_state.get("db_initialized"):
        try:
            init_db()
            st.session_state["db_initialized"] = True
        except Exception as exc:
            _render_db_setup_screen(error_message=str(exc))
            return

    # Keep sidebar radio highlighted on the matching section (Edit maps to All Contacts).
    current_page = st.session_state["active_page"]
    radio_page = current_page if current_page in NAV_PAGES else "All Contacts"
    st.session_state["sidebar_nav_radio"] = radio_page

    try:
        stats = get_dashboard_stats()
    except Exception as exc:
        _render_db_setup_screen(error_message=str(exc))
        return

    user_name = get_current_user()

    with st.sidebar:
        st.markdown(
            """
            <div class="pcb-brand">
                <div class="pcb-brand-icon">PC</div>
                <div>
                    <div class="pcb-brand-title">Pro Contact Book</div>
                    <div class="pcb-brand-sub">Cloud Directory</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("---")

        st.radio(
            "Navigation",
            options=NAV_PAGES,
            key="sidebar_nav_radio",
            on_change=_on_sidebar_nav_change,
            label_visibility="collapsed",
        )

        st.markdown("---")
        st.markdown(
            f"""
            <div class="pcb-side-stat">
                <div class="pcb-side-stat-row">
                    <span>Total Contacts</span>
                    <span class="pcb-side-stat-val">{stats['total']}</span>
                </div>
                <div class="pcb-side-stat-row">
                    <span>Favourites</span>
                    <span class="pcb-side-stat-val">{stats['favourites']}</span>
                </div>
                <div class="pcb-side-stat-row">
                    <span>Categories</span>
                    <span class="pcb-side-stat-val">{stats['categories_active']}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.write("")
        if st.button("Load Sample Contacts", width="stretch"):
            added = load_sample_contacts()
            if added:
                st.success(f"Added {added} sample contact(s).")
                st.rerun()
            else:
                st.info("All sample contacts are already present.")

        st.markdown("---")
        st.caption(f"Signed in as `{user_name}`")
        st.caption("Storage: `PostgreSQL`")
        if st.button("Sign Out", width="stretch"):
            logout()

    # Show any one-time confirmation banner from the previous action.
    flash = st.session_state.pop("flash_message", None)
    if flash:
        st.success(flash)

    # Route to the active view.
    if current_page == "Dashboard":
        render_dashboard(navigate_to)
    elif current_page == "All Contacts":
        render_contacts_page(
            navigate_to,
            favourites_only=False,
            detail_id=st.session_state.get("selected_detail_id"),
        )
    elif current_page == "Favourites":
        render_contacts_page(
            navigate_to,
            favourites_only=True,
            detail_id=st.session_state.get("selected_detail_id"),
        )
    elif current_page == "Add Contact":
        render_contact_form(navigate_to, edit_id=None)
    elif current_page == "Edit Contact":
        render_contact_form(
            navigate_to,
            edit_id=st.session_state.get("edit_contact_id"),
        )
    else:
        render_dashboard(navigate_to)


if __name__ == "__main__":
    main()
