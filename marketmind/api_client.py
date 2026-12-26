
import os
import time
import threading
from pathlib import Path
from typing import Any, Optional
from collections import OrderedDict

import requests
from dotenv import load_dotenv


# --------------------------------------------------
# API CONFIGURATION
# --------------------------------------------------

BASE_URL = "https://stock.indianapi.in"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(ENV_FILE)

API_KEY = os.getenv("INDIANAPI_KEY")

REQUEST_TIMEOUT = 20

CACHE_TTL = 900          # 15 minutes
MAX_CACHE_ENTRIES = 256

VALID_PERIODS = {
    "1m", "6m", "1yr", "3yr", "5yr", "10yr", "max"
}

VALID_HISTORICAL_FILTERS = {
    "default", "price", "pe", "sm", "evebitda", "ptb", "mcs"
}

VALID_ENDPOINTS = {
    "/stock",
    "/historical_data"
}


# --------------------------------------------------
# CUSTOM API ERROR
# --------------------------------------------------

class IndianAPIError(Exception):
    """Custom exception for IndianAPI errors."""
    pass


# --------------------------------------------------
# SHARED IN-PROCESS CACHE
# --------------------------------------------------

_response_cache = OrderedDict()
_cache_lock = threading.RLock()

_inflight_locks = {}
_inflight_guard = threading.Lock()


def _make_cache_key(endpoint: str, params: Optional[dict]) -> tuple:
    """Build a stable cache key from the endpoint and parameters."""

    normalized_params = tuple(
        sorted(
            (str(key), str(value).strip())
            for key, value in (params or {}).items()
        )
    )

    return endpoint, normalized_params


def clear_api_cache() -> None:
    """Clear all cached IndianAPI responses."""

    with _cache_lock:
        _response_cache.clear()


def _get_cached_response(cache_key: tuple) -> Optional[Any]:
    """Return a valid cached response, if available."""

    now = time.monotonic()

    with _cache_lock:
        cached = _response_cache.get(cache_key)

        if cached is None:
            return None

        expires_at, data = cached

        if now >= expires_at:
            del _response_cache[cache_key]
            return None

        _response_cache.move_to_end(cache_key)

        return data


def _store_cached_response(cache_key: tuple, data: Any) -> None:
    """Store a successful API response with expiry."""

    with _cache_lock:
        _response_cache[cache_key] = (
            time.monotonic() + CACHE_TTL,
            data
        )

        _response_cache.move_to_end(cache_key)

        while len(_response_cache) > MAX_CACHE_ENTRIES:
            _response_cache.popitem(last=False)


# --------------------------------------------------
# COMMON API REQUEST
# --------------------------------------------------


def make_api_request(
    endpoint: str,
    params: Optional[dict] = None
) -> Any:
    """Send a validated GET request with caching and request deduplication."""

    if not API_KEY:
        raise IndianAPIError(
            "INDIANAPI_KEY is missing. Check your project .env file."
        )

    if endpoint not in VALID_ENDPOINTS:
        raise IndianAPIError(
            "Invalid or unsupported IndianAPI endpoint."
        )

    if params is not None and not isinstance(params, dict):
        raise ValueError(
            "API parameters must be supplied as a dictionary."
        )

    cache_key = _make_cache_key(endpoint, params)

    # Return immediately if a valid cached response exists.
    cached_data = _get_cached_response(cache_key)

    if cached_data is not None:
        return cached_data

    # Obtain a lock specific to this request.
    with _inflight_guard:
        request_lock = _inflight_locks.setdefault(
            cache_key,
            threading.Lock()
        )

    # Only one thread can fetch the same request at a time.
    with request_lock:

        # Another thread may have populated the cache while we waited.
        cached_data = _get_cached_response(cache_key)

        if cached_data is not None:
            return cached_data

        url = "{}{}".format(BASE_URL, endpoint)

        headers = {
            "X-Api-Key": API_KEY,
            "Accept": "application/json"
        }

        try:
            response = requests.get(
                url,
                headers=headers,
                params=params,
                timeout=REQUEST_TIMEOUT
            )

            if response.status_code == 429:
                raise IndianAPIError(
                    "IndianAPI rate limit reached. Check your API quota "
                    "before making another request."
                )

            if response.status_code in (401, 403):
                raise IndianAPIError(
                    "IndianAPI authentication failed. Check your API key "
                    "and account permissions."
                )

            if not response.ok:
                raise IndianAPIError(
                    "IndianAPI returned HTTP {}: {}".format(
                        response.status_code,
                        response.text[:300]
                    )
                )

            try:
                data = response.json()

            except ValueError as error:
                raise IndianAPIError(
                    "IndianAPI returned an invalid JSON response."
                ) from error

            if isinstance(data, dict):
                api_error = data.get("error")

                if api_error:
                    raise IndianAPIError(
                        "IndianAPI error: {}".format(api_error)
                    )

            _store_cached_response(cache_key, data)

            return data

        except IndianAPIError:
            raise

        except requests.Timeout as error:
            raise IndianAPIError(
                "IndianAPI request timed out after {} seconds.".format(
                    REQUEST_TIMEOUT
                )
            ) from error

        except requests.ConnectionError as error:
            raise IndianAPIError(
                "Unable to connect to IndianAPI. Check your internet connection."
            ) from error

        except requests.RequestException as error:
            raise IndianAPIError(
                "API request failed: {}".format(error)
            ) from error



# --------------------------------------------------
# HISTORICAL STOCK DATA
# --------------------------------------------------

def get_historical_data(
    stock_name: str,
    period: str = "1yr",
    data_filter: str = "default"
) -> dict:
    """Fetch historical stock data from IndianAPI."""

    if not isinstance(stock_name, str) or not stock_name.strip():
        raise ValueError(
            "Please provide a valid stock symbol."
        )

    if not isinstance(period, str):
        raise ValueError("Historical period must be a string.")

    if not isinstance(data_filter, str):
        raise ValueError("Historical filter must be a string.")

    period = period.strip().lower()
    data_filter = data_filter.strip().lower()

    if period not in VALID_PERIODS:
        raise ValueError(
            "Invalid period. Choose from: {}".format(
                ", ".join(sorted(VALID_PERIODS))
            )
        )

    if data_filter not in VALID_HISTORICAL_FILTERS:
        raise ValueError(
            "Invalid historical data filter."
        )

    data = make_api_request(
        endpoint="/historical_data",
        params={
            "stock_name": stock_name.strip(),
            "period": period,
            "filter": data_filter
        }
    )

    if not isinstance(data, dict):
        raise IndianAPIError(
            "Unexpected historical data response format."
        )

    if not isinstance(data.get("datasets"), list):
        raise IndianAPIError(
            "Historical response does not contain a valid datasets list."
        )

    return data



# --------------------------------------------------
# STOCK DETAILS
# --------------------------------------------------

def get_stock_details(company_name: str) -> dict:
    """Fetch detailed stock information by company name or symbol."""

    if not isinstance(company_name, str) or not company_name.strip():
        raise ValueError(
            "Please provide a valid company name or symbol."
        )

    data = make_api_request(
        endpoint="/stock",
        params={
            "name": company_name.strip()
        }
    )

    if not isinstance(data, dict):
        raise IndianAPIError(
            "Unexpected stock details response format."
        )

    return data
