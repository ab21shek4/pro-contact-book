"""Contacts list, search/filter, detail view, and favourites view."""

from __future__ import annotations

import html
from typing import Callable

import pandas as pd
import streamlit as st

from database import (
    CATEGORIES,
    delete_contact,
    get_all_contacts,
    get_contact_by_id,
    toggle_favourite,
)
from styles import CATEGORY_STYLES, category_badge_html, get_initials, render_page_header


SORT_LABELS: dict[str, str] = {
    "Name (A → Z)": "name_asc",
    "Name (Z → A)": "name_desc",
    "Favourites First": "favourites",
    "Newest Added": "newest",
    "Recently Updated": "updated",
}


def _render_detail_view(contact_id: int, navigate_to: Callable[..., None], return_page: str) -> None:
    """Render a full profile view for one contact with Edit, Favourite, and Delete actions."""
    contact = get_contact_by_id(contact_id)
    if contact is None:
        st.warning("This contact is no longer available.")
        if st.button("← Back"):
            navigate_to(return_page)
        return

    top1, _ = st.columns([1.4, 5.0])
    with top1:
        if st.button(f"← Back to {return_page}", width="stretch"):
            navigate_to(return_page)

    full_name = f"{contact['first_name']} {contact['last_name']}".strip()
    initials = get_initials(contact["first_name"], contact["last_name"])
    _, _, avatar_bg = CATEGORY_STYLES.get(contact["category"], CATEGORY_STYLES["Other"])
    role_line = " · ".join(p for p in [contact.get("job_title"), contact.get("company")] if p)
    fav_badge = '<span class="pcb-fav-pill">★ Favourite</span>' if contact["is_favourite"] else ""

    safe_email = html.escape(contact["email"]) if contact.get("email") else ""
    safe_phone = html.escape(contact["phone"]) if contact.get("phone") else ""
    safe_website = html.escape(contact["website"]) if contact.get("website") else ""

    phone_html = (
        f'<a href="tel:{safe_phone}">{safe_phone}</a>'
        if safe_phone
        else '<span class="pcb-meta-muted">Not provided</span>'
    )
    email_html = (
        f'<a href="mailto:{safe_email}">{safe_email}</a>'
        if safe_email
        else '<span class="pcb-meta-muted">Not provided</span>'
    )
    website_html = (
        f'<a href="{safe_website}" target="_blank" rel="noopener noreferrer">{safe_website}</a>'
        if safe_website
        else '<span class="pcb-meta-muted">Not provided</span>'
    )
    address_html = (
        html.escape(contact["address"])
        if contact.get("address")
        else '<span class="pcb-meta-muted">Not provided</span>'
    )
    notes_html = (
        html.escape(contact["notes"]).replace("\n", "<br>")
        if contact.get("notes")
        else '<span class="pcb-meta-muted">No notes added yet.</span>'
    )

    with st.container(border=True):
        st.markdown(
            f"""
            <div style="display:flex;align-items:center;gap:18px;flex-wrap:wrap;margin-bottom:14px;">
                <div class="pcb-avatar pcb-avatar-lg" style="background:{avatar_bg};">
                    {html.escape(initials)}
                </div>
                <div style="flex:1;min-width:200px;">
                    <div style="font-size:1.55rem;font-weight:800;color:#0F172A;line-height:1.2;">
                        {html.escape(full_name)}
                    </div>
                    <div style="font-size:0.95rem;color:#64748B;margin:4px 0 8px 0;">
                        {html.escape(role_line) if role_line else "Personal Contact"}
                    </div>
                    {category_badge_html(contact["category"])}{fav_badge}
                </div>
            </div>

            <div class="pcb-detail-grid">
                <div class="pcb-detail-box">
                    <div class="pcb-detail-label">📞 Phone Number</div>
                    <div class="pcb-detail-val">{phone_html}</div>
                </div>
                <div class="pcb-detail-box">
                    <div class="pcb-detail-label">✉️ Email Address</div>
                    <div class="pcb-detail-val">{email_html}</div>
                </div>
                <div class="pcb-detail-box">
                    <div class="pcb-detail-label">🌐 Website</div>
                    <div class="pcb-detail-val">{website_html}</div>
                </div>
                <div class="pcb-detail-box">
                    <div class="pcb-detail-label">📍 Address</div>
                    <div class="pcb-detail-val">{address_html}</div>
                </div>
            </div>

            <div class="pcb-detail-box" style="margin-top:14px;">
                <div class="pcb-detail-label">📝 Notes</div>
                <div class="pcb-detail-val">{notes_html}</div>
            </div>

            <div style="font-size:0.78rem;color:#94A3B8;margin-top:14px;">
                Created: {html.escape(contact["created_at"])} &nbsp;·&nbsp; Last updated: {html.escape(contact["updated_at"])}
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.write("")
        a1, a2, a3, a_sp = st.columns([1.2, 1.4, 1.2, 2.5])
        with a1:
            if st.button("✏️ Edit Contact", type="primary", width="stretch"):
                navigate_to("Edit Contact", edit_id=contact_id)
        with a2:
            fav_label = "☆ Remove Favourite" if contact["is_favourite"] else "⭐ Add Favourite"
            if st.button(fav_label, width="stretch"):
                new_state = toggle_favourite(contact_id)
                msg = "Added to favourites." if new_state else "Removed from favourites."
                st.session_state["flash_message"] = msg
                st.rerun()
        with a3:
            if st.button("🗑️ Delete", width="stretch"):
                st.session_state["confirm_delete_id"] = contact_id

        # Safe 2-step delete confirmation banner
        if st.session_state.get("confirm_delete_id") == contact_id:
            st.warning(f"Are you sure you want to permanently delete **{full_name}**?")
            dc1, dc2, _ = st.columns([1.2, 1.0, 3.5])
            with dc1:
                if st.button("Confirm Delete", type="primary", key=f"confirm_del_{contact_id}"):
                    delete_contact(contact_id)
                    st.session_state.pop("confirm_delete_id", None)
                    st.session_state["flash_message"] = f"Deleted **{full_name}**."
                    navigate_to(return_page)
            with dc2:
                if st.button("Cancel", key=f"cancel_del_{contact_id}"):
                    st.session_state.pop("confirm_delete_id", None)
                    st.rerun()


def _render_contact_card(
    contact: dict,
    navigate_to: Callable[..., None],
    page_name: str,
) -> None:
    """Render a single styled contact card with quick actions."""
    cid = contact["id"]
    full_name = f"{contact['first_name']} {contact['last_name']}".strip()
    initials = get_initials(contact["first_name"], contact["last_name"])
    _, _, avatar_bg = CATEGORY_STYLES.get(contact["category"], CATEGORY_STYLES["Other"])
    role_line = " · ".join(p for p in [contact.get("job_title"), contact.get("company")] if p)
    role_html = html.escape(role_line) if role_line else "No organization listed"
    email_html = (
        html.escape(contact["email"])
        if contact.get("email")
        else '<span class="pcb-meta-muted">No email</span>'
    )
    address_html = (
        html.escape(contact["address"])
        if contact.get("address")
        else '<span class="pcb-meta-muted">No address</span>'
    )
    fav_badge = '<span class="pcb-fav-pill">★</span>' if contact["is_favourite"] else ""

    with st.container(border=True):
        st.markdown(
            f"""
            <div class="pcb-card-header">
                <div class="pcb-avatar" style="background:{avatar_bg};">
                    {html.escape(initials)}
                </div>
                <div style="min-width:0;flex:1;">
                    <div class="pcb-card-name">{html.escape(full_name)}</div>
                    <div class="pcb-card-role" title="{html.escape(role_line)}">{role_html}</div>
                </div>
                <div style="flex-shrink:0;">
                    {category_badge_html(contact["category"])}{fav_badge}
                </div>
            </div>
            <div class="pcb-meta-list">
                <div class="pcb-meta-item">📞 <span>{html.escape(contact["phone"])}</span></div>
                <div class="pcb-meta-item">✉️ <span>{email_html}</span></div>
                <div class="pcb-meta-item">📍 <span>{address_html}</span></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        b1, b2, b3, b4 = st.columns([1.1, 1.0, 0.72, 0.72])
        with b1:
            if st.button("View", key=f"view_{page_name}_{cid}", width="stretch"):
                navigate_to(page_name, detail_id=cid)
        with b2:
            if st.button("Edit", key=f"edit_{page_name}_{cid}", width="stretch"):
                navigate_to("Edit Contact", edit_id=cid)
        with b3:
            star_icon = "⭐" if contact["is_favourite"] else "☆"
            if st.button(
                star_icon,
                key=f"fav_{page_name}_{cid}",
                help="Toggle favourite",
                width="stretch",
            ):
                toggle_favourite(cid)
                st.rerun()
        with b4:
            if st.button(
                "🗑️",
                key=f"del_{page_name}_{cid}",
                help="Delete contact",
                width="stretch",
            ):
                st.session_state["confirm_delete_id"] = cid

        if st.session_state.get("confirm_delete_id") == cid:
            st.warning(f"Delete **{full_name}**?")
            c_yes, c_no = st.columns(2)
            with c_yes:
                if st.button(
                    "Yes, Delete",
                    type="primary",
                    key=f"card_confirm_{page_name}_{cid}",
                    width="stretch",
                ):
                    delete_contact(cid)
                    st.session_state.pop("confirm_delete_id", None)
                    st.session_state["flash_message"] = f"Deleted **{full_name}**."
                    st.rerun()
            with c_no:
                if st.button(
                    "Cancel",
                    key=f"card_cancel_{page_name}_{cid}",
                    width="stretch",
                ):
                    st.session_state.pop("confirm_delete_id", None)
                    st.rerun()


def render_contacts_page(
    navigate_to: Callable[..., None],
    favourites_only: bool = False,
    detail_id: int | None = None,
) -> None:
    """Render either the All Contacts page or the Favourites page."""
    page_name = "Favourites" if favourites_only else "All Contacts"

    # If a specific contact is selected, show its full detail view
    if detail_id is not None:
        _render_detail_view(detail_id, navigate_to, page_name)
        return

    if favourites_only:
        render_page_header(
            "Favourite Contacts",
            "Quick access to your starred family, friends, teammates, and top clients.",
        )
    else:
        render_page_header(
            "All Contacts",
            "Search, filter by category, switch between cards and table view, or export to CSV.",
        )

    # Search and filter toolbar inside a crisp white card
    with st.container(border=True):
        f1, f2, f3, f4 = st.columns([2.3, 1.15, 1.2, 0.95])
        with f1:
            search_query = st.text_input(
                "Search contacts",
                placeholder="Search by name, phone, email, company, or notes...",
                label_visibility="collapsed",
                key=f"search_{page_name}",
            )
        with f2:
            category_filter = st.selectbox(
                "Category",
                options=["All"] + CATEGORIES,
                label_visibility="collapsed",
                key=f"cat_{page_name}",
            )
        with f3:
            sort_label = st.selectbox(
                "Sort by",
                options=list(SORT_LABELS.keys()),
                label_visibility="collapsed",
                key=f"sort_{page_name}",
            )
        with f4:
            view_mode = st.selectbox(
                "Layout",
                options=["Cards", "Table"],
                label_visibility="collapsed",
                key=f"viewmode_{page_name}",
            )

    contacts = get_all_contacts(
        search=search_query,
        category=category_filter,
        favourites_only=favourites_only,
        sort_by=SORT_LABELS[sort_label],
    )

    # Result count + action buttons
    bar_l, bar_m, bar_r = st.columns([3.5, 1.2, 1.1])
    with bar_l:
        noun = "contact" if len(contacts) == 1 else "contacts"
        st.markdown(
            f'<div style="color:#475569;font-size:0.9rem;padding-top:8px;">'
            f"Showing <strong>{len(contacts)}</strong> {noun}</div>",
            unsafe_allow_html=True,
        )
    with bar_m:
        if contacts:
            export_df = pd.DataFrame(contacts).drop(columns=["id"], errors="ignore")
            csv_bytes = export_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="⬇ Export CSV",
                data=csv_bytes,
                file_name="pro_contact_book.csv",
                mime="text/csv",
                width="stretch",
            )
    with bar_r:
        if st.button("＋ Add New", type="primary", width="stretch"):
            navigate_to("Add Contact")

    st.write("")

    if not contacts:
        icon = "⭐" if favourites_only else "🔍"
        title = "No favourite contacts found" if favourites_only else "No contacts match your filters"
        hint = (
            "Click the star button on any contact to pin it here."
            if favourites_only and not search_query and category_filter == "All"
            else "Try clearing your search text, switching category to All, or add a new contact."
        )
        st.markdown(
            f"""
            <div class="pcb-empty">
                <div class="pcb-empty-icon">{icon}</div>
                <div class="pcb-empty-title">{html.escape(title)}</div>
                <div>{html.escape(hint)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    if view_mode == "Table":
        table_rows = [
            {
                "ID": c["id"],
                "Fav": "⭐" if c["is_favourite"] else "",
                "Name": f"{c['first_name']} {c['last_name']}".strip(),
                "Category": c["category"],
                "Phone": c["phone"],
                "Email": c["email"] or "—",
                "Company": c["company"] or "—",
                "Role": c["job_title"] or "—",
            }
            for c in contacts
        ]
        st.dataframe(
            pd.DataFrame(table_rows),
            hide_index=True,
            width="stretch",
        )
        st.caption("Tip: Open any contact's full profile or edit it below:")
        pick_options = {
            f"{c['first_name']} {c['last_name']} ({c['phone']})": c["id"] for c in contacts
        }
        p1, p2, p3 = st.columns([3.0, 1.0, 1.0])
        with p1:
            selected_label = st.selectbox(
                "Select contact",
                options=list(pick_options.keys()),
                label_visibility="collapsed",
            )
        selected_id = pick_options[selected_label]
        with p2:
            if st.button("View Details", width="stretch"):
                navigate_to(page_name, detail_id=selected_id)
        with p3:
            if st.button("Edit", type="primary", width="stretch"):
                navigate_to("Edit Contact", edit_id=selected_id)
        return

    # Responsive 2-column card grid
    for i in range(0, len(contacts), 2):
        cols = st.columns(2)
        for col_idx, contact in enumerate(contacts[i : i + 2]):
            with cols[col_idx]:
                _render_contact_card(contact, navigate_to, page_name)
