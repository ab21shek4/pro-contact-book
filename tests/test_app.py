"""Unit tests for Pro Contact Book (validators, auth, URL helpers, and DB CRUD).

Database tests run against an isolated temporary SQLite file so they work
offline without touching any cloud database or personal `contacts.db`.

Run with:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from auth import hash_password, verify_password
from database import (
    add_contact,
    delete_contact,
    find_duplicates,
    get_all_contacts,
    get_contact_by_id,
    get_dashboard_stats,
    init_db,
    load_sample_contacts,
    normalize_postgres_url,
    toggle_favourite,
    update_contact,
)
from validators import validate_contact


class TestValidators(unittest.TestCase):
    """Tests for input validation rules."""

    def test_valid_contact_passes_and_normalizes_website(self) -> None:
        is_valid, errors, cleaned = validate_contact(
            {
                "first_name": "  Elena ",
                "last_name": " Rao ",
                "phone": "+91 98765 43210",
                "email": "elena.rao@example.com",
                "category": "Work",
                "website": "example.com",
                "is_favourite": True,
            }
        )
        self.assertTrue(is_valid)
        self.assertEqual(errors, [])
        self.assertEqual(cleaned["first_name"], "Elena")
        self.assertEqual(cleaned["last_name"], "Rao")
        self.assertEqual(cleaned["website"], "https://example.com")
        self.assertTrue(cleaned["is_favourite"])

    def test_missing_required_fields_rejected(self) -> None:
        is_valid, errors, _ = validate_contact({"first_name": "", "phone": ""})
        self.assertFalse(is_valid)
        self.assertTrue(any("First name" in e for e in errors))
        self.assertTrue(any("Phone number" in e for e in errors))

    def test_invalid_email_phone_website_category_rejected(self) -> None:
        is_valid, errors, _ = validate_contact(
            {
                "first_name": "Alex",
                "phone": "123",
                "email": "not-an-email",
                "website": "not a url",
                "category": "UnknownGroup",
            }
        )
        self.assertFalse(is_valid)
        self.assertEqual(len(errors), 4)


class TestAuthAndConfig(unittest.TestCase):
    """Tests for PBKDF2 password hashing and PostgreSQL URL normalization."""

    def test_password_hash_and_verify(self) -> None:
        stored = hash_password("MyStrongPass!123")
        self.assertTrue(stored.startswith("pbkdf2_sha256$"))
        self.assertTrue(verify_password("MyStrongPass!123", stored))
        self.assertFalse(verify_password("WrongPassword", stored))
        self.assertFalse(verify_password("MyStrongPass!123", "corrupted-hash"))

    def test_postgres_url_normalization(self) -> None:
        normalized = normalize_postgres_url(
            "postgres://user:pass@ep-cool-host.neon.tech/neondb"
        )
        self.assertTrue(normalized.startswith("postgresql://"))
        self.assertIn("sslmode=require", normalized)

        local_url = normalize_postgres_url("postgresql://user:pass@localhost:5432/mydb")
        self.assertNotIn("sslmode=require", local_url)


class TestDatabase(unittest.TestCase):
    """Tests for CRUD, filtering, favourites, duplicates, and dashboard stats."""

    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp_dir.name) / "test_contacts.db"
        init_db(self.db_path)

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def test_crud_and_favourite_lifecycle(self) -> None:
        contact_id = add_contact(
            {
                "first_name": "Vikram",
                "last_name": "Nair",
                "phone": "+91 90000 12345",
                "email": "vikram@example.com",
                "company": "Skyline Systems",
                "job_title": "Architect",
                "category": "Client",
                "is_favourite": False,
            },
            db_path=self.db_path,
        )
        self.assertIsInstance(contact_id, int)

        fetched = get_contact_by_id(contact_id, db_path=self.db_path)
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched["first_name"], "Vikram")
        self.assertFalse(fetched["is_favourite"])

        # Toggle favourite on
        self.assertTrue(toggle_favourite(contact_id, db_path=self.db_path))
        self.assertEqual(
            len(get_all_contacts(favourites_only=True, db_path=self.db_path)), 1
        )

        # Update contact
        updated = update_contact(
            contact_id,
            {
                "first_name": "Vikram",
                "last_name": "Nair",
                "phone": "+91 90000 12345",
                "email": "vikram.nair@skyline.io",
                "company": "Skyline Systems",
                "job_title": "Principal Architect",
                "category": "Work",
                "is_favourite": True,
            },
            db_path=self.db_path,
        )
        self.assertTrue(updated)
        self.assertEqual(
            get_contact_by_id(contact_id, db_path=self.db_path)["category"], "Work"
        )

        # Duplicate detection excludes self
        self.assertEqual(
            find_duplicates(
                email="vikram.nair@skyline.io",
                phone="+91 90000 12345",
                exclude_id=contact_id,
                db_path=self.db_path,
            ),
            [],
        )
        self.assertEqual(
            len(
                find_duplicates(
                    email="VIKRAM.NAIR@SKYLINE.IO",
                    phone="+91 90000 12345",
                    db_path=self.db_path,
                )
            ),
            2,
        )

        # Delete contact
        self.assertTrue(delete_contact(contact_id, db_path=self.db_path))
        self.assertIsNone(get_contact_by_id(contact_id, db_path=self.db_path))

    def test_search_filter_and_dashboard_stats(self) -> None:
        added = load_sample_contacts(db_path=self.db_path)
        self.assertEqual(added, 8)
        self.assertEqual(load_sample_contacts(db_path=self.db_path), 0)

        work_contacts = get_all_contacts(category="Work", db_path=self.db_path)
        self.assertEqual(len(work_contacts), 2)

        search_results = get_all_contacts(search="northstar", db_path=self.db_path)
        self.assertEqual(len(search_results), 1)
        self.assertEqual(search_results[0]["first_name"], "Sophia")

        stats = get_dashboard_stats(db_path=self.db_path)
        self.assertEqual(stats["total"], 8)
        self.assertEqual(stats["favourites"], 4)
        self.assertEqual(stats["categories_active"], 5)
        self.assertEqual(len(stats["recent_contacts"]), 5)


if __name__ == "__main__":
    unittest.main()
