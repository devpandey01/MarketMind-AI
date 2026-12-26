
import streamlit as st

from marketmind.data_service import get_live_fundamental_data
from marketmind.research import (
    prepare_research_context,
    prepare_llm_research_context
)
from marketmind.llm import generate_financial_research


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="AI Research | MarketMind AI",
    page_icon="🤖",
    layout="wide"
)

from marketmind.auth import require_login

if not require_login():
    st.stop()

st.title("🤖 AI Research Assistant")

st.caption(
    "Investigate companies, understand financial performance "
    "and explore business fundamentals using AI."
)

st.info(
    "LIVE DATA | IndianAPI supplies company financial information. "
    "OpenAI generates research from the supplied data."
)


# --------------------------------------------------
# DATA LOADING
# --------------------------------------------------

@st.cache_data(ttl=900, show_spinner=False)
def load_live_data(symbol):
    """Fetch live fundamentals, cached for 15 minutes."""

    return get_live_fundamental_data(symbol)


# --------------------------------------------------
# WATCHLIST INTEGRATION
# --------------------------------------------------

watchlist_symbol = st.session_state.pop(
    "watchlist_research_symbol",
    None
)

if watchlist_symbol:
    st.session_state["ai_research_stock_input"] = (
        watchlist_symbol.upper().strip()
    )


# --------------------------------------------------
# COMPANY SELECTION
# --------------------------------------------------

st.subheader("Select Company")

selected_stock = st.text_input(
    "Enter NSE stock symbol",
    placeholder="e.g. TCS, RELIANCE, INFY",
    key="ai_research_stock_input"
).strip().upper()

if st.button("Load Company Data", type="primary"):

    if not selected_stock:
        st.warning("Please enter a stock symbol.")

    else:
        try:
            with st.spinner(
                "Fetching live company fundamentals from IndianAPI..."
            ):
                live_data = load_live_data(selected_stock)

                research_context = prepare_research_context(
                    selected_stock,
                    live_data
                )

                st.session_state["ai_research_live_data"] = live_data
                st.session_state["ai_research_context"] = research_context
                st.session_state["ai_research_loaded_symbol"] = selected_stock

                # Clear the previous company's response.
                st.session_state.pop("research_answer", None)
                st.session_state.pop("research_company", None)

        except Exception as error:
            st.error(
                "Unable to load company data: {}".format(error)
            )


# --------------------------------------------------
# DISPLAY LOADED COMPANY
# --------------------------------------------------

loaded_symbol = st.session_state.get(
    "ai_research_loaded_symbol"
)

if loaded_symbol == selected_stock and selected_stock:

    context = st.session_state["ai_research_context"]
    company = context["company"]
    ratios = context["financial_ratios"]
    health = context["financial_health"]

    st.divider()

    st.success("LIVE DATA LOADED | Source: IndianAPI")

    st.subheader(
        "{} ({})".format(
            company["name"],
            company["symbol"]
        )
    )

    st.caption("Industry: {}".format(company["sector"]))

    # --------------------------------------------------
    # COMPANY SNAPSHOT
    # --------------------------------------------------

    st.subheader("Company Snapshot")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "NSE Price",
        (
            "₹{:,.2f}".format(company["nse_price"])
            if company["nse_price"] is not None
            else "N/A"
        )
    )

    col2.metric(
        "P/E Ratio",
        (
            "{:.2f}x".format(company["pe_ratio"])
            if company["pe_ratio"] is not None
            else "N/A"
        )
    )

    col3.metric(
        "P/B Ratio",
        (
            "{:.2f}x".format(company["pb_ratio"])
            if company["pb_ratio"] is not None
            else "N/A"
        )
    )

    col4.metric(
        "EPS",
        (
            "{:,.2f}".format(company["eps"])
            if company["eps"] is not None
            else "N/A"
        )
    )

    # --------------------------------------------------
    # FINANCIAL OVERVIEW
    # --------------------------------------------------

    st.subheader("Financial Overview")

    def display_percentage(value):
        if value is None:
            return "N/A"

        return "{:.2f}%".format(value)

    def display_ratio(value):
        if value is None:
            return "N/A"

        return "{:.2f}x".format(value)

    def display_number(value):
        if value is None:
            return "N/A"

        return "{:,.2f}".format(value)

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Gross Profit Margin",
        display_percentage(
            ratios.get("gross_profit_margin")
        )
    )

    col2.metric(
        "Operating Profit Margin",
        display_percentage(
            ratios.get("operating_profit_margin")
        )
    )

    col3.metric(
        "Net Profit Margin",
        display_percentage(
            ratios.get("net_profit_margin")
        )
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Revenue Growth",
        display_percentage(
            ratios.get("revenue_growth")
        )
    )

    col2.metric(
        "Debt-to-Equity",
        display_ratio(
            ratios.get("debt_to_equity")
        )
    )

    col3.metric(
        "Current Ratio",
        display_ratio(
            ratios.get("current_ratio")
        )
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Free Cash Flow",
        display_number(
            ratios.get("free_cash_flow")
        )
    )

    col2.metric(
        "ROE",
        display_percentage(
            ratios.get("roe")
        )
    )

    col3.metric(
        "ROA",
        display_percentage(
            ratios.get("roa")
        )
    )

    # --------------------------------------------------
    # FINANCIAL HEALTH
    # --------------------------------------------------

    st.subheader("Financial Health")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Educational Health Score",
        (
            "{:.1f}/100".format(health["score"])
            if health["score"] is not None
            else "N/A"
        )
    )

    col2.metric(
        "Classification",
        health["classification"]
    )

    col3.metric(
        "Data Coverage",
        "{}%".format(health["coverage"])
    )

    st.caption(
        "The financial health score is a simplified educational "
        "scoring heuristic, not a standardized financial rating."
    )

    # --------------------------------------------------
    # RESEARCH WORKSPACE
    # --------------------------------------------------

    st.divider()

    st.subheader("Research Workspace")

    suggested_questions = [
        "Analyse the company's overall financial performance.",
        "Explain the company's profitability.",
        "How is the company's revenue growing?",
        "Explain its debt and liquidity position.",
        "Analyse its free cash flow.",
        "Explain its valuation metrics."
    ]

    selected_question = st.selectbox(
        "Suggested Research Questions",
        suggested_questions,
        key="ai_research_suggested_question"
    )

    research_mode = st.selectbox(
        "Research Mode",
        [
            "Comprehensive Analysis",
            "Focused Analysis",
            "Risk Analysis"
        ],
        help="Choose how MarketMind AI should approach your research.",
        key="ai_research_mode"
    )

    question = st.text_input(
        "Ask your own research question",
        value=selected_question,
        placeholder="e.g. Explain the company's profitability",
        key="ai_research_question"
    )

    if st.button(
        "Generate Research",
        type="primary",
        key="generate_ai_research"
    ):

        if not question.strip():
            st.warning("Please enter a research question.")

        else:
            try:
                with st.spinner(
                    "MarketMind AI is analysing the company..."
                ):

                    research_data = prepare_llm_research_context(
                        context
                    )

                    answer = generate_financial_research(
                        question,
                        research_data,
                        research_mode
                    )

                    st.session_state["research_answer"] = answer
                    st.session_state["research_company"] = selected_stock

            except Exception as error:
                st.error(
                    "Research generation failed: {}".format(error)
                )

    # --------------------------------------------------
    # RESEARCH RESPONSE
    # --------------------------------------------------

    if (
        st.session_state.get("research_answer")
        and st.session_state.get("research_company") == selected_stock
    ):

        st.divider()

        st.subheader("Research Response")

        st.markdown(
            st.session_state["research_answer"]
        )

        st.caption(
            "Generated by OpenAI using the loaded IndianAPI financial data."
        )

    # --------------------------------------------------
    # DATA LIMITATIONS
    # --------------------------------------------------

    with st.expander("Data Source and Limitations"):

        st.write("**Data Source:** IndianAPI")

        st.write("**Data Type:** Live API data")

        st.write(
            "Financial ratios are calculated from the available "
            "annual financial statements."
        )

        st.write(
            "Valuation metrics are taken from IndianAPI key metrics."
        )

        st.write(
            context["data_limitation"]
        )

        st.write(
            "AI-generated research is educational and should not "
            "be treated as personalized investment advice."
        )

else:

    st.info(
        "Enter a stock symbol and click **Load Company Data** "
        "to begin AI research."
    )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "MarketMind AI | IndianAPI + OpenAI | "
    "AI research is educational and is not an investment recommendation."
)
