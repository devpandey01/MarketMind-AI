
import pandas as pd


def calculate_returns(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate daily and cumulative returns."""

    df = df.copy()

    daily_returns = df["close"].pct_change(fill_method=None)

    df["daily_return"] = daily_returns * 100

    df["cumulative_return"] = (
        (1 + daily_returns).cumprod() - 1
    ) * 100

    return df


def calculate_moving_averages(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate simple and exponential moving averages."""

    df = df.copy()

    df["sma_20"] = df["close"].rolling(window=20).mean()
    df["sma_50"] = df["close"].rolling(window=50).mean()

    df["ema_20"] = df["close"].ewm(
        span=20,
        adjust=False
    ).mean()

    return df



def calculate_rsi(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """Calculate Relative Strength Index with edge-case handling."""

    df = df.copy()

    if not isinstance(period, int) or period <= 0:
        raise ValueError("RSI period must be a positive integer.")

    if len(df) <= period:
        df["rsi_14"] = float("nan")
        return df

    delta = df["close"].diff()

    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(
        alpha=1 / period,
        min_periods=period,
        adjust=False
    ).mean()

    avg_loss = loss.ewm(
        alpha=1 / period,
        min_periods=period,
        adjust=False
    ).mean()

    rs = avg_gain.div(avg_loss)

    rsi = 100 - (100 / (1 + rs))

    # Handle zero-loss and zero-gain scenarios
    rsi = rsi.mask(
        (avg_loss == 0) & (avg_gain > 0),
        100
    )

    rsi = rsi.mask(
        (avg_gain == 0) & (avg_loss > 0),
        0
    )

    rsi = rsi.mask(
        (avg_gain == 0) & (avg_loss == 0),
        50
    )

    df["rsi_14"] = rsi

    return df



def calculate_macd(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate MACD and signal line."""

    df = df.copy()

    ema_12 = df["close"].ewm(
        span=12,
        adjust=False
    ).mean()

    ema_26 = df["close"].ewm(
        span=26,
        adjust=False
    ).mean()

    df["macd"] = ema_12 - ema_26

    df["macd_signal"] = df["macd"].ewm(
        span=9,
        adjust=False
    ).mean()

    df["macd_histogram"] = df["macd"] - df["macd_signal"]

    return df



def run_technical_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """Validate stock data and run technical calculations."""

    if df is None or df.empty:
        raise ValueError("Stock dataset is empty.")

    if "close" not in df.columns:
        raise ValueError("Stock dataset must contain a close column.")

    df = df.copy()

    df["close"] = pd.to_numeric(
        df["close"],
        errors="coerce"
    )

    df = df.dropna(subset=["close"]).sort_index()

    if df.empty:
        raise ValueError("No valid closing prices available.")

    df = calculate_returns(df)
    df = calculate_moving_averages(df)
    df = calculate_rsi(df)
    df = calculate_macd(df)

    return df


def get_stock_summary(df: pd.DataFrame) -> dict:
    """Generate a safe summary from the latest available data."""

    if df is None or df.empty:
        raise ValueError("Cannot generate summary from empty data.")

    latest = df.iloc[-1]

    previous_close = (
        df["close"].iloc[-2] if len(df) > 1 else None
    )

    def safe_float(value):
        if pd.isna(value):
            return None
        return float(value)

    return {
        "latest_close": safe_float(latest["close"]),
        "daily_return": safe_float(latest["daily_return"]),
        "sma_20": safe_float(latest["sma_20"]),
        "sma_50": safe_float(latest["sma_50"]),
        "ema_20": safe_float(latest["ema_20"]),
        "rsi": safe_float(latest["rsi_14"]),
        "macd": safe_float(latest["macd"]),
        "macd_signal": safe_float(latest["macd_signal"]),
        "previous_close": safe_float(previous_close)
    }
