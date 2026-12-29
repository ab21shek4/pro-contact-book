"""Helper script to generate a secure PBKDF2-SHA256 password hash.

Usage:
    python scripts/generate_password_hash.py

Copy the printed APP_PASSWORD_HASH line into `.streamlit/secrets.toml` (local)
or App Settings -> Secrets on Streamlit Community Cloud.
"""

from __future__ import annotations

import getpass
import sys
from pathlib import Path

# Allow running this script directly from any folder.
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from auth import hash_password  # noqa: E402


def main() -> None:
    print("Pro Contact Book - Password Hash Generator")
    print("------------------------------------------")
    password = getpass.getpass("Enter your new private password: ")
    if len(password) < 8:
        print("Warning: For public hosting, use a password of at least 8 characters.")
    confirm = getpass.getpass("Confirm password: ")

    if not password:
        print("Error: Password cannot be empty.")
        sys.exit(1)
    if password != confirm:
        print("Error: Passwords did not match.")
        sys.exit(1)

    hashed = hash_password(password)
    print("\nCopy this line into your Streamlit Secrets:")
    print(f'APP_PASSWORD_HASH = "{hashed}"')


if __name__ == "__main__":
    main()
