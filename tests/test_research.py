
import json
from pathlib import Path
from unittest.mock import patch

import marketmind.data_service as data_service

from marketmind.research import (
    prepare_research_context,
    prepare_llm_research_context
)


# --------------------------------------------------
# LOAD SAVED API RESPONSE
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

SAVED_DATA_FILE = (
    BASE_DIR
    / "data"
    / "api_inspection"
    / "TCS_fundamentals.json"
)

if not SAVED_DATA_FILE.exists():
    raise FileNotFoundError(
        f"Saved TCS API response not found: {SAVED_DATA_FILE}"
    )

with open(SAVED_DATA_FILE, "r") as file:
    raw_response = json.load(file)


# --------------------------------------------------
# TEST LIVE DATA NORMALIZATION
# --------------------------------------------------

print("\nLoading saved TCS API response...")

# Replace the API request with the locally saved response.
with patch.object(
    data_service,
    "get_stock_details",
    return_value=raw_response
):

    live_data = data_service.get_live_fundamental_data("TCS")


# --------------------------------------------------
# TEST RESEARCH CONTEXT
# --------------------------------------------------

print("\nPreparing research context...")

context = prepare_research_context(
    "TCS",
    live_data
)

assert context["data_type"] == "LIVE_API"
assert context["data_source"] == "IndianAPI"

assert context["company"]["symbol"] == "TCS"
assert context["company"]["name"]

assert isinstance(context["financial_ratios"], dict)
assert isinstance(context["financial_health"], dict)

assert "latest_income_statement" in context
assert "latest_balance_sheet" in context
assert "latest_cash_flow" in context

print("\n" + "=" * 55)
print("RESEARCH CONTEXT TEST")
print("=" * 55)

print("Company:", context["company"]["name"])
print("Symbol:", context["company"]["symbol"])
print("Industry:", context["company"]["sector"])
print("P/E Ratio:", context["company"]["pe_ratio"])
print(
    "Net Profit Margin:",
    context["financial_ratios"].get("net_profit_margin")
)
print(
    "Financial Health Score:",
    context["financial_health"]["score"]
)
print(
    "Classification:",
    context["financial_health"]["classification"]
)
print(
    "Data Coverage:",
    context["financial_health"]["coverage"]
)
print("Data Source:", context["data_source"])
print("Data Type:", context["data_type"])


# --------------------------------------------------
# TEST LLM RESEARCH CONTEXT
# --------------------------------------------------

print("\nPreparing LLM research context...")

llm_context = prepare_llm_research_context(context)

assert llm_context["data_type"] == "LIVE_API"
assert llm_context["data_source"] == "IndianAPI"

assert "company_information" in llm_context
assert "valuation" in llm_context
assert "profitability" in llm_context
assert "growth" in llm_context
assert "financial_position" in llm_context
assert "cash_flow" in llm_context
assert "financial_health" in llm_context
assert "financial_statements" in llm_context

print("LLM context prepared successfully.")
print("LLM data source:", llm_context["data_source"])


# --------------------------------------------------
# TEST SAMPLE DATA REJECTION
# --------------------------------------------------

print("\nTesting sample data rejection...")

try:

    prepare_research_context(
        "TCS",
        {
            "symbol": "TCS",
            "data_type": "SAMPLE"
        }
    )

    raise AssertionError(
        "Sample data was incorrectly accepted."
    )

except ValueError as error:

    assert "live IndianAPI data" in str(error)

    print("Sample data correctly rejected.")


# --------------------------------------------------
# TEST SYMBOL MISMATCH
# --------------------------------------------------

print("\nTesting symbol mismatch...")

try:

    prepare_research_context(
        "INFY",
        live_data
    )

    raise AssertionError(
        "Mismatched company data was incorrectly accepted."
    )

except ValueError as error:

    assert "does not match" in str(error)

    print("Symbol mismatch correctly rejected.")


# --------------------------------------------------
# FINAL RESULT
# --------------------------------------------------

print("\n" + "=" * 55)
print("ALL RESEARCH TESTS PASSED")
print("=" * 55)
