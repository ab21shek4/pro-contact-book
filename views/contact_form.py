"""Add / Edit contact form view with input validation and duplicate alerts."""

from __future__ import annotations

from typing import Callable

import streamlit as st

from database import CATEGORIES, add_contact, find_duplicates, get_contact_by_id, update_contact
from styles import render_page_header
from validators import validate_contact


def render_contact_form(
    navigate_to: Callable[..., None],
    edit_id: int | None = None,
) -> None:
    """Render a clean form to create a new contact or edit an existing one."""
    is_edit = edit_id is not None
    existing = get_contact_by_id(edit_id) if is_edit else None

    if is_edit and existing is None:
        st.error("That contact could not be found. It may have been deleted.")
        if st.button("← Back to All Contacts"):
            navigate_to("All Contacts")
        return

    if is_edit:
        full_name = f"{existing['first_name']} {existing['last_name']}".strip()
        render_page_header(
            f"Edit Contact · {full_name}",
            "Update contact information below. Changes are saved straight to your cloud database.",
        )
    else:
        render_page_header(
            "Add New Contact",
            "Fill in the details below to save a new person to your contact book.",
        )

    # Pre-fill defaults for edit mode
    default_first = existing["first_name"] if existing else ""
    default_last = existing["last_name"] if existing else ""
    default_phone = existing["phone"] if existing else ""
    default_email = existing["email"] if existing else ""
    default_company = existing["company"] if existing else ""
    default_title = existing["job_title"] if existing else ""
    default_category = existing["category"] if existing else "Work"
    default_address = existing["address"] if existing else ""
    default_website = existing["website"] if existing else ""
    default_notes = existing["notes"] if existing else ""
    default_fav = bool(existing["is_favourite"]) if existing else False

    cat_index = CATEGORIES.index(default_category) if default_category in CATEGORIES else 0

    with st.form(key=f"contact_form_{edit_id or 'new'}", clear_on_submit=False, border=True):
        st.markdown(
            '<div class="pcb-section-title">👤 Basic Information</div>',
            unsafe_allow_html=True,
        )
        r1c1, r1c2 = st.columns(2)
        with r1c1:
            first_name = st.text_input(
                "First Name *",
                value=default_first,
                placeholder="e.g. Aarav",
                max_chars=60,
            )
        with r1c2:
            last_name = st.text_input(
                "Last Name",
                value=default_last,
                placeholder="e.g. Mehta",
                max_chars=60,
            )

        r2c1, r2c2 = st.columns(2)
        with r2c1:
            phone = st.text_input(
                "Phone Number *",
                value=default_phone,
                placeholder="e.g. +91 98201 44510",
                max_chars=25,
            )
        with r2c2:
            email = st.text_input(
                "Email Address",
                value=default_email,
                placeholder="e.g. aarav@company.com",
                max_chars=120,
            )

        st.markdown(
            '<div class="pcb-section-title" style="margin-top:10px;">💼 Organization & Category</div>',
            unsafe_allow_html=True,
        )
        r3c1, r3c2, r3c3 = st.columns([1.15, 1.15, 1.0])
        with r3c1:
            company = st.text_input(
                "Company",
                value=default_company,
                placeholder="e.g. CloudWorks India",
                max_chars=100,
            )
        with r3c2:
            job_title = st.text_input(
                "Job Title / Role",
                value=default_title,
                placeholder="e.g. Manager",
                max_chars=100,
            )
        with r3c3:
            category = st.selectbox("Category *", options=CATEGORIES, index=cat_index)

        st.markdown(
            '<div class="pcb-section-title" style="margin-top:10px;">📍 Additional Details</div>',
            unsafe_allow_html=True,
        )
        r4c1, r4c2 = st.columns(2)
        with r4c1:
            address = st.text_input(
                "Address",
                value=default_address,
                placeholder="Street, City, State",
                max_chars=250,
            )
        with r4c2:
            website = st.text_input(
                "Website",
                value=default_website,
                placeholder="e.g. https://example.com",
                max_chars=200,
            )

        notes = st.text_area(
            "Notes",
            value=default_notes,
            placeholder="Add helpful context, reminders, or meeting notes...",
            height=100,
            max_chars=1000,
        )

        is_favourite = st.checkbox(
            "⭐ Mark as Favourite contact",
            value=default_fav,
        )

        st.caption(r"\* Required fields. Phone numbers should contain 7 to 15 digits.")

        btn1, btn2, spacer = st.columns([1.3, 1.1, 3.0])
        with btn1:
            submitted = st.form_submit_button(
                "Save Changes" if is_edit else "＋ Add Contact",
                type="primary",
                width="stretch",
            )
        with btn2:
            cancelled = st.form_submit_button(
                "Cancel",
                width="stretch",
            )

    if cancelled:
        navigate_to("All Contacts", detail_id=edit_id if is_edit else None)
        return

    if submitted:
        raw_data = {
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
            "phone": phone,
            "company": company,
            "job_title": job_title,
            "category": category,
            "address": address,
            "website": website,
            "notes": notes,
            "is_favourite": is_favourite,
        }
        is_valid, errors, cleaned = validate_contact(raw_data)

        if not is_valid:
            for err in errors:
                st.error(err)
            return

        # Check for friendly duplicate warnings (phone or email already exists)
        duplicates = find_duplicates(
            email=cleaned["email"],
            phone=cleaned["phone"],
            exclude_id=edit_id,
        )
        if duplicates:
            st.warning(
                "Possible duplicate detected: "
                + " ".join(duplicates)
                + " The contact was still saved so you can review or merge later."
            )

        if is_edit and edit_id is not None:
            update_contact(edit_id, cleaned)
            st.session_state["flash_message"] = (
                f"Updated **{cleaned['first_name']} {cleaned['last_name']}** successfully."
            )
            navigate_to("All Contacts", detail_id=edit_id)
        else:
            new_id = add_contact(cleaned)
            st.session_state["flash_message"] = (
                f"Added **{cleaned['first_name']} {cleaned['last_name']}** to your contacts."
            )
            navigate_to("All Contacts", detail_id=new_id)
