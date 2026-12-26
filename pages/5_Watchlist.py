
import streamlit as st
import pandas as pd

from marketmind.watchlist import (
    load_watchlist,
    add_to_watchlist,
    remove_from_watchlist
)

from marketmind.data_service import (
    get_historical_stock_data,
    get_live_fundamental_data
)

from marketmind.research import prepare_research_context


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Watchlist | MarketMind AI",
    page_icon="⭐",
    layout="wide"
)

from marketmind.auth import require_login

if not require_login():
    st.stop()


# --------------------------------------------------
# CACHED LIVE DATA LOADERS
# --------------------------------------------------

@st.cache_data(ttl=900, show_spinner=False)
def load_live_price_history(symbol):
    """Load historical price data from IndianAPI."""
    return get_historical_stock_data(
        symbol,
        period="1yr",
        data_filter="default"
    )


@st.cache_data(ttl=900, show_spinner=False)
def load_live_fundamental_data(symbol):
    """Load live fundamental data from IndianAPI."""
    return get_live_fundamental_data(symbol)


# --------------------------------------------------
# PAGE HEADER
# --------------------------------------------------

st.title("⭐ My Watchlist")

st.caption(
    "Track selected companies, monitor historical market performance "
    "and review their fundamental health."
)

st.info(
    "LIVE DATA | Market prices and fundamental information are "
    "retrieved from IndianAPI. Historical closing prices are not "
    "real-time intraday quotes."
)

st.divider()


# --------------------------------------------------
# ADD STOCK
# --------------------------------------------------

st.subheader("Add a Stock")

watchlist = load_watchlist()

col1, col2 = st.columns([3, 1])

with col1:
    new_symbol = st.text_input(
        "Enter NSE stock symbol",
        placeholder="Example: TCS, RELIANCE, INFY",
        key="watchlist_new_symbol"
    )

with col2:
    st.write("")
    st.write("")

    if st.button(
        "➕ Add Stock",
        use_container_width=True
    ):

        symbol = new_symbol.strip().upper()

        if not symbol:
            st.warning("Please enter a stock symbol.")

        elif symbol in watchlist:
            st.warning(f"{symbol} is already in your watchlist.")

        elif add_to_watchlist(symbol):
            st.session_state["watchlist_prices_loaded"] = False
            st.success(f"{symbol} added to your watchlist.")
            st.rerun()

        else:
            st.error(
                "Unable to add this symbol. "
                "Check the symbol format and try again."
            )


st.divider()


# --------------------------------------------------
# DISPLAY WATCHLIST
# --------------------------------------------------

st.subheader("Your Stocks")

watchlist = load_watchlist()

if not watchlist:

    st.info(
        "Your watchlist is empty. Add a stock to start tracking it."
    )

else:

    # --------------------------------------------------
    # LOAD / REFRESH LIVE PRICES
    # --------------------------------------------------

    col1, col2 = st.columns([3, 1])

    with col1:
        st.caption(
            "Historical price data is requested only when you choose "
            "to load or refresh it. Responses are cached for 15 minutes."
        )

    with col2:
        if st.button(
            "🔄 Load / Refresh Live Prices",
            use_container_width=True
        ):
            load_live_price_history.clear()
            st.session_state["watchlist_prices_loaded"] = True

    if "watchlist_prices_loaded" not in st.session_state:
        st.session_state["watchlist_prices_loaded"] = False

    watchlist_data = []
    price_data = {}

    if st.session_state["watchlist_prices_loaded"]:

        progress = st.progress(0)

        for index, symbol in enumerate(watchlist):

            try:

                df = load_live_price_history(symbol)

                if (
                    df is None
                    or df.empty
                    or "close" not in df.columns
                ):
                    raise ValueError("Historical price data unavailable.")

                df = df.copy().sort_index()

                close = pd.to_numeric(
                    df["close"],
                    errors="coerce"
                ).dropna()

                if len(close) < 2:
                    raise ValueError(
                        "Insufficient historical price data."
                    )

                latest_price = float(close.iloc[-1])
                previous_price = float(close.iloc[-2])

                daily_change = latest_price - previous_price

                daily_change_pct = (
                    daily_change / previous_price * 100
                    if previous_price != 0
                    else None
                )

                latest_date = close.index[-1]

                watchlist_data.append({
                    "Symbol": symbol,
                    "Latest Available Date": str(latest_date)[:10],
                    "Closing Price": latest_price,
                    "Daily Change": daily_change,
                    "Daily Change (%)": daily_change_pct,
                    "Price Data": "Available"
                })

                price_data[symbol] = df

            except Exception as error:

                watchlist_data.append({
                    "Symbol": symbol,
                    "Latest Available Date": "N/A",
                    "Closing Price": None,
                    "Daily Change": None,
                    "Daily Change (%)": None,
                    "Price Data": "Unavailable"
                })

                st.warning(
                    f"{symbol}: Unable to load historical prices. "
                    f"{error}"
                )

            progress.progress((index + 1) / len(watchlist))

        progress.empty()

    else:

        st.info(
            "Click **Load / Refresh Live Prices** to retrieve "
            "historical price data for your watchlist."
        )

        watchlist_data = [
            {
                "Symbol": symbol,
                "Latest Available Date": "Not loaded",
                "Closing Price": None,
                "Daily Change": None,
                "Daily Change (%)": None,
                "Price Data": "Not loaded"
            }
            for symbol in watchlist
        ]

    watchlist_df = pd.DataFrame(watchlist_data)

    valid_price_df = watchlist_df[
        watchlist_df["Price Data"] == "Available"
    ].copy()

    # --------------------------------------------------
    # WATCHLIST OVERVIEW
    # --------------------------------------------------

    st.subheader("Watchlist Overview")

    positive_stocks = (
        valid_price_df["Daily Change"] > 0
    ).sum()

    negative_stocks = (
        valid_price_df["Daily Change"] < 0
    ).sum()

    average_change = (
        valid_price_df["Daily Change (%)"].dropna().mean()
        if not valid_price_df.empty
        else None
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Stocks Tracked",
        len(watchlist)
    )

    col2.metric(
        "Positive Stocks",
        int(positive_stocks)
    )

    col3.metric(
        "Negative Stocks",
        int(negative_stocks)
    )

    col4.metric(
        "Average Daily Change",
        f"{average_change:+.2f}%"
        if average_change is not None and pd.notna(average_change)
        else "N/A"
    )

    st.caption(
        f"{len(valid_price_df)} of {len(watchlist)} stocks "
        "have usable historical price data."
    )

    # --------------------------------------------------
    # WATCHLIST TABLE
    # --------------------------------------------------

    st.subheader("Stock Details")

    st.dataframe(
        watchlist_df.drop(columns=["Price Data"]),
        use_container_width=True,
        hide_index=True,
        column_config={
            "Closing Price": st.column_config.NumberColumn(
                format="%.2f"
            ),
            "Daily Change": st.column_config.NumberColumn(
                format="%+.2f"
            ),
            "Daily Change (%)": st.column_config.NumberColumn(
                format="%+.2f%%"
            )
        }
    )

    st.divider()

    # --------------------------------------------------
    # HISTORICAL PRICE CHART
    # --------------------------------------------------

    st.subheader("Historical Price Chart")

    if not st.session_state["watchlist_prices_loaded"]:

        st.info(
            "Load historical prices to view the stock charts."
        )

    elif not price_data:

        st.info(
            "No usable historical price data is available "
            "for the stocks in your watchlist."
        )

    else:

        chart_symbol = st.selectbox(
            "Select stock to view price history",
            list(price_data.keys()),
            key="watchlist_chart_symbol"
        )

        chart_df = price_data[chart_symbol]

        chart_series = pd.to_numeric(
            chart_df["close"],
            errors="coerce"
        ).dropna()

        st.line_chart(
            chart_series,
            y_label="Closing Price",
            x_label="Date"
        )

        st.caption(
            f"Historical closing prices for {chart_symbol}, "
            "retrieved from IndianAPI."
        )

    st.divider()

    # --------------------------------------------------
    # FUNDAMENTAL HEALTH SNAPSHOT
    # --------------------------------------------------

    st.subheader("Fundamental Health Snapshot")

    st.caption(
        "Fundamental data is loaded on demand for one selected company "
        "to conserve IndianAPI requests."
    )

    fundamental_symbol = st.selectbox(
        "Select company for fundamental analysis",
        watchlist,
        key="watchlist_fundamental_selector"
    )

    if st.button(
        "Load Fundamental Health",
        key="load_watchlist_fundamentals"
    ):

        try:

            with st.spinner(
                f"Loading {fundamental_symbol} fundamental data..."
            ):

                live_data = load_live_fundamental_data(
                    fundamental_symbol
                )

                research_context = prepare_research_context(
                    fundamental_symbol,
                    live_data
                )

            health = research_context["financial_health"]
            ratios = research_context["financial_ratios"]

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Financial Health Score",
                f"{health.get('score', 'N/A')}/100"
                if health.get("score") is not None
                else "N/A"
            )

            col2.metric(
                "Classification",
                health.get("classification", "N/A")
            )

            col3.metric(
                "Data Source",
                research_context.get("data_source", "IndianAPI")
            )

            fundamental_df = pd.DataFrame([{
                "Symbol": fundamental_symbol,
                "Net Profit Margin": ratios.get(
                    "net_profit_margin"
                ),
                "Debt-to-Equity": ratios.get(
                    "debt_to_equity"
                ),
                "Current Ratio": ratios.get(
                    "current_ratio"
                )
            }])

            st.dataframe(
                fundamental_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Net Profit Margin": st.column_config.NumberColumn(
                        format="%.2f"
                    ),
                    "Debt-to-Equity": st.column_config.NumberColumn(
                        format="%.2f"
                    ),
                    "Current Ratio": st.column_config.NumberColumn(
                        format="%.2f"
                    )
                }
            )

            st.caption(
                "The financial health score is an educational "
                "heuristic based on available reported data. "
                "It is not an investment recommendation."
            )

        except Exception as error:

            st.error(
                f"Unable to load fundamental data for "
                f"{fundamental_symbol}: {error}"
            )

    st.divider()

    # --------------------------------------------------
    # MANAGE WATCHLIST
    # --------------------------------------------------

    st.subheader("Manage Watchlist")

    for symbol in watchlist:

        col1, col2, col3, col4 = st.columns([3, 1.5, 1.5, 1])

        with col1:
            st.write(f"**{symbol}**")

        with col2:
            if st.button(
                "Fundamental Analysis",
                key=f"fundamental_{symbol}",
                use_container_width=True
            ):
                st.session_state[
                    "watchlist_fundamental_symbol"
                ] = symbol

                st.switch_page(
                    "pages/3_Fundamental_Analysis.py"
                )

        with col3:
            if st.button(
                "AI Research",
                key=f"research_{symbol}",
                use_container_width=True
            ):
                st.session_state[
                    "watchlist_research_symbol"
                ] = symbol

                st.switch_page(
                    "pages/4_AI_Research.py"
                )

        with col4:
            if st.button(
                "Remove",
                key=f"remove_{symbol}"
            ):
                remove_from_watchlist(symbol)

                st.session_state[
                    "watchlist_prices_loaded"
                ] = False

                st.success(f"{symbol} removed.")
                st.rerun()


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "MarketMind AI | Watchlist is stored locally. "
    "Market and fundamental data are retrieved from IndianAPI "
    "when requested. API availability and reporting dates may vary."
)
