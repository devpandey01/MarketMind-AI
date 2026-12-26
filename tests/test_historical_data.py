
from marketmind.data_service import get_historical_stock_data


def main():

    print("Fetching TCS historical data...")

    historical_data = get_historical_stock_data(
        symbol="TCS",
        period="1yr",
        data_filter="default"
    )

    print("\nHistorical Data Retrieved")
    print("-------------------------")

    print("Shape:", historical_data.shape)
    print("Columns:", historical_data.columns.tolist())
    print("Start date:", historical_data.index.min())
    print("End date:", historical_data.index.max())

    print("\nLatest 5 records:")
    print(
        historical_data.tail(5).to_string()
    )


if __name__ == "__main__":
    main()
