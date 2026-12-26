
import json
from pathlib import Path

from marketmind.api_client import get_stock_details


def main():

    print("Fetching TCS fundamental data...")

    data = get_stock_details("TCS")

    output_dir = Path("data/api_inspection")
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "TCS_fundamentals.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

    print("\nResponse saved successfully.")
    print("File:", output_file)

    print("\nFinancial record metadata:")

    for record in data.get("stockFinancialData", []):

        print({
            "FiscalYear": record.get("FiscalYear"),
            "Type": record.get("Type"),
            "EndDate": record.get("EndDate"),
            "StatementDate": record.get("StatementDate"),
            "fiscalPeriodNumber": record.get("fiscalPeriodNumber")
        })


if __name__ == "__main__":
    main()
