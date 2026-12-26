
import streamlit as st
import pandas as pd

from marketmind.history import (
    get_stock_history_data,
    compare_latest_snapshots,
    generate_monitoring_alerts,
)
from marketmind.monitoring_logs import get_monitoring_run_logs
from marketmind.watchlist import load_watchlist


st.set_page_config(
    page_title="MarketMind AI | Monitoring",
    page_icon="📊",
    layout="wide"
)

from marketmind.auth import require_login

if not require_login():
    st.stop()

st.title("Stock Monitoring Dashboard")
st.caption("Historical financial health and automation monitoring.")

st.info(
    "All information on this page is retrieved from SQLite. "
    "Refreshing this page does not consume IndianAPI credits."
)

watchlist = load_watchlist()

if not watchlist:
    st.warning("Your watchlist is empty.")
    st.stop()

selected_symbol = st.selectbox("Select stock", watchlist)

records = get_stock_history_data(selected_symbol, limit=365)

st.divider()
st.subheader(f"{selected_symbol} — Financial Health")

if records:
    latest = records[-1]
    comparison = compare_latest_snapshots(records)

    col1, col2, col3, col4 = st.columns(4)

    score = latest.get("health_score")
    score_delta = (
        comparison.get("score_change")
        if comparison.get("comparison_available")
        else None
    )

    col1.metric(
        "Health Score",
        f"{score:.1f}" if score is not None else "N/A",
        f"{score_delta:+.1f}" if score_delta is not None else None
    )

    col2.metric("Classification", latest.get("health_label") or "N/A")

    coverage = latest.get("coverage")
    col3.metric(
        "Data Coverage",
        f"{coverage:.1f}%" if coverage is not None else "N/A"
    )

    col4.metric("Saved Snapshots", len(records))

    st.caption(
        f"Latest record: {latest.get('observed_at')} | "
        f"Source: {latest.get('data_source')} | "
        f"Type: {latest.get('data_type')}"
    )

    st.subheader("Financial Health Score History")

    history_df = pd.DataFrame(records)

    if "health_score" in history_df.columns:
        chart_df = history_df[["observed_at", "health_score"]].copy()
        chart_df["observed_at"] = pd.to_datetime(
            chart_df["observed_at"],
            utc=True,
            errors="coerce"
        )
        chart_df = chart_df.dropna(
            subset=["observed_at", "health_score"]
        ).set_index("observed_at")

        if len(chart_df) >= 2:
            st.line_chart(chart_df["health_score"])
        else:
            st.info(
                "A trend will appear after another day's snapshot is saved."
            )

    st.subheader("Historical Alerts")

    alerts = generate_monitoring_alerts(records)

    if alerts:
        for alert in alerts:
            if alert["severity"] == "warning":
                st.warning(f"**{alert['title']}** — {alert['message']}")
            else:
                st.info(f"**{alert['title']}** — {alert['message']}")
    else:
        st.success("No changes have crossed the configured alert thresholds.")

    st.subheader("Snapshot History")

    display_columns = [
        "id", "observed_at", "company_name", "current_price",
        "health_score", "health_label", "coverage",
        "data_source", "data_type"
    ]

    available_columns = [
        col for col in display_columns if col in history_df.columns
    ]

    st.dataframe(
        history_df[available_columns].sort_values(
            "observed_at", ascending=False
        ),
        use_container_width=True,
        hide_index=True
    )

else:
    st.warning(f"No monitoring snapshots found for {selected_symbol}.")

st.divider()

st.subheader("Automation Execution Logs")

logs = get_monitoring_run_logs(
    limit=200,
    symbol=selected_symbol
)

if logs:
    logs_df = pd.DataFrame(logs)

    total = len(logs_df)
    successful = int((logs_df["status"] == "SUCCESS").sum())
    failed = int((logs_df["status"] == "FAILED").sum())

    col1, col2, col3 = st.columns(3)
    col1.metric("Executions", total)
    col2.metric("Successful", successful)
    col3.metric("Failed", failed)

    log_columns = [
        "executed_at",
        "symbol",
        "status",
        "snapshot_id",
        "already_monitored_today",
        "data_source",
        "error_message"
    ]

    available_log_columns = [
        col for col in log_columns if col in logs_df.columns
    ]

    st.dataframe(
        logs_df[available_log_columns],
        use_container_width=True,
        hide_index=True
    )
else:
    st.info(
        "No execution logs are available for this stock yet. "
        "They will appear after the updated monitoring API processes it."
    )

st.caption(
    "Monitoring observations are informational and are not investment "
    "recommendations or buy/sell signals."
)
