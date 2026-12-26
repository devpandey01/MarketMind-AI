
import os
from pathlib import Path
from typing import Any, Dict, Optional

import requests
from dotenv import load_dotenv


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(ENV_FILE)

REQUEST_TIMEOUT = 15


# --------------------------------------------------
# CUSTOM ERROR
# --------------------------------------------------

class N8nAutomationError(Exception):
    """Raised when communication with n8n fails."""
    pass


# --------------------------------------------------
# WEBHOOK URL
# --------------------------------------------------

def get_n8n_webhook_url() -> str:
    """Read the n8n webhook URL from environment variables."""

    webhook_url = os.getenv("MARKETMIND_N8N_WEBHOOK_URL", "").strip()

    if not webhook_url:
        raise N8nAutomationError(
            "MARKETMIND_N8N_WEBHOOK_URL is missing from .env"
        )

    if not webhook_url.startswith(("http://", "https://")):
        raise N8nAutomationError(
            "Invalid n8n webhook URL. Use HTTP or HTTPS."
        )

    return webhook_url


# --------------------------------------------------
# SEND EVENT TO N8N
# --------------------------------------------------

def send_n8n_event(
    payload: Dict[str, Any],
    webhook_url: Optional[str] = None
) -> Dict[str, Any]:
    """
    Send a JSON event to an n8n webhook.

    Returns the JSON response from n8n.
    """

    if not isinstance(payload, dict):
        raise N8nAutomationError(
            "Webhook payload must be a dictionary."
        )

    url = webhook_url or get_n8n_webhook_url()

    try:
        response = requests.post(
            url,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=REQUEST_TIMEOUT
        )

    except requests.Timeout as exc:
        raise N8nAutomationError(
            "n8n webhook request timed out."
        ) from exc

    except requests.ConnectionError as exc:
        raise N8nAutomationError(
            "Could not connect to n8n. Check that n8n is running."
        ) from exc

    except requests.RequestException as exc:
        raise N8nAutomationError(
            "Failed to send request to n8n."
        ) from exc

    if not 200 <= response.status_code < 300:
        error_body = response.text[:300]

        raise N8nAutomationError(
            "n8n returned HTTP "
            f"{response.status_code}: {error_body}"
        )

    try:
        result = response.json()

    except ValueError as exc:
        raise N8nAutomationError(
            "n8n returned a response that is not valid JSON."
        ) from exc

    if not isinstance(result, dict):
        raise N8nAutomationError(
            "Expected a JSON object in the n8n response."
        )

    return result


# --------------------------------------------------
# CONNECTION TEST
# --------------------------------------------------

def test_n8n_connection() -> Dict[str, Any]:
    """Send a basic connection-test event to n8n."""

    payload = {
        "source": "MarketMind AI",
        "action": "connection_test",
        "application": "MarketMind AI"
    }

    return send_n8n_event(payload)
