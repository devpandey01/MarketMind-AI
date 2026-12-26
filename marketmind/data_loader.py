
from curses import error
from pathlib import Path
import pandas as pd

# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Folder containing sample stock datasets
DATA_DIR = BASE_DIR / "data" / "sample"


def load_stock_data(symbol: str) -> pd.DataFrame:
    """
    Load historical stock data from a local CSV file.
    """

    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError("Please provide a valid stock symbol.")

    symbol = symbol.strip().upper()

    if not symbol.replace(".", "").replace("-", "").isalnum():
        raise ValueError("Invalid stock symbol format.")

    file_path = DATA_DIR / f"{symbol.upper()}.csv"

    if not file_path.exists():
        raise FileNotFoundError(
            f"No sample dataset found for {symbol}"
        )

    try:
        df = pd.read_csv(file_path)
    except (pd.errors.ParserError, UnicodeDecodeError, OSError) as error:
        raise ValueError(
            f"Unable to read dataset for {symbol}: {error}"
        ) from error

    # Standardise column names
    df.columns = [str(col).strip().lower() for col in df.columns]

    # Handle common date column names
    date_column = next(
        (col for col in ["date", "datetime"] if col in df.columns),
        None
    )

    if date_column is None:
        raise ValueError("Dataset must contain a Date column")

    df[date_column] = pd.to_datetime(df[date_column], errors="coerce")

    df[date_column] = pd.to_datetime(
        df[date_column],
        errors="coerce"
    )

    df = df.dropna(subset=[date_column])

    if df.empty:
        raise ValueError(
            f"No valid dates found in dataset for {symbol}."
        )

    df = df.set_index(date_column)
    df.index.name = "Date"

    # Standardise common price column names
    df = df.rename(columns={
        "adj close": "adj_close"
    })

    required_columns = ["open", "high", "low", "close", "volume"]

    missing_columns = [
        col for col in required_columns if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    # Convert numerical columns
    for col in required_columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=required_columns)

    df = df.sort_index()

    df = df[~df.index.duplicated(keep="last")]

    if df.empty:
        raise ValueError(
            f"No valid stock records available for {symbol}."
        )

    return df


def get_available_stocks():
    """
    Return stock symbols available in the sample data folder.
    """

    if not DATA_DIR.exists():
        return []

    return sorted(
        file.stem.upper()
        for file in DATA_DIR.glob("*.csv")
        if file.is_file()
    )
