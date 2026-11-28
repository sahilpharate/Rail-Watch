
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
    passengers = get_passenger_data()

except Exception as error:
    st.error(f"Unable to load data: {error}")
    st.stop()


# -------------------------------------------------
# 3. PAGE HEADER
# -------------------------------------------------

st.title("Platform Congestion Analysis")

st.markdown(
    """
    Analyze passenger density, platform traffic and
    congestion patterns across the railway station.
    """
)

st.caption(
    "Pune Central (Simulated)  |  "
    "Source: Local SQLite Database"
)

st.divider()


# -------------------------------------------------
# 4. PREPARE PASSENGER DATA
# -------------------------------------------------

passengers = passengers.dropna(
    subset=["time_window", "platform"]
).copy()

if passengers.empty:
    st.warning("No passenger observations available.")
    st.stop()

passengers["time_window"] = pd.to_datetime(
    passengers["time_window"],
    errors="coerce"
)

passengers = passengers.dropna(
    subset=["time_window"]
)

if passengers.empty:
    st.warning("No valid passenger timestamps available.")
    st.stop()

min_date = passengers["time_window"].min().date()
max_date = passengers["time_window"].max().date()


# -------------------------------------------------
# 5. FILTERS
# -------------------------------------------------

st.subheader("Analysis Filters")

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

filtered = passengers[
    passengers["time_window"].dt.date.between(
        start_date,
        end_date
    )
].copy()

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
    ].copy()

if filtered.empty:
    st.warning("No records found for the selected filters.")
    st.stop()

st.caption(
    f"Showing data from {start_date} to {end_date}"
)

st.divider()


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

with c1:
    st.metric(
        "Platforms Analyzed",
        f"{total_platforms:,}"
    )

with c2:
    st.metric(
        "Average Passengers",
        f"{average_passengers:.1f}"
    )

with c3:
    st.metric(
        "Busiest Platform",
        busiest_platform["platform"]
    )

with c4:
    st.metric(
        "High Congestion Windows",
        f"{high_windows:,}"
    )

st.caption(
    f"Total passenger observations represented: "
    f"{total_observations:,}"
)

st.divider()


# -------------------------------------------------
# 8. PLATFORM COMPARISON
# -------------------------------------------------

st.subheader("Platform Performance Comparison")

col1, col2 = st.columns(2)

with col1:

    fig_platform = px.bar(
        platform_summary.sort_values(
            "average_passengers",
            ascending=False
        ),
        x="platform",
        y="average_passengers",
        text_auto=".1f",
        color="average_passengers",
        color_continuous_scale=[
            "#BFDBFE",
            "#3B82F6",
            "#123B70"
        ],
        title="Average Passenger Count by Platform"
    )

    fig_platform.update_traces(
        textposition="outside",
        marker_line_width=0
    )

    fig_platform.update_layout(
        template="plotly_white",
        height=380,
        coloraxis_showscale=False,
        xaxis_title="Platform",
        yaxis_title="Average Passengers",
        margin=dict(t=65, b=25, l=20, r=20)
    )

    st.plotly_chart(
        fig_platform,
        use_container_width=True
    )


# -------------------------------------------------
# 9. CONGESTION DISTRIBUTION
# -------------------------------------------------

with col2:

    congestion_summary = (
        filtered["congestion_level"]
        .value_counts()
        .reindex(["Low", "Moderate", "High"], fill_value=0)
        .rename_axis("Congestion Level")
        .reset_index(name="Windows")
    )

    congestion_summary = congestion_summary[
        congestion_summary["Windows"] > 0
    ]

    fig_congestion = px.pie(
        congestion_summary,
        names="Congestion Level",
        values="Windows",
        hole=0.58,
        title="Congestion Level Distribution",
        color="Congestion Level",
        color_discrete_map={
            "Low": "#16A34A",
            "Moderate": "#E5A52B",
            "High": "#DC2626"
        }
    )

    fig_congestion.update_traces(
        textposition="inside",
        textinfo="percent+label"
    )

    fig_congestion.update_layout(
        template="plotly_white",
        height=380,
        margin=dict(t=65, b=25, l=20, r=20),
        legend_title_text="Congestion Level"
    )

    st.plotly_chart(
        fig_congestion,
        use_container_width=True
    )


st.divider()


# -------------------------------------------------
# 10. PLATFORM VS HOUR HEATMAP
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

heatmap_pivot = heatmap_pivot.reindex(
    sorted(heatmap_pivot.index)
)

fig_heatmap = px.imshow(
    heatmap_pivot,
    labels={
        "x": "Hour of Day",
        "y": "Platform",
        "color": "Average Passengers"
    },
    color_continuous_scale=[
        "#DCFCE7",
        "#FDE68A",
        "#F97316",
        "#DC2626"
    ],
    aspect="auto",
    title="Passenger Density Across Platforms and Hours"
)

fig_heatmap.update_layout(
    template="plotly_white",
    height=430,
    margin=dict(t=65, b=30, l=30, r=30),
    coloraxis_colorbar=dict(
        title="Passengers"
    )
)

st.plotly_chart(
    fig_heatmap,
    use_container_width=True
)


st.divider()


# -------------------------------------------------
# 11. HOURLY PASSENGER TREND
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

fig_trend.update_traces(
    line=dict(color="#2563EB", width=3),
    marker=dict(size=8, color="#123B70")
)

fig_trend.update_layout(
    template="plotly_white",
    height=390,
    xaxis_title="Hour of Day",
    yaxis_title="Average Passengers",
    xaxis=dict(
        tickmode="linear",
        dtick=1,
        range=[-0.5, 23.5]
    ),
    margin=dict(t=65, b=30, l=20, r=20)
)

st.plotly_chart(
    fig_trend,
    use_container_width=True
)


st.divider()


# -------------------------------------------------
# 12. PLATFORM SUMMARY TABLE
# -------------------------------------------------

st.subheader("Platform Performance Records")

display_summary = platform_summary.rename(
    columns={
        "platform": "Platform",
        "average_passengers": "Average Passengers",
        "maximum_passengers": "Maximum Passengers",
        "total_observations": "Total Observations"
    }
)

st.dataframe(
    display_summary.round(2),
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

display_records = (
    filtered[display_columns]
    .sort_values(
        "time_window",
        ascending=False
    )
    .rename(
        columns={
            "platform": "Platform",
            "time_window": "Time Window",
            "average_passengers": "Average Passengers",
            "maximum_passengers": "Maximum Passengers",
            "congestion_level": "Congestion Level",
            "observations": "Observations",
            "missing_observations": "Missing Observations"
        }
    )
)

st.dataframe(
    display_records,
    use_container_width=True,
    hide_index=True
)


# -------------------------------------------------
# 14. DOWNLOAD DATA
# -------------------------------------------------

st.download_button(
    label="📥 Download Platform Analysis CSV",
    data=filtered.to_csv(index=False).encode("utf-8"),
    file_name="railwatch_platform_analysis.csv",
    mime="text/csv"
)


# -------------------------------------------------
# 15. AUTOMATED INSIGHTS
# -------------------------------------------------

st.divider()

st.subheader("Platform Analysis Insights")

insight1, insight2 = st.columns(2)

with insight1:
    st.info(
        f"**Busiest Platform**\n\n"
        f"{busiest_platform['platform']} records the highest "
        f"average passenger count of "
        f"{busiest_platform['average_passengers']:.1f} "
        f"passengers per observation."
    )

with insight2:
    st.warning(
        f"**High Congestion**\n\n"
        f"{high_windows:,} high congestion windows were "
        f"identified using the configured prototype thresholds."
    )

peak_hour = hourly_trend.loc[
    hourly_trend["average_passengers"].idxmax()
]

st.success(
    f"**Peak Passenger Activity:** "
    f"Passenger traffic reached its highest average around "
    f"{int(peak_hour['hour']):02d}:00."
)


# -------------------------------------------------
# 16. FOOTER
# -------------------------------------------------

st.divider()

st.caption(
    "🚉 RAILWATCH | Platform Congestion Analysis | "
    "Simulated Operational Data"
)
