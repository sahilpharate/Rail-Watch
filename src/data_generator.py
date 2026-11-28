
import pandas as pd
import numpy as np
import random
from pathlib import Path
from datetime import datetime, timedelta

# -------------------------------------------------
# 1. CONFIGURATION
# -------------------------------------------------

random.seed(42)
np.random.seed(42)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

STATION_NAME = "Pune Central (Simulated)"

NUM_TRAINS = 100
NUM_PLATFORMS = 5
NUM_DAYS = 7

START_DATE = datetime.now().date() - timedelta(days=7)

PLATFORMS = ["P1", "P2", "P3", "P4", "P5"]

TRAIN_NAMES = [
    "Deccan Express",
    "Intercity Express",
    "Passenger Express",
    "Superfast Express",
    "Mail Express",
    "Shatabdi Express",
    "Duronto Express",
    "Jan Shatabdi",
    "Special Express",
    "Local Express"
]

# -------------------------------------------------
# 2. HELPER FUNCTIONS
# -------------------------------------------------

def random_time():
    """Generate a random time between 05:00 and 23:00."""

    hour = random.randint(5, 22)
    minute = random.choice([0, 10, 15, 20, 30, 40, 45, 50])

    return timedelta(hours=hour, minutes=minute)


def format_timestamp(dt, index):
    """Generate inconsistent timestamp formats intentionally."""

    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%d-%m-%Y %H:%M",
        "%Y/%m/%d %H:%M",
        "%d/%m/%Y %H:%M:%S"
    ]

    return dt.strftime(formats[index % len(formats)])


def inconsistent_platform(platform, index):
    """Generate different labels for the same platform."""

    variations = [
        platform,
        f"Platform {platform[1:]}",
        f"PF-{platform[1:]}",
        f"platform {platform[1:]}",
        f"PL-{platform[1:]}"
    ]

    return random.choice(variations)


# -------------------------------------------------
# 3. GENERATE TRAIN SCHEDULE DATA
# -------------------------------------------------

print("Generating train schedules...")

schedule_records = []

for i in range(1, NUM_TRAINS + 1):

    train_id = f"TR{i:04d}"
    train_number = str(10000 + i)

    service_date = START_DATE + timedelta(
        days=(i - 1) % NUM_DAYS
    )

    scheduled_arrival = (
        datetime.combine(service_date, datetime.min.time())
        + random_time()
    )

    dwell_duration = timedelta(
        minutes=random.randint(8, 25)
    )

    scheduled_departure = (
        scheduled_arrival + dwell_duration
    )

    platform = random.choice(PLATFORMS)

    schedule_records.append({
        "train_id": train_id,
        "train_number": train_number,
        "train_name": random.choice(TRAIN_NAMES),
        "station": STATION_NAME,
        "service_date": str(service_date),
        "scheduled_arrival": format_timestamp(
            scheduled_arrival, i
        ),
        "scheduled_departure": format_timestamp(
            scheduled_departure, i + 1
        ),
        "scheduled_platform": platform
    })


schedule_df = pd.DataFrame(schedule_records)

schedule_df.to_csv(
    DATA_DIR / "train_schedule.csv",
    index=False
)

print("Train schedule generated:", len(schedule_df))


# -------------------------------------------------
# 4. GENERATE ACTUAL TRAIN EVENTS
# -------------------------------------------------

print("Generating train events...")

event_records = []

for i, row in schedule_df.iterrows():

    scheduled_arrival = pd.to_datetime(
        row["scheduled_arrival"],
        dayfirst=True
    )

    scheduled_departure = pd.to_datetime(
        row["scheduled_departure"],
        dayfirst=True
    )

    # Arrival delay between -5 and 45 minutes
    arrival_delay = random.randint(-5, 45)

    actual_arrival = (
        scheduled_arrival
        + timedelta(minutes=arrival_delay)
    )

    # Actual dwell duration
    actual_dwell = random.randint(7, 45)

    actual_departure = (
        max(actual_arrival, scheduled_departure)
        + timedelta(minutes=random.randint(0, 20))
    )

    # Introduce some longer dwell times
    if random.random() < 0.12:
        actual_departure += timedelta(
            minutes=random.randint(20, 40)
        )

    # Introduce missing timestamps
    if random.random() < 0.04:
        actual_arrival_value = None
    else:
        actual_arrival_value = format_timestamp(
            actual_arrival, i + 2
        )

    if random.random() < 0.04:
        actual_departure_value = None
    else:
        actual_departure_value = format_timestamp(
            actual_departure, i + 3
        )

    # Introduce platform inconsistencies
    observed_platform = inconsistent_platform(
        row["scheduled_platform"], i
    )

    # Occasionally assign a different observed platform
    if random.random() < 0.10:
        observed_platform = inconsistent_platform(
            random.choice(PLATFORMS), i + 1
        )

    event_records.append({
        "event_id": f"EV{i + 1:04d}",
        "train_id": row["train_id"],
        "actual_arrival": actual_arrival_value,
        "actual_departure": actual_departure_value,
        "observed_platform": observed_platform,
        "event_status": "Completed"
    })


events_df = pd.DataFrame(event_records)

# Add intentional duplicate records
duplicates = events_df.sample(
    n=5,
    random_state=42
)

events_df = pd.concat(
    [events_df, duplicates],
    ignore_index=True
)

events_df.to_csv(
    DATA_DIR / "train_events.csv",
    index=False
)

print("Train events generated:", len(events_df))


# -------------------------------------------------
# 5. GENERATE PASSENGER COUNT DATA
# -------------------------------------------------

print("Generating passenger counts...")

passenger_records = []

observation_id = 1

for day in range(NUM_DAYS):

    current_date = START_DATE + timedelta(days=day)

    for platform in PLATFORMS:

        for interval in range(96):

            timestamp = (
                datetime.combine(
                    current_date,
                    datetime.min.time()
                )
                + timedelta(minutes=15 * interval)
            )

            hour = timestamp.hour

            # Base passenger count
            passengers = random.randint(40, 180)

            # Morning rush hour
            if 7 <= hour <= 10:
                passengers += random.randint(100, 250)

            # Evening rush hour
            if 17 <= hour <= 20:
                passengers += random.randint(100, 300)

            # Platform-specific variation
            if platform in ["P2", "P4"]:
                passengers += random.randint(20, 100)

            # Introduce occasional high passenger volume
            if random.random() < 0.05:
                passengers += random.randint(200, 400)

            # Introduce missing passenger counts
            if random.random() < 0.015:
                passengers_value = np.nan
            else:
                passengers_value = passengers

            passenger_records.append({
                "observation_id": f"PC{observation_id:05d}",
                "station": STATION_NAME,
                "platform": inconsistent_platform(
                    platform, observation_id
                ),
                "timestamp": format_timestamp(
                    timestamp, observation_id
                ),
                "passenger_count": passengers_value
            })

            observation_id += 1


passenger_df = pd.DataFrame(passenger_records)

passenger_df.to_csv(
    DATA_DIR / "passenger_counts.csv",
    index=False
)

print(
    "Passenger observations generated:",
    len(passenger_df)
)


# -------------------------------------------------
# 6. GENERATE DISRUPTION REPORTS
# -------------------------------------------------

print("Generating disruption reports...")

disruption_types = [
    "Signal Failure",
    "Technical Issue",
    "Track Maintenance",
    "Weather Delay",
    "Late Incoming Train",
    "Platform Change",
    "Operational Delay"
]

disruption_records = []

for i in range(1, 16):

    train = schedule_df.sample(
        n=1,
        random_state=i
    ).iloc[0]

    service_date = datetime.strptime(
        train["service_date"],
        "%Y-%m-%d"
    ).date()

    disruption_time = (
        datetime.combine(
            service_date,
            datetime.min.time()
        )
        + random_time()
    )

    disruption_records.append({
        "disruption_id": f"DR{i:03d}",
        "train_id": train["train_id"],
        "platform": inconsistent_platform(
            train["scheduled_platform"], i
        ),
        "disruption_type": random.choice(
            disruption_types
        ),
        "timestamp": format_timestamp(
            disruption_time, i + 2
        ),
        "duration_minutes": random.randint(5, 60),
        "description": "Simulated railway operational disruption"
    })


disruptions_df = pd.DataFrame(disruption_records)

disruptions_df.to_csv(
    DATA_DIR / "disruptions.csv",
    index=False
)

print("Disruptions generated:", len(disruptions_df))


# -------------------------------------------------
# 7. FINAL SUMMARY
# -------------------------------------------------

print("\n" + "=" * 50)
print("RAILWATCH DATA GENERATION COMPLETED")
print("=" * 50)

print(f"Station: {STATION_NAME}")
print(f"Operational Days: {NUM_DAYS}")
print(f"Trains: {len(schedule_df)}")
print(f"Train Events: {len(events_df)}")
print(f"Passenger Observations: {len(passenger_df)}")
print(f"Disruption Reports: {len(disruptions_df)}")

print("\nGenerated Files:")

for file in DATA_DIR.glob("*.csv"):
    print(f"- {file.name}")

print("\nAll datasets saved successfully!")
