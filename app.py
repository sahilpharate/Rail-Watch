
import streamlit as st
import pandas as pd
import plotly.express as px

from src.dashboard_utils import (
    get_train_data,
    get_passenger_data,
    get_disruption_data,
    calculate_kpis,
    apply_dashboard_style,
    format_minutes
)


# -------------------------------------------------
# 1. PAGE CONFIGURATION
# -------------------------------------------------

st.set_page_config(
    page_title="RAILWATCH | Railway Analytics",
    page_icon="🚆",
    layout="wide",
    initial_sidebar_state="expanded"
)

apply_dashboard_style()


# -------------------------------------------------
# 2. LOAD DATABASE DATA
# -------------------------------------------------

try:

    trains = get_train_data()

    passengers = get_passenger_data()

    disruptions = get_disruption_data()

except Exception as error:

    st.error(f"Database loading error: {error}")

    st.info(
        "Please initialize your database using "
        "'python -m src.database'."
    )

    st.stop()


# -------------------------------------------------
# 3. SIDEBAR BRANDING
# -------------------------------------------------

with st.sidebar:

    st.markdown("# 🚆 RAILWATCH")

    st.caption(
        "Railway Operations Intelligence"
    )

    st.divider()

    st.markdown("### Station Information")

    st.info(
        "📍 Pune Central\n\n"
        "Simulated railway operational dataset"
    )

    st.markdown("### Data Overview")

    st.write(f"🚆 Trains: {len(trains)}")

    st.write(f"👥 Passenger records: {len(passengers)}")

    st.write(f"⚠️ Disruptions: {len(disruptions)}")

    st.divider()

    st.caption("RAILWATCH | Version 1.0")


# -------------------------------------------------
# 4. DASHBOARD HEADER
# -------------------------------------------------

st.title("Railway Operations Dashboard")

st.markdown(
    "Monitor railway punctuality, platform utilization "
    "and passenger congestion."
)

st.caption(
    "Station: Pune Central (Simulated) | "
    "Data source: Local SQLite database"
)

st.divider()


# -------------------------------------------------
# 5. CALCULATE KPIs
# -------------------------------------------------

kpis = calculate_kpis(
    trains,
    passengers
)


# -------------------------------------------------
# 6. KPI CARDS
# -------------------------------------------------

st.subheader("Station Performance Overview")

col1, col2, col3, col4 = st.columns(4)

with col1:

    st.metric(
        label="Total Trains",
        value=f"{kpis['total_trains']:,}"
    )

with col2:

    st.metric(
        label="On-Time Performance",
        value=f"{kpis['on_time_percentage']:.1f}%",
        help="Arrival within 5 minutes of schedule."
    )

with col3:

    st.metric(
        label="Average Arrival Delay",
        value=format_minutes(
            kpis["average_arrival_delay"]
        )
    )

with col4:

    st.metric(
        label="Average Dwell Time",
        value=format_minutes(
            kpis["average_dwell"]
        )
    )


# -------------------------------------------------
# 7. SECONDARY KPI
# -------------------------------------------------

st.markdown("")

col1, col2, col3 = st.columns(3)

with col1:

    st.metric(
        "High Congestion Windows",
        f"{kpis['high_congestion_windows']:,}"
    )

with col2:

    mismatches = int(
        trains["platform_mismatch"].fillna(False).sum()
    )

    st.metric(
        "Platform Mismatches",
        mismatches
    )

with col3:

    delayed_trains = int(
        trains["arrival_delayed"].fillna(False).sum()
    )

    st.metric(
        "Delayed Trains",
        delayed_trains
    )


st.divider()


# -------------------------------------------------
# 8. TRAIN PUNCTUALITY DISTRIBUTION
# -------------------------------------------------

st.subheader("Train Punctuality Distribution")

valid_delays = trains[
    "arrival_delay_minutes"
].dropna()

punctuality_data = pd.DataFrame({

    "Status": [
        "Early",
        "On Time",
        "Delayed"
    ],

    "Trains": [
        int((valid_delays < -5).sum()),
        int(valid_delays.between(-5, 5).sum()),
        int((valid_delays > 5).sum())
    ]

})

fig_punctuality = px.pie(
    punctuality_data,
    names="Status",
    values="Trains",
    hole=0.55,
    title="Arrival Punctuality"
)

fig_punctuality.update_layout(
    legend_title_text="Train Status",
    margin=dict(t=50, b=20)
)

st.plotly_chart(
    fig_punctuality,
    use_container_width=True
)


st.divider()


# -------------------------------------------------
# 9. PLATFORM-WISE TRAIN DISTRIBUTION
# -------------------------------------------------

st.subheader("Platform-wise Train Distribution")

platform_data = (
    trains.groupby("platform_reconciled")
    .size()
    .reset_index(name="Total Trains")
    .rename(
        columns={
            "platform_reconciled": "Platform"
        }
    )
)

fig_platform = px.bar(
    platform_data,
    x="Platform",
    y="Total Trains",
    text="Total Trains",
    color="Total Trains",
    color_continuous_scale="Blues",
    title="Train Distribution Across Platforms"
)

fig_platform.update_layout(
    coloraxis_showscale=False,
    xaxis_title="Platform",
    yaxis_title="Number of Trains"
)

st.plotly_chart(
    fig_platform,
    use_container_width=True
)


st.divider()


# -------------------------------------------------
# 10. HOURLY PASSENGER CONGESTION
# -------------------------------------------------

st.subheader("Passenger Congestion by Platform")

if not passengers.empty:

    congestion_data = (
        passengers.groupby(
            "platform",
            as_index=False
        )
        .agg(
            average_passengers=(
                "average_passengers",
                "mean"
            )
        )
    )

    fig_congestion = px.bar(
        congestion_data,
        x="platform",
        y="average_passengers",
        text_auto=".1f",
        color="average_passengers",
        color_continuous_scale="RdYlGn_r",
        title="Average Passenger Count by Platform"
    )

    fig_congestion.update_layout(
        coloraxis_showscale=False,
        xaxis_title="Platform",
        yaxis_title="Average Passenger Count"
    )

    st.plotly_chart(
        fig_congestion,
        use_container_width=True
    )


st.divider()


# -------------------------------------------------
# 11. RECENT DISRUPTION RECORDS
# -------------------------------------------------

st.subheader("Railway Disruption Reports")

if not disruptions.empty:

    display_columns = [
        "disruption_id",
        "train_id",
        "platform",
        "disruption_type",
        "timestamp",
        "duration_minutes"
    ]

    st.dataframe(
        disruptions[display_columns]
        .sort_values(
            "timestamp",
            ascending=False
        )
        .head(10),
        use_container_width=True,
        hide_index=True
    )

else:

    st.success("No disruption records available.")


# -------------------------------------------------
# 12. FOOTER
# -------------------------------------------------

st.divider()

st.caption(
    "RAILWATCH | Railway Station Congestion "
    "& Punctuality Monitoring System"
)

st.caption(
    "Analytics generated from simulated railway "
    "operational data stored in SQLite."
)
