
import pandas as pd
import streamlit as st
import plotly.express as px

from marketmind.data_service import get_live_fundamental_data
from marketmind.research import prepare_research_context


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Fundamental Comparison | MarketMind AI",
    page_icon="⚖️",
    layout="wide"
)

from marketmind.auth import require_login

if not require_login():
    st.stop()


# --------------------------------------------------
# CACHED LIVE DATA
# --------------------------------------------------

@st.cache_data(ttl=900, show_spinner=False)
def load_live_company_data(symbol):
    """Fetch and prepare one company's live fundamental data."""

    live_data = get_live_fundamental_data(symbol)

    return prepare_research_context(
        symbol,
        live_data
    )


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def safe_number(value):
    """Convert a value to a number, otherwise return None."""

    try:
        if value is None:
            return None

        number = float(value)

        if pd.isna(number):
            return None

        return number

    except (ValueError, TypeError):
        return None


def get_company_value(company, *keys):
    """Return the first available company field."""

    for key in keys:
        value = company.get(key)

        if value is not None:
            return value

    return None


def build_comparison_row(symbol, context):
    """Convert prepared live research context into a comparison row."""

    company = context.get("company", {})
    ratios = context.get("financial_ratios", {})
    health = context.get("financial_health", {})

    return {
        "Symbol": symbol,

        "Company": get_company_value(
            company,
            "company_name",
            "name"
        ) or symbol,

        "P/E Ratio": safe_number(
            get_company_value(company, "pe_ratio")
        ),

        "P/B Ratio": safe_number(
            get_company_value(company, "pb_ratio")
        ),

        "EPS": safe_number(
            get_company_value(company, "eps")
        ),

        "Gross Margin (%)": safe_number(
            ratios.get("gross_profit_margin")
        ),

        "Operating Margin (%)": safe_number(
            ratios.get("operating_margin")
        ),

        "Net Margin (%)": safe_number(
            ratios.get("net_profit_margin")
        ),

        "ROE (%)": safe_number(
            ratios.get("roe")
        ),

        "ROA (%)": safe_number(
            ratios.get("roa")
        ),

        "Revenue Growth (%)": safe_number(
            ratios.get("revenue_growth")
        ),

        "Net Income Growth (%)": safe_number(
            ratios.get("net_income_growth")
        ),

        "Debt-to-Equity": safe_number(
            ratios.get("debt_to_equity")
        ),

        "Current Ratio": safe_number(
            ratios.get("current_ratio")
        ),

        "Financial Health Score": safe_number(
            health.get("score")
        ),

        "Health Classification": health.get(
            "classification",
            "Unavailable"
        ),

        "Score Coverage (%)": safe_number(
            health.get("coverage")
        ),

        "Data Source": context.get(
            "data_source",
            "Unknown"
        )
    }


def display_comparison_chart(
    comparison_df,
    metrics,
    title,
    y_axis_title=None
):
    """Display a grouped bar chart for available metrics."""

    available_metrics = [
        metric
        for metric in metrics
        if metric in comparison_df.columns
        and comparison_df[metric].notna().any()
    ]

    if not available_metrics:
        st.info(
            "No data is available for the selected metrics."
        )
        return

    chart_df = comparison_df.melt(
        id_vars=["Company"],
        value_vars=available_metrics,
        var_name="Metric",
        value_name="Value"
    )

    chart_df = chart_df.dropna(subset=["Value"])

    if chart_df.empty:
        st.info("No comparable values are available.")
        return

    fig = px.bar(
        chart_df,
        x="Company",
        y="Value",
        color="Metric",
        barmode="group",
        title=title,
        text_auto=".2f"
    )

    fig.update_layout(
        yaxis_title=y_axis_title or "Value",
        xaxis_title="Company",
        legend_title="Metric"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# --------------------------------------------------
# PAGE HEADER
# --------------------------------------------------

st.title("⚖️ Fundamental Comparison")

st.caption(
    "Compare companies using valuation, profitability, "
    "growth and financial health."
)

st.info(
    "LIVE DATA | Financial information is retrieved from IndianAPI. "
    "Reported figures and available metrics may differ by company."
)

st.divider()


# --------------------------------------------------
# COMPANY SELECTION
# --------------------------------------------------

st.subheader("Select Companies")

symbols_input = st.text_input(
    "Enter NSE stock symbols separated by commas",
    value="TCS, RELIANCE",
    placeholder="Example: TCS, RELIANCE, INFY"
)

selected_stocks = list(dict.fromkeys(
    symbol.strip().upper()
    for symbol in symbols_input.split(",")
    if symbol.strip()
))

if len(selected_stocks) < 2:

    st.warning(
        "Please enter at least two different stock symbols."
    )

    st.stop()

if len(selected_stocks) > 5:

    st.warning(
        "Please compare a maximum of five companies at a time "
        "to conserve API credits."
    )

    st.stop()


st.caption(
    f"{len(selected_stocks)} companies selected: "
    + ", ".join(selected_stocks)
)


# --------------------------------------------------
# FETCH LIVE DATA
# --------------------------------------------------

if st.button(
    "Fetch / Refresh Comparison",
    type="primary",
    use_container_width=True
):

    load_live_company_data.clear()

    comparison_results = {}
    failed_symbols = []

    progress = st.progress(0)

    for index, symbol in enumerate(selected_stocks):

        try:

            with st.spinner(
                f"Loading live fundamentals for {symbol}..."
            ):

                context = load_live_company_data(symbol)

                if context.get("data_type") != "LIVE_API":
                    raise ValueError(
                        "The returned data is not identified "
                        "as live API data."
                    )

                if context.get("data_source") != "IndianAPI":
                    raise ValueError(
                        "Unexpected data source. "
                        "IndianAPI data is required."
                    )

                comparison_results[symbol] = build_comparison_row(
                    symbol,
                    context
                )

        except Exception as error:

            failed_symbols.append({
                "Symbol": symbol,
                "Error": str(error)
            })

        progress.progress(
            (index + 1) / len(selected_stocks)
        )

    progress.empty()

    st.session_state[
        "fundamental_comparison_results"
    ] = comparison_results

    st.session_state[
        "fundamental_comparison_failed"
    ] = failed_symbols

    st.session_state[
        "fundamental_comparison_symbols"
    ] = selected_stocks


# --------------------------------------------------
# DISPLAY RESULTS
# --------------------------------------------------

results = st.session_state.get(
    "fundamental_comparison_results",
    {}
)

failed_symbols = st.session_state.get(
    "fundamental_comparison_failed",
    []
)

loaded_symbols = st.session_state.get(
    "fundamental_comparison_symbols",
    []
)


if not results:

    st.info(
        "Enter at least two symbols and click "
        "**Fetch / Refresh Comparison** to load live data."
    )

    st.stop()


if loaded_symbols != selected_stocks:

    st.warning(
        "The selected companies have changed. "
        "Fetch the comparison again to update the results."
    )

    st.stop()


if failed_symbols:

    st.warning(
        "Some companies could not be loaded. "
        "Only successfully retrieved companies are shown."
    )

    for item in failed_symbols:
        st.write(
            f"- **{item['Symbol']}**: {item['Error']}"
        )


comparison_df = pd.DataFrame(
    list(results.values())
)

if len(comparison_df) < 2:

    st.error(
        "At least two companies must load successfully "
        "to perform a comparison."
    )

    st.stop()


# --------------------------------------------------
# COMPANY COMPARISON
# --------------------------------------------------

st.divider()

st.subheader("Company Comparison")

display_columns = [
    "Symbol",
    "Company",
    "P/E Ratio",
    "P/B Ratio",
    "EPS",
    "Gross Margin (%)",
    "Operating Margin (%)",
    "Net Margin (%)",
    "ROE (%)",
    "ROA (%)",
    "Revenue Growth (%)",
    "Net Income Growth (%)",
    "Debt-to-Equity",
    "Current Ratio",
    "Financial Health Score",
    "Health Classification"
]

st.dataframe(
    comparison_df[display_columns],
    use_container_width=True,
    hide_index=True,
    column_config={
        "P/E Ratio": st.column_config.NumberColumn(
            format="%.2f"
        ),
        "P/B Ratio": st.column_config.NumberColumn(
            format="%.2f"
        ),
        "EPS": st.column_config.NumberColumn(
            format="%.2f"
        ),
        "Gross Margin (%)": st.column_config.NumberColumn(
            format="%.2f"
        ),
        "Operating Margin (%)": st.column_config.NumberColumn(
            format="%.2f"
        ),
        "Net Margin (%)": st.column_config.NumberColumn(
            format="%.2f"
        ),
        "ROE (%)": st.column_config.NumberColumn(
            format="%.2f"
        ),
        "ROA (%)": st.column_config.NumberColumn(
            format="%.2f"
        ),
        "Revenue Growth (%)": st.column_config.NumberColumn(
            format="%.2f"
        ),
        "Net Income Growth (%)": st.column_config.NumberColumn(
            format="%.2f"
        ),
        "Debt-to-Equity": st.column_config.NumberColumn(
            format="%.2f"
        ),
        "Current Ratio": st.column_config.NumberColumn(
            format="%.2f"
        ),
        "Financial Health Score": st.column_config.NumberColumn(
            format="%.1f"
        )
    }
)

st.caption(
    "N/A values indicate that the metric was unavailable "
    "or could not be calculated from the retrieved data."
)


# --------------------------------------------------
# VALUATION COMPARISON
# --------------------------------------------------

st.divider()

st.subheader("Valuation Comparison")

display_comparison_chart(
    comparison_df,
    [
        "P/E Ratio",
        "P/B Ratio"
    ],
    "P/E and P/B Ratio Comparison"
)

st.caption(
    "Valuation ratios compare market pricing relative to earnings "
    "and book value. A lower ratio does not automatically mean "
    "a company is undervalued."
)


# --------------------------------------------------
# PROFITABILITY COMPARISON
# --------------------------------------------------

st.divider()

st.subheader("Profitability Comparison")

display_comparison_chart(
    comparison_df,
    [
        "Gross Margin (%)",
        "Operating Margin (%)",
        "Net Margin (%)"
    ],
    "Profitability Ratios",
    "Margin (%)"
)


# --------------------------------------------------
# RETURN RATIOS
# --------------------------------------------------

st.divider()

st.subheader("Return Ratios Comparison")

display_comparison_chart(
    comparison_df,
    [
        "ROE (%)",
        "ROA (%)"
    ],
    "Return on Equity and Return on Assets",
    "Return (%)"
)


# --------------------------------------------------
# GROWTH COMPARISON
# --------------------------------------------------

st.divider()

st.subheader("Growth Comparison")

display_comparison_chart(
    comparison_df,
    [
        "Revenue Growth (%)",
        "Net Income Growth (%)"
    ],
    "Annual Growth Rates",
    "Growth (%)"
)


# --------------------------------------------------
# FINANCIAL POSITION COMPARISON
# --------------------------------------------------

st.divider()

st.subheader("Financial Position Comparison")

display_comparison_chart(
    comparison_df,
    [
        "Debt-to-Equity",
        "Current Ratio"
    ],
    "Debt and Liquidity Comparison"
)


# --------------------------------------------------
# FINANCIAL HEALTH SCORE
# --------------------------------------------------

st.divider()

st.subheader("Financial Health Score Comparison")

score_columns = [
    "Company",
    "Financial Health Score",
    "Health Classification",
    "Score Coverage (%)"
]

score_df = comparison_df[score_columns].copy()

st.dataframe(
    score_df,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Financial Health Score": st.column_config.NumberColumn(
            format="%.1f"
        ),
        "Score Coverage (%)": st.column_config.NumberColumn(
            format="%.1f"
        )
    }
)

score_chart_df = comparison_df.dropna(
    subset=["Financial Health Score"]
)

if not score_chart_df.empty:

    fig = px.bar(
        score_chart_df,
        x="Company",
        y="Financial Health Score",
        color="Company",
        text="Financial Health Score",
        title="Overall Financial Health Score",
        range_y=[0, 100]
    )

    fig.update_traces(
        texttemplate="%{text:.1f}",
        textposition="outside"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

else:

    st.warning(
        "Financial health scores are unavailable "
        "for the selected companies."
    )

st.caption(
    "Financial health scores are educational heuristics based on "
    "available metrics. They are not investment ratings."
)


# --------------------------------------------------
# BEST-IN-CLASS SCREENING
# --------------------------------------------------

st.divider()

st.subheader("🏆 Best-in-Class Screening")

higher_is_better = [
    "Gross Margin (%)",
    "Operating Margin (%)",
    "Net Margin (%)",
    "ROE (%)",
    "ROA (%)",
    "Revenue Growth (%)",
    "Net Income Growth (%)",
    "Current Ratio",
    "Financial Health Score"
]

lower_is_better = [
    "Debt-to-Equity"
]

leader_results = []

for metric in higher_is_better + lower_is_better:

    if metric not in comparison_df.columns:
        continue

    valid_data = comparison_df[
        ["Company", metric]
    ].dropna()

    if valid_data.empty:
        continue

    if metric in higher_is_better:

        best_index = valid_data[metric].idxmax()
        basis = "Highest"

    else:

        best_index = valid_data[metric].idxmin()
        basis = "Lowest"

    leader = comparison_df.loc[
        best_index,
        "Company"
    ]

    best_value = comparison_df.loc[
        best_index,
        metric
    ]

    leader_results.append({
        "Metric": metric,
        "Company": leader,
        "Value": best_value,
        "Comparison Basis": basis
    })


if leader_results:

    leader_df = pd.DataFrame(leader_results)

    st.dataframe(
        leader_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Value": st.column_config.NumberColumn(
                format="%.2f"
            )
        }
    )

else:

    st.info(
        "Insufficient data to identify metric leaders."
    )


st.caption(
    "This screening uses simple higher/lower comparisons. "
    "It does not account for industry differences, business models, "
    "risk, or valuation context. P/E and P/B are intentionally "
    "excluded from automatic winner selection."
)


# --------------------------------------------------
# DATA SOURCE INFORMATION
# --------------------------------------------------

st.divider()

st.subheader("Data Source and Limitations")

st.dataframe(
    comparison_df[
        [
            "Symbol",
            "Data Source"
        ]
    ],
    use_container_width=True,
    hide_index=True
)

st.caption(
    "All company fundamentals are retrieved from IndianAPI. "
    "Financial statement reporting periods and metric availability "
    "may vary between companies. Ratios and health scores are "
    "educational screening tools, not investment advice."
)


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "MarketMind AI | Fundamental Comparison | "
    "Live IndianAPI data | For educational purposes only."
)
