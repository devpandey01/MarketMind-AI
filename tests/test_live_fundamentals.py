
import json
from pathlib import Path

from marketmind.data_service import (
    normalize_financial_records,
    normalize_key_metrics,
    calculate_live_financial_ratios,
    calculate_live_financial_health_score
)


def main():

    file_path = Path("data/api_inspection/TCS_fundamentals.json")

    with open(file_path, "r", encoding="utf-8") as file:
        response = json.load(file)

    statements = normalize_financial_records(
        response.get("stockFinancialData", [])
    )

    key_metrics = normalize_key_metrics(
        response.get("keyMetrics", {})
    )

    ratios = calculate_live_financial_ratios(statements)

    score, breakdown, coverage = (
        calculate_live_financial_health_score(ratios)
    )

    print("\nCOMPANY:")
    print(response.get("companyName"))

    print("\nRECORD COUNTS:")

    for statement, periods in statements.items():
        print(
            statement,
            {
                period: len(records)
                for period, records in periods.items()
            }
        )

    print("\nKEY METRICS:")
    print("P/E:", key_metrics.get(
        "pPerEExcludingExtraordinaryItemsMostRecentFiscalYear"
    ))
    print("P/B:", key_metrics.get(
        "priceToBookMostRecentFiscalYear"
    ))
    print("EPS:", key_metrics.get(
        "ePSNormalizedMostRecentFiscalYear"
    ))

    print("\nCALCULATED RATIOS:")

    for name, value in ratios.items():
        print("{}: {}".format(name, value))

    print("\nFINANCIAL HEALTH:")
    print("Score:", score)
    print("Coverage:", coverage)
    print("Breakdown:", breakdown)


if __name__ == "__main__":
    main()
