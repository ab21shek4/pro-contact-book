"""Private login protection and password hashing for Pro Contact Book.

Credentials are loaded from Streamlit Secrets (`.streamlit/secrets.toml` locally
or App Settings -> Secrets on Streamlit Community Cloud), with environment
variables supported as a fallback. No credentials are ever hardcoded in code.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets as py_secrets

import streamlit as st

PBKDF2_ITERATIONS = 260_000


def get_secret(key: str, default: str | None = None) -> str | None:
    """Safely read a secret from Streamlit secrets or environment variables."""
    try:
        if key in st.secrets:
            value = st.secrets[key]
            if value is not None:
                text = str(value).strip()
                if text:
                    return text
    except Exception:
        # st.secrets can raise when no secrets.toml exists yet during local setup.
        pass

    env_val = os.getenv(key)
    if env_val is not None and env_val.strip():
        return env_val.strip()
    return default


def hash_password(password: str, iterations: int = PBKDF2_ITERATIONS) -> str:
    """Return a salted PBKDF2-SHA256 password hash safe to store in Secrets."""
    if not password:
        raise ValueError("Password cannot be empty.")
    salt = py_secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2-SHA256 hash."""
    try:
        algorithm, iter_str, salt_hex, hash_hex = stored_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
    except (ValueError, TypeError):
        return False

    computed = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(computed, expected)


def is_auth_configured() -> bool:
    """Return True when a username and password (or password hash) are set."""
    username = get_secret("APP_USERNAME")
    pw_hash = get_secret("APP_PASSWORD_HASH")
    pw_plain = get_secret("APP_PASSWORD")
    return bool(username and (pw_hash or pw_plain))


def authenticate(username: str, password: str) -> bool:
    """Check submitted credentials using constant-time comparisons."""
    expected_user = get_secret("APP_USERNAME")
    pw_hash = get_secret("APP_PASSWORD_HASH")
    pw_plain = get_secret("APP_PASSWORD")

    if not expected_user or not (pw_hash or pw_plain):
        return False

    user_ok = hmac.compare_digest(username.strip(), expected_user)
    if pw_hash:
        pw_ok = verify_password(password, pw_hash)
    else:
        pw_ok = hmac.compare_digest(password, pw_plain or "")

    return user_ok and pw_ok


def is_logged_in() -> bool:
    """Return True if the current browser session is authenticated."""
    return bool(st.session_state.get("authenticated", False))


def get_current_user() -> str:
    """Return the signed-in username."""
    return str(st.session_state.get("auth_user", ""))


def logout() -> None:
    """Clear login state and private view selections."""
    for key in (
        "authenticated",
        "auth_user",
        "selected_detail_id",
        "edit_contact_id",
        "confirm_delete_id",
        "flash_message",
    ):
        st.session_state.pop(key, None)
    st.session_state["active_page"] = "Dashboard"
    st.rerun()


def render_login_page() -> None:
    """Render the clean centered blue-and-white login screen."""
    # Hide the sidebar completely until the user signs in.
    st.markdown(
        """
        <style>
        section[data-testid="stSidebar"] { display: none !important; }
        button[data-testid="stSidebarCollapseButton"],
        div[data-testid="stSidebarCollapsedControl"] { display: none !important; }
        .block-container {
            max-width: 480px !important;
            padding-top: 4.5rem !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="pcb-login-brand">
            <div class="pcb-login-icon">PC</div>
            <div class="pcb-login-title">Pro Contact Book</div>
            <div class="pcb-login-sub">Private cloud-synced contact directory</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not is_auth_configured():
        with st.container(border=True):
            st.markdown(
                '<div class="pcb-section-title">🔐 Login Setup Required</div>',
                unsafe_allow_html=True,
            )
            st.info(
                "Before signing in, configure your private login credentials in "
                "**Streamlit Secrets** (`.streamlit/secrets.toml` locally or "
                "**App Settings → Secrets** on Streamlit Community Cloud)."
            )
            st.code(
                'APP_USERNAME = "your-username"\n'
                'APP_PASSWORD_HASH = "pbkdf2_sha256$..."\n'
                'DATABASE_URL = "postgresql://..."',
                language="toml",
            )
            st.caption(
                "Tip: Run `python scripts/generate_password_hash.py` to create a "
                "secure password hash. See `DEPLOYMENT.md` for full step-by-step instructions."
            )
        return

    with st.form("login_form", clear_on_submit=False, border=True):
        st.markdown(
            '<div class="pcb-section-title" style="margin-bottom:4px;">Sign in to continue</div>',
            unsafe_allow_html=True,
        )
        st.caption("This contact book is private. Enter your credentials to unlock.")
        username = st.text_input("Username", placeholder="Enter your username")
        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password",
        )
        submitted = st.form_submit_button(
            "Sign In",
            type="primary",
            width="stretch",
        )

    if submitted:
        if authenticate(username, password):
            st.session_state["authenticated"] = True
            st.session_state["auth_user"] = username.strip()
            st.session_state["active_page"] = "Dashboard"
            st.rerun()
        else:
            st.error("Invalid username or password. Please try again.")
