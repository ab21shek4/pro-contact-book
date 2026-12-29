"""Persistent cloud database layer for Pro Contact Book.

Production uses PostgreSQL via `DATABASE_URL` (stored in Streamlit Secrets or
environment variables), compatible with Neon, Supabase, Render Postgres, and
other standard PostgreSQL providers.

For offline automated unit tests only, callers may pass a local SQLite file
path (`Path`) explicitly via `db_path`. The live Streamlit app never silently
falls back to local SQLite so data is never accidentally lost on cloud restarts.
"""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

# Standard contact categories shown across forms, filters, and charts.
CATEGORIES: list[str] = [
    "Work",
    "Client",
    "Family",
    "Friends",
    "Personal",
    "Other",
]

# Allowed sort options mapping UI keys to safe SQL ORDER BY clauses.
SORT_OPTIONS: dict[str, str] = {
    "name_asc": "LOWER(first_name) ASC, LOWER(last_name) ASC",
    "name_desc": "LOWER(first_name) DESC, LOWER(last_name) DESC",
    "newest": "created_at DESC, id DESC",
    "updated": "updated_at DESC, id DESC",
    "favourites": "is_favourite DESC, LOWER(first_name) ASC, LOWER(last_name) ASC",
}

# Optional starter contacts loaded only when the user clicks "Load Sample Contacts".
SAMPLE_CONTACTS: list[dict[str, Any]] = [
    {
        "first_name": "Aarav",
        "last_name": "Mehta",
        "email": "aarav.mehta@cloudworks.io",
        "phone": "+91 98201 44510",
        "company": "CloudWorks India",
        "job_title": "Engineering Manager",
        "category": "Work",
        "address": "Bandra Kurla Complex, Mumbai, MH",
        "website": "https://cloudworks.io",
        "notes": "Key point of contact for Q1 platform migration.",
        "is_favourite": True,
    },
    {
        "first_name": "Sophia",
        "last_name": "Chen",
        "email": "sophia.chen@northstarlabs.com",
        "phone": "+1 (415) 555-0192",
        "company": "Northstar Labs",
        "job_title": "Product Director",
        "category": "Client",
        "address": "525 Market St, San Francisco, CA",
        "website": "https://northstarlabs.com",
        "notes": "Prefers concise email summaries before Thursday syncs.",
        "is_favourite": True,
    },
    {
        "first_name": "Priya",
        "last_name": "Sharma",
        "email": "priya.sharma@example.com",
        "phone": "+91 98112 77834",
        "company": "",
        "job_title": "Sister",
        "category": "Family",
        "address": "Indiranagar, Bengaluru, KA",
        "website": "",
        "notes": "Birthday on March 14. Lives near 100 Feet Road.",
        "is_favourite": True,
    },
    {
        "first_name": "Daniel",
        "last_name": "Brooks",
        "email": "d.brooks@harborfinance.co",
        "phone": "+1 (212) 555-0148",
        "company": "Harbor Finance",
        "job_title": "Senior Advisor",
        "category": "Client",
        "address": "200 Park Ave, New York, NY",
        "website": "https://harborfinance.co",
        "notes": "Interested in annual analytics dashboard renewal.",
        "is_favourite": False,
    },
    {
        "first_name": "Maya",
        "last_name": "Patel",
        "email": "maya.patel@designgrid.in",
        "phone": "+91 97654 22109",
        "company": "DesignGrid Studio",
        "job_title": "Lead UI Designer",
        "category": "Work",
        "address": "Koregaon Park, Pune, MH",
        "website": "https://designgrid.in",
        "notes": "Collaborated on the brand identity and component library.",
        "is_favourite": True,
    },
    {
        "first_name": "Liam",
        "last_name": "O'Connor",
        "email": "liam.oconnor@example.com",
        "phone": "+44 7700 900421",
        "company": "Brightpath Media",
        "job_title": "Photographer",
        "category": "Friends",
        "address": "Shoreditch, London, UK",
        "website": "https://brightpathmedia.example.com",
        "notes": "College roommate. Great recommendation for travel spots.",
        "is_favourite": False,
    },
    {
        "first_name": "Neha",
        "last_name": "Verma",
        "email": "neha.verma@vermaclinic.in",
        "phone": "+91 99001 55320",
        "company": "Verma Dental Care",
        "job_title": "Dentist",
        "category": "Personal",
        "address": "Jubilee Hills, Hyderabad, TS",
        "website": "",
        "notes": "Routine check-up every 6 months.",
        "is_favourite": False,
    },
    {
        "first_name": "Rohan",
        "last_name": "Kulkarni",
        "email": "rohan.k@bluepeak.tech",
        "phone": "+91 98450 61289",
        "company": "BluePeak Tech",
        "job_title": "Backend Developer",
        "category": "Friends",
        "address": "HSR Layout, Bengaluru, KA",
        "website": "https://bluepeak.tech",
        "notes": "Weekend badminton group organizer.",
        "is_favourite": False,
    },
]


def _now_iso() -> str:
    """Return the current UTC timestamp formatted as YYYY-MM-DD HH:MM:SS."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def normalize_postgres_url(raw_url: str) -> str:
    """Normalize a PostgreSQL connection URL and enforce SSL for remote hosts."""
    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://") :]

    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    is_local = host in {"localhost", "127.0.0.1", "::1"}

    query_params = dict(parse_qsl(parts.query, keep_blank_values=True))
    if not is_local and "sslmode" not in query_params:
        query_params["sslmode"] = "require"

    return urlunsplit(
        (parts.scheme, parts.netloc, parts.path, urlencode(query_params), parts.fragment)
    )


def get_database_url() -> str | None:
    """Read `DATABASE_URL` from Streamlit Secrets or environment variables."""
    try:
        import streamlit as st

        if "DATABASE_URL" in st.secrets:
            val = str(st.secrets["DATABASE_URL"]).strip()
            if val:
                return val
    except Exception:
        pass

    env_val = os.getenv("DATABASE_URL")
    if env_val and env_val.strip():
        return env_val.strip()
    return None


def is_database_configured() -> bool:
    """Return True if a cloud PostgreSQL DATABASE_URL is configured."""
    url = get_database_url()
    return bool(url and url.startswith(("postgresql://", "postgres://")))


def _resolve_backend(db_path: Path | str | None = None) -> tuple[str, str]:
    """Return `(backend_type, target)` where backend_type is 'postgres' or 'sqlite'."""
    if db_path is not None:
        target = str(db_path)
        if target.startswith(("postgresql://", "postgres://")):
            return "postgres", normalize_postgres_url(target)
        return "sqlite", target

    url = get_database_url()
    if not url:
        raise RuntimeError(
            "DATABASE_URL is not configured. Add it to Streamlit Secrets "
            "or set the DATABASE_URL environment variable."
        )
    if url.startswith(("postgresql://", "postgres://")):
        return "postgres", normalize_postgres_url(url)
    if url.startswith("sqlite:///"):
        return "sqlite", url[len("sqlite:///") :]

    raise RuntimeError(
        "Unsupported DATABASE_URL format. Expected a PostgreSQL URL starting "
        "with 'postgresql://'."
    )


def _row_to_dict(row: Any) -> dict[str, Any] | None:
    """Convert a database row object into a plain Python dictionary."""
    if row is None:
        return None
    data = dict(row)
    data["is_favourite"] = bool(data.get("is_favourite", False))
    return data


def _placeholder(backend: str) -> str:
    """Return the parameter placeholder token for the active SQL backend."""
    return "%s" if backend == "postgres" else "?"


def _format_sql(sql: str, backend: str) -> str:
    """Replace `{ph}` placeholders with `%s` (PostgreSQL) or `?` (SQLite)."""
    return sql.format(ph=_placeholder(backend))


@contextmanager
def get_connection(
    db_path: Path | str | None = None,
) -> Iterator[tuple[str, Any]]:
    """Yield `(backend, connection)` and always close the connection cleanly."""
    backend, target = _resolve_backend(db_path)

    if backend == "postgres":
        import psycopg
        from psycopg.rows import dict_row

        conn = psycopg.connect(
            target,
            row_factory=dict_row,
            connect_timeout=10,
        )
        try:
            yield backend, conn
        finally:
            conn.close()
    else:
        path = Path(target)
        path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(path))
        conn.row_factory = sqlite3.Row
        try:
            yield backend, conn
        finally:
            conn.close()


def init_db(db_path: Path | str | None = None) -> None:
    """Create database tables if they do not already exist.

    Never auto-inserts sample data into your cloud database so your private
    contact list starts completely clean.
    """
    with get_connection(db_path) as (backend, conn):
        if backend == "postgres":
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS contacts (
                        id SERIAL PRIMARY KEY,
                        first_name TEXT NOT NULL,
                        last_name TEXT NOT NULL DEFAULT '',
                        email TEXT DEFAULT '',
                        phone TEXT NOT NULL,
                        company TEXT DEFAULT '',
                        job_title TEXT DEFAULT '',
                        category TEXT NOT NULL DEFAULT 'Personal',
                        address TEXT DEFAULT '',
                        website TEXT DEFAULT '',
                        notes TEXT DEFAULT '',
                        is_favourite BOOLEAN NOT NULL DEFAULT FALSE,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
        else:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS contacts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    first_name TEXT NOT NULL,
                    last_name TEXT NOT NULL DEFAULT '',
                    email TEXT DEFAULT '',
                    phone TEXT NOT NULL,
                    company TEXT DEFAULT '',
                    job_title TEXT DEFAULT '',
                    category TEXT NOT NULL DEFAULT 'Personal',
                    address TEXT DEFAULT '',
                    website TEXT DEFAULT '',
                    notes TEXT DEFAULT '',
                    is_favourite INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
        conn.commit()


def _fav_value(backend: str, value: Any) -> bool | int:
    """Convert a truthy flag into PostgreSQL BOOLEAN or SQLite INTEGER."""
    return bool(value) if backend == "postgres" else (1 if value else 0)


def load_sample_contacts(db_path: Path | str | None = None) -> int:
    """Insert starter demo contacts, skipping any duplicate phone or email."""
    added = 0
    timestamp = _now_iso()
    with get_connection(db_path) as (backend, conn):
        check_sql = _format_sql(
            """
            SELECT id FROM contacts
            WHERE phone = {ph} OR (email != '' AND LOWER(email) = LOWER({ph}))
            LIMIT 1
            """,
            backend,
        )
        insert_sql = _format_sql(
            """
            INSERT INTO contacts (
                first_name, last_name, email, phone, company, job_title,
                category, address, website, notes, is_favourite,
                created_at, updated_at
            )
            VALUES ({ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph})
            """,
            backend,
        )

        cur = conn.cursor()
        for c in SAMPLE_CONTACTS:
            cur.execute(check_sql, (c["phone"], c["email"]))
            if cur.fetchone() is None:
                cur.execute(
                    insert_sql,
                    (
                        c["first_name"],
                        c["last_name"],
                        c["email"],
                        c["phone"],
                        c["company"],
                        c["job_title"],
                        c["category"],
                        c["address"],
                        c["website"],
                        c["notes"],
                        _fav_value(backend, c["is_favourite"]),
                        timestamp,
                        timestamp,
                    ),
                )
                added += 1
        conn.commit()
    return added


def add_contact(data: dict[str, Any], db_path: Path | str | None = None) -> int:
    """Insert a new contact record and return its new integer ID."""
    timestamp = _now_iso()
    with get_connection(db_path) as (backend, conn):
        params = (
            data.get("first_name", "").strip(),
            data.get("last_name", "").strip(),
            data.get("email", "").strip(),
            data.get("phone", "").strip(),
            data.get("company", "").strip(),
            data.get("job_title", "").strip(),
            data.get("category", "Personal").strip(),
            data.get("address", "").strip(),
            data.get("website", "").strip(),
            data.get("notes", "").strip(),
            _fav_value(backend, data.get("is_favourite")),
            timestamp,
            timestamp,
        )
        if backend == "postgres":
            sql = _format_sql(
                """
                INSERT INTO contacts (
                    first_name, last_name, email, phone, company, job_title,
                    category, address, website, notes, is_favourite,
                    created_at, updated_at
                )
                VALUES ({ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph})
                RETURNING id
                """,
                backend,
            )
            with conn.cursor() as cur:
                cur.execute(sql, params)
                new_id = int(cur.fetchone()["id"])
        else:
            sql = _format_sql(
                """
                INSERT INTO contacts (
                    first_name, last_name, email, phone, company, job_title,
                    category, address, website, notes, is_favourite,
                    created_at, updated_at
                )
                VALUES ({ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph})
                """,
                backend,
            )
            cur = conn.execute(sql, params)
            new_id = int(cur.lastrowid)

        conn.commit()
        return new_id


def get_all_contacts(
    search: str = "",
    category: str = "All",
    favourites_only: bool = False,
    sort_by: str = "name_asc",
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """Return contacts matching optional search text, category, favourite flag, and sort."""
    with get_connection(db_path) as (backend, conn):
        ph = _placeholder(backend)
        query = "SELECT * FROM contacts WHERE 1=1"
        params: list[Any] = []

        search_term = search.strip()
        if search_term:
            like = f"%{search_term.lower()}%"
            query += f"""
                AND (
                    LOWER(first_name) LIKE {ph}
                    OR LOWER(last_name) LIKE {ph}
                    OR LOWER(first_name || ' ' || last_name) LIKE {ph}
                    OR LOWER(COALESCE(email, '')) LIKE {ph}
                    OR LOWER(phone) LIKE {ph}
                    OR LOWER(COALESCE(company, '')) LIKE {ph}
                    OR LOWER(COALESCE(job_title, '')) LIKE {ph}
                    OR LOWER(category) LIKE {ph}
                    OR LOWER(COALESCE(notes, '')) LIKE {ph}
                )
            """
            params.extend([like] * 9)

        if category and category != "All":
            query += f" AND category = {ph}"
            params.append(category)

        if favourites_only:
            fav_literal = "TRUE" if backend == "postgres" else "1"
            query += f" AND is_favourite = {fav_literal}"

        order_clause = SORT_OPTIONS.get(sort_by, SORT_OPTIONS["name_asc"])
        query += f" ORDER BY {order_clause}"

        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()

    return [_row_to_dict(row) for row in rows if row is not None]


def get_contact_by_id(
    contact_id: int, db_path: Path | str | None = None
) -> dict[str, Any] | None:
    """Fetch a single contact by its integer ID, or return None if not found."""
    with get_connection(db_path) as (backend, conn):
        sql = _format_sql("SELECT * FROM contacts WHERE id = {ph}", backend)
        cur = conn.cursor()
        cur.execute(sql, (contact_id,))
        row = cur.fetchone()
    return _row_to_dict(row)


def update_contact(
    contact_id: int, data: dict[str, Any], db_path: Path | str | None = None
) -> bool:
    """Update an existing contact. Returns True if a record was updated."""
    timestamp = _now_iso()
    with get_connection(db_path) as (backend, conn):
        sql = _format_sql(
            """
            UPDATE contacts
            SET
                first_name = {ph},
                last_name = {ph},
                email = {ph},
                phone = {ph},
                company = {ph},
                job_title = {ph},
                category = {ph},
                address = {ph},
                website = {ph},
                notes = {ph},
                is_favourite = {ph},
                updated_at = {ph}
            WHERE id = {ph}
            """,
            backend,
        )
        params = (
            data.get("first_name", "").strip(),
            data.get("last_name", "").strip(),
            data.get("email", "").strip(),
            data.get("phone", "").strip(),
            data.get("company", "").strip(),
            data.get("job_title", "").strip(),
            data.get("category", "Personal").strip(),
            data.get("address", "").strip(),
            data.get("website", "").strip(),
            data.get("notes", "").strip(),
            _fav_value(backend, data.get("is_favourite")),
            timestamp,
            contact_id,
        )
        cur = conn.cursor()
        cur.execute(sql, params)
        updated = cur.rowcount > 0
        conn.commit()
        return updated


def delete_contact(contact_id: int, db_path: Path | str | None = None) -> bool:
    """Delete a contact by ID. Returns True if a record was removed."""
    with get_connection(db_path) as (backend, conn):
        sql = _format_sql("DELETE FROM contacts WHERE id = {ph}", backend)
        cur = conn.cursor()
        cur.execute(sql, (contact_id,))
        deleted = cur.rowcount > 0
        conn.commit()
        return deleted


def toggle_favourite(
    contact_id: int, db_path: Path | str | None = None
) -> bool | None:
    """Flip a contact's favourite status and return the new boolean value."""
    with get_connection(db_path) as (backend, conn):
        select_sql = _format_sql(
            "SELECT is_favourite FROM contacts WHERE id = {ph}", backend
        )
        update_sql = _format_sql(
            "UPDATE contacts SET is_favourite = {ph}, updated_at = {ph} WHERE id = {ph}",
            backend,
        )
        cur = conn.cursor()
        cur.execute(select_sql, (contact_id,))
        row = cur.fetchone()
        if row is None:
            return None
        new_bool = not bool(row["is_favourite"])
        cur.execute(
            update_sql,
            (_fav_value(backend, new_bool), _now_iso(), contact_id),
        )
        conn.commit()
        return new_bool


def find_duplicates(
    email: str = "",
    phone: str = "",
    exclude_id: int | None = None,
    db_path: Path | str | None = None,
) -> list[str]:
    """Return user-friendly warning messages if email or phone already exists."""
    warnings: list[str] = []
    clean_phone_digits = "".join(ch for ch in phone if ch.isdigit())
    clean_email = email.strip().lower()

    with get_connection(db_path) as (backend, conn):
        cur = conn.cursor()
        if exclude_id is not None:
            sql = _format_sql(
                "SELECT id, first_name, last_name, email, phone FROM contacts WHERE id != {ph}",
                backend,
            )
            cur.execute(sql, (exclude_id,))
        else:
            cur.execute("SELECT id, first_name, last_name, email, phone FROM contacts")
        rows = cur.fetchall()

    for row in rows:
        full_name = f"{row['first_name']} {row['last_name']}".strip()
        row_email = (row["email"] or "").strip().lower()
        row_phone_digits = "".join(ch for ch in (row["phone"] or "") if ch.isdigit())

        if clean_email and row_email == clean_email:
            warnings.append(f"Email already used by **{full_name}**.")
        if clean_phone_digits and row_phone_digits == clean_phone_digits:
            warnings.append(f"Phone number already used by **{full_name}**.")

    return warnings


def get_dashboard_stats(db_path: Path | str | None = None) -> dict[str, Any]:
    """Compute summary statistics for the Dashboard page."""
    with get_connection(db_path) as (backend, conn):
        fav_literal = "TRUE" if backend == "postgres" else "1"
        cur = conn.cursor()

        cur.execute("SELECT COUNT(*) AS cnt FROM contacts")
        total = int(cur.fetchone()["cnt"])

        cur.execute(
            f"SELECT COUNT(*) AS cnt FROM contacts WHERE is_favourite = {fav_literal}"
        )
        favourites = int(cur.fetchone()["cnt"])

        cur.execute(
            "SELECT COUNT(*) AS cnt FROM contacts WHERE email IS NOT NULL AND TRIM(email) != ''"
        )
        with_email = int(cur.fetchone()["cnt"])

        cur.execute(
            "SELECT COUNT(*) AS cnt FROM contacts WHERE company IS NOT NULL AND TRIM(company) != ''"
        )
        with_company = int(cur.fetchone()["cnt"])

        cur.execute(
            """
            SELECT category, COUNT(*) AS count
            FROM contacts
            GROUP BY category
            ORDER BY count DESC, category ASC
            """
        )
        cat_rows = cur.fetchall()

        cur.execute(
            """
            SELECT * FROM contacts
            ORDER BY updated_at DESC, id DESC
            LIMIT 5
            """
        )
        recent_rows = cur.fetchall()

        cur.execute(
            f"""
            SELECT * FROM contacts
            WHERE is_favourite = {fav_literal}
            ORDER BY LOWER(first_name) ASC, LOWER(last_name) ASC
            LIMIT 6
            """
        )
        fav_rows = cur.fetchall()

    category_breakdown = [
        {"Category": row["category"], "Contacts": int(row["count"])} for row in cat_rows
    ]

    return {
        "total": total,
        "favourites": favourites,
        "with_email": with_email,
        "with_company": with_company,
        "categories_active": len(category_breakdown),
        "category_breakdown": category_breakdown,
        "recent_contacts": [_row_to_dict(r) for r in recent_rows if r is not None],
        "top_favourites": [_row_to_dict(r) for r in fav_rows if r is not None],
    }
