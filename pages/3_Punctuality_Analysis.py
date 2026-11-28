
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
    page_title="Punctuality Analysis | RAILWATCH",
    page_icon="🚆",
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

st.title("Train Punctuality Analysis")

st.markdown(
    """
    Monitor train arrival and departure performance,
    identify delays and evaluate railway punctuality.
    """
)

st.caption(
    "Pune Central (Simulated)  |  "
    "Source: Local SQLite Database"
)

st.divider()


# -------------------------------------------------
# 4. PREPARE DATA
# -------------------------------------------------

trains = trains.copy()

required_columns = [
    "scheduled_arrival",
    "actual_arrival",
    "arrival_delay_minutes",
    "departure_delay_minutes",
    "arrival_on_time",
    "departure_on_time"
]

missing_columns = [
    col for col in required_columns
    if col not in trains.columns
]

if missing_columns:
    st.error(
        f"Required columns missing: {missing_columns}"
    )
    st.stop()

trains["scheduled_arrival"] = pd.to_datetime(
    trains["scheduled_arrival"],
    errors="coerce"
)

trains["actual_arrival"] = pd.to_datetime(
    trains["actual_arrival"],
    errors="coerce"
)

trains["arrival_delay_minutes"] = pd.to_numeric(
    trains["arrival_delay_minutes"],
    errors="coerce"
)

trains["departure_delay_minutes"] = pd.to_numeric(
    trains["departure_delay_minutes"],
    errors="coerce"
)


# -------------------------------------------------
# 5. DATE FILTER
# -------------------------------------------------

st.subheader("Analysis Filters")

valid_dates = trains["scheduled_arrival"].dropna()

if valid_dates.empty:
    st.warning("No valid scheduled arrival dates found.")
    st.stop()

min_date = valid_dates.min().date()
max_date = valid_dates.max().date()

col1, col2, col3 = st.columns(3)

with col1:
    selected_dates = st.date_input(
        "Select date range",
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


# -------------------------------------------------
# 6. TRAIN FILTER
# -------------------------------------------------

if "train_number" in filtered.columns:

    train_options = sorted(
        filtered["train_number"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    with col2:
        selected_train = st.selectbox(
            "Select train",
            ["All Trains"] + train_options
        )

    if selected_train != "All Trains":
        filtered = filtered[
            filtered["train_number"].astype(str)
            == selected_train
        ].copy()


# -------------------------------------------------
# 7. ARRIVAL STATUS FILTER
# -------------------------------------------------

def classify_delay(value):

    if pd.isna(value):
        return "Data Missing"

    if value < -5:
        return "Early"

    if value <= 5:
        return "On Time"

    return "Delayed"


filtered["punctuality_status"] = (
    filtered["arrival_delay_minutes"]
    .apply(classify_delay)
)

with col3:
    selected_status = st.selectbox(
        "Arrival status",
        [
            "All Statuses",
            "On Time",
            "Delayed",
            "Early",
            "Data Missing"
        ]
    )

if selected_status != "All Statuses":
    filtered = filtered[
        filtered["punctuality_status"] == selected_status
    ].copy()

if filtered.empty:
    st.warning("No records found for the selected filters.")
    st.stop()

st.caption(
    f"Showing records from {start_date} to {end_date}"
)

st.divider()


# -------------------------------------------------
# 8. CALCULATE KPI VALUES
# -------------------------------------------------

valid_arrival = filtered[
    "arrival_delay_minutes"
].dropna()

valid_departure = filtered[
    "departure_delay_minutes"
].dropna()

average_arrival_delay = (
    valid_arrival.mean()
    if not valid_arrival.empty
    else 0
)

average_departure_delay = (
    valid_departure.mean()
    if not valid_departure.empty
    else 0
)

on_time_arrivals = int(
    valid_arrival.between(-5, 5).sum()
)

on_time_percentage = (
    on_time_arrivals / len(valid_arrival) * 100
    if len(valid_arrival) > 0
    else 0
)

delayed_trains = int(
    (valid_arrival > 5).sum()
)

early_trains = int(
    (valid_arrival < -5).sum()
)

missing_arrivals = int(
    filtered["arrival_delay_minutes"].isna().sum()
)


# -------------------------------------------------
# 9. KPI CARDS
# -------------------------------------------------

st.subheader("Punctuality Performance Overview")

c1, c2, c3, c4 = st.columns(4)

with c1:
    st.metric(
        "Average Arrival Delay",
        format_minutes(average_arrival_delay)
    )

with c2:
    st.metric(
        "Average Departure Delay",
        format_minutes(average_departure_delay)
    )

with c3:
    st.metric(
        "On-Time Performance",
        f"{on_time_percentage:.1f}%"
    )

with c4:
    st.metric(
        "Delayed Trains",
        f"{delayed_trains:,}"
    )

c5, c6, c7 = st.columns(3)

with c5:
    st.metric(
        "Early Arrivals",
        f"{early_trains:,}"
    )

with c6:
    st.metric(
        "Valid Arrival Records",
        f"{len(valid_arrival):,}"
    )

with c7:
    st.metric(
        "Missing Arrival Records",
        f"{missing_arrivals:,}"
    )

st.divider()


# -------------------------------------------------
# 10. PUNCTUALITY DISTRIBUTION
# -------------------------------------------------

st.subheader("Arrival Punctuality Distribution")

punctuality_summary = (
    filtered["punctuality_status"]
    .value_counts()
    .reindex(
        ["Early", "On Time", "Delayed", "Data Missing"],
        fill_value=0
    )
    .rename_axis("Status")
    .reset_index(name="Train Count")
)

col1, col2 = st.columns(2)

with col1:

    pie_data = punctuality_summary[
        punctuality_summary["Train Count"] > 0
    ]

    fig_punctuality = px.pie(
        pie_data,
        names="Status",
        values="Train Count",
        hole=0.58,
        color="Status",
        color_discrete_map={
            "Early": "#3B82F6",
            "On Time": "#16A34A",
            "Delayed": "#DC2626",
            "Data Missing": "#94A3B8"
        },
        title="Train Arrival Status Distribution"
    )

    fig_punctuality.update_traces(
        textposition="inside",
        textinfo="percent+label"
    )

    fig_punctuality.update_layout(
        template="plotly_white",
        height=390,
        margin=dict(t=65, b=25, l=20, r=20),
        legend_title_text="Arrival Status"
    )

    st.plotly_chart(
        fig_punctuality,
        use_container_width=True
    )


# -------------------------------------------------
# 11. ARRIVAL VS DEPARTURE DELAY
# -------------------------------------------------

with col2:

    comparison_data = pd.DataFrame({
        "Metric": [
            "Arrival Delay",
            "Departure Delay"
        ],
        "Average Delay": [
            average_arrival_delay,
            average_departure_delay
        ]
    })

    fig_comparison = px.bar(
        comparison_data,
        x="Metric",
        y="Average Delay",
        color="Metric",
        text_auto=".2f",
        color_discrete_map={
            "Arrival Delay": "#2563EB",
            "Departure Delay": "#0F766E"
        },
        title="Average Arrival vs Departure Delay"
    )

    fig_comparison.add_hline(
        y=0,
        line_dash="dash",
        line_color="#64748B"
    )

    fig_comparison.update_traces(
        textposition="outside"
    )

    fig_comparison.update_layout(
        template="plotly_white",
        height=390,
        yaxis_title="Average Delay (Minutes)",
        showlegend=False,
        margin=dict(t=65, b=25, l=20, r=20)
    )

    st.plotly_chart(
        fig_comparison,
        use_container_width=True
    )


st.divider()


# -------------------------------------------------
# 12. TOP 10 MOST DELAYED TRAINS
# -------------------------------------------------

st.subheader("Top 10 Most Delayed Trains")

delayed_data = filtered.dropna(
    subset=["arrival_delay_minutes"]
).copy()

delayed_data = delayed_data[
    delayed_data["arrival_delay_minutes"] > 5
]

if "train_number" in delayed_data.columns:
    delayed_data["Train"] = (
        delayed_data["train_number"].astype(str)
    )
else:
    delayed_data["Train"] = (
        delayed_data["train_id"].astype(str)
    )

top_delayed = (
    delayed_data.sort_values(
        "arrival_delay_minutes",
        ascending=False
    )
    .head(10)
    .copy()
)

if not top_delayed.empty:

    top_delayed["Train"] = pd.Categorical(
        top_delayed["Train"],
        categories=top_delayed["Train"].tolist(),
        ordered=True
    )

    fig_delayed = px.bar(
        top_delayed,
        x="arrival_delay_minutes",
        y="Train",
        orientation="h",
        color="arrival_delay_minutes",
        text_auto=".1f",
        color_continuous_scale=[
            "#FECACA",
            "#EF4444",
            "#991B1B"
        ],
        title="10 Trains with Highest Arrival Delay"
    )

    fig_delayed.update_traces(
        textposition="outside"
    )

    fig_delayed.update_layout(
        template="plotly_white",
        height=450,
        xaxis_title="Arrival Delay (Minutes)",
        yaxis_title="Train",
        yaxis=dict(autorange="reversed"),
        coloraxis_showscale=False,
        margin=dict(t=65, b=25, l=30, r=35)
    )

    st.plotly_chart(
        fig_delayed,
        use_container_width=True
    )

else:
    st.info("No delayed trains found for the selected filters.")


st.divider()


# -------------------------------------------------
# 13. HOURLY ARRIVAL DELAY TREND
# -------------------------------------------------

st.subheader("Hourly Arrival Delay Trends")

hourly_data = filtered.dropna(
    subset=[
        "scheduled_arrival",
        "arrival_delay_minutes"
    ]
).copy()

hourly_data["hour"] = (
    hourly_data["scheduled_arrival"].dt.hour
)

if not hourly_data.empty:

    hourly_summary = (
        hourly_data.groupby("hour")
        .agg(
            average_delay=(
                "arrival_delay_minutes",
                "mean"
            ),
            train_count=(
                "arrival_delay_minutes",
                "count"
            )
        )
        .reset_index()
    )

    fig_hourly = px.line(
        hourly_summary,
        x="hour",
        y="average_delay",
        markers=True,
        hover_data=["train_count"],
        title="Average Arrival Delay by Scheduled Hour"
    )

    fig_hourly.update_traces(
        line=dict(color="#2563EB", width=3),
        marker=dict(size=8, color="#123B70")
    )

    fig_hourly.add_hline(
        y=5,
        line_dash="dash",
        line_color="#DC2626",
        annotation_text="5-minute delay threshold"
    )

    fig_hourly.update_layout(
        template="plotly_white",
        height=400,
        xaxis_title="Scheduled Arrival Hour",
        yaxis_title="Average Delay (Minutes)",
        xaxis=dict(
            tickmode="linear",
            dtick=1,
            range=[-0.5, 23.5]
        ),
        margin=dict(t=65, b=30, l=20, r=20)
    )

    st.plotly_chart(
        fig_hourly,
        use_container_width=True
    )

else:
    st.info("No hourly delay data available.")


st.divider()


# -------------------------------------------------
# 14. TRAIN-WISE RECORDS
# -------------------------------------------------

st.subheader("Train Punctuality Records")

display_columns = [
    "train_id",
    "train_number",
    "train_name",
    "scheduled_arrival",
    "actual_arrival",
    "arrival_delay_minutes",
    "departure_delay_minutes",
    "punctuality_status"
]

available_columns = [
    column for column in display_columns
    if column in filtered.columns
]

records = filtered[available_columns].copy()

records = records.sort_values(
    "arrival_delay_minutes",
    ascending=False,
    na_position="last"
)

st.dataframe(
    records,
    use_container_width=True,
    hide_index=True
)


# -------------------------------------------------
# 15. DOWNLOAD REPORT
# -------------------------------------------------

st.download_button(
    label="📥 Download Punctuality Report",
    data=records.to_csv(index=False).encode("utf-8"),
    file_name="railwatch_punctuality_report.csv",
    mime="text/csv"
)


# -------------------------------------------------
# 16. AUTOMATED INSIGHTS
# -------------------------------------------------

st.divider()

st.subheader("Punctuality Insights")

insight1, insight2 = st.columns(2)

with insight1:
    st.info(
        f"**Train Operations**\n\n"
        f"The selected period contains "
        f"{len(filtered):,} train records, including "
        f"{len(valid_arrival):,} valid arrival delay records."
    )

with insight2:
    st.info(
        f"**Average Delays**\n\n"
        f"Average arrival delay: "
        f"{average_arrival_delay:.2f} minutes.\n\n"
        f"Average departure delay: "
        f"{average_departure_delay:.2f} minutes."
    )

st.success(
    f"**On-Time Performance:** {on_time_percentage:.1f}% "
    f"of trains with valid arrival delay records arrived "
    f"within the ±5-minute tolerance."
)

if not top_delayed.empty:

    worst_train = top_delayed.iloc[0]

    st.warning(
        f"**Highest Delay:** Train {worst_train['Train']} "
        f"recorded an arrival delay of "
        f"{worst_train['arrival_delay_minutes']:.1f} minutes."
    )


# -------------------------------------------------
# 17. FOOTER
# -------------------------------------------------

st.divider()

st.caption(
    "🚆 RAILWATCH | Train Punctuality Analysis | "
    "Simulated Operational Data"
)
