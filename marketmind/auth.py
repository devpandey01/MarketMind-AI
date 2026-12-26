"""SQLite-backed account authentication for MarketMind AI.

Passwords are stored as salted scrypt hashes. Authentication state is held in
Streamlit's per-browser session and expires after 12 hours of inactivity.
"""

import hashlib
import hmac
import re
import secrets
import time
from datetime import datetime, timezone

from marketmind.database import get_connection, initialize_database

SESSION_SECONDS = 12 * 60 * 60
MAX_FAILED_ATTEMPTS = 5
LOCK_SECONDS = 15 * 60
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def initialize_accounts():
    initialize_database()
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                display_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                is_admin INTEGER NOT NULL DEFAULT 0,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                last_login_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_watchlists (
                user_id INTEGER NOT NULL,
                symbol TEXT NOT NULL,
                created_at TEXT NOT NULL,
                PRIMARY KEY (user_id, symbol),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS auth_attempts (
                email TEXT PRIMARY KEY COLLATE NOCASE,
                failed_count INTEGER NOT NULL DEFAULT 0,
                locked_until REAL NOT NULL DEFAULT 0
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_user_watchlists_user ON user_watchlists(user_id)")
        conn.commit()


def _hash_password(password, salt_hex=None):
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        600_000,
        dklen=64
    )

    return digest.hex(), salt.hex()

# Used to make unknown-account login attempts perform password hashing too.
_DUMMY_PASSWORD_SALT = "00112233445566778899aabbccddeeff"
_DUMMY_PASSWORD_HASH, _ = _hash_password(
    "MarketMind-Dummy-Password-2026",
    _DUMMY_PASSWORD_SALT
)

def _valid_password(password):
    return isinstance(password, str) and len(password) >= 10 and len(password) <= 128 and any(c.isalpha() for c in password) and any(c.isdigit() for c in password)


def _record_failed_attempt(email):
    now = time.time()

    with get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")

        row = conn.execute(
            "SELECT failed_count, locked_until FROM auth_attempts WHERE email=?",
            (email,)
        ).fetchone()

        count = (row["failed_count"] if row else 0) + 1

        locked_until = (
            now + LOCK_SECONDS
            if count >= MAX_FAILED_ATTEMPTS
            else (row["locked_until"] if row else 0)
        )

        conn.execute("""
            INSERT INTO auth_attempts(email, failed_count, locked_until)
            VALUES (?, ?, ?)
            ON CONFLICT(email) DO UPDATE SET
                failed_count=excluded.failed_count,
                locked_until=excluded.locked_until
        """, (email, count, locked_until))


def _clear_failed_attempts(email):
    with get_connection() as conn:
        conn.execute("DELETE FROM auth_attempts WHERE email=?", (email,))
        conn.commit()


def register_user(email, display_name, password):
    email = (email or "").strip().lower()
    display_name = (display_name or "").strip()
    if not EMAIL_RE.fullmatch(email):
        return False, "Enter a valid email address."
    if not display_name or len(display_name) > 80:
        return False, "Enter a name (maximum 80 characters)."
    if not _valid_password(password):
        return False, "Use 10–128 characters with at least one letter and one number."

    password_hash, salt = _hash_password(password)
    now = datetime.now(timezone.utc).isoformat()
    try:
        with get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")

            first_user = (
                conn.execute("SELECT COUNT(*) AS n FROM users").fetchone()["n"] == 0
            )
            cur = conn.execute("""
                INSERT INTO users(email, display_name, password_hash, password_salt, is_admin, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (email, display_name, password_hash, salt, 1 if first_user else 0, now))
            user_id = cur.lastrowid
            # Preserve the existing global watchlist by assigning it to the first account only.
            if first_user:
                from marketmind.watchlist import load_legacy_watchlist
                for symbol in load_legacy_watchlist():
                    conn.execute("INSERT OR IGNORE INTO user_watchlists(user_id, symbol, created_at) VALUES (?, ?, ?)", (user_id, symbol, now))
            conn.commit()
    except Exception as exc:
        if "UNIQUE" in str(exc).upper():
            return False, "An account with this email already exists."
        return False, "Account creation failed. Please try again."
    return True, "Account created. You can now sign in."


def authenticate_user(email, password):
    email = (email or "").strip().lower()
    now = time.time()
    with get_connection() as conn:
        attempt = conn.execute("SELECT failed_count, locked_until FROM auth_attempts WHERE email=?", (email,)).fetchone()
        if attempt and attempt["locked_until"] > now:
            return None, "Too many failed attempts. Try again in 15 minutes."
        row = conn.execute("SELECT * FROM users WHERE email=? AND is_active=1", (email,)).fetchone()

    if row is None:
        _hash_password(password or "", _DUMMY_PASSWORD_SALT)
        _record_failed_attempt(email)
        return None, "Email or password is incorrect."
    candidate, _ = _hash_password(password or "", row["password_salt"])
    if not hmac.compare_digest(candidate, row["password_hash"]):
        _record_failed_attempt(email)
        return None, "Email or password is incorrect."

    _clear_failed_attempts(email)
    with get_connection() as conn:
        conn.execute("UPDATE users SET last_login_at=? WHERE id=?", (datetime.now(timezone.utc).isoformat(), row["id"]))
        conn.commit()
    return {"id": row["id"], "email": row["email"], "display_name": row["display_name"], "is_admin": bool(row["is_admin"])}, None


def current_user():
    import streamlit as st

    user = st.session_state.get("marketmind_user")
    last_activity = st.session_state.get("marketmind_last_activity")

    if not user or not last_activity:
        return None

    now = time.time()

    if now - last_activity > SESSION_SECONDS:
        logout_user()
        return None

    # Refresh the timer whenever the user interacts with the app.
    st.session_state["marketmind_last_activity"] = now

    return user


def logout_user():
    import streamlit as st
    for key in list(st.session_state.keys()):
        if key.startswith("marketmind_"):
            del st.session_state[key]


def require_login():
    """Render sign-in/sign-up when needed; return True only for an active session."""
    import streamlit as st
    initialize_accounts()
    user = current_user()
    if user:
        with st.sidebar:
            st.caption("Signed in as")
            st.write("**{}**".format(user["display_name"]))
            if st.button("Log out", key="marketmind_logout"):
                logout_user()
                st.rerun()
        return True

    st.title("MarketMind AI")
    st.caption("Global Equity Research & Intelligence Platform")
    sign_in, sign_up = st.tabs(["Log in", "Create account"])

    with sign_in:
        with st.form("marketmind_login_form"):
            email = st.text_input("Email", key="marketmind_login_email")
            password = st.text_input("Password", type="password", key="marketmind_login_password")
            submitted = st.form_submit_button("Log in", type="primary", use_container_width=True)
        if submitted:
            account, error = authenticate_user(email, password)
            if error:
                st.error(error)
            else:
                st.session_state["marketmind_user"] = account
                st.session_state["marketmind_last_activity"] = time.time()
                st.rerun()

    with sign_up:
        st.caption("Create a free account. Your watchlist is private to your account.")
        with st.form("marketmind_register_form"):
            name = st.text_input("Name", key="marketmind_register_name")
            email = st.text_input("Email address", key="marketmind_register_email")
            password = st.text_input("Password", type="password", key="marketmind_register_password")
            confirm = st.text_input("Confirm password", type="password", key="marketmind_register_confirm")
            submitted = st.form_submit_button("Create account", type="primary", use_container_width=True)
        if submitted:
            if password != confirm:
                st.error("Passwords do not match.")
            else:
                ok, message = register_user(email, name, password)
                if ok:
                    st.success(message)
                else:
                    st.error(message)
    st.info("Password requirements: 10–128 characters, including at least one letter and one number.")
    st.caption("MarketMind AI is an educational research platform, not investment advice.")
    return False
