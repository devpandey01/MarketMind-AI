
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Any, Dict, List


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_PATH = PROJECT_ROOT / "data" / "marketmind_monitoring.db"


def initialize_monitoring_logs():
    """Create the monitoring execution log table."""

    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(str(DATABASE_PATH), timeout=30) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS monitoring_run_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                executed_at TEXT NOT NULL,
                status TEXT NOT NULL,
                snapshot_id INTEGER,
                already_monitored_today INTEGER DEFAULT 0,
                error_message TEXT,
                data_source TEXT
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_monitoring_logs_symbol_time
            ON monitoring_run_logs (symbol, executed_at)
        """)

        connection.commit()


def record_monitoring_run(
    symbol: str,
    status: str,
    snapshot_id: Optional[int] = None,
    already_monitored_today: bool = False,
    error_message: Optional[str] = None,
    data_source: Optional[str] = None,
) -> int:
    """Record one API monitoring execution."""

    initialize_monitoring_logs()

    with sqlite3.connect(str(DATABASE_PATH), timeout=30) as connection:
        cursor = connection.execute("""
            INSERT INTO monitoring_run_logs (
                symbol,
                executed_at,
                status,
                snapshot_id,
                already_monitored_today,
                error_message,
                data_source
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            symbol.strip().upper(),
            datetime.now(timezone.utc).isoformat(),
            status,
            snapshot_id,
            int(already_monitored_today),
            error_message,
            data_source
        ))

        connection.commit()
        return cursor.lastrowid


def get_monitoring_run_logs(
    limit: int = 100,
    symbol: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Retrieve recent monitoring execution logs."""

    initialize_monitoring_logs()

    limit = max(1, min(int(limit), 1000))

    with sqlite3.connect(str(DATABASE_PATH), timeout=30) as connection:
        connection.row_factory = sqlite3.Row

        if symbol and symbol.strip():
            rows = connection.execute("""
                SELECT *
                FROM monitoring_run_logs
                WHERE symbol = ?
                ORDER BY executed_at DESC
                LIMIT ?
            """, (symbol.strip().upper(), limit)).fetchall()
        else:
            rows = connection.execute("""
                SELECT *
                FROM monitoring_run_logs
                ORDER BY executed_at DESC
                LIMIT ?
            """, (limit,)).fetchall()

    return [dict(row) for row in rows]
