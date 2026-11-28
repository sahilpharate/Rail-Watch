
import pandas as pd
import streamlit as st

from src.database import get_table_data


# -------------------------------------------------
# DATABASE DATA LOADING
# -------------------------------------------------

@st.cache_data
def load_table(table_name):

    return get_table_data(table_name)


# -------------------------------------------------
# LOAD TRAIN ANALYSIS
# -------------------------------------------------

def get_train_data():

    df = load_table("train_analysis").copy()

    date_columns = [
        "scheduled_arrival",
        "scheduled_departure",
        "actual_arrival",
        "actual_departure"
    ]

    for column in date_columns:

        if column in df.columns:

            df[column] = pd.to_datetime(
                df[column],
                errors="coerce"
            )

    return df


# -------------------------------------------------
# LOAD PASSENGER DATA
# -------------------------------------------------

def get_passenger_data():

    df = load_table("passenger_analysis").copy()

    if "time_window" in df.columns:

        df["time_window"] = pd.to_datetime(
            df["time_window"],
            errors="coerce"
        )

    return df


# -------------------------------------------------
# LOAD DISRUPTION DATA
# -------------------------------------------------

def get_disruption_data():

    df = load_table("disruptions").copy()

    if "timestamp" in df.columns:

        df["timestamp"] = pd.to_datetime(
            df["timestamp"],
            errors="coerce"
        )

    return df


# -------------------------------------------------
# CALCULATE KPI VALUES
# -------------------------------------------------

def calculate_kpis(df, passenger_df):

    total_trains = len(df)

    valid_arrivals = df[
        "arrival_delay_minutes"
    ].dropna()

    average_arrival_delay = (
        valid_arrivals.mean()
        if len(valid_arrivals) > 0
        else 0
    )

    on_time_trains = valid_arrivals.between(
        -5, 5
    ).sum()

    on_time_percentage = (
        (on_time_trains / len(valid_arrivals)) * 100
        if len(valid_arrivals) > 0
        else 0
    )

    valid_dwell = df[
        "dwell_time_minutes"
    ].dropna()

    average_dwell = (
        valid_dwell.mean()
        if len(valid_dwell) > 0
        else 0
    )

    high_congestion_windows = (
        (passenger_df["congestion_level"] == "High").sum()
    )

    return {
        "total_trains": total_trains,
        "average_arrival_delay": average_arrival_delay,
        "on_time_percentage": on_time_percentage,
        "average_dwell": average_dwell,
        "high_congestion_windows": high_congestion_windows
    }


# -------------------------------------------------
# COMMON DASHBOARD STYLING
# -------------------------------------------------

def apply_dashboard_style():

    st.markdown(
        """
        <style>

        .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
        }

        [data-testid="stMetric"] {
            background-color: rgba(128,128,128,0.08);
            padding: 18px;
            border-radius: 12px;
            border: 1px solid rgba(128,128,128,0.15);
        }

        [data-testid="stSidebar"] {
            border-right: 1px solid rgba(128,128,128,0.2);
        }

        h1, h2, h3 {
            font-weight: 650;
        }

        </style>
        """,
        unsafe_allow_html=True
    )


# -------------------------------------------------
# FORMAT HELPERS
# -------------------------------------------------

def format_minutes(value):

    if pd.isna(value):
        return "N/A"

    return f"{value:.2f} min"
