
import json
from pathlib import Path


def main():

    file_path = Path("data/api_inspection/TCS_fundamentals.json")

    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    print("TOP-LEVEL KEYS:")
    print(list(data.keys()))

    print("\nKEY METRICS:")
    key_metrics = data.get("keyMetrics")

    if isinstance(key_metrics, dict):
        for key, value in key_metrics.items():
            print(f"{key}: {value}")

    records = data.get("stockFinancialData", [])

    # Inspect the latest annual record only
    annual_records = [
        record for record in records
        if record.get("Type") == "Annual"
    ]

    annual_records.sort(
        key=lambda record: record.get("EndDate", ""),
        reverse=True
    )

    if not annual_records:
        print("\nNo annual records found.")
        return

    record = annual_records[0]

    print("\nLATEST ANNUAL RECORD:")
    print("Fiscal Year:", record.get("FiscalYear"))
    print("End Date:", record.get("EndDate"))

    financial_map = record.get("stockFinancialMap", {})

    for statement_code, statement_name in [
        ("INC", "INCOME STATEMENT"),
        ("BAL", "BALANCE SHEET"),
        ("CAS", "CASH FLOW STATEMENT")
    ]:

        print(f"\n{'=' * 55}")
        print(statement_name)
        print(f"{'=' * 55}")

        entries = financial_map.get(statement_code, [])

        for item in entries:
            print(
                f"{item.get('key')} | "
                f"{item.get('displayName')} | "
                f"{item.get('value')}"
            )


if __name__ == "__main__":
    main()
