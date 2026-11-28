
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

# Force consistent light appearance
st.markdown("""
<style>
    .stApp {
        background-color: #FFFFFF;
        color: #172033;
    }

    [data-testid="stSidebar"] {
        background-color: #F1F5F9;
        border-right: 1px solid #E2E8F0;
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

    div[data-testid="stDataFrame"] {
        border: 1px solid #E2E8F0;
        border-radius: 10px;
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

    st.markdown(
        """
        <div style="padding: 8px 0 15px 0;">
            <h1 style="color:#123B70; margin-bottom:0;">
                🚆 RAILWATCH
            </h1>
            <p style="color:#64748B; font-size:14px;">
                Railway Operations Intelligence
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.divider()

    st.markdown("### 📍 Station Information")

    st.info(
        "**Pune Central**\n\n"
        "Simulated railway operational dataset"
    )

    st.markdown("### 📊 Data Overview")

    st.write(f"🚆 Trains: **{len(trains):,}**")
    st.write(f"👥 Passenger records: **{len(passengers):,}**")
    st.write(f"⚠️ Disruptions: **{len(disruptions):,}**")

    st.divider()

    st.caption("RAILWATCH | Version 1.0")


# -------------------------------------------------
# 4. DASHBOARD HEADER
# -------------------------------------------------

st.title("Railway Operations Dashboard")

st.markdown(
    """
    Monitor railway punctuality, platform utilization,
    passenger traffic and congestion across the station.
    """
)

st.caption(
    "Pune Central (Simulated)  |  "
    "Data source: Local SQLite Database"
)

st.divider()


# -------------------------------------------------
# 5. CALCULATE KPIs
# -------------------------------------------------

kpis = calculate_kpis(trains, passengers)


# -------------------------------------------------
# 6. PRIMARY KPI CARDS
# -------------------------------------------------

st.subheader("Station Performance Overview")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Total Trains",
        f"{kpis['total_trains']:,}"
    )

with col2:
    st.metric(
        "On-Time Performance",
        f"{kpis['on_time_percentage']:.1f}%",
        help="Train arrivals within 5 minutes of scheduled arrival."
    )

with col3:
    st.metric(
        "Average Arrival Delay",
        format_minutes(kpis["average_arrival_delay"])
    )

with col4:
    st.metric(
        "Average Dwell Time",
        format_minutes(kpis["average_dwell"])
    )


# -------------------------------------------------
# 7. SECONDARY KPI CARDS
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
        f"{mismatches:,}"
    )

with col3:
    delayed_trains = int(
        trains["arrival_delayed"].fillna(False).sum()
    )

    st.metric(
        "Delayed Trains",
        f"{delayed_trains:,}"
    )


st.divider()


# -------------------------------------------------
# 8. TRAIN PUNCTUALITY DISTRIBUTION
# -------------------------------------------------

st.subheader("Train Punctuality Distribution")

valid_delays = trains["arrival_delay_minutes"].dropna()

punctuality_data = pd.DataFrame({
    "Status": ["Early", "On Time", "Delayed"],
    "Trains": [
        int((valid_delays < -5).sum()),
        int(valid_delays.between(-5, 5).sum()),
        int((valid_delays > 5).sum())
    ]
})

col1, col2 = st.columns(2)

with col1:

    fig_punctuality = px.pie(
        punctuality_data,
        names="Status",
        values="Trains",
        hole=0.58,
        color="Status",
        color_discrete_map={
            "Early": "#3B82F6",
            "On Time": "#16A34A",
            "Delayed": "#DC2626"
        },
        title="Arrival Punctuality"
    )

    fig_punctuality.update_traces(
        textposition="inside",
        textinfo="percent",
        hole=0.58
    )

    fig_punctuality.update_layout(
        template="plotly_white",
        height=380,
        margin=dict(t=60, b=20, l=20, r=20),
        legend_title_text="Train Status"
    )

    st.plotly_chart(
        fig_punctuality,
        use_container_width=True
    )


# -------------------------------------------------
# 9. PLATFORM-WISE TRAIN DISTRIBUTION
# -------------------------------------------------

with col2:

    platform_data = (
        trains.dropna(subset=["platform_reconciled"])
        .groupby("platform_reconciled")
        .size()
        .reset_index(name="Total Trains")
        .rename(columns={"platform_reconciled": "Platform"})
    )

    fig_platform = px.bar(
        platform_data,
        x="Platform",
        y="Total Trains",
        text="Total Trains",
        color="Total Trains",
        color_continuous_scale=[
            "#BFDBFE",
            "#2563EB",
            "#123B70"
        ],
        title="Train Distribution Across Platforms"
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
        yaxis_title="Number of Trains",
        margin=dict(t=60, b=20, l=20, r=20)
    )

    st.plotly_chart(
        fig_platform,
        use_container_width=True
    )


st.divider()


# -------------------------------------------------
# 10. PASSENGER CONGESTION BY PLATFORM
# -------------------------------------------------

st.subheader("Passenger Congestion by Platform")

if not passengers.empty:

    congestion_data = (
        passengers.groupby("platform", as_index=False)
        .agg(
            average_passengers=(
                "average_passengers",
                "mean"
            )
        )
        .sort_values(
            "average_passengers",
            ascending=False
        )
    )

    fig_congestion = px.bar(
        congestion_data,
        x="platform",
        y="average_passengers",
        text_auto=".1f",
        color="average_passengers",
        color_continuous_scale=[
            "#16A34A",
            "#FACC15",
            "#DC2626"
        ],
        title="Average Passenger Count by Platform"
    )

    fig_congestion.update_traces(
        textposition="outside"
    )

    fig_congestion.update_layout(
        template="plotly_white",
        height=420,
        coloraxis_showscale=False,
        xaxis_title="Platform",
        yaxis_title="Average Passenger Count",
        margin=dict(t=60, b=30, l=20, r=20)
    )

    st.plotly_chart(
        fig_congestion,
        use_container_width=True
    )

else:
    st.info("No passenger records available.")


st.divider()


# -------------------------------------------------
# 11. RAILWAY DISRUPTION REPORTS
# -------------------------------------------------

st.subheader("Recent Railway Disruption Reports")

if not disruptions.empty:

    display_columns = [
        "disruption_id",
        "train_id",
        "platform",
        "disruption_type",
        "timestamp",
        "duration_minutes"
    ]

    recent_disruptions = (
        disruptions[display_columns]
        .sort_values(
            "timestamp",
            ascending=False
        )
        .head(10)
    )

    st.dataframe(
        recent_disruptions,
        use_container_width=True,
        hide_index=True
    )

else:
    st.success("No disruption records available.")


# -------------------------------------------------
# 12. FOOTER
# -------------------------------------------------

st.divider()

st.markdown(
    """
    <div style="text-align:center; padding:10px 0;">
        <p style="color:#123B70; font-weight:600;">
            🚆 RAILWATCH | Railway Station Congestion
            & Punctuality Monitoring System
        </p>
        <p style="color:#64748B; font-size:13px;">
            Analytics generated from simulated railway
            operational data stored in SQLite.
        </p>
    </div>
    """,
    unsafe_allow_html=True
)
