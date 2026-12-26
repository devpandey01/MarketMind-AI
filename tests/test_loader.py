
from marketmind.data_loader import load_stock_data, get_available_stocks

print("Available stocks:", get_available_stocks())

for symbol in get_available_stocks():
    data = load_stock_data(symbol)

    print(f"\n{symbol}")
    print("Rows:", len(data))
    print("First date:", data.index.min())
    print("Last date:", data.index.max())
    print(data.head(3))
