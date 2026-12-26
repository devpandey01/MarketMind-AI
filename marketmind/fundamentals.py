
from pathlib import Path

import pandas as pd


# --------------------------------------------------
# 1. DATASET CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
FUNDAMENTALS_DIR = BASE_DIR / "data" / "sample" / "fundamentals"

DATA_FILES = {
    "overview": "company_overview.csv",
    "income_annual": "income_statement_annual.csv",
    "income_quarterly": "income_statement_quarterly.csv",
    "balance_annual": "balance_sheet_annual.csv",
    "balance_quarterly": "balance_sheet_quarterly.csv",
    "cashflow_annual": "cash_flow_annual.csv",
    "cashflow_quarterly": "cash_flow_quarterly.csv"
}

REQUIRED_COLUMNS = {
    "overview": [
        "symbol",
        "company_name",
        "sector"
    ],
    "income_annual": [
        "symbol",
        "revenue",
        "gross_profit",
        "operating_income",
        "net_income"
    ],
    "income_quarterly": [
        "symbol",
        "revenue",
        "net_income"
    ],
    "balance_annual": [
        "symbol",
        "total_debt",
        "total_equity",
        "current_assets",
        "current_liabilities",
        "total_assets"
    ],
    "balance_quarterly": [
        "symbol",
        "total_debt",
        "total_equity",
        "current_assets",
        "current_liabilities"
    ],
    "cashflow_annual": [
        "symbol",
        "free_cash_flow"
    ],
    "cashflow_quarterly": [
        "symbol",
        "free_cash_flow"
    ]
}

NON_NUMERIC_COLUMNS = {
    "symbol",
    "company_name",
    "sector",
    "currency",
    "data_type",
    "fiscal_year",
    "quarter",
    "period",
    "date"
}


# --------------------------------------------------
# 2. LOAD AND VALIDATE FUNDAMENTAL DATASETS
# --------------------------------------------------

def load_fundamental_datasets():
    """Load, validate and clean all seven fundamental datasets."""

    datasets = {}

    for name, filename in DATA_FILES.items():

        file_path = FUNDAMENTALS_DIR / filename

        # Check file availability
        if not file_path.exists():
            raise FileNotFoundError(
                f"Missing fundamental dataset: {file_path}"
            )

        # Read CSV
        try:
            df = pd.read_csv(file_path)

        except (
            pd.errors.ParserError,
            UnicodeDecodeError,
            OSError
        ) as error:
            raise ValueError(
                f"Unable to read fundamental dataset "
                f"{filename}: {error}"
            ) from error

        # Standardise column names
        df.columns = (
            df.columns.astype(str)
            .str.strip()
            .str.lower()
        )

        # Validate required columns
        missing_columns = [
            column
            for column in REQUIRED_COLUMNS[name]
            if column not in df.columns
        ]

        if missing_columns:
            raise ValueError(
                f"Dataset {filename} is missing required columns: "
                f"{', '.join(missing_columns)}"
            )

        # Standardise stock symbols
        df["symbol"] = (
            df["symbol"]
            .astype("string")
            .str.upper()
            .str.strip()
        )

        # Remove missing and blank symbols
        df = df.dropna(subset=["symbol"])

        df = df[
            df["symbol"].str.len() > 0
        ].copy()

        if df.empty:
            raise ValueError(
                f"Dataset {filename} contains no valid records."
            )

        # Remove duplicate records
        duplicate_columns = ["symbol"]

        if "fiscal_year" in df.columns:
            duplicate_columns.append("fiscal_year")

        if "quarter" in df.columns:
            duplicate_columns.append("quarter")

        df = df.drop_duplicates(
            subset=duplicate_columns,
            keep="last"
        )

        # Convert financial values to numeric
        numeric_columns = [
            column
            for column in df.columns
            if column not in NON_NUMERIC_COLUMNS
        ]

        for column in numeric_columns:
            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

        # Sort financial records chronologically
        sort_columns = []

        if "fiscal_year" in df.columns:
            sort_columns.append("fiscal_year")

        if "quarter" in df.columns:
            sort_columns.append("quarter")

        if sort_columns:
            df = df.sort_values(
                sort_columns,
                kind="stable"
            )

        datasets[name] = df.reset_index(drop=True)

    return datasets


# --------------------------------------------------
# 3. LOAD COMPANY OVERVIEW
# --------------------------------------------------

def load_fundamental_data():
    """
    Load company overview data.

    Kept separate for compatibility with the existing
    Fundamental Analysis Streamlit page.
    """

    datasets = load_fundamental_datasets()

    return datasets["overview"]


# --------------------------------------------------
# 4. GET SELECTED COMPANY INFORMATION
# --------------------------------------------------

def get_company_fundamentals(symbol, fundamentals_df):
    """Return company information for a valid stock symbol."""

    if (
        not isinstance(symbol, str)
        or not symbol.strip()
        or fundamentals_df is None
        or fundamentals_df.empty
        or "symbol" not in fundamentals_df.columns
    ):
        return None

    symbol = symbol.strip().upper()

    company_data = fundamentals_df[
        fundamentals_df["symbol"] == symbol
    ]

    if company_data.empty:
        return None

    return company_data.iloc[0].to_dict()


# --------------------------------------------------
# 5. GET FINANCIAL STATEMENTS
# --------------------------------------------------

def get_financial_statements(
    symbol,
    datasets,
    statement,
    period="annual"
):
    """
    Retrieve annual or quarterly financial statements.

    statement: income, balance, cashflow
    period: annual, quarterly
    """

    dataset_key = f"{statement}_{period}"

    if dataset_key not in DATA_FILES:
        raise ValueError(
            f"Invalid statement or period: {dataset_key}"
        )

    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError("Please provide a valid stock symbol.")

    if dataset_key not in datasets:
        raise ValueError(
            f"Dataset not loaded: {dataset_key}"
        )

    df = datasets[dataset_key]

    if df is None or df.empty:
        return pd.DataFrame()

    if "symbol" not in df.columns:
        raise ValueError(
            f"{dataset_key} dataset must contain a symbol column."
        )

    company_data = df[
        df["symbol"] == symbol.strip().upper()
    ].copy()

    if company_data.empty:
        return company_data

    if "fiscal_year" in company_data.columns:

        sort_columns = ["fiscal_year"]

        if "quarter" in company_data.columns:
            sort_columns.append("quarter")

        company_data = company_data.sort_values(
            sort_columns,
            kind="stable"
        )

    return company_data.reset_index(drop=True)


# --------------------------------------------------
# 6. FINANCIAL CALCULATION HELPERS
# --------------------------------------------------

def safe_divide(numerator, denominator):
    """Safely divide two financial values."""

    if pd.isna(numerator) or pd.isna(denominator):
        return None

    if denominator == 0:
        return None

    return numerator / denominator


def get_numeric_value(row, column):
    """Safely retrieve a numeric value from a financial record."""

    if column not in row.index:
        return None

    value = pd.to_numeric(
        row[column],
        errors="coerce"
    )

    if pd.isna(value):
        return None

    return float(value)


# --------------------------------------------------
# 7. CALCULATE FINANCIAL RATIOS
# --------------------------------------------------

def calculate_financial_ratios(symbol, datasets):
    """
    Calculate financial ratios using the latest annual
    income statement, balance sheet and cash flow data.
    """

    income = get_financial_statements(
        symbol, datasets, "income", "annual"
    )

    balance = get_financial_statements(
        symbol, datasets, "balance", "annual"
    )

    cashflow = get_financial_statements(
        symbol, datasets, "cashflow", "annual"
    )

    if income.empty or balance.empty:
        return None

    latest_income = income.iloc[-1]
    latest_balance = balance.iloc[-1]

    previous_income = (
        income.iloc[-2] if len(income) >= 2 else None
    )

    previous_balance = (
        balance.iloc[-2] if len(balance) >= 2 else None
    )

    ratios = {}

    # --------------------------------------------------
    # PROFITABILITY RATIOS
    # --------------------------------------------------

    revenue = get_numeric_value(latest_income, "revenue")

    gross_profit = get_numeric_value(
        latest_income, "gross_profit"
    )

    operating_income = get_numeric_value(
        latest_income, "operating_income"
    )

    net_income = get_numeric_value(
        latest_income, "net_income"
    )

    gross_margin = safe_divide(
        gross_profit, revenue
    )

    operating_margin = safe_divide(
        operating_income, revenue
    )

    net_margin = safe_divide(
        net_income, revenue
    )

    ratios["gross_profit_margin"] = (
        gross_margin * 100
        if gross_margin is not None else None
    )

    ratios["operating_profit_margin"] = (
        operating_margin * 100
        if operating_margin is not None else None
    )

    ratios["net_profit_margin"] = (
        net_margin * 100
        if net_margin is not None else None
    )

    # --------------------------------------------------
    # BALANCE SHEET RATIOS
    # --------------------------------------------------

    total_debt = get_numeric_value(
        latest_balance, "total_debt"
    )

    total_equity = get_numeric_value(
        latest_balance, "total_equity"
    )

    current_assets = get_numeric_value(
        latest_balance, "current_assets"
    )

    current_liabilities = get_numeric_value(
        latest_balance, "current_liabilities"
    )

    ratios["debt_to_equity"] = safe_divide(
        total_debt,
        total_equity
    )

    ratios["current_ratio"] = safe_divide(
        current_assets,
        current_liabilities
    )

    # --------------------------------------------------
    # RETURN ON EQUITY AND RETURN ON ASSETS
    # --------------------------------------------------

    if previous_balance is not None:

        previous_equity = get_numeric_value(
            previous_balance, "total_equity"
        )

        previous_assets = get_numeric_value(
            previous_balance, "total_assets"
        )

        total_assets = get_numeric_value(
            latest_balance, "total_assets"
        )

        average_equity = (
            (total_equity + previous_equity) / 2
            if total_equity is not None
            and previous_equity is not None
            else None
        )

        average_assets = (
            (total_assets + previous_assets) / 2
            if total_assets is not None
            and previous_assets is not None
            else None
        )

        roe = (
            safe_divide(net_income, average_equity)
            if average_equity is not None
            and average_equity > 0
            else None
        )

        roa = (
            safe_divide(net_income, average_assets)
            if average_assets is not None
            and average_assets > 0
            else None
        )

        ratios["roe"] = (
            roe * 100 if roe is not None else None
        )

        ratios["roa"] = (
            roa * 100 if roa is not None else None
        )

    else:
        ratios["roe"] = None
        ratios["roa"] = None

    # --------------------------------------------------
    # REVENUE AND NET INCOME GROWTH
    # --------------------------------------------------

    if previous_income is not None:

        previous_revenue = get_numeric_value(
            previous_income, "revenue"
        )

        previous_net_income = get_numeric_value(
            previous_income, "net_income"
        )

        revenue_growth = (
            safe_divide(
                revenue - previous_revenue,
                previous_revenue
            )
            if revenue is not None
            and previous_revenue is not None
            and previous_revenue > 0
            else None
        )

        net_income_growth = (
            safe_divide(
                net_income - previous_net_income,
                previous_net_income
            )
            if net_income is not None
            and previous_net_income is not None
            and previous_net_income > 0
            else None
        )

        ratios["revenue_growth"] = (
            revenue_growth * 100
            if revenue_growth is not None else None
        )

        ratios["net_income_growth"] = (
            net_income_growth * 100
            if net_income_growth is not None else None
        )

    else:
        ratios["revenue_growth"] = None
        ratios["net_income_growth"] = None

    # --------------------------------------------------
    # FREE CASH FLOW
    # --------------------------------------------------

    if not cashflow.empty:

        latest_cashflow = cashflow.iloc[-1]

        free_cash_flow = get_numeric_value(
            latest_cashflow, "free_cash_flow"
        )

        ratios["free_cash_flow"] = free_cash_flow

        fcf_margin = safe_divide(
            free_cash_flow,
            revenue
        )

        ratios["free_cash_flow_margin"] = (
            fcf_margin * 100
            if fcf_margin is not None else None
        )

    else:
        ratios["free_cash_flow"] = None
        ratios["free_cash_flow_margin"] = None

    return ratios


# --------------------------------------------------
# 8. INTERPRET FINANCIAL RATIOS
# --------------------------------------------------

def interpret_financial_ratios(ratios):
    """Generate basic interpretations of financial ratios."""

    interpretations = {}

    gross_margin = ratios.get("gross_profit_margin")

    if gross_margin is not None and pd.notna(gross_margin):
        if gross_margin >= 40:
            interpretations["Gross Profit Margin"] = (
                "Strong gross profitability."
            )
        elif gross_margin >= 20:
            interpretations["Gross Profit Margin"] = (
                "Moderate gross profitability."
            )
        else:
            interpretations["Gross Profit Margin"] = (
                "Low gross profitability."
            )

    operating_margin = ratios.get("operating_profit_margin")

    if operating_margin is not None and pd.notna(operating_margin):
        if operating_margin >= 20:
            interpretations["Operating Profit Margin"] = (
                "Strong operating efficiency."
            )
        elif operating_margin >= 10:
            interpretations["Operating Profit Margin"] = (
                "Moderate operating efficiency."
            )
        else:
            interpretations["Operating Profit Margin"] = (
                "Low operating profitability."
            )

    net_margin = ratios.get("net_profit_margin")

    if net_margin is not None and pd.notna(net_margin):
        if net_margin >= 15:
            interpretations["Net Profit Margin"] = (
                "Strong net profitability."
            )
        elif net_margin >= 5:
            interpretations["Net Profit Margin"] = (
                "Moderate net profitability."
            )
        else:
            interpretations["Net Profit Margin"] = (
                "Low net profitability."
            )

    debt_to_equity = ratios.get("debt_to_equity")

    if debt_to_equity is not None and pd.notna(debt_to_equity):
        if debt_to_equity <= 0.5:
            interpretations["Debt-to-Equity"] = (
                "Relatively low financial leverage."
            )
        elif debt_to_equity <= 1:
            interpretations["Debt-to-Equity"] = (
                "Moderate financial leverage."
            )
        else:
            interpretations["Debt-to-Equity"] = (
                "High financial leverage."
            )

    current_ratio = ratios.get("current_ratio")

    if current_ratio is not None and pd.notna(current_ratio):
        if current_ratio >= 2:
            interpretations["Current Ratio"] = (
                "Strong short-term liquidity."
            )
        elif current_ratio >= 1:
            interpretations["Current Ratio"] = (
                "Current assets cover current liabilities, "
                "but the buffer is smaller."
            )
        else:
            interpretations["Current Ratio"] = (
                "Current liabilities exceed current assets."
            )

    return interpretations


# --------------------------------------------------
# 9. FINANCIAL HEALTH SCORE
# --------------------------------------------------

def calculate_financial_health_score(ratios):
    """
    Calculate a financial health score out of 100.

    Only available metrics contribute to the score.
    Coverage indicates the maximum available points.
    """

    score = 0
    max_possible_score = 0
    breakdown = {}

    # --------------------------------------------------
    # PROFITABILITY: 30 POINTS
    # --------------------------------------------------

    profitability_metrics = [
        ("gross_profit_margin", 10, 30),
        ("operating_profit_margin", 10, 15),
        ("net_profit_margin", 10, 10)
    ]

    profitability_score = 0
    profitability_max = 0

    for metric, weight, threshold in profitability_metrics:

        value = ratios.get(metric)

        if value is not None and pd.notna(value):

            profitability_max += weight

            if value >= threshold:
                profitability_score += weight

            elif value > 0:
                profitability_score += weight / 2

    breakdown["Profitability"] = {
        "score": profitability_score,
        "max": profitability_max
    }

    score += profitability_score
    max_possible_score += profitability_max

    # --------------------------------------------------
    # LIQUIDITY: 20 POINTS
    # --------------------------------------------------

    current_ratio = ratios.get("current_ratio")

    if current_ratio is not None and pd.notna(current_ratio):

        liquidity_score = (
            20 if current_ratio >= 1.5
            else 10 if current_ratio >= 1
            else 0
        )

        breakdown["Liquidity"] = {
            "score": liquidity_score,
            "max": 20
        }

        score += liquidity_score
        max_possible_score += 20

    else:
        breakdown["Liquidity"] = {
            "score": None,
            "max": 20
        }

    # --------------------------------------------------
    # DEBT MANAGEMENT: 20 POINTS
    # --------------------------------------------------

    debt_ratio = ratios.get("debt_to_equity")

    if debt_ratio is not None and pd.notna(debt_ratio):

        debt_score = (
            20 if debt_ratio <= 0.5
            else 10 if debt_ratio <= 1
            else 0
        )

        breakdown["Debt Management"] = {
            "score": debt_score,
            "max": 20
        }

        score += debt_score
        max_possible_score += 20

    else:
        breakdown["Debt Management"] = {
            "score": None,
            "max": 20
        }

    # --------------------------------------------------
    # REVENUE GROWTH: 15 POINTS
    # --------------------------------------------------

    growth = ratios.get("revenue_growth")

    if growth is not None and pd.notna(growth):

        growth_score = (
            15 if growth > 10
            else 10 if growth > 0
            else 0
        )

        breakdown["Revenue Growth"] = {
            "score": growth_score,
            "max": 15
        }

        score += growth_score
        max_possible_score += 15

    else:
        breakdown["Revenue Growth"] = {
            "score": None,
            "max": 15
        }

    # --------------------------------------------------
    # FREE CASH FLOW: 15 POINTS
    # --------------------------------------------------

    fcf = ratios.get("free_cash_flow")

    if fcf is not None and pd.notna(fcf):

        cashflow_score = 15 if fcf > 0 else 0

        breakdown["Free Cash Flow"] = {
            "score": cashflow_score,
            "max": 15
        }

        score += cashflow_score
        max_possible_score += 15

    else:
        breakdown["Free Cash Flow"] = {
            "score": None,
            "max": 15
        }

    # --------------------------------------------------
    # NORMALISE SCORE
    # --------------------------------------------------

    if max_possible_score > 0:

        final_score = round(
            (score / max_possible_score) * 100,
            2
        )

    else:
        final_score = None

    coverage = round(max_possible_score, 2)

    return final_score, breakdown, coverage


# --------------------------------------------------
# 10. CLASSIFY FINANCIAL HEALTH
# --------------------------------------------------

def classify_financial_health(score):
    """Classify a company's financial health score."""

    if score is None or pd.isna(score):
        return (
            "Insufficient Data",
            "Not enough financial information to assess."
        )

    if score >= 80:
        return (
            "Strong",
            "The available metrics indicate relatively "
            "strong financial health."
        )

    elif score >= 60:
        return (
            "Moderate",
            "The available metrics indicate moderate "
            "financial health."
        )

    elif score >= 40:
        return (
            "Needs Attention",
            "Some financial metrics may require closer "
            "examination."
        )

    else:
        return (
            "Weak",
            "The available metrics indicate potential "
            "financial weaknesses."
        )
