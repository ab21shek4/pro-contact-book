"""Input validation helpers for Pro Contact Book.

Keeping validation logic in its own module makes the Streamlit forms clean,
easy to read for beginners, and simple to unit test.
"""

from __future__ import annotations

import re
from typing import Any

from database import CATEGORIES

# Simple, reliable patterns for contact fields.
EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
PHONE_ALLOWED_PATTERN = re.compile(r"^[0-9+\-\s().]+$")
DOMAIN_PATTERN = re.compile(
    r"^https?://[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)+([/?#].*)?$"
)


def normalize_website(raw_url: str) -> str:
    """Trim whitespace and prepend https:// when the user omits the scheme."""
    url = raw_url.strip()
    if not url:
        return ""
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"
    return url


def validate_contact(data: dict[str, Any]) -> tuple[bool, list[str], dict[str, Any]]:
    """Validate and clean contact form values.

    Returns:
        (is_valid, errors, cleaned_data)
    """
    errors: list[str] = []

    first_name = str(data.get("first_name", "")).strip()
    last_name = str(data.get("last_name", "")).strip()
    email = str(data.get("email", "")).strip()
    phone = str(data.get("phone", "")).strip()
    company = str(data.get("company", "")).strip()
    job_title = str(data.get("job_title", "")).strip()
    category = str(data.get("category", "Personal")).strip()
    address = str(data.get("address", "")).strip()
    website = normalize_website(str(data.get("website", "")))
    notes = str(data.get("notes", "")).strip()
    is_favourite = bool(data.get("is_favourite", False))

    # First name (required)
    if not first_name:
        errors.append("First name is required.")
    elif len(first_name) > 60:
        errors.append("First name must be 60 characters or fewer.")
    elif not any(ch.isalpha() for ch in first_name):
        errors.append("First name should contain at least one letter.")

    # Last name (optional)
    if len(last_name) > 60:
        errors.append("Last name must be 60 characters or fewer.")

    # Phone number (required, 7–15 digits)
    if not phone:
        errors.append("Phone number is required.")
    elif not PHONE_ALLOWED_PATTERN.match(phone):
        errors.append(
            "Phone number can only include digits, spaces, +, -, and parentheses."
        )
    else:
        digits = "".join(ch for ch in phone if ch.isdigit())
        if len(digits) < 7 or len(digits) > 15:
            errors.append("Phone number must contain between 7 and 15 digits.")

    # Email address (optional, must be valid if entered)
    if email:
        if len(email) > 120:
            errors.append("Email address must be 120 characters or fewer.")
        elif not EMAIL_PATTERN.match(email):
            errors.append("Please enter a valid email address (e.g. name@example.com).")

    # Category (must match supported categories)
    if category not in CATEGORIES:
        errors.append(f"Please choose a valid category: {', '.join(CATEGORIES)}.")

    # Optional text lengths
    if len(company) > 100:
        errors.append("Company name must be 100 characters or fewer.")
    if len(job_title) > 100:
        errors.append("Job title must be 100 characters or fewer.")
    if len(address) > 250:
        errors.append("Address must be 250 characters or fewer.")
    if len(notes) > 1000:
        errors.append("Notes must be 1000 characters or fewer.")

    # Website (optional, valid http/https URL if entered)
    if website:
        if len(website) > 200:
            errors.append("Website URL must be 200 characters or fewer.")
        elif not DOMAIN_PATTERN.match(website):
            errors.append("Please enter a valid website URL (e.g. https://example.com).")

    cleaned_data: dict[str, Any] = {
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

    return len(errors) == 0, errors, cleaned_data
