
import os
from concurrent.futures import ThreadPoolExecutor

import pytest

from marketmind.auth import (
    authenticate_user,
    register_user,
)
from marketmind.database import (
    get_connection,
    get_latest_snapshot,
    get_stock_history,
    initialize_database,
    save_snapshot,
)
from marketmind.monitoring_logs import (
    initialize_monitoring_logs,
    record_monitoring_run,
    get_monitoring_run_logs,
)
from marketmind.watchlist import (
    add_to_watchlist,
    load_watchlist,
    save_watchlist,
)


@pytest.fixture(autouse=True)
def isolated_postgres_database(monkeypatch):
    """
    Run only against an explicitly configured disposable PostgreSQL database.

    These tests truncate tables. Never use a production database URL here.
    """

    test_url = os.getenv("MARKETMIND_TEST_DATABASE_URL")

    if not test_url:
        pytest.skip("MARKETMIND_TEST_DATABASE_URL is not configured.")

    if os.getenv("MARKETMIND_ALLOW_DESTRUCTIVE_TESTS") != "YES":
        pytest.skip("Destructive PostgreSQL tests are not explicitly enabled.")

    monkeypatch.setenv("DATABASE_URL", test_url)

    initialize_database()
    from marketmind.auth import initialize_accounts
    initialize_accounts()
    initialize_monitoring_logs()

    def clear_tables():
        with get_connection() as conn:
            conn.execute("""
                TRUNCATE TABLE
                    monitoring_run_logs,
                    stock_snapshots,
                    user_watchlists,
                    auth_attempts,
                    users
                RESTART IDENTITY CASCADE
            """)

    clear_tables()

    yield

    clear_tables()


def test_00_concurrent_registration_creates_one_admin():
    """Only one concurrent first registration should become admin."""

    def register(index):
        return register_user(
            "concurrent{}@example.com".format(index),
            "Test User {}".format(index),
            "MarketMindTest123"
        )

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(register, range(8)))

    assert all(success for success, _ in results)

    with get_connection() as conn:
        result = conn.execute("""
            SELECT
                COUNT(*) AS total_users,
                COUNT(*) FILTER (WHERE is_admin = 1) AS admin_users
            FROM users
        """).fetchone()

    assert result["total_users"] == 8
    assert result["admin_users"] == 1


def test_registration_and_password_authentication():
    success, message = register_user(
        "login@example.com",
        "Login Test",
        "MarketMindTest123"
    )

    assert success, message

    user, error = authenticate_user(
        "login@example.com",
        "MarketMindTest123"
    )

    assert error is None
    assert user is not None
    assert user["email"] == "login@example.com"


def test_duplicate_email_is_case_insensitive():
    first, _ = register_user(
        "duplicate@example.com",
        "First User",
        "MarketMindTest123"
    )

    second, message = register_user(
        "DUPLICATE@example.com",
        "Second User",
        "MarketMindTest123"
    )

    assert first is True
    assert second is False
    assert "already exists" in message.lower()


def test_watchlists_are_isolated_between_users():
    register_user(
        "userone@example.com",
        "User One",
        "MarketMindTest123"
    )

    register_user(
        "usertwo@example.com",
        "User Two",
        "MarketMindTest123"
    )

    user_one, _ = authenticate_user(
        "userone@example.com",
        "MarketMindTest123"
    )

    user_two, _ = authenticate_user(
        "usertwo@example.com",
        "MarketMindTest123"
    )

    save_watchlist([], user_id=user_one["id"])
    save_watchlist([], user_id=user_two["id"])

    assert add_to_watchlist("TCS", user_id=user_one["id"])
    assert add_to_watchlist("INFY", user_id=user_two["id"])

    assert load_watchlist(user_id=user_one["id"]) == ["TCS"]
    assert load_watchlist(user_id=user_two["id"]) == ["INFY"]


def test_stock_snapshot_save_and_retrieval():
    payload = {
        "symbol": "TEST",
        "data_type": "LIVE_API",
        "data_source": "TEST_SOURCE",
        "company": {
            "company_name": "Test Company",
            "industry": "Technology",
            "nse_price": 125.50,
            "bse_price": None,
        },
        "financial_health": {
            "score": 92.0,
            "classification": "Strong",
            "coverage": 100.0,
        },
    }

    snapshot_id = save_snapshot(payload)

    assert snapshot_id is not None

    latest = get_latest_snapshot("TEST")

    assert latest is not None
    assert latest["id"] == snapshot_id
    assert latest["symbol"] == "TEST"
    assert latest["payload"]["company"]["company_name"] == "Test Company"

    history = get_stock_history("TEST")

    assert len(history) == 1
    assert history[0]["id"] == snapshot_id


def test_monitoring_log_save_and_retrieval():
    log_id = record_monitoring_run(
        symbol="TEST",
        status="SUCCESS",
        snapshot_id=None,
        already_monitored_today=False,
        error_message=None,
        data_source="TEST_SOURCE",
    )

    assert log_id is not None

    logs = get_monitoring_run_logs(
        limit=10,
        symbol="TEST"
    )

    assert len(logs) == 1
    assert logs[0]["id"] == log_id
    assert logs[0]["symbol"] == "TEST"
    assert logs[0]["status"] == "SUCCESS"
