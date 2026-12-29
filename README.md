# Pro Contact Book

A clean, modern **Contact Book** web application built with **Streamlit**, **Python**, and **PostgreSQL** (cloud-ready for Streamlit Community Cloud).

It features a blue-and-white theme, private login protection, sidebar navigation, responsive contact cards, interactive category analytics, instant search & filtering, favourite contacts, safe two-step deletion, duplicate warnings, and CSV export.

---

## Features

- **Private Login Protection**: Credentials are loaded safely from Streamlit Secrets (`APP_USERNAME` + salted PBKDF2-SHA256 `APP_PASSWORD_HASH`). No contacts are exposed before sign-in.
- **Persistent Cloud Database**: Backed by **PostgreSQL** via `DATABASE_URL` (compatible with Neon, Supabase, Render Postgres, etc.) so your contacts stay saved across app restarts.
- **Professional Dashboard**: KPI summary cards, an interactive category bar chart, pinned favourite contacts, and recently updated contacts.
- **Full CRUD Operations**: Add, view detailed 2×2 profiles, edit, and delete contacts (with a two-step confirmation banner).
- **Instant Search & Filtering**: Search across names, phone numbers, emails, companies, roles, categories, and notes. Filter by category and sort easily.
- **Cards & Table Views**: Switch between modern two-column profile cards and a spreadsheet-style table.
- **Favourite Contacts & Categories**: Color-coded category badges (`Work`, `Client`, `Family`, `Friends`, `Personal`, `Other`) and one-click favourite toggling.
- **Input Validation & Duplicate Alerts**: Checks required fields, phone digits (7–15), email format, URL format, and field lengths.
- **CSV Export**: Download filtered contacts as a CSV file anytime.

---

## Project Structure

```text
proff contactbook/
├── .streamlit/
│   ├── config.toml            # Blue-and-white theme and minimal toolbar config
│   └── secrets.toml.example   # Template for cloud DB & login secrets (safe to commit)
├── scripts/
│   └── generate_password_hash.py  # Generates a PBKDF2-SHA256 password hash
├── views/
│   ├── __init__.py
│   ├── dashboard.py           # KPI cards, Altair chart, favourites & recents
│   ├── contacts.py            # Search, filter, cards/table toggle, detail view & delete
│   └── contact_form.py        # Add / Edit contact form with validation
├── tests/
│   └── test_app.py            # Unit tests for validators, auth, URL helpers & CRUD
├── .gitignore                 # Excludes contacts.db, secrets.toml, and unrelated files
├── app.py                     # Main entry point, login gate & sidebar navigation
├── auth.py                    # Password hashing, secret loading & login screen
├── database.py                # PostgreSQL cloud DB layer (with temp SQLite test support)
├── validators.py              # Input validation helpers
├── styles.py                  # Custom blue-and-white CSS styling
├── requirements.txt           # Python package dependencies
├── DEPLOYMENT.md              # Step-by-step Streamlit Community Cloud hosting guide
└── README.md                  # Project overview
```

---

## Quick Start (Local)

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Generate a password hash:

```bash
python scripts/generate_password_hash.py
```

3. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill in your PostgreSQL `DATABASE_URL`, `APP_USERNAME`, and `APP_PASSWORD_HASH`.

4. Start the app:

```bash
streamlit run app.py
```

---

## Deploying Publicly

See [DEPLOYMENT.md](DEPLOYMENT.md) for the complete step-by-step guide to host **Pro Contact Book** on **Streamlit Community Cloud** with **Neon** or **Supabase**.

---

## Running Unit Tests

```bash
python -m unittest discover -s tests -v
```

*(Tests run against an isolated temporary SQLite database and never touch your cloud database or personal `contacts.db`.)*
