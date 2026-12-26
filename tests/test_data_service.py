
from marketmind.data_service import get_live_stock_snapshot


def main():
    stock = get_live_stock_snapshot("TCS")

    print("\nNormalized Stock Data")
    print("---------------------")

    for key, value in stock.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
