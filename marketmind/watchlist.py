"""User-scoped watchlists with a read-only legacy JSON migration source."""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from marketmind.database import get_connection

BASE_DIR = Path(__file__).resolve().parent.parent
WATCHLIST_FILE = BASE_DIR / "data" / "watchlist.json"


def is_valid_symbol(symbol):
    if not isinstance(symbol, str):
        return False
    return bool(re.fullmatch(r"[A-Z0-9]+([.-][A-Z0-9]+)*", symbol.strip().upper()))


def load_legacy_watchlist():
    if not WATCHLIST_FILE.exists():
        return []
    try:
        with open(WATCHLIST_FILE, "r", encoding="utf-8") as file:
            symbols = json.load(file)
        if not isinstance(symbols, list):
            return []
        return sorted({s.strip().upper() for s in symbols if is_valid_symbol(s)})
    except (json.JSONDecodeError, OSError):
        return []


def _active_user_id():
    try:
        import streamlit as st
        user = st.session_state.get("marketmind_user")
        if user and st.session_state.get("marketmind_authenticated_at"):
            return int(user["id"])
    except Exception:
        pass
    return None


def load_watchlist(user_id=None):
    user_id = user_id or _active_user_id()
    if user_id is None:
        return load_legacy_watchlist()
    with get_connection() as conn:
        rows = conn.execute("SELECT symbol FROM user_watchlists WHERE user_id=? ORDER BY symbol", (int(user_id),)).fetchall()
    return [row["symbol"] for row in rows]


def save_watchlist(watchlist, user_id=None):
    user_id = user_id or _active_user_id()
    if user_id is None:
        raise RuntimeError("A signed-in user is required to save a watchlist.")
    valid = sorted({str(s).strip().upper() for s in watchlist if is_valid_symbol(s)})
    now = datetime.now(timezone.utc).isoformat()
    with get_connection() as conn:
        conn.execute("DELETE FROM user_watchlists WHERE user_id=?", (int(user_id),))
        conn.executemany("INSERT INTO user_watchlists(user_id, symbol, created_at) VALUES (?, ?, ?)", [(int(user_id), s, now) for s in valid])
        conn.commit()


def add_to_watchlist(symbol, user_id=None):
    if not is_valid_symbol(symbol):
        return False
    user_id = user_id or _active_user_id()
    if user_id is None:
        return False
    symbol = symbol.strip().upper()
    with get_connection() as conn:
        cur = conn.execute("INSERT OR IGNORE INTO user_watchlists(user_id, symbol, created_at) VALUES (?, ?, ?)", (int(user_id), symbol, datetime.now(timezone.utc).isoformat()))
        conn.commit()
        return cur.rowcount > 0


def remove_from_watchlist(symbol, user_id=None):
    if not is_valid_symbol(symbol):
        return False
    user_id = user_id or _active_user_id()
    if user_id is None:
        return False
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM user_watchlists WHERE user_id=? AND symbol=?", (int(user_id), symbol.strip().upper()))
        conn.commit()
        return cur.rowcount > 0
