import sqlite3
import pytest

import marketmind.auth as auth


@pytest.fixture
def test_db(tmp_path, monkeypatch):
    db_path = tmp_path / "test_auth.db"

    def temporary_connection():
        conn = sqlite3.connect(str(db_path), timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    monkeypatch.setattr(auth, "get_connection", temporary_connection)
    monkeypatch.setattr(auth, "initialize_database", lambda: None)

    monkeypatch.setattr(
        "marketmind.watchlist.load_legacy_watchlist",
        lambda: ["TCS", "INFY"]
    )

    auth.initialize_accounts()
    return db_path


def get_user_rows(db_path):
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM users ORDER BY id").fetchall()
    conn.close()
    return rows


def get_watchlist(db_path, user_id):
    conn = sqlite3.connect(str(db_path))
    rows = conn.execute(
        "SELECT symbol FROM user_watchlists WHERE user_id=? ORDER BY symbol",
        (user_id,)
    ).fetchall()
    conn.close()
    return [row[0] for row in rows]


def test_successful_registration_and_login(test_db):
    success, message = auth.register_user(
        "first@example.com",
        "First User",
        "StrongPassword123"
    )

    assert success is True

    account, error = auth.authenticate_user(
        "first@example.com",
        "StrongPassword123"
    )

    assert error is None
    assert account["email"] == "first@example.com"
    assert account["display_name"] == "First User"


def test_duplicate_email_rejected(test_db):
    auth.register_user(
        "first@example.com",
        "First User",
        "StrongPassword123"
    )

    success, message = auth.register_user(
        "FIRST@example.com",
        "Another User",
        "AnotherPassword123"
    )

    assert success is False
    assert "already exists" in message


def test_weak_password_rejected(test_db):
    success, message = auth.register_user(
        "first@example.com",
        "First User",
        "weak"
    )

    assert success is False


def test_incorrect_password_rejected(test_db):
    auth.register_user(
        "first@example.com",
        "First User",
        "StrongPassword123"
    )

    account, error = auth.authenticate_user(
        "first@example.com",
        "WrongPassword123"
    )

    assert account is None
    assert error == "Email or password is incorrect."


def test_unknown_email_rejected(test_db):
    account, error = auth.authenticate_user(
        "unknown@example.com",
        "StrongPassword123"
    )

    assert account is None
    assert error == "Email or password is incorrect."


def test_failed_login_lockout(test_db):
    auth.register_user(
        "first@example.com",
        "First User",
        "StrongPassword123"
    )

    for _ in range(auth.MAX_FAILED_ATTEMPTS):
        auth.authenticate_user(
            "first@example.com",
            "WrongPassword123"
        )

    account, error = auth.authenticate_user(
        "first@example.com",
        "StrongPassword123"
    )

    assert account is None
    assert "Too many failed attempts" in error


def test_first_user_is_admin(test_db):
    auth.register_user(
        "first@example.com",
        "First User",
        "StrongPassword123"
    )

    users = get_user_rows(test_db)

    assert len(users) == 1
    assert users[0]["is_admin"] == 1


def test_second_user_is_not_admin(test_db):
    auth.register_user(
        "first@example.com",
        "First User",
        "StrongPassword123"
    )

    auth.register_user(
        "second@example.com",
        "Second User",
        "StrongPassword456"
    )

    users = get_user_rows(test_db)

    assert users[0]["is_admin"] == 1
    assert users[1]["is_admin"] == 0


def test_watchlists_are_isolated(test_db):
    auth.register_user(
        "first@example.com",
        "First User",
        "StrongPassword123"
    )

    auth.register_user(
        "second@example.com",
        "Second User",
        "StrongPassword456"
    )

    users = get_user_rows(test_db)

    first_id = users[0]["id"]
    second_id = users[1]["id"]

    assert get_watchlist(test_db, first_id) == ["INFY", "TCS"]
    assert get_watchlist(test_db, second_id) == []

    conn = sqlite3.connect(str(test_db))
    conn.execute(
        "INSERT INTO user_watchlists(user_id, symbol, created_at) VALUES (?, ?, ?)",
        (second_id, "AAPL", "2026-12-26")
    )
    conn.commit()
    conn.close()

    assert get_watchlist(test_db, first_id) == ["INFY", "TCS"]
    assert get_watchlist(test_db, second_id) == ["AAPL"]

def test_session_remains_active(test_db, monkeypatch):
    import sys
    from unittest.mock import MagicMock

    session_state = {
        "marketmind_user": {"id": 1, "email": "first@example.com"},
        "marketmind_last_activity": 1000.0,
        "marketmind_other_data": "preserved"
    }

    fake_streamlit = MagicMock()
    fake_streamlit.session_state = session_state

    monkeypatch.setitem(sys.modules, "streamlit", fake_streamlit)
    monkeypatch.setattr(auth.time, "time", lambda: 1000.0 + 3600)

    user = auth.current_user()

    assert user["id"] == 1
    assert session_state["marketmind_last_activity"] == 4600.0


def test_expired_session_is_logged_out(test_db, monkeypatch):
    import sys
    from unittest.mock import MagicMock

    session_state = {
        "marketmind_user": {"id": 1},
        "marketmind_last_activity": 1000.0,
        "marketmind_other_data": "temporary"
    }

    fake_streamlit = MagicMock()
    fake_streamlit.session_state = session_state

    monkeypatch.setitem(sys.modules, "streamlit", fake_streamlit)
    monkeypatch.setattr(
        auth.time,
        "time",
        lambda: 1000.0 + auth.SESSION_SECONDS + 1
    )

    user = auth.current_user()

    assert user is None
    assert not any(
        key.startswith("marketmind_")
        for key in session_state
    )


def test_logout_clears_marketmind_session():
    import sys
    from unittest.mock import MagicMock

    session_state = {
        "marketmind_user": {"id": 1},
        "marketmind_last_activity": 1000.0,
        "marketmind_other_data": "temporary",
        "unrelated_key": "preserved"
    }

    fake_streamlit = MagicMock()
    fake_streamlit.session_state = session_state

    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setitem(sys.modules, "streamlit", fake_streamlit)

    try:
        auth.logout_user()
    finally:
        monkeypatch.undo()

    assert "unrelated_key" in session_state
    assert not any(
        key.startswith("marketmind_")
        for key in session_state
    )