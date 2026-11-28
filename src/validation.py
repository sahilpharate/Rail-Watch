
import pandas as pd

from src.database import (
    get_table_names,
    get_table_data,
    get_database_summary
)


# -------------------------------------------------
# 1. VALIDATION CONFIGURATION
# -------------------------------------------------

EXPECTED_TABLES = [
    "trains",
    "train_events",
    "passenger_counts",
    "passenger_analysis",
    "disruptions",
    "train_analysis",
    "data_quality_report"
]

passed = 0
failed = 0


def check(name, condition, details=""):

    global passed, failed

    if condition:

        passed += 1

        print(f"[PASS] {name}")

    else:

        failed += 1

        print(f"[FAIL] {name}")

    if details:
        print(f"       {details}")


# -------------------------------------------------
# 2. DATABASE TABLE VALIDATION
# -------------------------------------------------

def validate_database():

    print("\nDATABASE VALIDATION")
    print("=" * 50)

    tables = get_table_names()

    for table in EXPECTED_TABLES:

        check(
            f"Table exists: {table}",
            table in tables
        )

    summary = get_database_summary()

    check(
        "All seven expected tables available",
        all(table in tables for table in EXPECTED_TABLES)
    )

    print("\nDATABASE RECORD COUNTS")

    print(summary.to_string(index=False))

    for table in EXPECTED_TABLES:

        if table in tables:

            count = summary.loc[
                summary["table_name"] == table,
                "total_records"
            ].iloc[0]

            check(
                f"{table} contains records",
                count > 0,
                f"Records: {count}"
            )


# -------------------------------------------------
# 3. TRAIN DATA VALIDATION
# -------------------------------------------------

def validate_train_data():

    print("\nTRAIN DATA VALIDATION")
    print("=" * 50)

    df = get_table_data("train_analysis")

    check(
        "Train analysis contains records",
        not df.empty
    )

    required_columns = [
        "train_id",
        "scheduled_arrival",
        "actual_arrival",
        "scheduled_departure",
        "actual_departure",
        "arrival_delay_minutes",
        "departure_delay_minutes",
        "dwell_time_minutes",
        "platform_reconciled"
    ]

    for column in required_columns:

        check(
            f"Required column: {column}",
            column in df.columns
        )

    if df.empty:
        return

    check(
        "Train IDs are unique",
        not df["train_id"].duplicated().any()
    )

    check(
        "Platform labels are standardized",
        df["platform_reconciled"]
        .dropna()
        .astype(str)
        .str.match(r"^P\d+$")
        .all()
    )

    # Validate arrival delay calculations
    expected_arrival = (
        pd.to_datetime(
            df["actual_arrival"],
            errors="coerce"
        )
        -
        pd.to_datetime(
            df["scheduled_arrival"],
            errors="coerce"
        )
    ).dt.total_seconds() / 60

    actual_arrival = pd.to_numeric(
        df["arrival_delay_minutes"],
        errors="coerce"
    )

    arrival_match = (
        expected_arrival.isna()
        == actual_arrival.isna()
    ) & (
        (expected_arrival - actual_arrival)
        .abs()
        .fillna(0)
        < 0.01
    )

    check(
        "Arrival delay calculations are correct",
        arrival_match.all()
    )

    # Validate dwell calculations
    expected_dwell = (
        pd.to_datetime(
            df["actual_departure"],
            errors="coerce"
        )
        -
        pd.to_datetime(
            df["actual_arrival"],
            errors="coerce"
        )
    ).dt.total_seconds() / 60

    actual_dwell = pd.to_numeric(
        df["dwell_time_minutes"],
        errors="coerce"
    )

    valid_expected = (
        expected_dwell.isna()
        | (expected_dwell >= 0)
    )

    valid_dwell = (
        valid_expected
        & (
            expected_dwell.isna()
            == actual_dwell.isna()
        )
        & (
            (expected_dwell - actual_dwell)
            .abs()
            .fillna(0)
            < 0.01
        )
    )

    check(
        "Dwell time calculations are correct",
        valid_dwell.all()
    )


# -------------------------------------------------
# 4. PASSENGER DATA VALIDATION
# -------------------------------------------------

def validate_passenger_data():

    print("\nPASSENGER DATA VALIDATION")
    print("=" * 50)

    df = get_table_data("passenger_counts")

    check(
        "Passenger records available",
        not df.empty
    )

    if df.empty:
        return

    counts = pd.to_numeric(
        df["passenger_count_clean"],
        errors="coerce"
    )

    check(
        "Passenger counts are non-negative",
        counts.dropna().ge(0).all()
    )

    check(
        "Passenger platform labels standardized",
        df["platform"]
        .dropna()
        .astype(str)
        .str.match(r"^P\d+$")
        .all()
    )

    check(
        "Passenger timestamps valid",
        pd.to_datetime(
            df["timestamp"],
            errors="coerce"
        ).notna().all()
    )


# -------------------------------------------------
# 5. CONGESTION DATA VALIDATION
# -------------------------------------------------

def validate_congestion_data():

    print("\nCONGESTION VALIDATION")
    print("=" * 50)

    df = get_table_data("passenger_analysis")

    check(
        "Passenger analysis records available",
        not df.empty
    )

    if df.empty:
        return

    valid_levels = [
        "Low",
        "Moderate",
        "High"
    ]

    check(
        "Congestion levels are valid",
        df["congestion_level"]
        .dropna()
        .isin(valid_levels)
        .all()
    )

    check(
        "Average passenger values non-negative",
        pd.to_numeric(
            df["average_passengers"],
            errors="coerce"
        ).dropna().ge(0).all()
    )


# -------------------------------------------------
# 6. DISRUPTION VALIDATION
# -------------------------------------------------

def validate_disruptions():

    print("\nDISRUPTION VALIDATION")
    print("=" * 50)

    df = get_table_data("disruptions")

    check(
        "Disruption records available",
        not df.empty
    )

    if df.empty:
        return

    check(
        "Disruption IDs are unique",
        not df["disruption_id"].duplicated().any()
    )


# -------------------------------------------------
# 7. RUN ALL VALIDATION TESTS
# -------------------------------------------------

def run_all_tests():

    global passed, failed

    print("\n")
    print("=" * 55)
    print("RAILWATCH - FINAL VALIDATION")
    print("=" * 55)

    validate_database()

    validate_train_data()

    validate_passenger_data()

    validate_congestion_data()

    validate_disruptions()

    print("\n")
    print("=" * 55)
    print("VALIDATION SUMMARY")
    print("=" * 55)

    print(f"Tests Passed: {passed}")
    print(f"Tests Failed: {failed}")
    print(f"Total Tests: {passed + failed}")

    if failed == 0:

        print("\nALL VALIDATION TESTS PASSED!")

    else:

        print("\nSOME TESTS NEED ATTENTION.")

    return failed == 0


if __name__ == "__main__":

    run_all_tests()
