
import pandas as pd
import numpy as np
from pathlib import Path

from src.data_cleaning import clean_all_data


# -------------------------------------------------
# 1. PROJECT PATHS
# -------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

PROCESSED_DIR = BASE_DIR / "data" / "processed"

PROCESSED_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# -------------------------------------------------
# 2. MERGE SCHEDULES AND EVENTS
# -------------------------------------------------

def merge_train_data(schedule, events):

    print("\nMerging train schedules and events...")

    merged = pd.merge(
        schedule,
        events,
        on="train_id",
        how="left",
        validate="one_to_one",
        suffixes=("_schedule", "_event")
    )

    print("Merged train records:", len(merged))

    return merged


# -------------------------------------------------
# 3. CALCULATE ARRIVAL AND DEPARTURE DELAYS
# -------------------------------------------------

def calculate_delays(df):

    df = df.copy()

    df["arrival_delay_minutes"] = (
        df["actual_arrival"]
        - df["scheduled_arrival"]
    ).dt.total_seconds() / 60

    df["departure_delay_minutes"] = (
        df["actual_departure"]
        - df["scheduled_departure"]
    ).dt.total_seconds() / 60

    # Negative delay means the train arrived/departed early.
    # Preserve negative values in the data.

    df["arrival_delayed"] = (
        df["arrival_delay_minutes"] > 5
    )

    df["departure_delayed"] = (
        df["departure_delay_minutes"] > 5
    )

    df["arrival_on_time"] = (
        df["arrival_delay_minutes"].between(
            -5, 5, inclusive="both"
        )
    )

    df["departure_on_time"] = (
        df["departure_delay_minutes"].between(
            -5, 5, inclusive="both"
        )
    )

    return df


# -------------------------------------------------
# 4. CALCULATE DWELL TIME
# -------------------------------------------------

def calculate_dwell_time(df):

    df = df.copy()

    df["dwell_time_minutes"] = (
        df["actual_departure"]
        - df["actual_arrival"]
    ).dt.total_seconds() / 60

    # Negative dwell time is invalid.
    df["invalid_dwell_time"] = (
        df["dwell_time_minutes"] < 0
    )

    df.loc[
        df["invalid_dwell_time"],
        "dwell_time_minutes"
    ] = np.nan

    return df


# -------------------------------------------------
# 5. RECONCILE PLATFORM ASSIGNMENTS
# -------------------------------------------------


def reconcile_platforms(df):

    df = df.copy()

    # Only compare when both platform values exist
    both_available = (
        df["scheduled_platform"].notna()
        & df["observed_platform"].notna()
    )

    df["platform_mismatch"] = (
        both_available
        & (
            df["scheduled_platform"]
            != df["observed_platform"]
        )
    )

    # Prefer observed platform when available
    df["platform_reconciled"] = (
        df["observed_platform"]
        .fillna(df["scheduled_platform"])
    )

    df["platform_assignment_status"] = np.select(
        [
            df["observed_platform"].isna(),
            df["scheduled_platform"].isna(),
            df["platform_mismatch"]
        ],
        [
            "Observed platform missing",
            "Scheduled platform missing",
            "Platform mismatch"
        ],
        default="Matched"
    )

    return df



# -------------------------------------------------
# 6. INTEGRATE DISRUPTION DATA
# -------------------------------------------------

def integrate_disruptions(df, disruptions):

    df = df.copy()

    disruption_summary = (
        disruptions.groupby("train_id")
        .agg(
            disruption_count=(
                "disruption_id",
                "count"
            ),
            disruption_types=(
                "disruption_type",
                lambda x: ", ".join(
                    sorted(x.dropna().unique())
                )
            ),
            total_disruption_minutes=(
                "duration_minutes",
                "sum"
            )
        )
        .reset_index()
    )

    df = df.merge(
        disruption_summary,
        on="train_id",
        how="left",
        validate="one_to_one"
    )

    df["disruption_count"] = (
        df["disruption_count"].fillna(0).astype(int)
    )

    df["total_disruption_minutes"] = (
        df["total_disruption_minutes"].fillna(0)
    )

    df["disruption_types"] = (
        df["disruption_types"].fillna("None")
    )

    return df


# -------------------------------------------------
# 7. CREATE HOURLY PASSENGER ANALYSIS
# -------------------------------------------------

def create_passenger_analysis(passengers):

    df = passengers.copy()

    df["time_window"] = (
        df["timestamp"].dt.floor("h")
    )

    hourly = (
        df.groupby(
            ["platform", "time_window"],
            as_index=False
        )
        .agg(
            average_passengers=(
                "passenger_count_clean",
                "mean"
            ),
            maximum_passengers=(
                "passenger_count_clean",
                "max"
            ),
            observations=(
                "observation_id",
                "count"
            ),
            missing_observations=(
                "passenger_count_missing",
                "sum"
            )
        )
    )

    # Prototype thresholds; tune with domain evidence
    hourly["congestion_level"] = np.select(
        [
            hourly["average_passengers"] >= 450,
            hourly["average_passengers"] >= 300
        ],
        [
            "High",
            "Moderate"
        ],
        default="Low"
    )

    return hourly


# -------------------------------------------------
# 8. CREATE DATA QUALITY REPORT
# -------------------------------------------------

def create_quality_report(
    schedule,
    events,
    passengers,
    disruptions,
    merged
):

    quality = [

        {
            "dataset": "Train Schedule",
            "total_records": len(schedule),
            "missing_values": int(
                schedule.isna().sum().sum()
            ),
            "duplicate_records": int(
                schedule["train_id"].duplicated().sum()
            )
        },

        {
            "dataset": "Train Events",
            "total_records": len(events),
            "missing_values": int(
                events.isna().sum().sum()
            ),
            "duplicate_records": int(
                events["event_id"].duplicated().sum()
            )
        },

        {
            "dataset": "Passenger Counts",
            "total_records": len(passengers),
            "missing_values": int(
                passengers["passenger_count"].isna().sum()
            ),
            "duplicate_records": int(
                passengers["observation_id"].duplicated().sum()
            )
        },

        {
            "dataset": "Disruptions",
            "total_records": len(disruptions),
            "missing_values": int(
                disruptions.isna().sum().sum()
            ),
            "duplicate_records": int(
                disruptions["disruption_id"].duplicated().sum()
            )
        },

        {
            "dataset": "Merged Train Analysis",
            "total_records": len(merged),
            "missing_values": int(
                merged.isna().sum().sum()
            ),
            "duplicate_records": int(
                merged["train_id"].duplicated().sum()
            )
        }
    ]

    return pd.DataFrame(quality)


# -------------------------------------------------
# 9. MAIN ETL PIPELINE
# -------------------------------------------------

def run_etl_pipeline():

    print("\n" + "=" * 50)
    print("RAILWATCH ETL PIPELINE")
    print("=" * 50)

    # EXTRACT AND TRANSFORM
    datasets = clean_all_data()

    schedule = datasets["schedule"]
    events = datasets["events"]
    passengers = datasets["passengers"]
    disruptions = datasets["disruptions"]

    # INTEGRATE TRAIN DATA
    merged = merge_train_data(
        schedule,
        events
    )

    # CALCULATE OPERATIONAL MEASURES
    merged = calculate_delays(merged)

    merged = calculate_dwell_time(merged)

    merged = reconcile_platforms(merged)

    merged = integrate_disruptions(
        merged,
        disruptions
    )

    # PASSENGER ANALYSIS
    passenger_analysis = create_passenger_analysis(
        passengers
    )

    # DATA QUALITY REPORT
    quality_report = create_quality_report(
        schedule,
        events,
        passengers,
        disruptions,
        merged
    )

    # SAVE FINAL OUTPUTS
    outputs = {
        "train_analysis.csv": merged,
        "passenger_analysis.csv": passenger_analysis,
        "disruption_analysis.csv": disruptions,
        "data_quality_report.csv": quality_report
    }

    for filename, dataframe in outputs.items():

        dataframe.to_csv(
            PROCESSED_DIR / filename,
            index=False
        )

        print(
            f"Saved {filename}: "
            f"{len(dataframe)} records"
        )

    print("\nETL PIPELINE COMPLETED SUCCESSFULLY!")

    return {
        "train_analysis": merged,
        "passenger_analysis": passenger_analysis,
        "disruption_analysis": disruptions,
        "quality_report": quality_report
    }


# -------------------------------------------------
# 10. STANDALONE EXECUTION
# -------------------------------------------------

if __name__ == "__main__":

    run_etl_pipeline()
