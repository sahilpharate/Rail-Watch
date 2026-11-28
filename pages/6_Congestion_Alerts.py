
import streamlit as st
import pandas as pd
import plotly.express as px
from itertools import combinations


from src.dashboard_utils import (
    get_train_data,
    get_passenger_data,
    apply_dashboard_style
)


# -------------------------------------------------
# 1. PAGE CONFIGURATION
# -------------------------------------------------

st.set_page_config(
    page_title="Congestion Alerts | RAILWATCH",
    page_icon="🚨",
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
# 2. LOAD DATABASE DATA
# -------------------------------------------------

try:
    trains = get_train_data().copy()
    passengers = get_passenger_data().copy()

except Exception as error:
    st.error(f"Unable to load database records: {error}")
    st.stop()


# -------------------------------------------------
# 3. PAGE HEADER
# -------------------------------------------------

st.title("Station Congestion Alerts")

st.markdown(
    """
    Identify possible congestion windows, extended train
    dwell times and platform occupancy overlaps to support
    railway operational monitoring.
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

required_passenger_columns = [
    "time_window",
    "platform",
    "average_passengers",
    "maximum_passengers",
    "congestion_level"
]

required_train_columns = [
    "actual_arrival",
    "actual_departure",
    "arrival_delay_minutes",
    "dwell_time_minutes",
    "platform_reconciled",
    "train_id"
]

missing_passenger = [
    col for col in required_passenger_columns
    if col not in passengers.columns
]

missing_train = [
    col for col in required_train_columns
    if col not in trains.columns
]

if missing_passenger or missing_train:
    st.error(
        f"Missing passenger columns: {missing_passenger}\n\n"
        f"Missing train columns: {missing_train}"
    )
    st.stop()


passengers["time_window"] = pd.to_datetime(
    passengers["time_window"],
    errors="coerce"
)

trains["actual_arrival"] = pd.to_datetime(
    trains["actual_arrival"],
    errors="coerce"
)

trains["actual_departure"] = pd.to_datetime(
    trains["actual_departure"],
    errors="coerce"
)

for col in [
    "average_passengers",
    "maximum_passengers"
]:
    passengers[col] = pd.to_numeric(
        passengers[col],
        errors="coerce"
    )

for col in [
    "arrival_delay_minutes",
    "dwell_time_minutes"
]:
    trains[col] = pd.to_numeric(
        trains[col],
        errors="coerce"
    )

passengers = passengers.dropna(
    subset=["time_window", "platform"]
).copy()


# -------------------------------------------------
# 5. DATE AND PLATFORM FILTERS
# -------------------------------------------------

st.subheader("Alert Filters")

if passengers.empty:
    st.warning("No passenger records available.")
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

if isinstance(selected_dates, (tuple, list)):
    if len(selected_dates) == 2:
        start_date, end_date = selected_dates
    elif len(selected_dates) == 1:
        start_date = end_date = selected_dates[0]
    else:
        start_date, end_date = min_date, max_date
else:
    start_date = end_date = selected_dates


passenger_filtered = passengers[
    passengers["time_window"].dt.date.between(
        start_date,
        end_date
    )
].copy()


platform_options = sorted(
    passenger_filtered["platform"]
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
    passenger_filtered = passenger_filtered[
        passenger_filtered["platform"].astype(str)
        == selected_platform
    ].copy()


train_filtered = trains[
    trains["actual_arrival"].dt.date.between(
        start_date,
        end_date
    )
].copy()


if selected_platform != "All Platforms":
    train_filtered = train_filtered[
        train_filtered["platform_reconciled"].astype(str)
        == selected_platform
    ].copy()


if passenger_filtered.empty and train_filtered.empty:
    st.warning("No operational records found for these filters.")
    st.stop()


st.caption(
    f"Analysis period: {start_date} to {end_date}"
)

st.divider()


# -------------------------------------------------
# 6. PASSENGER CONGESTION ALERTS
# -------------------------------------------------


passenger_alerts = passenger_filtered.copy()

passenger_alerts["alert_level"] = (
    passenger_alerts["congestion_level"]
    .map({
        "High": "High",
        "Moderate": "Moderate",
        "Low": "Low"
    })
    .fillna("Unknown")
)

passenger_alerts["alert_reason"] = (
    passenger_alerts["congestion_level"]
    .map({
        "High": "High passenger volume",
        "Moderate": "Moderate passenger volume",
        "Low": "Normal passenger volume"
    })
    .fillna("Unclassified congestion level")
)

passenger_alerts["alert_type"] = "Passenger Congestion"

passenger_alerts = passenger_alerts.rename(
    columns={
        "platform": "platform_label",
        "time_window": "alert_time",
        "average_passengers": "passenger_volume"
    }
)


# -------------------------------------------------
# 7. PLATFORM OCCUPANCY OVERLAP DETECTION
# -------------------------------------------------


occupancy_records = train_filtered.dropna(
    subset=[
        "actual_arrival",
        "actual_departure",
        "platform_reconciled"
    ]
).copy()

# Retain only valid positive occupancy intervals.

occupancy_records = occupancy_records[
    occupancy_records["actual_departure"]
    > occupancy_records["actual_arrival"]
].copy()

overlap_alerts = []

for platform, group in occupancy_records.groupby(
    "platform_reconciled"
):

    group = group.sort_values(
        "actual_arrival"
    )

    records = group.to_dict("records")

    # Check every pair so nested intervals are not missed.

    for first, second in combinations(records, 2):

        overlap_start = max(
            first["actual_arrival"],
            second["actual_arrival"]
        )

        overlap_end = min(
            first["actual_departure"],
            second["actual_departure"]
        )

        overlap_minutes = (
            overlap_end - overlap_start
        ).total_seconds() / 60

        if overlap_minutes > 0:

            overlap_alerts.append({

                "platform_label": platform,

                "alert_time": overlap_start,

                "train_1": str(first["train_id"]),

                "train_2": str(second["train_id"]),

                "overlap_minutes": round(
                    overlap_minutes, 2
                ),

                "alert_level": "High",

                "alert_reason": (
                    "Overlapping actual train occupancy intervals"
                )

            })


overlap_df = pd.DataFrame(overlap_alerts)


# -------------------------------------------------
# 8. EXTENDED DWELL DETECTION
# -------------------------------------------------


long_dwell = train_filtered.dropna(
    subset=["dwell_time_minutes"]
).copy()

long_dwell = long_dwell[
    long_dwell["dwell_time_minutes"] > 20
].copy()


if not long_dwell.empty:

    long_dwell_alerts = pd.DataFrame({

        "platform_label": long_dwell[
            "platform_reconciled"
        ],

        "alert_time": long_dwell[
            "actual_arrival"
        ],

        "train_id": long_dwell[
            "train_id"
        ].astype(str),

        "dwell_minutes": long_dwell[
            "dwell_time_minutes"
        ],

        "alert_level": "Moderate",

        "alert_reason": "Extended train dwell time"

    })

else:
    long_dwell_alerts = pd.DataFrame(
        columns=[
            "platform_label",
            "alert_time",
            "train_id",
            "dwell_minutes",
            "alert_level",
            "alert_reason"
        ]
    )


# -------------------------------------------------
# 9. CALCULATE ALERT KPIs
# -------------------------------------------------

high_passenger_alerts = int(
    (passenger_alerts["alert_level"] == "High").sum()
)

moderate_passenger_alerts = int(
    (passenger_alerts["alert_level"] == "Moderate").sum()
)

high_overlap_alerts = len(overlap_df)

extended_dwell_alerts = len(long_dwell_alerts)

total_high_alerts = (
    high_passenger_alerts + high_overlap_alerts
)

total_moderate_alerts = (
    moderate_passenger_alerts + extended_dwell_alerts
)

total_alerts = (
    total_high_alerts + total_moderate_alerts
)


# -------------------------------------------------
# 10. ALERT SUMMARY CARDS
# -------------------------------------------------

st.subheader("Congestion Alert Overview")

c1, c2, c3, c4 = st.columns(4)

with c1:
    st.metric(
        "Total Alerts",
        f"{total_alerts:,}"
    )

with c2:
    st.metric(
        "High Priority",
        f"{total_high_alerts:,}"
    )

with c3:
    st.metric(
        "Moderate Priority",
        f"{total_moderate_alerts:,}"
    )

with c4:
    st.metric(
        "Platform Overlaps",
        f"{high_overlap_alerts:,}"
    )

st.caption(
    "Alert counts represent detected conditions and may "
    "include multiple records for the same platform or period."
)

st.divider()


# -------------------------------------------------
# 11. ALERT DISTRIBUTION
# -------------------------------------------------

st.subheader("Detection Results")
st.caption(
    "Passenger congestion, platform occupancy overlaps, "
    "and extended train dwell conditions identified "
    "from the selected operational data."
)

st.subheader("Operational Alert Distribution")

alert_summary = pd.DataFrame({

    "Alert Type": [
        "Passenger Congestion",
        "Platform Overlap",
        "Extended Dwell"
    ],

    "Alert Count": [
        high_passenger_alerts + moderate_passenger_alerts,
        high_overlap_alerts,
        extended_dwell_alerts
    ]

})

alert_summary = alert_summary[
    alert_summary["Alert Count"] > 0
]

if not alert_summary.empty:

    fig_alerts = px.bar(
        alert_summary,
        x="Alert Type",
        y="Alert Count",
        color="Alert Type",
        text_auto=True,
        color_discrete_map={
            "Passenger Congestion": "#2563EB",
            "Platform Overlap": "#DC2626",
            "Extended Dwell": "#E5A52B"
        },
        title="Detected Operational Conditions"
    )

    fig_alerts.update_traces(
        textposition="outside"
    )

    fig_alerts.update_layout(
        template="plotly_white",
        height=390,
        showlegend=False,
        xaxis_title="Alert Category",
        yaxis_title="Number of Alerts",
        margin=dict(t=65, b=25, l=20, r=20)
    )

    st.plotly_chart(
        fig_alerts,
        use_container_width=True
    )

else:
    st.success("No alert conditions detected.")


st.divider()


# -------------------------------------------------
# 12. PLATFORM CONGESTION RANKING
# -------------------------------------------------

st.subheader("Platform Congestion Ranking")

if not passenger_filtered.empty:

    platform_ranking = (
        passenger_filtered.groupby("platform")
        .agg(
            average_passengers=(
                "average_passengers",
                "mean"
            ),
            maximum_passengers=(
                "maximum_passengers",
                "max"
            ),
            high_windows=(
                "congestion_level",
                lambda x: (x == "High").sum()
            )
        )
        .reset_index()
        .sort_values(
            "average_passengers",
            ascending=False
        )
    )

    fig_ranking = px.bar(
        platform_ranking,
        x="platform",
        y="average_passengers",
        color="high_windows",
        text_auto=".1f",
        color_continuous_scale=[
            "#FECACA",
            "#EF4444",
            "#991B1B"
        ],
        title="Average Passenger Volume by Platform",
        hover_data=[
            "maximum_passengers",
            "high_windows"
        ]
    )

    fig_ranking.update_traces(
        textposition="outside"
    )

    fig_ranking.update_layout(
        template="plotly_white",
        height=400,
        xaxis_title="Platform",
        yaxis_title="Average Passengers",
        coloraxis_colorbar_title="High Windows",
        margin=dict(t=65, b=25, l=20, r=20)
    )

    st.plotly_chart(
        fig_ranking,
        use_container_width=True
    )

else:
    st.info("No passenger ranking data available.")


st.divider()


# -------------------------------------------------
# 13. PEAK CONGESTION WINDOWS
# -------------------------------------------------

st.subheader("Peak Congestion Time Windows")

if not passenger_filtered.empty:

    peak_windows = passenger_filtered[
        passenger_filtered["congestion_level"].isin(
            ["High", "Moderate"]
        )
    ].sort_values(
        "average_passengers",
        ascending=False
    )

    if not peak_windows.empty:

        peak_display = peak_windows[
            [
                "platform",
                "time_window",
                "average_passengers",
                "maximum_passengers",
                "congestion_level"
            ]
        ].rename(
            columns={
                "platform": "Platform",
                "time_window": "Time Window",
                "average_passengers": "Average Passengers",
                "maximum_passengers": "Maximum Passengers",
                "congestion_level": "Congestion Level"
            }
        )

        st.dataframe(
            peak_display,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.success(
            "No moderate or high passenger congestion "
            "windows detected."
        )


st.divider()


# -------------------------------------------------
# 14. PLATFORM OVERLAP RECORDS
# -------------------------------------------------

st.subheader("Platform Occupancy Overlap Records")

if not overlap_df.empty:

    st.warning(
        f"{len(overlap_df)} overlapping train pairs "
        "were identified for operational review."
    )

    st.dataframe(
        overlap_df.sort_values(
            "overlap_minutes",
            ascending=False
        ),
        use_container_width=True,
        hide_index=True
    )

else:

    st.success(
        "No overlapping actual train occupancy intervals detected."
    )

st.info(
    "An overlap is a potential scheduling or data inconsistency. "
    "It does not independently prove a physical platform conflict."
)


st.divider()


# -------------------------------------------------
# 15. EXTENDED DWELL RECORDS
# -------------------------------------------------

st.subheader("Extended Dwell Train Records")

if not long_dwell_alerts.empty:

    st.dataframe(
        long_dwell_alerts.sort_values(
            "dwell_minutes",
            ascending=False
        ),
        use_container_width=True,
        hide_index=True
    )

else:

    st.success(
        "No trains exceeded the 20-minute extended dwell "
        "review threshold."
    )


st.divider()


# -------------------------------------------------
# 16. PASSENGER CONGESTION ALERT RECORDS
# -------------------------------------------------

st.subheader("Passenger Congestion Alert Records")

if not passenger_alerts.empty:

    display_passenger_alerts = passenger_alerts[
        [
            "platform_label",
            "alert_time",
            "passenger_volume",
            "maximum_passengers",
            "alert_level",
            "alert_reason"
        ]
    ].copy()

    display_passenger_alerts = (
        display_passenger_alerts.sort_values(
            "passenger_volume",
            ascending=False
        )
    )

    st.dataframe(
        display_passenger_alerts,
        use_container_width=True,
        hide_index=True
    )


# -------------------------------------------------
# 17. OPERATIONAL RECOMMENDATIONS
# -------------------------------------------------

st.divider()

st.subheader("Operational Recommendations")

if total_high_alerts > 0:

    st.error(
        f"{total_high_alerts} high-priority conditions "
        "were identified. Review the affected platforms "
        "and train occupancy records."
    )

if total_moderate_alerts > 0:

    st.warning(
        f"{total_moderate_alerts} moderate-priority "
        "conditions were identified. Review passenger "
        "traffic and extended dwell records."
    )

if total_alerts == 0:

    st.success(
        "No conditions crossed the configured alert "
        "thresholds in the selected period."
    )

if high_passenger_alerts > 0:

    st.write(
        "• Review passenger management arrangements "
        "during high-volume platform windows."
    )

if high_overlap_alerts > 0:

    st.write(
        "• Investigate overlapping train occupancy "
        "intervals and verify platform assignments."
    )

if extended_dwell_alerts > 0:

    st.write(
        "• Investigate trains with extended dwell times "
        "to identify possible operational causes."
    )

if moderate_passenger_alerts > 0:

    st.write(
        "• Monitor moderate passenger congestion windows "
        "for possible escalation."
    )


# -------------------------------------------------
# 18. EXPORT ALERT REPORT
# -------------------------------------------------

st.divider()

st.subheader("Download Congestion Alert Report")

export_passenger = passenger_alerts[
    [
        "platform_label",
        "alert_time",
        "passenger_volume",
        "maximum_passengers",
        "alert_level",
        "alert_reason"
    ]
].copy()

export_passenger["alert_category"] = "Passenger Congestion"


export_overlap = overlap_df.copy()

if not export_overlap.empty:
    export_overlap["alert_category"] = "Platform Overlap"


export_dwell = long_dwell_alerts.copy()

if not export_dwell.empty:
    export_dwell["alert_category"] = "Extended Dwell"


alert_export = pd.concat(
    [
        export_passenger,
        export_overlap,
        export_dwell
    ],
    ignore_index=True,
    sort=False
)

csv_data = alert_export.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    label="📥 Download Congestion Alert Report",
    data=csv_data,
    file_name="railwatch_congestion_alerts.csv",
    mime="text/csv"
)


# -------------------------------------------------
# 19. FOOTER
# -------------------------------------------------

st.divider()

st.caption(
    "🚨 RAILWATCH | Station Congestion Monitoring System | "
    "Simulated Operational Data"
)
