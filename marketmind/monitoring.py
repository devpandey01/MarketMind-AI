
from copy import deepcopy
from datetime import datetime
from typing import Any, Dict
from zoneinfo import ZoneInfo

from marketmind.data_service import (
    validate_symbol,
    get_live_fundamental_data,
    calculate_live_financial_health_score,
    classify_live_financial_health
)

from marketmind.database import (
    save_snapshot,
    get_latest_snapshot
)


INDIA_TZ = ZoneInfo("Asia/Kolkata")
UTC_TZ = ZoneInfo("UTC")


def monitor_stock(symbol: str) -> Dict[str, Any]:
    """Monitor a stock once per Indian calendar day."""

    symbol = validate_symbol(symbol)

    latest = get_latest_snapshot(symbol)

    if latest is not None:
        try:
            recorded_at = datetime.fromisoformat(
                latest["observed_at"]
            )

            if recorded_at.tzinfo is None:
                recorded_at = recorded_at.replace(
                    tzinfo=UTC_TZ
                )

            recorded_date = recorded_at.astimezone(
                INDIA_TZ
            ).date()

            today = datetime.now(INDIA_TZ).date()

            if recorded_date == today:
                existing_result = deepcopy(
                    latest["payload"]
                )

                existing_result["snapshot_id"] = latest["id"]
                existing_result["already_monitored_today"] = True

                return existing_result

        except (KeyError, TypeError, ValueError, OverflowError):
            # Invalid cached metadata: fetch fresh data instead.
            pass

    live_data = get_live_fundamental_data(symbol)

    if live_data.get("data_type") != "LIVE_API":
        raise ValueError(
            "Monitoring accepts LIVE_API data only."
        )

    ratios = live_data.get("ratios") or {}

    score, breakdown, coverage = (
        calculate_live_financial_health_score(ratios)
    )

    classification, explanation = (
        classify_live_financial_health(score)
    )

    result = {
        "symbol": symbol,
        "company": live_data.get("company", {}),
        "key_metrics": live_data.get("key_metrics", {}),
        "ratios": ratios,
        "interpretations": live_data.get("interpretations", {}),
        "financial_health": {
            "score": score,
            "classification": classification,
            "explanation": explanation,
            "coverage": coverage,
            "score_breakdown": breakdown
        },
        "data_source": "IndianAPI",
        "data_type": "LIVE_API",
        "already_monitored_today": False
    }

    snapshot_id = save_snapshot(result)
    result["snapshot_id"] = snapshot_id

    return result
