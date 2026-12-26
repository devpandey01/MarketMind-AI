
from typing import Any, Optional
import math
import re
import pandas as pd

from marketmind.api_client import (
    get_stock_details,
    get_historical_data,
    IndianAPIError
)


# --------------------------------------------------
# DATA NORMALIZATION HELPERS
# --------------------------------------------------

def safe_float(value: Any) -> Optional[float]:
    """Convert a value to a finite float safely."""

    if value is None or isinstance(value, bool):
        return None

    try:
        result = float(value)

        if not math.isfinite(result):
            return None

        return result

    except (TypeError, ValueError, OverflowError):
        return None


def validate_symbol(symbol: str) -> str:
    """Validate and normalize a stock symbol."""

    if not isinstance(symbol, str):
        raise ValueError("Please provide a valid stock symbol.")

    symbol = symbol.strip().upper()

    if not symbol:
        raise ValueError("Please provide a valid stock symbol.")

    if len(symbol) > 30:
        raise ValueError("Stock symbol is too long.")

    if not re.fullmatch(r"[A-Z0-9^][A-Z0-9.^&_-]{0,29}", symbol):
        raise ValueError("Stock symbol contains invalid characters.")

    return symbol


# --------------------------------------------------
# LIVE STOCK SNAPSHOT
# --------------------------------------------------

def get_live_stock_snapshot(symbol: str) -> dict:
    """Fetch and normalize stock details from IndianAPI."""

    symbol = validate_symbol(symbol)
    response = get_stock_details(symbol)

    if not isinstance(response, dict):
        raise IndianAPIError(
            "Invalid stock details response for {}.".format(symbol)
        )

    current_price = response.get("currentPrice")

    if not isinstance(current_price, dict):
        current_price = {}

    return {
        "symbol": symbol,
        "company_name": response.get("companyName"),
        "industry": response.get("industry"),
        "nse_price": safe_float(current_price.get("NSE")),
        "bse_price": safe_float(current_price.get("BSE")),
        "year_high": safe_float(response.get("yearHigh")),
        "year_low": safe_float(response.get("yearLow")),
        "data_source": "IndianAPI",
        "data_type": "LIVE_API"
    }


# --------------------------------------------------
# HISTORICAL DATA NORMALIZATION
# --------------------------------------------------

def get_historical_stock_data(
    symbol: str,
    period: str = "1yr",
    data_filter: str = "default"
) -> pd.DataFrame:
    """Fetch and normalize historical stock data."""

    symbol = validate_symbol(symbol)

    response = get_historical_data(
        stock_name=symbol,
        period=period,
        data_filter=data_filter
    )

    datasets = response.get("datasets", [])

    if not datasets:
        raise IndianAPIError(
            "No historical datasets were returned for {}.".format(symbol)
        )

    metric_mapping = {
        "price": "close",
        "volume": "volume",
        "dma50": "dma_50",
        "dma200": "dma_200"
    }

    normalized_series = {}

    for dataset in datasets:

        if not isinstance(dataset, dict):
            continue

        metric = str(
            dataset.get("metric", "")
        ).strip().lower()

        column_name = metric_mapping.get(metric)

        if column_name is None:
            continue

        values = dataset.get("values", [])

        if not isinstance(values, list):
            continue

        records = []

        for item in values:

            if not isinstance(item, (list, tuple)) or len(item) < 2:
                continue

            numeric_value = safe_float(item[1])

            if numeric_value is None:
                continue

            records.append({
                "Date": item[0],
                column_name: numeric_value
            })

        if not records:
            continue

        series_df = pd.DataFrame(records)

        series_df["Date"] = pd.to_datetime(
            series_df["Date"],
            errors="coerce"
        )

        series_df = series_df.dropna(subset=["Date"])

        series_df = series_df.drop_duplicates(
            subset=["Date"],
            keep="last"
        )

        series_df = series_df.set_index("Date")

        normalized_series[column_name] = series_df[column_name]

    if "close" not in normalized_series:
        raise IndianAPIError(
            "Historical response does not contain usable price records."
        )

    historical_df = pd.concat(
        normalized_series.values(),
        axis=1
    )

    historical_df = historical_df.sort_index()

    historical_df.index.name = "Date"

    historical_df = historical_df.dropna(subset=["close"])

    historical_df = historical_df[
        historical_df["close"] > 0
    ]

    if historical_df.empty:
        raise IndianAPIError(
            "No valid historical closing prices were returned."
        )

    historical_df["symbol"] = symbol
    historical_df["data_source"] = "IndianAPI"
    historical_df["data_type"] = "LIVE_API"

    return historical_df


# --------------------------------------------------
# KEY METRICS NORMALIZATION
# --------------------------------------------------

def normalize_key_metrics(raw_metrics: Any) -> dict:
    """Normalize IndianAPI key metrics."""

    normalized = {}

    if not isinstance(raw_metrics, dict):
        return normalized

    for category, metrics in raw_metrics.items():

        if not isinstance(metrics, list):
            continue

        for item in metrics:

            if not isinstance(item, dict):
                continue

            key = item.get("key")

            if not isinstance(key, str) or not key.strip():
                continue

            value = item.get("value")

            if isinstance(value, bool):
                normalized[key] = value

            elif isinstance(value, str) and value.lower() == "true":
                normalized[key] = True

            elif isinstance(value, str) and value.lower() == "false":
                normalized[key] = False

            else:
                normalized[key] = safe_float(value)

    return normalized


# --------------------------------------------------
# FINANCIAL STATEMENT NORMALIZATION
# --------------------------------------------------

def normalize_financial_record(
    record: dict,
    statement_code: str
) -> pd.DataFrame:
    """Normalize one IndianAPI financial statement."""

    if not isinstance(record, dict):
        return pd.DataFrame(columns=["Metric", "Key", "Value"])

    financial_map = record.get("stockFinancialMap", {})

    if not isinstance(financial_map, dict):
        financial_map = {}

    entries = financial_map.get(statement_code, [])

    if not isinstance(entries, list):
        entries = []

    rows = []

    for item in entries:

        if not isinstance(item, dict):
            continue

        key = item.get("key")

        if not key:
            continue

        rows.append({
            "Metric": item.get("displayName") or key,
            "Key": key,
            "Value": safe_float(item.get("value"))
        })

    if not rows:
        return pd.DataFrame(columns=["Metric", "Key", "Value"])

    return pd.DataFrame(rows)


def normalize_financial_records(raw_records: Any) -> dict:
    """
    Normalize annual and interim financial records.

    EndDate is used as the reporting date.
    StatementDate is not used because it may be stale or repeated.
    """

    result = {
        "income": {"annual": [], "quarterly": []},
        "balance": {"annual": [], "quarterly": []},
        "cashflow": {"annual": [], "quarterly": []}
    }

    statement_mapping = {
        "INC": "income",
        "BAL": "balance",
        "CAS": "cashflow"
    }

    if not isinstance(raw_records, list):
        return result

    for record in raw_records:

        if not isinstance(record, dict):
            continue

        end_date = pd.to_datetime(
            record.get("EndDate"),
            errors="coerce"
        )

        if pd.isna(end_date):
            continue

        record_type = str(
            record.get("Type", "")
        ).strip().lower()

        if record_type == "annual":
            period_type = "annual"

        elif record_type in ("interim", "quarterly"):
            period_type = "quarterly"

        else:
            continue

        for statement_code, statement_name in statement_mapping.items():

            df = normalize_financial_record(
                record,
                statement_code
            )

            if df.empty:
                continue

            result[statement_name][period_type].append({
                "fiscal_year": str(record.get("FiscalYear", "")),
                "end_date": end_date,
                "record_type": record.get("Type"),
                "data": df
            })

    for statement_name in result:

        for period_type in result[statement_name]:

            result[statement_name][period_type].sort(
                key=lambda item: item["end_date"],
                reverse=True
            )

    return result


# --------------------------------------------------
# FINANCIAL RECORD HELPERS
# --------------------------------------------------

def statement_to_dict(record: dict) -> dict:
    """Convert normalized statement rows into a key-value dictionary."""

    if not isinstance(record, dict):
        return {}

    df = record.get("data")

    if df is None or df.empty:
        return {}

    result = {}

    for _, row in df.iterrows():

        key = row.get("Key")

        if key:
            result[key] = safe_float(row.get("Value"))

    return result


def get_statement_value(
    statement: dict,
    key: str
) -> Optional[float]:
    """Get a numeric value from a normalized statement."""

    if not isinstance(statement, dict):
        return None

    return safe_float(statement.get(key))


def calculate_percentage(numerator, denominator):
    """Calculate a percentage safely."""

    numerator = safe_float(numerator)
    denominator = safe_float(denominator)

    if numerator is None or denominator in (None, 0):
        return None

    result = (numerator / denominator) * 100

    return safe_float(result)


def calculate_ratio(numerator, denominator):
    """Calculate a ratio safely."""

    numerator = safe_float(numerator)
    denominator = safe_float(denominator)

    if numerator is None or denominator in (None, 0):
        return None

    return safe_float(numerator / denominator)


def calculate_growth(
    current_value,
    previous_value
) -> Optional[float]:
    """
    Calculate year-over-year growth.

    Growth is not calculated when the previous value is zero
    or negative because the conventional percentage-growth
    interpretation would be misleading.
    """

    current_value = safe_float(current_value)
    previous_value = safe_float(previous_value)

    if current_value is None or previous_value is None:
        return None

    if previous_value <= 0:
        return None

    return calculate_percentage(
        current_value - previous_value,
        previous_value
    )


# --------------------------------------------------
# REPORTING PERIOD ALIGNMENT
# --------------------------------------------------

def find_matching_annual_record(
    records: list,
    reference_date
) -> Optional[dict]:
    """Find a statement record with the same reporting date."""

    if not records or reference_date is None:
        return None

    for record in records:

        if record.get("end_date") == reference_date:
            return record

    return None


# --------------------------------------------------
# FINANCIAL RATIOS
# --------------------------------------------------

def calculate_live_financial_ratios(
    normalized_statements: dict
) -> dict:
    """
    Calculate annual financial ratios.

    Balance-sheet and cash-flow metrics are calculated only
    when their reporting date matches the income statement date.
    """

    ratios = {
        "gross_profit_margin": None,
        "operating_profit_margin": None,
        "net_profit_margin": None,
        "debt_to_equity": None,
        "current_ratio": None,
        "roe": None,
        "roa": None,
        "revenue_growth": None,
        "net_income_growth": None,
        "free_cash_flow": None,
        "free_cash_flow_margin": None
    }

    if not isinstance(normalized_statements, dict):
        return ratios

    income_records = normalized_statements.get(
        "income", {}
    ).get("annual", [])

    balance_records = normalized_statements.get(
        "balance", {}
    ).get("annual", [])

    cashflow_records = normalized_statements.get(
        "cashflow", {}
    ).get("annual", [])

    if not income_records:
        return ratios

    latest_income_record = income_records[0]

    income = statement_to_dict(latest_income_record)

    reporting_date = latest_income_record.get("end_date")

    revenue = get_statement_value(income, "TotalRevenue")
    gross_profit = get_statement_value(income, "GrossProfit")
    operating_income = get_statement_value(income, "OperatingIncome")
    net_income = get_statement_value(income, "NetIncome")

    # Profitability ratios use the latest annual income statement.

    ratios["gross_profit_margin"] = calculate_percentage(
        gross_profit,
        revenue
    )

    ratios["operating_profit_margin"] = calculate_percentage(
        operating_income,
        revenue
    )

    ratios["net_profit_margin"] = calculate_percentage(
        net_income,
        revenue
    )

    # Balance-sheet ratios require the same reporting date.

    matching_balance_record = find_matching_annual_record(
        balance_records,
        reporting_date
    )

    if matching_balance_record:

        balance = statement_to_dict(matching_balance_record)

        total_debt = get_statement_value(balance, "TotalDebt")
        total_equity = get_statement_value(balance, "TotalEquity")
        total_assets = get_statement_value(balance, "TotalAssets")

        current_assets = get_statement_value(
            balance,
            "TotalCurrentAssets"
        )

        current_liabilities = get_statement_value(
            balance,
            "TotalCurrentLiabilities"
        )

        ratios["debt_to_equity"] = calculate_ratio(
            total_debt,
            total_equity
        )

        ratios["current_ratio"] = calculate_ratio(
            current_assets,
            current_liabilities
        )

        ratios["roe"] = calculate_percentage(
            net_income,
            total_equity
        )

        ratios["roa"] = calculate_percentage(
            net_income,
            total_assets
        )

    # Revenue and net income growth use consecutive annual
    # income records.

    if len(income_records) >= 2:

        previous_income = statement_to_dict(
            income_records[1]
        )

        current_revenue = get_statement_value(
            income,
            "TotalRevenue"
        )

        previous_revenue = get_statement_value(
            previous_income,
            "TotalRevenue"
        )

        current_net_income = get_statement_value(
            income,
            "NetIncome"
        )

        previous_net_income = get_statement_value(
            previous_income,
            "NetIncome"
        )

        ratios["revenue_growth"] = calculate_growth(
            current_revenue,
            previous_revenue
        )

        ratios["net_income_growth"] = calculate_growth(
            current_net_income,
            previous_net_income
        )

    # Cash flow ratios require the same reporting date
    # as the latest annual income statement.

    matching_cashflow_record = find_matching_annual_record(
        cashflow_records,
        reporting_date
    )

    if matching_cashflow_record:

        cashflow = statement_to_dict(
            matching_cashflow_record
        )

        operating_cashflow = get_statement_value(
            cashflow,
            "CashfromOperatingActivities"
        )

        capital_expenditure = get_statement_value(
            cashflow,
            "CapitalExpenditures"
        )

        if (
            operating_cashflow is not None
            and capital_expenditure is not None
        ):

            # CapEx may already be negative in the API response.
            # Preserve the sign supplied by the API.

            free_cash_flow = (
                operating_cashflow + capital_expenditure
            )

            ratios["free_cash_flow"] = safe_float(
                free_cash_flow
            )

            ratios["free_cash_flow_margin"] = calculate_percentage(
                free_cash_flow,
                revenue
            )

    return ratios


# --------------------------------------------------
# RATIO INTERPRETATIONS
# --------------------------------------------------

def interpret_live_financial_ratios(ratios: dict) -> dict:
    """Generate basic educational interpretations."""

    interpretations = {}

    rules = {
        "gross_profit_margin": (
            "Gross Profit Margin",
            lambda x: (
                "Higher gross profitability based on this metric."
                if x >= 40
                else "Gross profitability is below the configured reference threshold."
            )
        ),

        "operating_profit_margin": (
            "Operating Profit Margin",
            lambda x: (
                "Higher operating profitability based on this metric."
                if x >= 15
                else "Operating profitability is below the configured reference threshold."
            )
        ),

        "net_profit_margin": (
            "Net Profit Margin",
            lambda x: (
                "Higher net profitability based on this metric."
                if x >= 10
                else "Net profitability is below the configured reference threshold."
            )
        ),

        "roe": (
            "Return on Equity",
            lambda x: (
                "Higher return on equity based on this metric."
                if x >= 15
                else "Return on equity is below the configured reference threshold."
            )
        ),

        "roa": (
            "Return on Assets",
            lambda x: (
                "Higher return on assets based on this metric."
                if x >= 5
                else "Return on assets is below the configured reference threshold."
            )
        ),

        "debt_to_equity": (
            "Debt-to-Equity",
            lambda x: (
                "Debt is relatively low compared with equity under this reference threshold."
                if x <= 1
                else "Debt is relatively high compared with equity under this reference threshold."
            )
        ),

        "current_ratio": (
            "Current Ratio",
            lambda x: (
                "Current assets exceed current liabilities."
                if x >= 1
                else "Current liabilities exceed current assets."
            )
        )
    }

    for key, (label, interpreter) in rules.items():

        value = safe_float(ratios.get(key))

        if value is None:
            interpretations[label] = "Data unavailable."

        else:
            interpretations[label] = interpreter(value)

    return interpretations


# --------------------------------------------------
# FINANCIAL HEALTH SCORE
# --------------------------------------------------

def calculate_live_financial_health_score(ratios: dict):
    """
    Calculate an educational financial health heuristic.

    Each category contributes up to 20 points.
    Individual metrics receive graduated scores.
    Coverage measures the percentage of available metrics.
    """

    score_breakdown = {}

    metric_count = 0
    total_metric_count = 9

    def scale_score(value, lower, upper, inverse=False):

        value = safe_float(value)

        if value is None:
            return None

        if upper == lower:
            return 20.0

        normalized = (value - lower) / (upper - lower)

        if inverse:
            normalized = 1 - normalized

        return max(
            0.0,
            min(20.0, normalized * 20)
        )

    categories = {
        "Profitability": [
            ("gross_profit_margin", 0, 40, False),
            ("operating_profit_margin", 0, 15, False),
            ("net_profit_margin", 0, 10, False)
        ],

        "Returns": [
            ("roe", 0, 15, False),
            ("roa", 0, 5, False)
        ],

        "Liquidity": [
            ("current_ratio", 0, 1.5, False)
        ],

        "Leverage": [
            ("debt_to_equity", 0.25, 2, True)
        ],

        "Growth": [
            ("revenue_growth", -10, 10, False),
            ("net_income_growth", -10, 10, False)
        ]
    }

    available_category_scores = []

    for category, metrics in categories.items():

        metric_scores = []

        for key, lower, upper, inverse in metrics:

            value = safe_float(ratios.get(key))

            if value is None:
                continue

            metric_count += 1

            points = scale_score(
                value,
                lower,
                upper,
                inverse
            )

            if points is not None:
                metric_scores.append(points)

        if metric_scores:

            category_score = sum(metric_scores) / len(metric_scores)

            category_score = round(category_score, 1)

            score_breakdown[category] = {
                "score": category_score,
                "max": 20
            }

            available_category_scores.append(category_score)

        else:

            score_breakdown[category] = {
                "score": None,
                "max": 20
            }

    if not available_category_scores:
        return None, score_breakdown, 0

    # Normalize available category scores to a 100-point scale.
    overall_score = round(
        (
            sum(available_category_scores)
            / len(available_category_scores)
        ) * 5,
        1
    )

    coverage = round(
        (metric_count / total_metric_count) * 100
    )

    return overall_score, score_breakdown, coverage


def classify_live_financial_health(score: float):
    """Classify the educational financial health score."""

    score = safe_float(score)

    if score is None:
        return (
            "Unavailable",
            "Insufficient financial data to calculate a score."
        )

    if score >= 80:
        return (
            "Strong",
            "The available financial indicators are generally positive."
        )

    if score >= 60:
        return (
            "Moderate",
            "The available financial indicators show a mixed picture."
        )

    if score >= 40:
        return (
            "Weak",
            "Several financial indicators may require attention."
        )

    return (
        "Poor",
        "The available financial indicators are relatively weak."
    )


# --------------------------------------------------
# LIVE FUNDAMENTAL DATA
# --------------------------------------------------

def get_live_fundamental_data(symbol: str) -> dict:
    """
    Fetch and normalize fundamental data using one
    IndianAPI stock-details request.
    """

    symbol = validate_symbol(symbol)

    response = get_stock_details(symbol)

    if not isinstance(response, dict):
        raise IndianAPIError(
            "Invalid fundamental response returned for {}.".format(symbol)
        )

    normalized_statements = normalize_financial_records(
        response.get("stockFinancialData", [])
    )

    key_metrics = normalize_key_metrics(
        response.get("keyMetrics", {})
    )

    current_price = response.get("currentPrice")

    if not isinstance(current_price, dict):
        current_price = {}

    company = {
        "symbol": symbol,
        "company_name": response.get("companyName") or symbol,
        "industry": response.get("industry") or "N/A",
        "market_cap": key_metrics.get("marketCap"),
        "pe_ratio": key_metrics.get(
            "pPerEExcludingExtraordinaryItemsMostRecentFiscalYear"
        ),
        "pb_ratio": key_metrics.get(
            "priceToBookMostRecentFiscalYear"
        ),
        "eps": key_metrics.get(
            "ePSNormalizedMostRecentFiscalYear"
        ),
        "dividend_yield": key_metrics.get(
            "currentDividendYieldCommonStockPrimaryIssueLTM"
        ),
        "nse_price": safe_float(current_price.get("NSE")),
        "bse_price": safe_float(current_price.get("BSE")),
        "year_high": safe_float(response.get("yearHigh")),
        "year_low": safe_float(response.get("yearLow"))
    }

    ratios = calculate_live_financial_ratios(
        normalized_statements
    )

    return {
        "symbol": symbol,
        "company": company,
        "key_metrics": key_metrics,
        "statements": normalized_statements,
        "ratios": ratios,
        "interpretations": interpret_live_financial_ratios(ratios),
        "data_source": "IndianAPI",
        "data_type": "LIVE_API"
    }


# --------------------------------------------------
# FINANCIAL STATEMENT DISPLAY
# --------------------------------------------------

def get_live_financial_statement(
    normalized_statements: dict,
    statement: str,
    period: str
) -> pd.DataFrame:
    """Build a display-ready financial statement."""

    statement = statement.lower()
    period = period.lower()

    if statement not in normalized_statements:
        return pd.DataFrame()

    if period not in normalized_statements[statement]:
        return pd.DataFrame()

    records = normalized_statements[statement][period]

    if not records:
        return pd.DataFrame()

    rows = []

    for record in records:

        df = record["data"]

        if df.empty:
            continue

        for _, item in df.iterrows():

            rows.append({
                "Fiscal Year": record["fiscal_year"],
                "End Date": record["end_date"].strftime("%Y-%m-%d"),
                "Metric": item["Metric"],
                "Value (API-reported unit)": item["Value"]
            })

    return pd.DataFrame(rows)
