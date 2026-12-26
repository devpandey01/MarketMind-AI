
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from marketmind.data_service import get_historical_stock_data
from marketmind.analysis import run_technical_analysis


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="MarketMind AI",
    page_icon="📈",
    layout="wide"
)

from marketmind.auth import require_login

if not require_login():
    st.stop()

st.title("📈 MarketMind AI")
st.caption("Global Equity Research & Intelligence Platform")

st.success("LIVE MODE — Market data fetched from IndianAPI.")


# --------------------------------------------------
# DATA LOADING
# --------------------------------------------------

@st.cache_data(ttl=900, show_spinner=False)
def get_analysed_data(symbol):

    data = get_historical_stock_data(
        symbol=symbol,
        period="1yr",
        data_filter="default"
    )

    if data is None or data.empty:
        raise ValueError("No historical data returned by IndianAPI.")

    analysed_data = run_technical_analysis(data)

    return analysed_data


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title("MarketMind AI")
st.sidebar.caption("Stock Research Terminal")

selected_stock = st.sidebar.text_input(
    "Enter NSE Stock Symbol",
    value="TCS",
    help="Enter a supported stock symbol, for example TCS or RELIANCE."
).strip().upper()

period = st.sidebar.selectbox(
    "Historical Period",
    ["1 Month", "3 Months", "6 Months", "1 Year", "All Available Data"],
    index=3
)

load_button = st.sidebar.button(
    "Load Stock Data",
    use_container_width=True
)

if not selected_stock:
    st.warning("Please enter a stock symbol.")
    st.stop()


# --------------------------------------------------
# LOAD AND ANALYSE DATA
# --------------------------------------------------

try:

    with st.spinner(f"Fetching live historical data for {selected_stock}..."):

        stock_data = get_analysed_data(selected_stock)

except Exception as error:

    st.error(f"Unable to load live stock data: {error}")
    st.stop()


# --------------------------------------------------
# VALIDATE DATA
# --------------------------------------------------

if stock_data is None or stock_data.empty:
    st.error("No historical data is available for this stock.")
    st.stop()

if "close" not in stock_data.columns:
    st.error("IndianAPI response does not contain closing prices.")
    st.stop()

stock_data = stock_data.sort_index()

stock_data["close"] = pd.to_numeric(
    stock_data["close"],
    errors="coerce"
)

stock_data = stock_data.dropna(subset=["close"])

if stock_data.empty:
    st.error("No valid closing-price records are available.")
    st.stop()


# --------------------------------------------------
# HISTORICAL PERIOD FILTER
# --------------------------------------------------

period_mapping = {
    "1 Month": 21,
    "3 Months": 63,
    "6 Months": 126,
    "1 Year": 252
}

if period == "All Available Data":
    display_data = stock_data.copy()
else:
    requested_days = period_mapping[period]
    display_data = stock_data.tail(requested_days).copy()

if display_data.empty:
    st.warning("No data available for the selected period.")
    st.stop()

if len(display_data) < period_mapping.get(period, 0):
    st.warning(
        f"Only {len(display_data)} records are available "
        "for the selected period."
    )


# --------------------------------------------------
# LATEST STOCK INFORMATION
# --------------------------------------------------

latest = display_data.iloc[-1]

previous = (
    display_data.iloc[-2]
    if len(display_data) > 1
    else None
)

latest_date = display_data.index[-1]

st.header(f"{selected_stock} — Stock Overview")

st.caption(
    f"Latest available data: {latest_date.strftime('%d %b %Y')} "
    "| Source: IndianAPI"
)

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Latest Close",
    f"{latest['close']:,.2f}",
    f"{latest['daily_return']:.2f}%"
    if "daily_return" in display_data.columns
    and pd.notna(latest.get("daily_return"))
    else None
)

col2.metric(
    "Trading Volume",
    f"{latest['volume']:,.0f}"
    if "volume" in display_data.columns
    and pd.notna(latest.get("volume"))
    else "N/A"
)

col3.metric(
    "RSI (14)",
    f"{latest['rsi_14']:.2f}"
    if "rsi_14" in display_data.columns
    and pd.notna(latest.get("rsi_14"))
    else "N/A"
)

col4.metric(
    "MACD",
    f"{latest['macd']:.2f}"
    if "macd" in display_data.columns
    and pd.notna(latest.get("macd"))
    else "N/A"
)


st.divider()


# --------------------------------------------------
# HISTORICAL PRICE ANALYSIS
# --------------------------------------------------

st.subheader("Historical Price Analysis")

st.caption(
    "Closing-price chart. IndianAPI's current historical response "
    "does not provide Open, High or Low values."
)

show_sma20 = st.checkbox("Show SMA 20", value=True)
show_sma50 = st.checkbox("Show SMA 50", value=True)
show_ema20 = st.checkbox("Show EMA 20", value=False)
show_dma50 = st.checkbox("Show DMA 50", value=False)
show_dma200 = st.checkbox("Show DMA 200", value=False)

fig_price = make_subplots(
    rows=2,
    cols=1,
    shared_xaxes=True,
    vertical_spacing=0.04,
    row_heights=[0.75, 0.25]
)


# Closing price
fig_price.add_trace(
    go.Scatter(
        x=display_data.index,
        y=display_data["close"],
        name="Closing Price",
        mode="lines"
    ),
    row=1,
    col=1
)


# SMA 20
if show_sma20 and "sma_20" in display_data.columns:
    fig_price.add_trace(
        go.Scatter(
            x=display_data.index,
            y=display_data["sma_20"],
            name="SMA 20",
            mode="lines"
        ),
        row=1,
        col=1
    )


# SMA 50
if show_sma50 and "sma_50" in display_data.columns:
    fig_price.add_trace(
        go.Scatter(
            x=display_data.index,
            y=display_data["sma_50"],
            name="SMA 50",
            mode="lines"
        ),
        row=1,
        col=1
    )


# EMA 20
if show_ema20 and "ema_20" in display_data.columns:
    fig_price.add_trace(
        go.Scatter(
            x=display_data.index,
            y=display_data["ema_20"],
            name="EMA 20",
            mode="lines"
        ),
        row=1,
        col=1
    )


# DMA 50 from IndianAPI
if show_dma50 and "dma_50" in display_data.columns:
    fig_price.add_trace(
        go.Scatter(
            x=display_data.index,
            y=display_data["dma_50"],
            name="DMA 50 (API)",
            mode="lines"
        ),
        row=1,
        col=1
    )


# DMA 200 from IndianAPI
if show_dma200 and "dma_200" in display_data.columns:
    fig_price.add_trace(
        go.Scatter(
            x=display_data.index,
            y=display_data["dma_200"],
            name="DMA 200 (API)",
            mode="lines"
        ),
        row=1,
        col=1
    )


# Volume
if "volume" in display_data.columns:
    fig_price.add_trace(
        go.Bar(
            x=display_data.index,
            y=display_data["volume"],
            name="Volume",
            showlegend=False
        ),
        row=2,
        col=1
    )


fig_price.update_layout(
    height=700,
    template="plotly_dark",
    hovermode="x unified",
    legend=dict(orientation="h")
)

fig_price.update_yaxes(title_text="Price", row=1, col=1)
fig_price.update_yaxes(title_text="Volume", row=2, col=1)

st.plotly_chart(
    fig_price,
    use_container_width=True
)


# --------------------------------------------------
# TECHNICAL INDICATORS
# --------------------------------------------------

st.divider()
st.subheader("Technical Indicators")

tab1, tab2 = st.tabs(["RSI", "MACD"])


# RSI
with tab1:

    if "rsi_14" not in display_data.columns:

        st.warning("RSI data is unavailable.")

    else:

        rsi_data = display_data.dropna(subset=["rsi_14"])

        if rsi_data.empty:

            st.warning(
                "RSI data is unavailable for the selected period."
            )

        else:

            fig_rsi = go.Figure()

            fig_rsi.add_trace(
                go.Scatter(
                    x=rsi_data.index,
                    y=rsi_data["rsi_14"],
                    name="RSI 14",
                    mode="lines"
                )
            )

            fig_rsi.add_hline(y=70, line_dash="dash")
            fig_rsi.add_hline(y=30, line_dash="dash")

            fig_rsi.update_layout(
                height=350,
                yaxis_title="RSI",
                yaxis_range=[0, 100],
                template="plotly_dark",
                hovermode="x unified"
            )

            st.plotly_chart(
                fig_rsi,
                use_container_width=True
            )

            st.caption(
                "RSI above 70 is commonly considered overbought; "
                "below 30 is commonly considered oversold."
            )


# MACD
with tab2:

    macd_columns = [
        "macd",
        "macd_signal",
        "macd_histogram"
    ]

    if not all(
        column in display_data.columns
        for column in macd_columns
    ):

        st.warning("Required MACD columns are unavailable.")

    else:

        macd_data = display_data.dropna(
            subset=macd_columns
        )

        if macd_data.empty:

            st.warning(
                "MACD data is unavailable for the selected period."
            )

        else:

            fig_macd = go.Figure()

            fig_macd.add_trace(
                go.Scatter(
                    x=macd_data.index,
                    y=macd_data["macd"],
                    name="MACD"
                )
            )

            fig_macd.add_trace(
                go.Scatter(
                    x=macd_data.index,
                    y=macd_data["macd_signal"],
                    name="Signal Line"
                )
            )

            fig_macd.add_trace(
                go.Bar(
                    x=macd_data.index,
                    y=macd_data["macd_histogram"],
                    name="Histogram"
                )
            )

            fig_macd.update_layout(
                height=400,
                template="plotly_dark",
                hovermode="x unified"
            )

            st.plotly_chart(
                fig_macd,
                use_container_width=True
            )


# --------------------------------------------------
# HISTORICAL DATA TABLE
# --------------------------------------------------

st.divider()
st.subheader("Historical Stock Data")

with st.expander("View historical data for selected period"):

    available_columns = [
        "close",
        "volume",
        "dma_50",
        "dma_200",
        "daily_return",
        "cumulative_return",
        "sma_20",
        "sma_50",
        "ema_20",
        "rsi_14",
        "macd",
        "macd_signal",
        "macd_histogram"
    ]

    columns_to_display = [
        column
        for column in available_columns
        if column in display_data.columns
    ]

    st.dataframe(
        display_data[columns_to_display].sort_index(
            ascending=False
        ),
        use_container_width=True
    )

    csv_data = display_data.to_csv().encode("utf-8")

    st.download_button(
        label="Download Analysis CSV",
        data=csv_data,
        file_name=f"{selected_stock}_live_analysis.csv",
        mime="text/csv"
    )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "MarketMind AI | Live data powered by IndianAPI. "
    "Technical indicators are calculated using historical closing prices. "
    "For educational and research purposes only. Not investment advice."
)
