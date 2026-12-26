
import os
import sys
import unittest
from unittest.mock import Mock, patch

from marketmind.automation import (
    N8nAutomationError,
    send_n8n_event,
    test_n8n_connection
)


TEST_URL = "http://localhost:5678/webhook-test/marketmind-test"


class TestMarketMindAutomation(unittest.TestCase):

    @patch("marketmind.automation.requests.post")
    def test_successful_webhook_request(self, mock_post):

        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "status": "success",
            "application": "MarketMind AI",
            "message": "n8n integration successful"
        }

        mock_post.return_value = mock_response

        result = send_n8n_event(
            {"symbol": "TCS"},
            webhook_url=TEST_URL
        )

        self.assertEqual(result["status"], "success")
        mock_post.assert_called_once()

    @patch.dict(os.environ, {"MARKETMIND_N8N_WEBHOOK_URL": ""})
    def test_missing_webhook_url(self):

        with self.assertRaises(N8nAutomationError):
            test_n8n_connection()

    @patch("marketmind.automation.requests.post")
    def test_http_error(self, mock_post):

        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"

        mock_post.return_value = mock_response

        with self.assertRaises(N8nAutomationError):
            send_n8n_event(
                {"symbol": "TCS"},
                webhook_url=TEST_URL
            )

    @patch("marketmind.automation.requests.post")
    def test_invalid_json_response(self, mock_post):

        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.side_effect = ValueError(
            "Invalid JSON"
        )

        mock_post.return_value = mock_response

        with self.assertRaises(N8nAutomationError):
            send_n8n_event(
                {"symbol": "TCS"},
                webhook_url=TEST_URL
            )

    @patch("marketmind.automation.requests.post")
    def test_connection_error(self, mock_post):

        import requests

        mock_post.side_effect = requests.ConnectionError(
            "Connection refused"
        )

        with self.assertRaises(N8nAutomationError):
            send_n8n_event(
                {"symbol": "TCS"},
                webhook_url=TEST_URL
            )


if __name__ == "__main__":

    if "--live" in sys.argv:
        try:
            result = test_n8n_connection()
            print("\nN8N CONNECTION SUCCESSFUL")
            print(result)

        except N8nAutomationError as exc:
            print("\nN8N CONNECTION FAILED")
            print(exc)
            sys.exit(1)

    else:
        unittest.main(argv=[sys.argv[0]])
