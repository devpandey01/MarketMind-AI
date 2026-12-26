
import os
import hmac

from pathlib import Path
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Query

from marketmind.data_service import validate_symbol
from marketmind.api_client import IndianAPIError

from marketmind.database import (
    initialize_database,
    get_latest_snapshot,
    get_stock_history
)

from marketmind.monitoring import monitor_stock

from marketmind.monitoring_logs import (
    initialize_monitoring_logs,
    record_monitoring_run,
    get_monitoring_run_logs
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize databases when the API starts."""

    initialize_database()
    initialize_monitoring_logs()

    yield


app = FastAPI(
    title="MarketMind AI Monitoring API",
    description=(
        "Live stock monitoring, financial health analysis, "
        "historical monitoring and execution logging."
    ),
    version="1.2.0",
    lifespan=lifespan
)


def verify_api_token(x_api_key: str = Header(default=None)):
    """Verify the monitoring API token."""

    expected_token = os.getenv(
        "MARKETMIND_SERVICE_TOKEN", ""
    ).strip()

    if not expected_token:
        raise HTTPException(
            status_code=503,
            detail="Monitoring service token is not configured."
        )

    if not x_api_key or not hmac.compare_digest(
        x_api_key, expected_token
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API token."
        )


def safely_record_run(**kwargs):
    """Prevent a logging failure from masking the monitor response."""

    try:
        record_monitoring_run(**kwargs)
    except Exception:
        # Monitoring result should remain available even if
        # execution logging encounters a database issue.
        pass


def normalize_api_symbol(symbol: str) -> str:
    """Normalize and validate a symbol for API endpoints."""

    try:
        return validate_symbol(symbol)
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "MarketMind AI",
        "service": "Stock Monitoring API"
    }


@app.post("/api/v1/monitor/{symbol}")
def run_stock_monitor(
    symbol: str,
    x_api_key: str = Header(default=None)
):
    verify_api_token(x_api_key)

    normalized_symbol = normalize_api_symbol(symbol)

    try:
        result = monitor_stock(normalized_symbol)

        safely_record_run(
            symbol=normalized_symbol,
            status="SUCCESS",
            snapshot_id=result.get("snapshot_id"),
            already_monitored_today=result.get(
                "already_monitored_today", False
            ),
            data_source=result.get("data_source")
        )

        return {
            "status": "success",
            "result": result
        }

    except IndianAPIError as error:
        safely_record_run(
            symbol=normalized_symbol,
            status="FAILED",
            error_message=str(error)
        )

        raise HTTPException(
            status_code=502,
            detail="Live market data provider request failed."
        )

    except ValueError as error:
        safely_record_run(
            symbol=normalized_symbol,
            status="FAILED",
            error_message=str(error)
        )

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        safely_record_run(
            symbol=normalized_symbol,
            status="FAILED",
            error_message="Unexpected monitoring service error."
        )

        raise HTTPException(
            status_code=500,
            detail="Unexpected monitoring service error."
        )


@app.get("/api/v1/monitor/{symbol}/latest")
def latest_stock_monitor(
    symbol: str,
    x_api_key: str = Header(default=None)
):
    verify_api_token(x_api_key)

    normalized_symbol = normalize_api_symbol(symbol)

    snapshot = get_latest_snapshot(normalized_symbol)

    if snapshot is None:
        raise HTTPException(
            status_code=404,
            detail="No monitoring snapshot found for this symbol."
        )

    return {
        "status": "success",
        "result": snapshot
    }


@app.get("/api/v1/monitor/{symbol}/history")
def stock_monitoring_history(
    symbol: str,
    limit: int = Query(default=30, ge=1, le=365),
    x_api_key: str = Header(default=None)
):
    verify_api_token(x_api_key)

    normalized_symbol = normalize_api_symbol(symbol)

    snapshots = get_stock_history(
        normalized_symbol,
        limit
    )

    return {
        "status": "success",
        "symbol": normalized_symbol,
        "count": len(snapshots),
        "history": snapshots
    }


@app.get("/api/v1/monitoring/logs")
def monitoring_execution_logs(
    limit: int = Query(default=100, ge=1, le=1000),
    symbol: str = Query(default=None),
    x_api_key: str = Header(default=None)
):
    verify_api_token(x_api_key)

    normalized_symbol = None

    if symbol is not None:
        normalized_symbol = normalize_api_symbol(symbol)

    logs = get_monitoring_run_logs(
        limit=limit,
        symbol=normalized_symbol
    )

    return {
        "status": "success",
        "count": len(logs),
        "logs": logs
    }
