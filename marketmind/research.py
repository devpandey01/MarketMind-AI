
from marketmind.data_service import (
    validate_symbol,
    statement_to_dict,
    calculate_live_financial_health_score,
    classify_live_financial_health
)


def prepare_research_context(symbol, live_data):
    """
    Prepare a structured research context from live IndianAPI data.
    No sample datasets are used.
    """

    symbol = validate_symbol(symbol)

    if not isinstance(live_data, dict):
        raise ValueError("Invalid live financial data.")

    if live_data.get("data_type") != "LIVE_API":
        raise ValueError(
            "AI Research requires live IndianAPI data. "
            "Sample data is not accepted."
        )

    if live_data.get("symbol") != symbol:
        raise ValueError(
            "The selected symbol does not match the loaded company data."
        )

    company_data = live_data.get("company", {})
    ratios = live_data.get("ratios", {})
    statements = live_data.get("statements", {})

    if not company_data:
        raise ValueError("Company information is unavailable.")

    # Calculate educational financial health score.
    score, breakdown, coverage = (
        calculate_live_financial_health_score(ratios)
    )

    if score is not None:
        health_label, health_description = (
            classify_live_financial_health(score)
        )
    else:
        health_label = "Unavailable"
        health_description = (
            "Insufficient financial information to calculate a score."
        )

    def get_latest_statement(statement_name):
        """Return the latest annual statement and its metadata."""

        records = (
            statements
            .get(statement_name, {})
            .get("annual", [])
        )

        if not records:
            return {}

        latest = records[0]

        return {
            "fiscal_year": latest.get("fiscal_year"),
            "end_date": str(latest.get("end_date")),
            "record_type": latest.get("record_type"),
            "values": statement_to_dict(latest)
        }

    company = {
        "name": company_data.get("company_name") or symbol,
        "symbol": symbol,
        "sector": company_data.get("industry") or "Unavailable",
        "market_cap": company_data.get("market_cap"),
        "pe_ratio": company_data.get("pe_ratio"),
        "pb_ratio": company_data.get("pb_ratio"),
        "eps": company_data.get("eps"),
        "dividend_yield": company_data.get("dividend_yield"),
        "nse_price": company_data.get("nse_price"),
        "bse_price": company_data.get("bse_price"),
        "year_high": company_data.get("year_high"),
        "year_low": company_data.get("year_low")
    }

    context = {
        "company": company,

        "financial_ratios": ratios,

        "financial_health": {
            "score": score,
            "classification": health_label,
            "description": health_description,
            "coverage": coverage,
            "breakdown": breakdown
        },

        "latest_income_statement": get_latest_statement("income"),

        "latest_balance_sheet": get_latest_statement("balance"),

        "latest_cash_flow": get_latest_statement("cashflow"),

        "key_metrics": live_data.get("key_metrics", {}),

        "data_source": live_data.get("data_source"),
        "data_type": live_data.get("data_type"),

        "data_limitation": (
            "Financial statement values are provided as returned by "
            "IndianAPI. Their currency and unit scale have not been "
            "independently verified."
        )
    }

    return context


def prepare_llm_research_context(context):
    """
    Convert the live financial research context into a
    structured dictionary suitable for OpenAI.
    """

    company = context["company"]
    ratios = context["financial_ratios"]
    health = context["financial_health"]

    research_data = {
        "data_source": context["data_source"],
        "data_type": context["data_type"],
        "data_limitation": context["data_limitation"],

        "company_information": {
            "company_name": company["name"],
            "stock_symbol": company["symbol"],
            "industry": company["sector"],
            "market_cap": company["market_cap"],
            "nse_price": company["nse_price"],
            "bse_price": company["bse_price"],
            "year_high": company["year_high"],
            "year_low": company["year_low"]
        },

        "valuation": {
            "pe_ratio": company["pe_ratio"],
            "pb_ratio": company["pb_ratio"],
            "eps": company["eps"],
            "dividend_yield": company["dividend_yield"]
        },

        "profitability": {
            "gross_profit_margin": ratios.get(
                "gross_profit_margin"
            ),
            "operating_profit_margin": ratios.get(
                "operating_profit_margin"
            ),
            "net_profit_margin": ratios.get(
                "net_profit_margin"
            ),
            "roe": ratios.get("roe"),
            "roa": ratios.get("roa")
        },

        "growth": {
            "revenue_growth": ratios.get("revenue_growth"),
            "net_income_growth": ratios.get("net_income_growth")
        },

        "financial_position": {
            "debt_to_equity": ratios.get("debt_to_equity"),
            "current_ratio": ratios.get("current_ratio")
        },

        "cash_flow": {
            "free_cash_flow": ratios.get("free_cash_flow"),
            "free_cash_flow_margin": ratios.get(
                "free_cash_flow_margin"
            )
        },

        "financial_health": {
            "score": health["score"],
            "classification": health["classification"],
            "description": health["description"],
            "data_coverage": health["coverage"],
            "breakdown": health["breakdown"]
        },

        "financial_statements": {
            "income_statement": context["latest_income_statement"],
            "balance_sheet": context["latest_balance_sheet"],
            "cash_flow_statement": context["latest_cash_flow"]
        },

        "additional_key_metrics": context["key_metrics"]
    }

    return research_data
