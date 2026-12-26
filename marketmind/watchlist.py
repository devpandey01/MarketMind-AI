
"""User-scoped watchlists with a read-only legacy JSON migration source."""

import json
import re
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

from marketmind.database import (
    get_connection,
    get_placeholder,
    is_postgres,
)


BASE_DIR = Path(__file__).resolve().parent.parent
WATCHLIST_FILE = BASE_DIR / "data" / "watchlist.json"


def is_valid_symbol(symbol):
    """Validate a stock symbol."""

    if not isinstance(symbol, str):
        return False

    return bool(
        re.fullmatch(
            r"[A-Z0-9]+([.-][A-Z0-9]+)*",
            symbol.strip().upper()
        )
    )


def _normalise_symbols(symbols):
    """Return sorted, unique, valid uppercase symbols."""

    if not isinstance(symbols, (list, tuple, set)):
        return []

    valid_symbols = {
        symbol.strip().upper()
        for symbol in symbols
        if is_valid_symbol(symbol)
    }

    return sorted(valid_symbols)


def load_legacy_watchlist():
    """Read the old JSON watchlist without modifying it."""

    if not WATCHLIST_FILE.exists():
        return []

    try:
        with WATCHLIST_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)

        return _normalise_symbols(data)

    except (OSError, json.JSONDecodeError, TypeError):
        return []


def _active_user_id():
    """Return the authenticated user's ID from the Streamlit session."""

    try:
        user = st.session_state.get("marketmind_user")

        # Keep this key consistent with auth.py.
        last_activity = st.session_state.get(
            "marketmind_last_activity"
        )

        if user and last_activity:
            return int(user["id"])

    except (KeyError, TypeError, ValueError):
        pass

    return None


def load_watchlist(user_id=None):
    """Load a user's watchlist, or the legacy list if no user is active."""

    if user_id is None:
        user_id = _active_user_id()

    if user_id is None:
        return load_legacy_watchlist()

    p = get_placeholder()

    with get_connection() as conn:
        rows = conn.execute("""
            SELECT symbol
            FROM user_watchlists
            WHERE user_id={}
            ORDER BY symbol
        """.format(p), (user_id,)).fetchall()

    return [row["symbol"] for row in rows]


def save_watchlist(watchlist, user_id=None):
    """Replace a user's watchlist with validated symbols."""

    if user_id is None:
        user_id = _active_user_id()

    if user_id is None:
        return None

    symbols = _normalise_symbols(watchlist)
    now = datetime.now(timezone.utc).isoformat()
    p = get_placeholder()

    with get_connection() as conn:

        conn.execute(
            "DELETE FROM user_watchlists WHERE user_id={}".format(p),
            (user_id,)
        )

        if symbols:
            query = """
                INSERT INTO user_watchlists(
                    user_id, symbol, created_at
                )
                VALUES ({p}, {p}, {p})
            """.format(p=p)

            conn.executemany(
                query,
                [
                    (user_id, symbol, now)
                    for symbol in symbols
                ]
            )

    return None


def add_to_watchlist(symbol, user_id=None):
    """Add a symbol to the active user's watchlist."""

    if not is_valid_symbol(symbol):
        return False

    if user_id is None:
        user_id = _active_user_id()

    if user_id is None:
        return False

    symbol = symbol.strip().upper()
    now = datetime.now(timezone.utc).isoformat()
    p = get_placeholder()

    if is_postgres():
        query = """
            INSERT INTO user_watchlists(
                user_id, symbol, created_at
            )
            VALUES ({p}, {p}, {p})
            ON CONFLICT(user_id, symbol) DO NOTHING
        """.format(p=p)
    else:
        query = """
            INSERT OR IGNORE INTO user_watchlists(
                user_id, symbol, created_at
            )
            VALUES ({p}, {p}, {p})
        """.format(p=p)

    with get_connection() as conn:
        cursor = conn.execute(
            query,
            (user_id, symbol, now)
        )

    return cursor.rowcount > 0


def remove_from_watchlist(symbol, user_id=None):
    """Remove a symbol from the active user's watchlist."""

    if not is_valid_symbol(symbol):
        return False

    if user_id is None:
        user_id = _active_user_id()

    if user_id is None:
        return False

    symbol = symbol.strip().upper()
    p = get_placeholder()

    with get_connection() as conn:
        cursor = conn.execute("""
            DELETE FROM user_watchlists
            WHERE user_id={} AND symbol={}
        """.format(p, p), (user_id, symbol))

    return cursor.rowcount > 0
