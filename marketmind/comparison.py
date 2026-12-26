
import pandas as pd


# Exchange time zones for our initial three stocks
EXCHANGE_TIMEZONES = {
    "TCS": "Asia/Kolkata",
    "RELIANCE": "Asia/Kolkata",
    "AAPL": "America/New_York"
}


def prepare_comparison_data(stock_data: dict) -> pd.DataFrame:
    """
    Prepare normalised closing prices for multiple stocks.
    Handles different exchange time zones and trading calendars.
    """

    close_prices = pd.DataFrame()

    for symbol, df in stock_data.items():

        if df.empty:
            continue

        prices = df["close"].copy()

        # Handle exchange-specific time zones
        timezone = EXCHANGE_TIMEZONES.get(symbol.upper())

        if isinstance(prices.index, pd.DatetimeIndex):
            if prices.index.tz is not None and timezone:
                prices.index = prices.index.tz_convert(timezone)

            # Remove timezone and retain the local trading date
            if prices.index.tz is not None:
                prices.index = prices.index.tz_localize(None)

            prices.index = prices.index.normalize()

        close_prices[symbol] = prices

    if close_prices.empty:
        raise ValueError("No valid stock data available for comparison.")

    close_prices = close_prices.sort_index()

    # Remove duplicate dates
    close_prices = close_prices[~close_prices.index.duplicated(keep="last")]

    # Align trading calendars
    close_prices = close_prices.ffill()

    # Remove dates before all selected stocks have data
    close_prices = close_prices.dropna()

    if close_prices.empty:
        raise ValueError(
            "No overlapping historical data found. "
            "Check the date ranges of your CSV files."
        )

    # Normalise all stocks to a base value of 100
    normalised = (
        close_prices.div(close_prices.iloc[0])
    ) * 100

    return normalised


def calculate_comparison_metrics(stock_data: dict) -> pd.DataFrame:
    """
    Calculate total returns and annualised volatility.
    """

    results = []

    for symbol, df in stock_data.items():

        close = df["close"].dropna()

        if len(close) < 2:
            continue

        daily_returns = close.pct_change().dropna()

        total_return = (
            (close.iloc[-1] / close.iloc[0]) - 1
        ) * 100

        volatility = (
            daily_returns.std() * (252 ** 0.5) * 100
        )

        results.append({
            "Stock": symbol,
            "Total Return (%)": total_return,
            "Annualised Volatility (%)": volatility
        })

    if not results:
        raise ValueError("Not enough historical data to calculate metrics.")

    return pd.DataFrame(results).set_index("Stock")
