
import os
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from marketmind.api import app


TEST_TOKEN = "marketmind-test-token"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv(
        "MARKETMIND_SERVICE_TOKEN",
        TEST_TOKEN
    )

    return TestClient(app)


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_monitor_requires_token(client):
    response = client.post("/api/v1/monitor/TCS")

    assert response.status_code == 401


def test_monitor_rejects_invalid_token(client):
    response = client.post(
        "/api/v1/monitor/TCS",
        headers={"X-API-Key": "wrong-token"}
    )

    assert response.status_code == 401


def test_monitor_accepts_valid_token(client):
    mock_result = {
        "symbol": "TCS",
        "snapshot_id": 999,
        "already_monitored_today": False,
        "data_source": "IndianAPI",
        "data_type": "LIVE_API"
    }

    with patch(
        "marketmind.api.monitor_stock",
        return_value=mock_result
    ), patch(
        "marketmind.api.safely_record_run"
    ):
        response = client.post(
            "/api/v1/monitor/TCS",
            headers={"X-API-Key": TEST_TOKEN}
        )

    assert response.status_code == 200
    assert response.json()["status"] == "success"
    assert response.json()["result"]["symbol"] == "TCS"


def test_monitor_rejects_invalid_symbol(client):
    with patch("marketmind.api.monitor_stock") as mock_monitor:
        response = client.post(
            "/api/v1/monitor/TCS!",
            headers={"X-API-Key": TEST_TOKEN}
        )

    assert response.status_code == 400
    mock_monitor.assert_not_called()


def test_latest_requires_token(client):
    response = client.get(
        "/api/v1/monitor/TCS/latest"
    )

    assert response.status_code == 401


def test_latest_rejects_invalid_symbol(client):
    response = client.get(
        "/api/v1/monitor/INVALID%20SYMBOL/latest",
        headers={"X-API-Key": TEST_TOKEN}
    )

    assert response.status_code == 400


def test_latest_returns_snapshot(client):
    mock_snapshot = {
        "id": 999,
        "symbol": "TCS"
    }

    with patch(
        "marketmind.api.get_latest_snapshot",
        return_value=mock_snapshot
    ):
        response = client.get(
            "/api/v1/monitor/TCS/latest",
            headers={"X-API-Key": TEST_TOKEN}
        )

    assert response.status_code == 200
    assert response.json()["result"]["symbol"] == "TCS"


def test_history_rejects_invalid_symbol(client):
    response = client.get(
        "/api/v1/monitor/INVALID%20SYMBOL/history",
        headers={"X-API-Key": TEST_TOKEN}
    )

    assert response.status_code == 400


def test_history_returns_records(client):
    mock_history = [
        {"id": 1, "symbol": "TCS"},
        {"id": 2, "symbol": "TCS"}
    ]

    with patch(
        "marketmind.api.get_stock_history",
        return_value=mock_history
    ):
        response = client.get(
            "/api/v1/monitor/TCS/history?limit=30",
            headers={"X-API-Key": TEST_TOKEN}
        )

    assert response.status_code == 200
    assert response.json()["count"] == 2


def test_logs_requires_token(client):
    response = client.get(
        "/api/v1/monitoring/logs"
    )

    assert response.status_code == 401


def test_logs_rejects_invalid_symbol(client):
    response = client.get(
        "/api/v1/monitoring/logs?symbol=INVALID%20SYMBOL",
        headers={"X-API-Key": TEST_TOKEN}
    )

    assert response.status_code == 400


def test_logs_returns_records(client):
    mock_logs = [
        {"symbol": "TCS", "status": "SUCCESS"}
    ]

    with patch(
        "marketmind.api.get_monitoring_run_logs",
        return_value=mock_logs
    ):
        response = client.get(
            "/api/v1/monitoring/logs?symbol=TCS",
            headers={"X-API-Key": TEST_TOKEN}
        )

    assert response.status_code == 200
    assert response.json()["count"] == 1
