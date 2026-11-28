
import streamlit as st
import pandas as pd
import plotly.express as px

from src.dashboard_utils import (
    get_train_data,
    get_passenger_data,
    apply_dashboard_style
)


# -------------------------------------------------
# 1. PAGE CONFIGURATION
# -------------------------------------------------

st.set_page_config(
    page_title="Platform Analysis | RAILWATCH",
    page_icon="🚉",
    layout="wide"
)

apply_dashboard_style()


# -------------------------------------------------
# 2. LOAD DATA
# -------------------------------------------------

try:

    trains = get_train_data()
    passengers = get_passenger_data()

except Exception as error:

    st.error(f"Unable to load data: {error}")
    st.stop()


# -------------------------------------------------
# 3. PAGE HEADER
# -------------------------------------------------

st.title("Platform Congestion Analysis")

st.markdown(
    "Analyze passenger density, platform traffic "
    "and congestion patterns across the railway station."
)

st.caption(
    "Station: Pune Central (Simulated) | "
    "Source: SQLite Database"
)

st.divider()


# -------------------------------------------------
# 4. DATE FILTER
# -------------------------------------------------

passengers = passengers.dropna(
    subset=["time_window", "platform"]
).copy()

if passengers.empty:

    st.warning("No passenger observations available.")
    st.stop()

min_date = passengers["time_window"].min().date()
max_date = passengers["time_window"].max().date()

col1, col2 = st.columns(2)

with col1:

    selected_dates = st.date_input(
        "Select analysis period",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )

if isinstance(selected_dates, tuple):

    if len(selected_dates) == 2:

        start_date, end_date = selected_dates

    else:

        start_date = selected_dates[0]
        end_date = selected_dates[0]

else:

    start_date = selected_dates
    end_date = selected_dates


filtered = passengers[
    passengers["time_window"].dt.date.between(
        start_date,
        end_date
    )
].copy()


# -------------------------------------------------
# 5. PLATFORM FILTER
# -------------------------------------------------

platform_options = sorted(
    filtered["platform"].dropna().unique().tolist()
)

with col2:

    selected_platform = st.selectbox(
        "Select platform",
        ["All Platforms"] + platform_options
    )


if selected_platform != "All Platforms":

    filtered = filtered[
        filtered["platform"] == selected_platform
    ]


if filtered.empty:

    st.warning("No records found for the selected filters.")
    st.stop()


# -------------------------------------------------
# 6. KPI CALCULATIONS
# -------------------------------------------------

total_platforms = filtered["platform"].nunique()

average_passengers = filtered[
    "average_passengers"
].mean()

total_observations = int(
    filtered["observations"].sum()
)

platform_summary = (
    filtered.groupby("platform")
    .agg(
        average_passengers=("average_passengers", "mean"),
        maximum_passengers=("maximum_passengers", "max"),
        total_observations=("observations", "sum")
    )
    .reset_index()
)

busiest_platform = platform_summary.sort_values(
    "average_passengers",
    ascending=False
).iloc[0]

high_windows = int(
    (filtered["congestion_level"] == "High").sum()
)


# -------------------------------------------------
# 7. KPI CARDS
# -------------------------------------------------

st.subheader("Platform Performance Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Platforms Analyzed",
    total_platforms
)

c2.metric(
    "Average Passengers",
    f"{average_passengers:.1f}"
)

c3.metric(
    "Busiest Platform",
    busiest_platform["platform"]
)

c4.metric(
    "High Congestion Windows",
    high_windows
)

st.caption(
    f"Passenger observations represented: "
    f"{total_observations:,}"
)

st.divider()


# -------------------------------------------------
# 8. PLATFORM-WISE PASSENGER COMPARISON
# -------------------------------------------------

st.subheader("Platform-wise Passenger Comparison")

fig_platform = px.bar(
    platform_summary.sort_values(
        "average_passengers",
        ascending=False
    ),
    x="platform",
    y="average_passengers",
    color="average_passengers",
    text_auto=".1f",
    color_continuous_scale="Blues",
    title="Average Passenger Count by Platform"
)

fig_platform.update_layout(
    xaxis_title="Platform",
    yaxis_title="Average Passengers",
    coloraxis_showscale=False
)

st.plotly_chart(
    fig_platform,
    use_container_width=True
)


st.divider()


# -------------------------------------------------
# 9. CONGESTION HEATMAP
# -------------------------------------------------

st.subheader("Platform vs Hour Congestion Heatmap")

heatmap_data = filtered.copy()

heatmap_data["hour"] = (
    heatmap_data["time_window"].dt.hour
)

heatmap_pivot = heatmap_data.pivot_table(
    index="platform",
    columns="hour",
    values="average_passengers",
    aggfunc="mean"
)

fig_heatmap = px.imshow(
    heatmap_pivot,
    labels={
        "x": "Hour of Day",
        "y": "Platform",
        "color": "Average Passengers"
    },
    color_continuous_scale="RdYlGn_r",
    aspect="auto",
    title="Passenger Density Across Platforms and Hours"
)

st.plotly_chart(
    fig_heatmap,
    use_container_width=True
)


st.divider()


# -------------------------------------------------
# 10. HOURLY PASSENGER TREND
# -------------------------------------------------

st.subheader("Hourly Passenger Traffic")

hourly_trend = (
    heatmap_data.groupby("hour")
    ["average_passengers"]
    .mean()
    .reset_index()
)

fig_trend = px.line(
    hourly_trend,
    x="hour",
    y="average_passengers",
    markers=True,
    title="Average Passenger Traffic Throughout the Day"
)

fig_trend.update_layout(
    xaxis_title="Hour of Day",
    yaxis_title="Average Passengers",
    xaxis=dict(
        tickmode="linear",
        dtick=1
    )
)

st.plotly_chart(
    fig_trend,
    use_container_width=True
)


st.divider()


# -------------------------------------------------
# 11. CONGESTION DISTRIBUTION
# -------------------------------------------------

st.subheader("Congestion Level Distribution")

congestion_summary = (
    filtered["congestion_level"]
    .value_counts()
    .reset_index()
)

congestion_summary.columns = [
    "Congestion Level",
    "Windows"
]

fig_congestion = px.pie(
    congestion_summary,
    names="Congestion Level",
    values="Windows",
    hole=0.5,
    title="Distribution of Congestion Windows",
    color="Congestion Level",
    color_discrete_map={
        "Low": "#16A36A",
        "Moderate": "#E5A52B",
        "High": "#DC5555"
    }
)

st.plotly_chart(
    fig_congestion,
    use_container_width=True
)


st.divider()


# -------------------------------------------------
# 12. PLATFORM SUMMARY TABLE
# -------------------------------------------------

st.subheader("Platform Performance Records")

st.dataframe(
    platform_summary.round(2),
    use_container_width=True,
    hide_index=True
)


# -------------------------------------------------
# 13. SUPPORTING RECORDS
# -------------------------------------------------

st.subheader("Passenger Observation Records")

display_columns = [
    "platform",
    "time_window",
    "average_passengers",
    "maximum_passengers",
    "congestion_level",
    "observations",
    "missing_observations"
]

st.dataframe(
    filtered[display_columns].sort_values(
        "time_window",
        ascending=False
    ),
    use_container_width=True,
    hide_index=True
)


# -------------------------------------------------
# 14. DOWNLOAD DATA
# -------------------------------------------------

csv_data = filtered.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    label="Download Platform Analysis CSV",
    data=csv_data,
    file_name="railwatch_platform_analysis.csv",
    mime="text/csv"
)


# -------------------------------------------------
# 15. AUTOMATED INTERPRETATION
# -------------------------------------------------

st.divider()

st.subheader("Platform Analysis Insights")

st.write(
    f"The busiest platform in the selected period is "
    f"**{busiest_platform['platform']}**, with an average "
    f"of **{busiest_platform['average_passengers']:.1f} "
    f"passengers** per hourly observation."
)

st.write(
    f"A total of **{high_windows} high congestion windows** "
    f"were identified using the configured passenger "
    f"thresholds."
)

peak_hour = hourly_trend.loc[
    hourly_trend["average_passengers"].idxmax()
]

st.write(
    f"Peak passenger activity occurred around "
    f"**{int(peak_hour['hour']):02d}:00**."
)


# -------------------------------------------------
# 16. FOOTER
# -------------------------------------------------

st.divider()

st.caption(
    "RAILWATCH | Platform Congestion Analysis | "
    "Simulated Operational Data"
)
