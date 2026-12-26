
from marketmind.data_loader import load_stock_data
from marketmind.comparison import (
    prepare_comparison_data,
    calculate_comparison_metrics
)

symbols = ["TCS", "RELIANCE", "AAPL"]

stock_data = {
    symbol: load_stock_data(symbol)
    for symbol in symbols
}

# Normalised performance
comparison = prepare_comparison_data(stock_data)

print("\nNORMALISED PERFORMANCE")
print(comparison.tail())

# Comparison metrics
metrics = calculate_comparison_metrics(stock_data)

print("\nCOMPARISON METRICS")
print(metrics)

print("\nBEST PERFORMER")
print(metrics["Total Return (%)"].idxmax())

print("\nWORST PERFORMER")
print(metrics["Total Return (%)"].idxmin())
