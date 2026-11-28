
import streamlit as st
import pandas as pd
import plotly.express as px

from src.dashboard_utils import (
    get_train_data,
    apply_dashboard_style,
    format_minutes
)


# -------------------------------------------------
# 1. PAGE CONFIGURATION
# -------------------------------------------------

st.set_page_config(
    page_title="Dwell Time Analysis | RAILWATCH",
    page_icon="⏱️",
    layout="wide"
)

apply_dashboard_style()

st.markdown("""
<style>
    .stApp {
        background-color: #FFFFFF;
        color: #172033;
    }

    [data-testid="stSidebar"] {
        background-color: #F1F5F9;
    }

    [data-testid="stMetric"] {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        padding: 18px;
        border-radius: 12px;
    }

    [data-testid="stMetricLabel"] {
        color: #475569;
        font-weight: 600;
    }

    [data-testid="stMetricValue"] {
        color: #123B70;
    }

    h1, h2, h3 {
        color: #123B70;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    hr {
        border-color: #E2E8F0;
    }
</style>
""", unsafe_allow_html=True)


# -------------------------------------------------
# 2. LOAD DATA
# -------------------------------------------------

try:
    trains = get_train_data()

except Exception as error:
    st.error(f"Unable to load train data: {error}")
    st.stop()


# -------------------------------------------------
# 3. PAGE HEADER
# -------------------------------------------------

st.title("Train Dwell Time Analysis")

st.markdown(
    """
    Analyze train platform occupancy duration, identify
    extended dwell times and compare scheduled versus
    actual train stopping times.
    """
)

st.caption(
    "Pune Central (Simulated)  |  "
    "Source: Local SQLite Database"
)

st.divider()


# -------------------------------------------------
# 4. PREPARE DWELL TIME DATA
# -------------------------------------------------

trains = trains.copy()

required_columns = [
    "actual_arrival",
    "actual_departure",
    "scheduled_arrival",
    "scheduled_departure",
    "platform_reconciled",
    "train_id"
]

missing_columns = [
    col for col in required_columns
    if col not in trains.columns
]

if missing_columns:
    st.error(
        f"Missing required columns: {missing_columns}"
    )
    st.stop()


# Ensure timestamps are datetime values

timestamp_columns = [
    "actual_arrival",
    "actual_departure",
    "scheduled_arrival",
    "scheduled_departure"
]

for col in timestamp_columns:
    trains[col] = pd.to_datetime(
        trains[col],
        errors="coerce"
    )


# Actual dwell time

trains["actual_dwell_minutes"] = (
    trains["actual_departure"]
    - trains["actual_arrival"]
).dt.total_seconds() / 60


# Scheduled dwell time

trains["scheduled_dwell_minutes"] = (
    trains["scheduled_departure"]
    - trains["scheduled_arrival"]
).dt.total_seconds() / 60


# Excess dwell time

trains["excess_dwell_minutes"] = (
    trains["actual_dwell_minutes"]
    - trains["scheduled_dwell_minutes"]
)


# Invalid dwell records

trains["invalid_dwell"] = (
    trains["actual_dwell_minutes"] < 0
)


# Exclude invalid actual dwell values

trains.loc[
    trains["invalid_dwell"],
    [
        "actual_dwell_minutes",
        "excess_dwell_minutes"
    ]
] = None


# -------------------------------------------------
# 5. ANALYSIS FILTERS
# -------------------------------------------------

st.subheader("Analysis Filters")

valid_dates = trains[
    "scheduled_arrival"
].dropna()

if valid_dates.empty:
    st.warning("No valid train schedule dates available.")
    st.stop()

min_date = valid_dates.min().date()
max_date = valid_dates.max().date()

col1, col2 = st.columns(2)

with col1:
    selected_dates = st.date_input(
        "Select analysis period",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )

if isinstance(selected_dates, (tuple, list)):
    if len(selected_dates) == 2:
        start_date, end_date = selected_dates
    elif len(selected_dates) == 1:
        start_date = end_date = selected_dates[0]
    else:
        start_date, end_date = min_date, max_date
else:
    start_date = end_date = selected_dates


filtered = trains[
    trains["scheduled_arrival"].dt.date.between(
        start_date,
        end_date
    )
].copy()


# Platform filter

platform_options = sorted(
    filtered["platform_reconciled"]
    .dropna()
    .astype(str)
    .unique()
    .tolist()
)

with col2:
    selected_platform = st.selectbox(
        "Select platform",
        ["All Platforms"] + platform_options
    )

if selected_platform != "All Platforms":
    filtered = filtered[
        filtered["platform_reconciled"].astype(str)
        == selected_platform
    ].copy()


if filtered.empty:
    st.warning("No records available for selected filters.")
    st.stop()

st.caption(
    f"Showing records from {start_date} to {end_date}"
)

st.divider()


# -------------------------------------------------
# 6. PREPARE VALID DWELL RECORDS
# -------------------------------------------------

valid_dwell = filtered.dropna(
    subset=[
        "actual_dwell_minutes",
        "scheduled_dwell_minutes",
        "excess_dwell_minutes",
        "platform_reconciled"
    ]
).copy()

valid_dwell = valid_dwell[
    valid_dwell["actual_dwell_minutes"] >= 0
].copy()

if valid_dwell.empty:
    st.warning("No valid dwell time records available.")
    st.stop()


# -------------------------------------------------
# 7. KPI CALCULATIONS
# -------------------------------------------------

average_dwell = (
    valid_dwell["actual_dwell_minutes"].mean()
)

maximum_dwell = (
    valid_dwell["actual_dwell_minutes"].max()
)

average_scheduled_dwell = (
    valid_dwell["scheduled_dwell_minutes"].mean()
)

average_excess_dwell = (
    valid_dwell["excess_dwell_minutes"].mean()
)

long_dwell_trains = int(
    (valid_dwell["actual_dwell_minutes"] > 20).sum()
)

valid_records = len(valid_dwell)

missing_records = len(filtered) - valid_records


# -------------------------------------------------
# 8. KPI CARDS
# -------------------------------------------------

st.subheader("Dwell Time Performance Overview")

c1, c2, c3, c4 = st.columns(4)

with c1:
    st.metric(
        "Average Dwell Time",
        format_minutes(average_dwell)
    )

with c2:
    st.metric(
        "Maximum Dwell Time",
        format_minutes(maximum_dwell)
    )

with c3:
    st.metric(
        "Scheduled Dwell Time",
        format_minutes(average_scheduled_dwell)
    )

with c4:
    st.metric(
        "Average Excess Dwell",
        format_minutes(average_excess_dwell)
    )


c5, c6 = st.columns(2)

with c5:
    st.metric(
        "Extended Dwell Trains",
        f"{long_dwell_trains:,}",
        help="Trains with actual dwell time exceeding 20 minutes."
    )

with c6:
    st.metric(
        "Valid Dwell Records",
        f"{valid_records:,}"
    )

st.caption(
    f"Records excluded due to missing or invalid dwell data: "
    f"{missing_records:,}"
)

st.divider()


# -------------------------------------------------
# 9. PLATFORM-WISE DWELL TIME
# -------------------------------------------------

st.subheader("Platform Dwell Time Comparison")

platform_dwell = (
    valid_dwell.groupby("platform_reconciled")
    .agg(
        average_dwell=("actual_dwell_minutes", "mean"),
        maximum_dwell=("actual_dwell_minutes", "max"),
        total_trains=("train_id", "count")
    )
    .reset_index()
)

platform_dwell = platform_dwell.rename(
    columns={
        "platform_reconciled": "Platform"
    }
)

col1, col2 = st.columns(2)

with col1:

    fig_platform = px.bar(
        platform_dwell.sort_values(
            "average_dwell",
            ascending=False
        ),
        x="Platform",
        y="average_dwell",
        text_auto=".2f",
        color="average_dwell",
        color_continuous_scale=[
            "#BFDBFE",
            "#3B82F6",
            "#123B70"
        ],
        title="Average Dwell Time by Platform"
    )

    fig_platform.update_traces(
        textposition="outside"
    )

    fig_platform.update_layout(
        template="plotly_white",
        height=390,
        coloraxis_showscale=False,
        xaxis_title="Platform",
        yaxis_title="Average Dwell Time (Minutes)",
        margin=dict(t=65, b=25, l=20, r=20)
    )

    st.plotly_chart(
        fig_platform,
        use_container_width=True
    )


# -------------------------------------------------
# 10. SCHEDULED VS ACTUAL DWELL
# -------------------------------------------------

with col2:

    comparison = (
        valid_dwell.groupby("platform_reconciled")
        .agg(
            scheduled_dwell=(
                "scheduled_dwell_minutes",
                "mean"
            ),
            actual_dwell=(
                "actual_dwell_minutes",
                "mean"
            )
        )
        .reset_index()
        .rename(
            columns={
                "platform_reconciled": "Platform"
            }
        )
    )

    comparison_melted = comparison.melt(
        id_vars="Platform",
        value_vars=[
            "scheduled_dwell",
            "actual_dwell"
        ],
        var_name="Dwell Type",
        value_name="Minutes"
    )

    comparison_melted["Dwell Type"] = (
        comparison_melted["Dwell Type"].map({
            "scheduled_dwell": "Scheduled",
            "actual_dwell": "Actual"
        })
    )

    fig_comparison = px.bar(
        comparison_melted,
        x="Platform",
        y="Minutes",
        color="Dwell Type",
        barmode="group",
        text_auto=".1f",
        title="Scheduled vs Actual Dwell",
        color_discrete_map={
            "Scheduled": "#3B82F6",
            "Actual": "#E5A52B"
        }
    )

    fig_comparison.update_traces(
        textposition="outside"
    )

    fig_comparison.update_layout(
        template="plotly_white",
        height=390,
        xaxis_title="Platform",
        yaxis_title="Dwell Time (Minutes)",
        margin=dict(t=65, b=25, l=20, r=20)
    )

    st.plotly_chart(
        fig_comparison,
        use_container_width=True
    )


st.divider()


# -------------------------------------------------
# 11. TOP 10 LONGEST DWELL TRAINS
# -------------------------------------------------

st.subheader("Top 10 Trains with Longest Dwell Time")

top_dwell = (
    valid_dwell.sort_values(
        "actual_dwell_minutes",
        ascending=False
    )
    .head(10)
    .copy()
)

if "train_number" in top_dwell.columns:
    top_dwell["Train"] = (
        top_dwell["train_number"].astype(str)
    )
else:
    top_dwell["Train"] = (
        top_dwell["train_id"].astype(str)
    )

top_dwell["Train"] = pd.Categorical(
    top_dwell["Train"],
    categories=top_dwell["Train"].tolist(),
    ordered=True
)

fig_top = px.bar(
    top_dwell,
    x="actual_dwell_minutes",
    y="Train",
    orientation="h",
    color="actual_dwell_minutes",
    text_auto=".1f",
    color_continuous_scale=[
        "#FECACA",
        "#EF4444",
        "#991B1B"
    ],
    title="10 Trains with Highest Dwell Time"
)

fig_top.update_traces(
    textposition="outside"
)

fig_top.update_layout(
    template="plotly_white",
    height=450,
    xaxis_title="Actual Dwell Time (Minutes)",
    yaxis_title="Train",
    yaxis=dict(autorange="reversed"),
    coloraxis_showscale=False,
    margin=dict(t=65, b=25, l=30, r=35)
)

st.plotly_chart(
    fig_top,
    use_container_width=True
)


st.divider()


# -------------------------------------------------
# 12. DWELL TIME DISTRIBUTION
# -------------------------------------------------

st.subheader("Dwell Time Distribution")

fig_distribution = px.histogram(
    valid_dwell,
    x="actual_dwell_minutes",
    nbins=15,
    color_discrete_sequence=["#3B82F6"],
    title="Distribution of Actual Train Dwell Time"
)

fig_distribution.add_vline(
    x=20,
    line_dash="dash",
    line_color="#DC2626",
    annotation_text="20-minute review threshold"
)

fig_distribution.update_layout(
    template="plotly_white",
    height=400,
    xaxis_title="Actual Dwell Time (Minutes)",
    yaxis_title="Number of Trains",
    margin=dict(t=65, b=30, l=20, r=20)
)

st.plotly_chart(
    fig_distribution,
    use_container_width=True
)


st.divider()


# -------------------------------------------------
# 13. DWELL TIME RECORDS
# -------------------------------------------------

st.subheader("Train Dwell Time Records")

display_columns = [
    "train_id",
    "train_number",
    "train_name",
    "platform_reconciled",
    "scheduled_dwell_minutes",
    "actual_dwell_minutes",
    "excess_dwell_minutes"
]

available_columns = [
    col for col in display_columns
    if col in filtered.columns
]

records = filtered[available_columns].copy()

records = records.sort_values(
    "actual_dwell_minutes",
    ascending=False,
    na_position="last"
)

records = records.rename(
    columns={
        "train_id": "Train ID",
        "train_number": "Train Number",
        "train_name": "Train Name",
        "platform_reconciled": "Platform",
        "scheduled_dwell_minutes": "Scheduled Dwell (Min)",
        "actual_dwell_minutes": "Actual Dwell (Min)",
        "excess_dwell_minutes": "Excess Dwell (Min)"
    }
)

st.dataframe(
    records,
    use_container_width=True,
    hide_index=True
)


# -------------------------------------------------
# 14. DOWNLOAD REPORT
# -------------------------------------------------

st.download_button(
    label="📥 Download Dwell Time Report",
    data=records.to_csv(index=False).encode("utf-8"),
    file_name="railwatch_dwell_analysis.csv",
    mime="text/csv"
)


st.divider()


# -------------------------------------------------
# 15. AUTOMATED INSIGHTS
# -------------------------------------------------

st.subheader("Dwell Time Insights")

busiest_dwell_platform = platform_dwell.sort_values(
    "average_dwell",
    ascending=False
).iloc[0]

insight1, insight2 = st.columns(2)

with insight1:
    st.info(
        f"**Actual vs Scheduled Dwell**\n\n"
        f"Average actual dwell time is "
        f"{average_dwell:.2f} minutes, compared with "
        f"{average_scheduled_dwell:.2f} minutes scheduled."
    )

with insight2:
    st.info(
        f"**Platform with Highest Dwell**\n\n"
        f"Platform {busiest_dwell_platform['Platform']} "
        f"has the highest average dwell time of "
        f"{busiest_dwell_platform['average_dwell']:.2f} minutes."
    )

st.warning(
    f"**Extended Dwell:** {long_dwell_trains} trains "
    f"exceeded the 20-minute review threshold. "
    f"This is a prototype threshold, not an official railway standard."
)

if average_excess_dwell > 0:

    st.warning(
        "Average actual dwell time exceeds scheduled dwell time. "
        "These records may require operational review."
    )

else:

    st.success(
        "Average actual dwell time is within the average "
        "scheduled dwell time."
    )


# -------------------------------------------------
# 16. FOOTER
# -------------------------------------------------

st.divider()

st.caption(
    "⏱️ RAILWATCH | Train Dwell Time Analysis | "
    "Simulated Operational Data"
)
