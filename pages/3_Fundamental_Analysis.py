
import streamlit as st
import pandas as pd
import plotly.express as px

from marketmind.data_service import (
    get_live_fundamental_data,
    get_live_financial_statement,
    calculate_live_financial_health_score,
    classify_live_financial_health
)


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Fundamental Analysis | MarketMind AI",
    page_icon="📊",
    layout="wide"
)

from marketmind.auth import require_login

if not require_login():
    st.stop()

st.title("📊 Fundamental Analysis")
st.caption(
    "Live company valuation, profitability, financial health and statements."
)


# --------------------------------------------------
# LIVE DATA LOADING
# --------------------------------------------------

@st.cache_data(ttl=900, show_spinner=False)
def load_live_fundamentals(symbol):
    return get_live_fundamental_data(symbol)


# --------------------------------------------------
# COMPANY SELECTION
# --------------------------------------------------

watchlist_symbol = st.session_state.pop(
    "watchlist_fundamental_symbol",
    None
)

if watchlist_symbol:
    st.session_state["fundamental_analysis_stock"] = (
        watchlist_symbol.strip().upper()
    )

default_symbol = st.session_state.get(
    "fundamental_analysis_stock",
    "TCS"
)

selected_stock = st.text_input(
    "Enter NSE Stock Symbol",
    value=default_symbol,
    key="fundamental_analysis_stock_input",
    help="For example: TCS, RELIANCE, INFY or HDFCBANK."
).strip().upper()

load_button = st.button(
    "Load Fundamental Data",
    type="primary"
)

if load_button:
    if not selected_stock:
        st.error("Please enter a stock symbol.")
        st.stop()

    st.session_state["fundamental_analysis_stock"] = selected_stock
    st.session_state["fundamental_analysis_loaded_symbol"] = selected_stock

loaded_symbol = st.session_state.get(
    "fundamental_analysis_loaded_symbol"
)

if not loaded_symbol:
    st.info("Enter a stock symbol and click Load Fundamental Data.")
    st.stop()

if selected_stock != loaded_symbol:
    st.info("Click Load Fundamental Data to load the selected company.")
    st.stop()


# --------------------------------------------------
# FETCH LIVE DATA
# --------------------------------------------------

try:
    with st.spinner("Fetching live fundamental data from IndianAPI..."):
        data = load_live_fundamentals(loaded_symbol)

except Exception as error:
    st.error(
        "Unable to load live fundamental data for {}.".format(
            loaded_symbol
        )
    )
    st.exception(error)
    st.stop()


company = data["company"]
ratios = data["ratios"]
key_metrics = data["key_metrics"]
statements = data["statements"]


# --------------------------------------------------
# DATA SOURCE
# --------------------------------------------------

st.success("LIVE DATA | Source: IndianAPI")

latest_annual = statements["income"]["annual"]

if latest_annual:
    latest_date = latest_annual[0]["end_date"].strftime("%d %b %Y")
    st.caption(
        "Latest annual financial reporting date: {}".format(latest_date)
    )

st.caption(
    "Financial statement values are displayed in the API's reported units. "
    "Valuation metrics are sourced from IndianAPI keyMetrics."
)

st.divider()


# --------------------------------------------------
# DISPLAY HELPERS
# --------------------------------------------------

def display_number(value, suffix="", prefix=""):
    if value is None:
        return "N/A"

    return "{}{:,.2f}{}".format(prefix, value, suffix)


def display_metric(label, value, suffix="", prefix=""):
    st.metric(
        label,
        display_number(value, suffix, prefix)
    )


# --------------------------------------------------
# COMPANY OVERVIEW
# --------------------------------------------------

st.subheader("Company Overview")

col1, col2, col3 = st.columns(3)

col1.metric(
    "Company",
    company["company_name"]
)

col2.metric(
    "Industry",
    company["industry"]
)

display_metric(
    "Market Capitalisation",
    company["market_cap"],
    " Cr",
    "₹"
)

col1, col2, col3 = st.columns(3)

display_metric(
    "NSE Price",
    company["nse_price"],
    "",
    "₹"
)

display_metric(
    "52-Week High",
    company["year_high"],
    "",
    "₹"
)

display_metric(
    "52-Week Low",
    company["year_low"],
    "",
    "₹"
)

st.divider()


# --------------------------------------------------
# VALUATION
# --------------------------------------------------

st.subheader("Valuation")

col1, col2, col3 = st.columns(3)

display_metric(
    "P/E Ratio",
    company["pe_ratio"],
    "x"
)

display_metric(
    "P/B Ratio",
    company["pb_ratio"],
    "x"
)

display_metric(
    "EPS",
    company["eps"],
    "",
    "₹"
)

col1, col2 = st.columns(2)

display_metric(
    "Dividend Yield",
    company["dividend_yield"],
    "%"
)

display_metric(
    "BSE Price",
    company["bse_price"],
    "",
    "₹"
)

st.divider()


# --------------------------------------------------
# PROFITABILITY
# --------------------------------------------------

st.subheader("Profitability")

col1, col2, col3 = st.columns(3)

display_metric(
    "Gross Profit Margin",
    ratios["gross_profit_margin"],
    "%"
)

display_metric(
    "Operating Profit Margin",
    ratios["operating_profit_margin"],
    "%"
)

display_metric(
    "Net Profit Margin",
    ratios["net_profit_margin"],
    "%"
)

col1, col2 = st.columns(2)

display_metric(
    "Return on Equity",
    ratios["roe"],
    "%"
)

display_metric(
    "Return on Assets",
    ratios["roa"],
    "%"
)

st.divider()


# --------------------------------------------------
# FINANCIAL HEALTH
# --------------------------------------------------

st.subheader("Financial Health")

col1, col2 = st.columns(2)

display_metric(
    "Debt-to-Equity",
    ratios["debt_to_equity"],
    "x"
)

display_metric(
    "Current Ratio",
    ratios["current_ratio"],
    "x"
)

st.subheader("📖 Financial Ratio Interpretation")

for metric, explanation in data["interpretations"].items():
    st.markdown("**{}:** {}".format(metric, explanation))


# --------------------------------------------------
# FINANCIAL HEALTH SCORE
# --------------------------------------------------

st.divider()
st.subheader("🏥 Financial Health Score")

health_score, score_breakdown, score_coverage = (
    calculate_live_financial_health_score(ratios)
)

if health_score is not None:

    health_label, health_description = (
        classify_live_financial_health(health_score)
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Overall Score",
        "{}/100".format(health_score)
    )

    col2.metric(
        "Data Coverage",
        "{}%".format(score_coverage)
    )

    available_categories = sum(
        1
        for item in score_breakdown.values()
        if item["score"] is not None
    )

    col3.metric(
        "Available Categories",
        "{}/5".format(available_categories)
    )

    st.markdown("### Assessment: {}".format(health_label))
    st.caption(health_description)

    st.caption(
        "This is an educational heuristic based on available financial "
        "indicators, not an investment rating."
    )

    for category, details in score_breakdown.items():

        if details["score"] is not None:
            st.write(
                "**{}:** {:.1f} / {} points".format(
                    category,
                    details["score"],
                    details["max"]
                )
            )
        else:
            st.write("**{}:** Data unavailable".format(category))

else:
    st.warning("Insufficient financial data to calculate a health score.")


# --------------------------------------------------
# GROWTH ANALYSIS
# --------------------------------------------------

st.divider()
st.subheader("Growth Analysis")

col1, col2 = st.columns(2)

display_metric(
    "Revenue Growth",
    ratios["revenue_growth"],
    "%"
)

display_metric(
    "Net Income Growth",
    ratios["net_income_growth"],
    "%"
)

st.caption(
    "Growth is calculated by comparing the latest annual record "
    "with the preceding annual record."
)


# --------------------------------------------------
# CASH FLOW
# --------------------------------------------------

st.divider()
st.subheader("Cash Flow Analysis")

col1, col2 = st.columns(2)

display_metric(
    "Free Cash Flow",
    ratios["free_cash_flow"],
    " Cr",
    "₹"
)

display_metric(
    "Free Cash Flow Margin",
    ratios["free_cash_flow_margin"],
    "%"
)

st.caption(
    "Free Cash Flow = Cash from Operating Activities + Capital Expenditures."
)


# --------------------------------------------------
# FINANCIAL STATEMENTS
# --------------------------------------------------

st.divider()
st.subheader("Financial Statements")

statement_options = {
    "Income Statement": "income",
    "Balance Sheet": "balance",
    "Cash Flow Statement": "cashflow"
}

statement_label = st.selectbox(
    "Select Statement",
    list(statement_options.keys())
)

statement_period = st.radio(
    "Reporting Period",
    ["Annual", "Quarterly"],
    horizontal=True
)

statement_key = statement_options[statement_label]
period_key = statement_period.lower()

financial_data = get_live_financial_statement(
    statements,
    statement_key,
    period_key
)

if financial_data.empty:
    st.warning(
        "No {} {} statement data is available from IndianAPI.".format(
            statement_period.lower(),
            statement_label.lower()
        )
    )
else:
    st.dataframe(
        financial_data,
        use_container_width=True,
        hide_index=True
    )


# --------------------------------------------------
# REVENUE AND PROFIT TRENDS
# --------------------------------------------------

st.divider()
st.subheader("Revenue and Profit Trends")

annual_income = statements["income"]["annual"]

trend_records = []

for record in reversed(annual_income):

    values = {
        row["Key"]: row["Value"]
        for _, row in record["data"].iterrows()
    }

    trend_records.append({
        "Fiscal Year": str(record["fiscal_year"]),
        "End Date": record["end_date"],
        "Revenue": values.get("TotalRevenue"),
        "Net Income": values.get("NetIncome")
    })

trend_data = pd.DataFrame(trend_records)

if not trend_data.empty:

    chart_data = trend_data.melt(
        id_vars=["Fiscal Year"],
        value_vars=["Revenue", "Net Income"],
        var_name="Metric",
        value_name="Amount"
    )

    chart_data = chart_data.dropna(subset=["Amount"])

    if not chart_data.empty:

        fig = px.bar(
            chart_data,
            x="Fiscal Year",
            y="Amount",
            color="Metric",
            barmode="group",
            title="Annual Revenue vs Net Income"
        )

        fig.update_layout(
            template="plotly_dark",
            xaxis_title="Fiscal Year",
            yaxis_title="Amount (₹ Cr)"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:
        st.warning("Revenue and profit trend data is unavailable.")

else:
    st.warning("No annual income statement records are available.")


# --------------------------------------------------
# KEY METRICS
# --------------------------------------------------

with st.expander("View Additional IndianAPI Key Metrics"):

    if key_metrics:

        metrics_df = pd.DataFrame([
            {
                "Metric Key": key,
                "Value": value
            }
            for key, value in key_metrics.items()
        ])

        st.dataframe(
            metrics_df,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("Additional key metrics are unavailable.")


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "MarketMind AI | Live financial data from IndianAPI. "
    "Financial research and educational analysis only. "
    "Not investment advice."
)
