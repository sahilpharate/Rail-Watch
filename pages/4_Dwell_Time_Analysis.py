
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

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
    "Analyze train platform occupancy duration, "
    "identify extended dwell times and compare "
    "scheduled versus actual train stopping times."
)

st.caption(
    "Station: Pune Central (Simulated) | "
    "Source: SQLite Database"
)

st.divider()


# -------------------------------------------------
# 4. CALCULATE DWELL TIME
# -------------------------------------------------

trains = trains.copy()

required_columns = [
    "actual_arrival",
    "actual_departure",
    "scheduled_arrival",
    "scheduled_departure"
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


# Exclude invalid dwell records from calculations
trains.loc[
    trains["invalid_dwell"],
    "actual_dwell_minutes"
] = None

trains.loc[
    trains["invalid_dwell"],
    "excess_dwell_minutes"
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

    start_date = selected_dates[0]

    end_date = (
        selected_dates[-1]
        if len(selected_dates) == 2
        else selected_dates[0]
    )

else:

    start_date = selected_dates
    end_date = selected_dates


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
        filtered["platform_reconciled"]
        == selected_platform
    ]


if filtered.empty:

    st.warning("No records available for selected filters.")
    st.stop()


# -------------------------------------------------
# 6. PREPARE VALID DWELL RECORDS
# -------------------------------------------------

valid_dwell = filtered.dropna(
    subset=[
        "actual_dwell_minutes",
        "scheduled_dwell_minutes"
    ]
).copy()

valid_dwell = valid_dwell[
    valid_dwell["actual_dwell_minutes"] >= 0
]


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

missing_records = (
    len(filtered) - valid_records
)


# -------------------------------------------------
# 8. KPI CARDS
# -------------------------------------------------

st.subheader("Dwell Time Performance Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Average Dwell Time",
    format_minutes(average_dwell)
)

c2.metric(
    "Maximum Dwell Time",
    format_minutes(maximum_dwell)
)

c3.metric(
    "Scheduled Dwell Time",
    format_minutes(average_scheduled_dwell)
)

c4.metric(
    "Average Excess Dwell",
    format_minutes(average_excess_dwell)
)


c5, c6 = st.columns(2)

c5.metric(
    "Extended Dwell Trains",
    long_dwell_trains,
    help="Trains with actual dwell time exceeding 20 minutes."
)

c6.metric(
    "Valid Dwell Records",
    valid_records
)

st.caption(
    f"Records excluded due to missing or invalid dwell data: "
    f"{missing_records}"
)


st.divider()


# -------------------------------------------------
# 9. PLATFORM-WISE DWELL TIME
# -------------------------------------------------

st.subheader("Platform-wise Average Dwell Time")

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

fig_platform = px.bar(
    platform_dwell,
    x="Platform",
    y="average_dwell",
    color="average_dwell",
    text_auto=".2f",
    color_continuous_scale="Blues",
    title="Average Train Dwell Time by Platform"
)

fig_platform.update_layout(
    xaxis_title="Platform",
    yaxis_title="Average Dwell Time (Minutes)",
    coloraxis_showscale=False
)

st.plotly_chart(
    fig_platform,
    use_container_width=True
)


st.divider()


# -------------------------------------------------
# 10. SCHEDULED VS ACTUAL DWELL
# -------------------------------------------------

st.subheader("Scheduled vs Actual Dwell Time")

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
)

comparison = comparison.rename(
    columns={
        "platform_reconciled": "Platform"
    }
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
    title="Scheduled vs Actual Dwell by Platform",
    color_discrete_map={
        "Scheduled": "#398CE0",
        "Actual": "#E5A52B"
    }
)

fig_comparison.update_layout(
    xaxis_title="Platform",
    yaxis_title="Dwell Time (Minutes)"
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

top_dwell["Train"] = (
    top_dwell["train_number"].astype(str)
    if "train_number" in top_dwell.columns
    else top_dwell["train_id"].astype(str)
)

fig_top = px.bar(
    top_dwell,
    x="actual_dwell_minutes",
    y="Train",
    orientation="h",
    color="actual_dwell_minutes",
    text_auto=".1f",
    color_continuous_scale="Reds",
    title="10 Trains with Highest Dwell Time"
)

fig_top.update_layout(
    xaxis_title="Actual Dwell Time (Minutes)",
    yaxis_title="Train",
    yaxis=dict(autorange="reversed"),
    coloraxis_showscale=False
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
    color_discrete_sequence=["#398CE0"],
    title="Distribution of Actual Train Dwell Time"
)

fig_distribution.add_vline(
    x=20,
    line_dash="dash",
    line_color="red",
    annotation_text="20-minute review threshold"
)

fig_distribution.update_layout(
    xaxis_title="Actual Dwell Time (Minutes)",
    yaxis_title="Number of Trains"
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

st.dataframe(
    records,
    use_container_width=True,
    hide_index=True
)


# -------------------------------------------------
# 14. DOWNLOAD REPORT
# -------------------------------------------------

csv_data = records.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    label="Download Dwell Time Report",
    data=csv_data,
    file_name="railwatch_dwell_analysis.csv",
    mime="text/csv"
)


st.divider()


# -------------------------------------------------
# 15. AUTOMATED INTERPRETATION
# -------------------------------------------------

st.subheader("Dwell Time Insights")

busiest_dwell_platform = platform_dwell.sort_values(
    "average_dwell",
    ascending=False
).iloc[0]

st.write(
    f"The average actual dwell time across the selected "
    f"records is **{average_dwell:.2f} minutes**, compared "
    f"with a scheduled average of "
    f"**{average_scheduled_dwell:.2f} minutes**."
)

st.write(
    f"Platform **{busiest_dwell_platform['Platform']}** "
    f"has the highest average dwell time of "
    f"**{busiest_dwell_platform['average_dwell']:.2f} minutes**."
)

st.write(
    f"**{long_dwell_trains} trains** exceeded the "
    f"20-minute extended dwell review threshold."
)

if average_excess_dwell > 0:

    st.warning(
        "Actual dwell time exceeds scheduled dwell time "
        "on average. These records should be reviewed "
        "for possible platform occupancy issues."
    )

else:

    st.success(
        "Average actual dwell time is within the "
        "average scheduled dwell time."
    )


# -------------------------------------------------
# 16. FOOTER
# -------------------------------------------------

st.divider()

st.caption(
    "RAILWATCH | Train Dwell Time Analysis | "
    "Simulated Operational Data"
)
