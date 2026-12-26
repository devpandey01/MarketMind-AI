
from marketmind.data_loader import load_stock_data
from marketmind.analysis import run_technical_analysis

symbol = "TCS"

data = load_stock_data(symbol)

analysed_data = run_technical_analysis(data)

print(analysed_data[[
    "close",
    "daily_return",
    "sma_20",
    "sma_50",
    "ema_20",
    "rsi_14",
    "macd",
    "macd_signal"
]].tail(10))
