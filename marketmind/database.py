
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_PATH = PROJECT_ROOT / "data" / "marketmind_monitoring.db"


def get_connection():
    """Create a SQLite connection."""

    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(
        str(DATABASE_PATH),
        timeout=30
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 30000")
    connection.execute("PRAGMA journal_mode = WAL")

    return connection


def initialize_database():
    """Create monitoring tables if they do not exist."""

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS stock_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                observed_at TEXT NOT NULL,
                company_name TEXT,
                industry TEXT,
                current_price REAL,
                health_score REAL,
                health_label TEXT,
                coverage REAL,
                data_source TEXT NOT NULL,
                data_type TEXT NOT NULL,
                payload_json TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_stock_snapshots_symbol_time
            ON stock_snapshots (symbol, observed_at)
        """)

        connection.commit()


def save_snapshot(payload: Dict[str, Any]) -> int:
    """Save one live stock-monitoring snapshot."""

    if payload.get("data_type") != "LIVE_API":
        raise ValueError(
            "Only verified LIVE_API data can be stored."
        )

    company = payload.get("company", {})
    health = payload.get("financial_health", {})

    observed_at = datetime.now(
        timezone.utc
    ).isoformat()

    current_price = (
        company.get("nse_price")
        or company.get("bse_price")
    )

    serialized_payload = json.dumps(
        payload,
        default=str
    )

    with get_connection() as connection:

        cursor = connection.execute("""
            INSERT INTO stock_snapshots (
                symbol,
                observed_at,
                company_name,
                industry,
                current_price,
                health_score,
                health_label,
                coverage,
                data_source,
                data_type,
                payload_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            payload["symbol"],
            observed_at,
            company.get("company_name"),
            company.get("industry"),
            current_price,
            health.get("score"),
            health.get("classification"),
            health.get("coverage"),
            payload.get("data_source"),
            payload.get("data_type"),
            serialized_payload
        ))

        connection.commit()

        return cursor.lastrowid


def get_latest_snapshot(symbol: str):
    """Return the latest saved snapshot for a symbol."""

    symbol = symbol.strip().upper()

    with get_connection() as connection:

        row = connection.execute("""
            SELECT *
            FROM stock_snapshots
            WHERE symbol = ?
            ORDER BY observed_at DESC
            LIMIT 1
        """, (symbol,)).fetchone()

    if row is None:
        return None

    result = dict(row)
    result["payload"] = json.loads(
        result.pop("payload_json")
    )

    return result



def get_stock_history(symbol: str, limit: int = 30):
    """Return recent monitoring snapshots for a stock."""

    symbol = symbol.strip().upper()

    limit = max(1, min(int(limit), 365))

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT
                id,
                symbol,
                observed_at,
                company_name,
                industry,
                current_price,
                health_score,
                health_label,
                coverage,
                data_source,
                data_type
            FROM stock_snapshots
            WHERE symbol = ?
            ORDER BY observed_at DESC
            LIMIT ?
        """, (symbol, limit)).fetchall()

    return [dict(row) for row in rows]
