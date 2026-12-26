
from marketmind.fundamentals import (
    load_fundamental_datasets,
    get_company_fundamentals,
    get_financial_statements,
    calculate_financial_ratios
)


# Load all datasets
datasets = load_fundamental_datasets()

print("\nDATASETS LOADED")

for name, df in datasets.items():
    print(f"{name}: {len(df)} records")


# Test company overview
overview = datasets["overview"]

company = get_company_fundamentals("TCS", overview)

print("\nTCS COMPANY OVERVIEW")
print(company)


# Test annual income statement
income = get_financial_statements(
    "TCS", datasets, "income", "annual"
)

print("\nTCS ANNUAL INCOME STATEMENT")
print(income)


# Test financial ratios
ratios = calculate_financial_ratios("TCS", datasets)

print("\nTCS FINANCIAL RATIOS")

for metric, value in ratios.items():
    print(f"{metric}: {value}")

print("\nVALIDATION CHECK")

expected_values = {
    "gross_profit_margin": 30.3571,
    "operating_profit_margin": 16.0714,
    "net_profit_margin": 12.0714,
    "debt_to_equity": 0.0462,
    "current_ratio": 2.1212,
    "revenue_growth": 7.6923,
    "net_income_growth": 12.6667,
    "free_cash_flow": 33000
}

for metric, expected in expected_values.items():
    actual = ratios[metric]

    if abs(actual - expected) < 0.01:
        print(f"PASS: {metric}")
    else:
        print(
            f"CHECK: {metric} | "
            f"Expected: {expected} | Actual: {actual}"
        )