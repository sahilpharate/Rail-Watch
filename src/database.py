
import pandas as pd
from pathlib import Path

from sqlalchemy import (
    create_engine,
    text,
    inspect
)


# -------------------------------------------------
# 1. PROJECT CONFIGURATION
# -------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data" / "processed"
DATABASE_DIR = BASE_DIR / "database"

DATABASE_DIR.mkdir(
    parents=True,
    exist_ok=True
)

DATABASE_PATH = DATABASE_DIR / "railway.db"

DATABASE_URL = f"sqlite:///{DATABASE_PATH}"

# Create SQLAlchemy engine
engine = create_engine(
    DATABASE_URL,
    echo=False
)


# -------------------------------------------------
# 2. DEFINE CSV TO DATABASE TABLE MAPPING
# -------------------------------------------------

TABLE_MAPPING = {
    "train_analysis": "train_analysis.csv",

    "trains": "cleaned_schedule.csv",

    "train_events": "cleaned_events.csv",

    "passenger_counts": "cleaned_passengers.csv",

    "passenger_analysis": "passenger_analysis.csv",

    "disruptions": "cleaned_disruptions.csv",

    "data_quality_report": "data_quality_report.csv"
}


# -------------------------------------------------
# 3. CHECK PROCESSED DATA FILES
# -------------------------------------------------

def validate_processed_files():

    missing_files = []

    for filename in TABLE_MAPPING.values():

        filepath = DATA_DIR / filename

        if not filepath.exists():
            missing_files.append(filename)

    if missing_files:

        raise FileNotFoundError(
            "The following processed files are missing:\n"
            + "\n".join(missing_files)
            + "\nRun the ETL pipeline before loading the database."
        )

    print("All processed CSV files found.")


# -------------------------------------------------
# 4. LOAD CSV INTO PANDAS DATAFRAMES
# -------------------------------------------------

def load_processed_data():

    datasets = {}

    for table_name, filename in TABLE_MAPPING.items():

        filepath = DATA_DIR / filename

        datasets[table_name] = pd.read_csv(
            filepath
        )

        print(
            f"Loaded {filename}: "
            f"{len(datasets[table_name])} records"
        )

    return datasets


# -------------------------------------------------
# 5. LOAD DATA INTO SQLITE
# -------------------------------------------------

def load_data_into_database(datasets):

    print("\nLoading records into SQLite...")

    with engine.begin() as connection:

        for table_name, dataframe in datasets.items():

            # Replace previous table contents.
            # This makes repeated imports safe.
            dataframe.to_sql(
                name=table_name,
                con=connection,
                if_exists="replace",
                index=False,
                chunksize=500
            )

            print(
                f"Inserted {len(dataframe)} records "
                f"into {table_name}"
            )


# -------------------------------------------------
# 6. CREATE DATABASE INDEXES
# -------------------------------------------------

def create_database_indexes():

    indexes = [
        """
        CREATE INDEX IF NOT EXISTS idx_trains_train_id
        ON trains(train_id)
        """,

        """
        CREATE INDEX IF NOT EXISTS idx_events_train_id
        ON train_events(train_id)
        """,

        """
        CREATE INDEX IF NOT EXISTS idx_analysis_train_id
        ON train_analysis(train_id)
        """,

        """
        CREATE INDEX IF NOT EXISTS idx_analysis_platform
        ON train_analysis(platform_reconciled)
        """,

        """
        CREATE INDEX IF NOT EXISTS idx_passenger_platform
        ON passenger_counts(platform)
        """,

        """
        CREATE INDEX IF NOT EXISTS idx_passenger_timestamp
        ON passenger_counts(timestamp)
        """,

        """
        CREATE INDEX IF NOT EXISTS idx_disruptions_train_id
        ON disruptions(train_id)
        """
    ]

    with engine.begin() as connection:

        for index_query in indexes:

            connection.execute(
                text(index_query)
            )

    print("Database indexes created.")


# -------------------------------------------------
# 7. GET DATABASE TABLE NAMES
# -------------------------------------------------

def get_table_names():

    inspector = inspect(engine)

    return inspector.get_table_names()


# -------------------------------------------------
# 8. GET TABLE RECORDS
# -------------------------------------------------

def get_table_data(table_name):

    allowed_tables = list(TABLE_MAPPING.keys())

    if table_name not in allowed_tables:

        raise ValueError(
            f"Invalid table name: {table_name}"
        )

    query = text(
        f'SELECT * FROM "{table_name}"'
    )

    with engine.connect() as connection:

        dataframe = pd.read_sql(
            query,
            connection
        )

    return dataframe


# -------------------------------------------------
# 9. EXECUTE CUSTOM SQL QUERIES
# -------------------------------------------------

def execute_query(query, params=None):

    with engine.connect() as connection:

        dataframe = pd.read_sql(
            text(query),
            connection,
            params=params or {}
        )

    return dataframe


# -------------------------------------------------
# 10. DATABASE SUMMARY
# -------------------------------------------------

def get_database_summary():

    summary = []

    inspector = inspect(engine)

    for table_name in inspector.get_table_names():

        query = text(
            f'SELECT COUNT(*) AS total FROM "{table_name}"'
        )

        with engine.connect() as connection:

            count = connection.execute(
                query
            ).scalar_one()

        summary.append({
            "table_name": table_name,
            "total_records": count
        })

    return pd.DataFrame(summary)


# -------------------------------------------------
# 11. MAIN DATABASE INITIALIZATION
# -------------------------------------------------

def initialize_database():

    print("\n" + "=" * 50)
    print("RAILWATCH DATABASE INITIALIZATION")
    print("=" * 50)

    # Check processed files
    validate_processed_files()

    # Load processed CSV files
    datasets = load_processed_data()

    # Import into SQLite
    load_data_into_database(datasets)

    # Create indexes
    create_database_indexes()

    # Display database information
    print("\nDATABASE TABLES")
    print("-" * 50)

    summary = get_database_summary()

    print(summary.to_string(index=False))

    print("\nDatabase location:")
    print(DATABASE_PATH)

    print("\nDATABASE INITIALIZATION COMPLETED!")

    return summary


# -------------------------------------------------
# 12. STANDALONE EXECUTION
# -------------------------------------------------

if __name__ == "__main__":

    initialize_database()
