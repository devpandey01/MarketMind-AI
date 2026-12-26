
from typing import Any, Dict, List, Optional

from marketmind.database import (
    initialize_database,
    get_stock_history,
)


def get_stock_history_data(
    symbol: str,
    limit: int = 365
) -> List[Dict[str, Any]]:
    """Retrieve saved monitoring records without calling IndianAPI."""

    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError("A valid stock symbol is required.")

    initialize_database()

    records = get_stock_history(
        symbol.strip().upper(),
        limit
    )

    # Database returns newest first.
    return list(reversed(records))


def compare_latest_snapshots(
    records: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """Compare the latest two available monitoring snapshots."""

    if not records:
        return {
            "available": False,
            "message": "No monitoring history is available."
        }

    latest = records[-1]

    if len(records) < 2:
        return {
            "available": True,
            "comparison_available": False,
            "latest": latest,
            "message": (
                "A previous snapshot is required "
                "to calculate historical changes."
            )
        }

    previous = records[-2]

    latest_score = latest.get("health_score")
    previous_score = previous.get("health_score")

    latest_coverage = latest.get("coverage")
    previous_coverage = previous.get("coverage")

    score_change = None
    coverage_change = None

    if latest_score is not None and previous_score is not None:
        score_change = round(
            float(latest_score) - float(previous_score),
            2
        )

    if latest_coverage is not None and previous_coverage is not None:
        coverage_change = round(
            float(latest_coverage) - float(previous_coverage),
            2
        )

    return {
        "available": True,
        "comparison_available": True,
        "latest": latest,
        "previous": previous,
        "score_change": score_change,
        "coverage_change": coverage_change,
        "classification_changed": (
            latest.get("health_label")
            != previous.get("health_label")
        ),
    }


def generate_monitoring_alerts(
    records: List[Dict[str, Any]],
    score_threshold: float = 5.0,
    coverage_threshold: float = 15.0
) -> List[Dict[str, str]]:
    """Generate informational alerts from saved historical records."""

    comparison = compare_latest_snapshots(records)

    if not comparison.get("comparison_available"):
        return []

    alerts = []

    score_change = comparison.get("score_change")
    coverage_change = comparison.get("coverage_change")

    if score_change is not None and score_change <= -score_threshold:
        alerts.append({
            "severity": "warning",
            "title": "Financial health score declined",
            "message": (
                f"Score changed by {score_change} points "
                "compared with the previous snapshot."
            )
        })

    if score_change is not None and score_change >= score_threshold:
        alerts.append({
            "severity": "info",
            "title": "Financial health score improved",
            "message": (
                f"Score changed by +{score_change} points "
                "compared with the previous snapshot."
            )
        })

    if (
        coverage_change is not None
        and coverage_change <= -coverage_threshold
    ):
        alerts.append({
            "severity": "warning",
            "title": "Data coverage declined",
            "message": (
                f"Coverage changed by {coverage_change} percentage points."
            )
        })

    if comparison.get("classification_changed"):
        alerts.append({
            "severity": "info",
            "title": "Financial health classification changed",
            "message": (
                f"Classification changed from "
                f"{comparison['previous'].get('health_label')} to "
                f"{comparison['latest'].get('health_label')}."
            )
        })

    return alerts
