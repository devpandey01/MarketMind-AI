
from marketmind.api_client import (
    get_stock_details,
    IndianAPIError
)

try:
    stock = get_stock_details("TCS")

    print("\nIndianAPI connection successful!")
    print("Company:", stock.get("companyName"))
    print("Industry:", stock.get("industry"))
    print("NSE Price:", stock.get("currentPrice", {}).get("NSE"))
    print("BSE Price:", stock.get("currentPrice", {}).get("BSE"))
    print("52 Week High:", stock.get("yearHigh"))
    print("52 Week Low:", stock.get("yearLow"))

except (IndianAPIError, ValueError) as error:
    print("IndianAPI connection failed:", error)
