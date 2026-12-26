
import pandas as pd

from marketmind.fundamentals import (
    get_company_fundamentals,
    calculate_financial_ratios,
    calculate_financial_health_score,
    classify_financial_health
)


def prepare_fundamental_comparison(symbols, datasets):
    results = []

    for symbol in symbols:

        company = get_company_fundamentals(
            symbol,
            datasets["overview"]
        )

        ratios = calculate_financial_ratios(
            symbol,
            datasets
        )

        if company is None or ratios is None:
            continue

        health_score, score_breakdown, score_coverage = (
            calculate_financial_health_score(ratios)
        )

        if health_score is not None:
            health_label, _ = classify_financial_health(
                health_score
            )
        else:
            health_label = "Insufficient Data"

        row = {
            "Company": company["company_name"],
            "Symbol": symbol,
            "Sector": company["sector"],
            "Market Cap": company["market_cap"],
            "P/E Ratio": company["pe_ratio"],
            "P/B Ratio": company["pb_ratio"],
            "EPS": company["eps"],

            "Gross Margin (%)": ratios["gross_profit_margin"],
            "Operating Margin (%)": ratios["operating_profit_margin"],
            "Net Margin (%)": ratios["net_profit_margin"],
            "ROE (%)": ratios["roe"],
            "ROA (%)": ratios["roa"],

            "Debt-to-Equity": ratios["debt_to_equity"],
            "Current Ratio": ratios["current_ratio"],

            "Revenue Growth (%)": ratios["revenue_growth"],
            "Net Income Growth (%)": ratios["net_income_growth"],

            "Free Cash Flow": ratios["free_cash_flow"],

            "Financial Health Score": health_score,
            "Health Classification": health_label,
            "Score Coverage (%)": score_coverage
        }

        results.append(row)

    if not results:
        raise ValueError(
            "No fundamental data available for comparison."
        )

    return pd.DataFrame(results)
