
import streamlit as st
import plotly.graph_objects as go

from marketmind.data_service import get_historical_stock_data
from marketmind.comparison import (
    prepare_comparison_data,
    calculate_comparison_metrics
)


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Stock Comparison | MarketMind AI",
    page_icon="📊",
    layout="wide"
)

from marketmind.auth import require_login

if not require_login():
    st.stop()

st.title("📊 Stock Comparison")
st.caption("Compare live historical equity performance")

st.success("LIVE MODE — Historical market data powered by IndianAPI.")


# --------------------------------------------------
# DATA LOADING
# --------------------------------------------------

@st.cache_data(ttl=900, show_spinner=False)
def load_live_comparison_data(symbols):

    stock_data = {}

    for symbol in symbols:

        data = get_historical_stock_data(
            symbol=symbol,
            period="1yr",
            data_filter="default"
        )

        if data is None or data.empty:
            raise ValueError(
                f"No historical data available for {symbol}."
            )

        stock_data[symbol] = data

    return stock_data


# --------------------------------------------------
# STOCK SELECTION
# --------------------------------------------------

st.subheader("Select Stocks")

with st.form("stock_comparison_form"):

    symbols_input = st.text_input(
        "Enter NSE stock symbols",
        value="TCS, RELIANCE",
        help="Enter at least two symbols separated by commas."
    )

    submitted = st.form_submit_button(
        "Compare Stocks",
        use_container_width=True
    )


if submitted:

    selected_stocks = list(dict.fromkeys(
        symbol.strip().upper()
        for symbol in symbols_input.split(",")
        if symbol.strip()
    ))

    if len(selected_stocks) < 2:

        st.error("Please enter at least two different stock symbols.")
        st.stop()

    st.session_state["comparison_symbols"] = selected_stocks


if "comparison_symbols" not in st.session_state:

    st.info("Enter at least two stock symbols and click Compare Stocks.")
    st.stop()


selected_stocks = st.session_state["comparison_symbols"]


# --------------------------------------------------
# LOAD LIVE DATA
# --------------------------------------------------

try:

    with st.spinner(
        f"Fetching live historical data for {', '.join(selected_stocks)}..."
    ):

        stock_data = load_live_comparison_data(
            tuple(selected_stocks)
        )

except Exception as error:

    st.error(f"Unable to load comparison data: {error}")
    st.stop()


# --------------------------------------------------
# COMPARISON CALCULATIONS
# --------------------------------------------------

try:

    normalised_data = prepare_comparison_data(stock_data)

    metrics = calculate_comparison_metrics(stock_data)

except Exception as error:

    st.error(f"Unable to calculate comparison metrics: {error}")
    st.stop()


if normalised_data is None or normalised_data.empty:

    st.error("Unable to prepare normalised performance data.")
    st.stop()

if metrics is None or metrics.empty:

    st.error("Unable to calculate stock comparison metrics.")
    st.stop()


# --------------------------------------------------
# DATA SOURCE INFORMATION
# --------------------------------------------------

st.caption(
    f"Stocks compared: {', '.join(selected_stocks)} "
    "| Source: IndianAPI "
    "| Historical period: 1 year"
)


# --------------------------------------------------
# PERFORMANCE CHART
# --------------------------------------------------

st.divider()
st.subheader("Normalised Stock Performance")

st.caption(
    "All selected stocks start at a common baseline of 100. "
    "This compares percentage performance, not share prices."
)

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
    height=500,
    template="plotly_dark",
    hovermode="x unified",
    xaxis_title="Date",
    yaxis_title="Normalised Price (Base = 100)",
    legend=dict(orientation="h")
)

st.plotly_chart(
    fig,
    use_container_width=True
)


# --------------------------------------------------
# COMPARISON METRICS
# --------------------------------------------------

st.divider()
st.subheader("Performance Metrics")

st.dataframe(
    metrics.style.format({
        "Total Return (%)": "{:.2f}%",
        "Annualised Volatility (%)": "{:.2f}%"
    }),
    use_container_width=True
)


# --------------------------------------------------
# BEST AND WORST PERFORMERS
# --------------------------------------------------

if "Total Return (%)" in metrics.columns:

    valid_returns = metrics["Total Return (%)"].dropna()

    if not valid_returns.empty:

        best_stock = valid_returns.idxmax()
        worst_stock = valid_returns.idxmin()

        col1, col2 = st.columns(2)

        col1.metric(
            "Best Historical Performer",
            best_stock,
            f"{valid_returns.loc[best_stock]:.2f}%"
        )

        col2.metric(
            "Worst Historical Performer",
            worst_stock,
            f"{valid_returns.loc[worst_stock]:.2f}%"
        )

    else:

        st.warning("Performance returns are unavailable.")

else:

    st.warning("Total Return metrics are unavailable.")


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "MarketMind AI | Live historical comparison powered by IndianAPI. "
    "For research and educational purposes only. Not investment advice."
)
