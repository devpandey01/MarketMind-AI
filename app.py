
import streamlit as st
import plotly.graph_objects as go
import pandas as pd

from marketmind.watchlist import load_watchlist
from marketmind.data_service import get_historical_stock_data
from marketmind.analysis import run_technical_analysis
from marketmind.comparison import (
    prepare_comparison_data,
    calculate_comparison_metrics
)


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="MarketMind AI | Dashboard",
    page_icon="📈",
    layout="wide"
)

from marketmind.auth import require_login

if not require_login():
    st.stop()


# --------------------------------------------------
# CACHED LIVE DATA
# --------------------------------------------------

@st.cache_data(ttl=900, show_spinner=False)
def get_dashboard_stock_data(symbol):
    """Fetch and analyse historical data from IndianAPI."""

    data = get_historical_stock_data(
        symbol,
        period="1yr"
    )

    if data is None or data.empty:
        raise ValueError(
            f"No historical data returned for {symbol}."
        )

    analysed_data = run_technical_analysis(data)

    if analysed_data is None or analysed_data.empty:
        raise ValueError(
            f"Technical analysis could not be generated for {symbol}."
        )

    return analysed_data


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("📈 MarketMind AI")

st.caption(
    "Global Equity Research & Intelligence Platform"
)

st.success(
    "LIVE DATA MODE | Market data is sourced from IndianAPI. "
    "Historical prices are not real-time quotes."
)

st.caption(
    "Historical data is cached for 15 minutes to conserve API credits."
)

st.divider()


# --------------------------------------------------
# QUICK NAVIGATION
# --------------------------------------------------

st.subheader("🚀 Research Modules")

pages = [
    ("🔍 Stock Explorer", "pages/1_Stock_Explorer.py"),
    ("⚖️ Stock Comparison", "pages/2_Stock_Comparison.py"),
    ("📊 Fundamental Analysis", "pages/3_Fundamental_Analysis.py"),
    ("🤖 AI Research", "pages/4_AI_Research.py"),
    ("⭐ Watchlist", "pages/5_Watchlist.py"),
    ("📈 Fundamental Comparison", "pages/6_Fundamental_Comparison.py")
]

cols = st.columns(3)

for index, (label, page_path) in enumerate(pages):

    with cols[index % 3]:

        if st.button(
            label,
            use_container_width=True,
            key=f"home_nav_{index}"
        ):
            st.switch_page(page_path)

st.divider()


# --------------------------------------------------
# WATCHLIST
# --------------------------------------------------

watchlist = load_watchlist()

st.subheader("⭐ Your Watchlist")

if watchlist:

    col1, col2 = st.columns([1, 3])

    with col1:
        st.metric("Stocks Tracked", len(watchlist))

    with col2:
        st.write("**Your Companies**")
        st.write(" | ".join(watchlist))

else:
    st.info(
        "Your watchlist is empty. You can still enter stock "
        "symbols below or add companies through the Watchlist page."
    )

st.divider()


# --------------------------------------------------
# LIVE DASHBOARD DATA SELECTION
# --------------------------------------------------

st.subheader("📊 Live Market Overview")

default_symbols = (
    ", ".join(watchlist[:5])
    if watchlist
    else "TCS, RELIANCE"
)

symbol_input = st.text_input(
    "Enter NSE symbols (comma-separated)",
    value=default_symbols,
    help="Maximum 5 companies per dashboard refresh."
)

symbols = list(dict.fromkeys(
    symbol.strip().upper()
    for symbol in symbol_input.split(",")
    if symbol.strip()
))

if len(symbols) > 5:
    st.warning(
        "Maximum 5 companies can be loaded at once. "
        "Only the first 5 symbols will be used."
    )
    symbols = symbols[:5]

if not symbols:
    st.warning("Enter at least one valid stock symbol.")
    st.stop()


# --------------------------------------------------
# FETCH CONTROL
# --------------------------------------------------

if "dashboard_data_loaded" not in st.session_state:
    st.session_state.dashboard_data_loaded = False

if "dashboard_loaded_symbols" not in st.session_state:
    st.session_state.dashboard_loaded_symbols = []

if "dashboard_stock_data" not in st.session_state:
    st.session_state.dashboard_stock_data = {}

col1, col2 = st.columns([1, 3])

with col1:

    fetch_clicked = st.button(
        "Load / Refresh Dashboard Data",
        type="primary",
        use_container_width=True
    )

with col2:

    st.caption(
        "Data is requested only when you click the button. "
        "Cached responses are reused for 15 minutes."
    )


# --------------------------------------------------
# FETCH LIVE HISTORICAL DATA
# --------------------------------------------------

if fetch_clicked:

    st.session_state.dashboard_data_loaded = False
    st.session_state.dashboard_stock_data = {}
    st.session_state.dashboard_loaded_symbols = []

    results = {}
    errors = {}

    progress = st.progress(0)

    for index, symbol in enumerate(symbols):

        try:

            results[symbol] = get_dashboard_stock_data(symbol)

        except Exception as error:

            errors[symbol] = str(error)

        progress.progress((index + 1) / len(symbols))

    progress.empty()

    st.session_state.dashboard_stock_data = results
    st.session_state.dashboard_loaded_symbols = symbols
    st.session_state.dashboard_data_loaded = True

    if errors:

        for symbol, error in errors.items():
            st.error(f"{symbol}: {error}")

    if results:

        st.success(
            f"Successfully loaded historical data for "
            f"{len(results)} of {len(symbols)} companies."
        )

    elif not errors:

        st.error("No historical data was returned.")


# --------------------------------------------------
# DISPLAY LOADED DATA
# --------------------------------------------------

if not st.session_state.dashboard_data_loaded:

    st.info(
        "Enter your stock symbols and click "
        "'Load / Refresh Dashboard Data' to view the dashboard."
    )

    st.stop()


stock_data = st.session_state.dashboard_stock_data

loaded_symbols = st.session_state.dashboard_loaded_symbols

if not stock_data:
    st.error(
        "No company data is available. Check the symbols and "
        "try again. No sample data will be displayed."
    )
    st.stop()


# --------------------------------------------------
# DATA SOURCE INFORMATION
# --------------------------------------------------

st.success(
    "Data Source: IndianAPI | Data Type: LIVE_API | "
    "Price Type: Historical market data"
)

st.caption(
    "The latest available historical closing price is shown, "
    "not an intraday live quote."
)

st.divider()


# --------------------------------------------------
# MARKET OVERVIEW
# --------------------------------------------------

st.subheader("Your Market Overview")

cols = st.columns(len(stock_data))

for col, (symbol, data) in zip(cols, stock_data.items()):

    latest = data.iloc[-1]

    latest_close = latest["close"]
    daily_return = latest.get("daily_return", float("nan"))

    with col:

        st.metric(
            label=symbol,
            value=f"{latest_close:,.2f}",
            delta=(
                f"{daily_return:.2f}%"
                if pd.notna(daily_return)
                else None
            )
        )

        st.caption(
            "Last available date: "
            f"{data.index[-1].strftime('%d %b %Y')}"
        )

st.divider()


# --------------------------------------------------
# DATASET OVERVIEW
# --------------------------------------------------

st.subheader("📂 Historical Data Overview")

col1, col2, col3 = st.columns(3)

col1.metric(
    "Companies Loaded",
    len(stock_data)
)

col2.metric(
    "Historical Data Records",
    sum(len(data) for data in stock_data.values())
)

latest_dates = [
    data.index.max()
    for data in stock_data.values()
    if not data.empty
]

if latest_dates:

    latest_date = max(latest_dates)

    col3.metric(
        "Latest Available Date",
        latest_date.strftime("%d %b %Y")
    )

else:

    col3.metric("Latest Available Date", "N/A")

st.caption(
    "Statistics are calculated from historical IndianAPI data."
)

st.divider()


# --------------------------------------------------
# STOCK PERFORMANCE
# --------------------------------------------------

st.subheader("Stock Performance")

if len(stock_data) >= 2:

    normalised_data = prepare_comparison_data(stock_data)

    if normalised_data is not None and not normalised_data.empty:

        fig = go.Figure()

        for symbol in normalised_data.columns:

            fig.add_trace(
                go.Scatter(
                    x=normalised_data.index,
                    y=normalised_data[symbol],
                    mode="lines",
                    name=symbol
                )
            )

        fig.update_layout(
            height=400,
            template="plotly_dark",
            hovermode="x unified",
            xaxis_title="Date",
            yaxis_title="Normalised Performance (Base = 100)",
            legend=dict(orientation="h")
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:

        st.info("Normalised performance data is unavailable.")

else:

    st.info(
        "Load at least two companies to compare their "
        "normalised historical performance."
    )

st.divider()


# --------------------------------------------------
# PERFORMANCE LEADERBOARD
# --------------------------------------------------

st.subheader("Performance Leaderboard")

if len(stock_data) >= 2:

    metrics = calculate_comparison_metrics(stock_data)

    if metrics is not None and not metrics.empty:

        if "Total Return (%)" in metrics.columns:

            metrics = metrics.sort_values(
                "Total Return (%)",
                ascending=False
            )

        st.dataframe(
            metrics.style.format({
                "Total Return (%)": "{:.2f}%",
                "Annualised Volatility (%)": "{:.2f}%"
            }),
            use_container_width=True
        )

    else:

        st.info("Performance metrics are unavailable.")

else:

    st.info(
        "Load at least two companies to generate "
        "the performance leaderboard."
    )

st.divider()


# --------------------------------------------------
# TECHNICAL INDICATORS SNAPSHOT
# --------------------------------------------------

st.subheader("📉 Technical Indicators Snapshot")

technical_summary = []

for symbol, data in stock_data.items():

    if data.empty:
        continue

    latest = data.iloc[-1]

    rsi = latest.get("rsi_14", float("nan"))
    macd = latest.get("macd", float("nan"))

    if pd.isna(rsi):

        rsi_status = "Unavailable"

    elif rsi >= 70:

        rsi_status = "Overbought Zone"

    elif rsi <= 30:

        rsi_status = "Oversold Zone"

    else:

        rsi_status = "Neutral Zone"

    if pd.isna(macd):

        macd_status = "Unavailable"

    elif macd > 0:

        macd_status = "Positive"

    elif macd < 0:

        macd_status = "Negative"

    else:

        macd_status = "Neutral"

    technical_summary.append({
        "Symbol": symbol,
        "RSI (14)": rsi,
        "RSI Status": rsi_status,
        "MACD": macd,
        "MACD Position": macd_status
    })


if technical_summary:

    technical_df = pd.DataFrame(technical_summary)

    st.dataframe(
        technical_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "RSI (14)": st.column_config.NumberColumn(
                format="%.2f"
            ),
            "MACD": st.column_config.NumberColumn(
                format="%.2f"
            )
        }
    )

else:

    st.info("Technical indicator data is unavailable.")

st.caption(
    "RSI and MACD are descriptive technical indicators, "
    "not standalone buy or sell signals."
)

st.divider()


# --------------------------------------------------
# EXPLORE LOADED STOCKS
# --------------------------------------------------

st.subheader("Explore Your Stocks")

selected_stock = st.selectbox(
    "Select a stock to inspect",
    list(stock_data.keys())
)

selected_data = stock_data[selected_stock]

col1, col2, col3 = st.columns(3)

latest = selected_data.iloc[-1]

rsi_value = latest.get("rsi_14", float("nan"))
macd_value = latest.get("macd", float("nan"))

col1.metric(
    "Latest Closing Price",
    f"{latest['close']:,.2f}"
)

col2.metric(
    "RSI (14)",
    f"{rsi_value:.2f}" if pd.notna(rsi_value) else "N/A"
)

col3.metric(
    "MACD",
    f"{macd_value:.2f}" if pd.notna(macd_value) else "N/A"
)


# --------------------------------------------------
# ABOUT MARKETMIND AI
# --------------------------------------------------

st.divider()

st.subheader("ℹ️ About MarketMind AI")

st.markdown("""
MarketMind AI is an equity research and financial intelligence
platform designed to bring multiple financial analysis tools
together in one place.

**Platform Capabilities**

- **Stock Explorer:** Historical price analysis and technical indicators.
- **Stock Comparison:** Compare historical performance across companies.
- **Fundamental Analysis:** Evaluate valuation, profitability and financial health.
- **AI Research:** Generate structured financial research using OpenAI.
- **Watchlist:** Track selected companies and monitor their performance.
- **Fundamental Comparison:** Compare financial metrics across companies.

**Technology Stack**

Python · Streamlit · Pandas · Plotly · IndianAPI · OpenAI
""")

st.caption(
    "MarketMind AI is an educational research project. "
    "Data availability and accuracy depend on the underlying data source. "
    "It does not provide personalized investment recommendations."
)


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "MarketMind AI | Financial research and educational analysis. "
    "Not investment advice."
)
