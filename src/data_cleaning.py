
import pandas as pd
import numpy as np
import re
from pathlib import Path

# -------------------------------------------------
# 1. PROJECT PATHS
# -------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
PROCESSED_DIR = DATA_DIR / "processed"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


# -------------------------------------------------
# 2. STANDARDIZE PLATFORM LABELS
# -------------------------------------------------

def standardize_platform(value):

    if pd.isna(value):
        return np.nan

    value = str(value).strip().upper()

    # Match P1, PF-1, PL-1, PLATFORM 1, etc.
    match = re.search(
        r"(?:PLATFORM|PF|PL|P)\s*[-_]?\s*(\d+)",
        value
    )

    if match:
        return f"P{int(match.group(1))}"

    return np.nan


# -------------------------------------------------
# 3. STANDARDIZE TRAIN IDS
# -------------------------------------------------

def standardize_train_id(series):

    return (
        series.astype("string")
        .str.strip()
        .str.upper()
    )


# -------------------------------------------------
# 4. CONVERT INCONSISTENT TIMESTAMPS
# -------------------------------------------------

def standardize_datetime(series):

    return pd.to_datetime(
        series,
        format="mixed",
        errors="coerce",
        dayfirst=True
    )


# -------------------------------------------------
# 5. LOAD RAW DATASETS
# -------------------------------------------------

def load_raw_data():

    files = {
        "schedule": "train_schedule.csv",
        "events": "train_events.csv",
        "passengers": "passenger_counts.csv",
        "disruptions": "disruptions.csv"
    }

    datasets = {}

    for key, filename in files.items():

        filepath = DATA_DIR / filename

        if not filepath.exists():
            raise FileNotFoundError(
                f"Missing dataset: {filepath}"
            )

        datasets[key] = pd.read_csv(filepath)

        print(
            f"Loaded {filename}: "
            f"{len(datasets[key])} records"
        )

    return datasets


# -------------------------------------------------
# 6. CLEAN TRAIN SCHEDULE
# -------------------------------------------------

def clean_schedule(df):

    df = df.copy()

    df["train_id"] = standardize_train_id(
        df["train_id"]
    )

    df["scheduled_arrival"] = standardize_datetime(
        df["scheduled_arrival"]
    )

    df["scheduled_departure"] = standardize_datetime(
        df["scheduled_departure"]
    )

    df["scheduled_platform"] = df[
        "scheduled_platform"
    ].apply(standardize_platform)

    df["service_date"] = pd.to_datetime(
        df["service_date"],
        errors="coerce"
    ).dt.date

    df = df.drop_duplicates(
        subset=["train_id"],
        keep="first"
    )

    df["schedule_valid"] = (
        df["train_id"].notna()
        & df["scheduled_arrival"].notna()
        & df["scheduled_departure"].notna()
        & df["scheduled_platform"].notna()
    )

    return df


# -------------------------------------------------
# 7. CLEAN TRAIN EVENTS
# -------------------------------------------------

def clean_events(df):

    df = df.copy()

    df["train_id"] = standardize_train_id(
        df["train_id"]
    )

    df["actual_arrival"] = standardize_datetime(
        df["actual_arrival"]
    )

    df["actual_departure"] = standardize_datetime(
        df["actual_departure"]
    )

    df["observed_platform"] = df[
        "observed_platform"
    ].apply(standardize_platform)

    original_count = len(df)

    # Remove duplicate event IDs
    df = df.drop_duplicates(
        subset=["event_id"],
        keep="first"
    )

    removed = original_count - len(df)

    print(f"Duplicate events removed: {removed}")

    df["missing_arrival"] = (
        df["actual_arrival"].isna()
    )

    df["missing_departure"] = (
        df["actual_departure"].isna()
    )

    df["event_valid"] = (
        df["train_id"].notna()
        & df["observed_platform"].notna()
    )

    return df


# -------------------------------------------------
# 8. CLEAN PASSENGER COUNTS
# -------------------------------------------------

def clean_passengers(df):

    df = df.copy()

    df["platform"] = df["platform"].apply(
        standardize_platform
    )

    df["timestamp"] = standardize_datetime(
        df["timestamp"]
    )

    df["passenger_count"] = pd.to_numeric(
        df["passenger_count"],
        errors="coerce"
    )

    # Identify missing passenger values
    df["passenger_count_missing"] = (
        df["passenger_count"].isna()
    )

    # Remove invalid negative counts
    df.loc[
        df["passenger_count"] < 0,
        "passenger_count"
    ] = np.nan

    df["passenger_count_missing"] = (
        df["passenger_count"].isna()
    )

    # Impute missing counts using platform median
    platform_medians = df.groupby(
        "platform"
    )["passenger_count"].transform("median")

    global_median = df[
        "passenger_count"
    ].median()

    df["passenger_count_clean"] = (
        df["passenger_count"]
        .fillna(platform_medians)
        .fillna(global_median)
    )

    return df


# -------------------------------------------------
# 9. CLEAN DISRUPTION REPORTS
# -------------------------------------------------

def clean_disruptions(df):

    df = df.copy()

    df["train_id"] = standardize_train_id(
        df["train_id"]
    )

    df["platform"] = df["platform"].apply(
        standardize_platform
    )

    df["timestamp"] = standardize_datetime(
        df["timestamp"]
    )

    df["duration_minutes"] = pd.to_numeric(
        df["duration_minutes"],
        errors="coerce"
    )

    df = df.drop_duplicates(
        subset=["disruption_id"],
        keep="first"
    )

    return df


# -------------------------------------------------
# 10. MAIN CLEANING PIPELINE
# -------------------------------------------------

def clean_all_data():

    print("\nStarting data cleaning...\n")

    datasets = load_raw_data()

    schedule = clean_schedule(
        datasets["schedule"]
    )

    events = clean_events(
        datasets["events"]
    )

    passengers = clean_passengers(
        datasets["passengers"]
    )

    disruptions = clean_disruptions(
        datasets["disruptions"]
    )

    cleaned = {
        "schedule": schedule,
        "events": events,
        "passengers": passengers,
        "disruptions": disruptions
    }

    # Save cleaned CSV files
    output_files = {
        "schedule": "cleaned_schedule.csv",
        "events": "cleaned_events.csv",
        "passengers": "cleaned_passengers.csv",
        "disruptions": "cleaned_disruptions.csv"
    }

    for key, filename in output_files.items():

        filepath = PROCESSED_DIR / filename

        cleaned[key].to_csv(
            filepath,
            index=False
        )

        print(
            f"Saved: {filename} "
            f"({len(cleaned[key])} records)"
        )

    print("\nData cleaning completed!")

    return cleaned


# -------------------------------------------------
# 11. ALLOW STANDALONE EXECUTION
# -------------------------------------------------

if __name__ == "__main__":

    clean_all_data()
