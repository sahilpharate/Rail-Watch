
import streamlit as st
import pandas as pd

from src.database import get_table_data
from src.dashboard_utils import apply_dashboard_style


# -------------------------------------------------
# 1. PAGE CONFIGURATION
# -------------------------------------------------

st.set_page_config(
    page_title="Data Explorer | RAILWATCH",
    page_icon="🗄️",
    layout="wide"
)

apply_dashboard_style()


# -------------------------------------------------
# 2. PAGE HEADER
# -------------------------------------------------

st.title("Railway Data Explorer")

st.markdown(
    "Explore, search, filter and inspect railway "
    "operational records stored in the SQLite database."
)

st.caption(
    "Station: Pune Central (Simulated) | "
    "Source: Local SQLite Database"
)

st.divider()


# -------------------------------------------------
# 3. AVAILABLE DATABASE TABLES
# -------------------------------------------------

TABLES = {
    "Train Analysis": "train_analysis",
    "Train Schedules": "trains",
    "Train Events": "train_events",
    "Passenger Counts": "passenger_counts",
    "Passenger Analysis": "passenger_analysis",
    "Disruption Reports": "disruptions",
    "Data Quality Report": "data_quality_report"
}


# -------------------------------------------------
# 4. LOAD SELECTED DATASET
# -------------------------------------------------

st.subheader("Select Dataset")

selected_dataset = st.selectbox(
    "Choose a database table",
    list(TABLES.keys())
)

table_name = TABLES[selected_dataset]


@st.cache_data
def load_dataset(name):

    return get_table_data(name)


try:

    df = load_dataset(table_name).copy()

except Exception as error:

    st.error(f"Unable to retrieve database records: {error}")
    st.stop()


# -------------------------------------------------
# 5. DATASET INFORMATION
# -------------------------------------------------

st.subheader("Dataset Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Records",
    f"{len(df):,}"
)

col2.metric(
    "Total Columns",
    len(df.columns)
)

col3.metric(
    "Missing Values",
    f"{int(df.isna().sum().sum()):,}"
)

col4.metric(
    "Duplicate Rows",
    f"{int(df.duplicated().sum()):,}"
)


st.divider()


# -------------------------------------------------
# 6. SEARCH AND FILTERS
# -------------------------------------------------

st.subheader("Search and Filter Records")

search_query = st.text_input(
    "Search across all columns",
    placeholder="Enter train ID, platform, disruption type..."
)

filtered = df.copy()


# Global search
if search_query.strip():

    search_mask = filtered.astype(
        str
    ).apply(
        lambda column: column.str.contains(
            search_query.strip(),
            case=False,
            na=False,
            regex=False
        )
    ).any(axis=1)

    filtered = filtered[search_mask]


# -------------------------------------------------
# 7. PLATFORM FILTER
# -------------------------------------------------

platform_columns = [
    "platform",
    "observed_platform",
    "scheduled_platform",
    "platform_reconciled"
]

available_platform_columns = [
    col for col in platform_columns
    if col in filtered.columns
]

if available_platform_columns:

    platform_column = st.selectbox(
        "Platform filter field",
        available_platform_columns
    )

    platform_options = sorted(
        filtered[platform_column]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    selected_platforms = st.multiselect(
        "Select platforms",
        platform_options
    )

    if selected_platforms:

        filtered = filtered[
            filtered[platform_column].astype(str)
            .isin(selected_platforms)
        ]


# -------------------------------------------------
# 8. TRAIN FILTER
# -------------------------------------------------

train_columns = [
    "train_id",
    "train_number"
]

available_train_columns = [
    col for col in train_columns
    if col in filtered.columns
]

if available_train_columns:

    train_column = st.selectbox(
        "Train search field",
        available_train_columns
    )

    train_options = sorted(
        filtered[train_column]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    selected_trains = st.multiselect(
        "Select trains",
        train_options
    )

    if selected_trains:

        filtered = filtered[
            filtered[train_column].astype(str)
            .isin(selected_trains)
        ]


# -------------------------------------------------
# 9. DATE FILTER
# -------------------------------------------------

date_columns = [
    "timestamp",
    "time_window",
    "scheduled_arrival",
    "scheduled_departure",
    "actual_arrival",
    "actual_departure"
]

available_date_columns = [
    col for col in date_columns
    if col in filtered.columns
]


if available_date_columns:

    date_column = st.selectbox(
        "Date filter field",
        available_date_columns
    )

    date_values = pd.to_datetime(
        filtered[date_column],
        errors="coerce"
    )

    valid_dates = date_values.dropna()

    if not valid_dates.empty:

        min_date = valid_dates.min().date()
        max_date = valid_dates.max().date()

        selected_dates = st.date_input(
            "Select date range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
            key=f"date_filter_{table_name}"
        )

        if isinstance(selected_dates, (tuple, list)):

            start_date = selected_dates[0]

            end_date = (
                selected_dates[-1]
                if len(selected_dates) == 2
                else selected_dates[0]
            )

        else:

            start_date = selected_dates
            end_date = selected_dates

        filtered_dates = pd.to_datetime(
            filtered[date_column],
            errors="coerce"
        )

        date_mask = (
            filtered_dates.dt.date.between(
                start_date,
                end_date
            )
        )

        filtered = filtered[date_mask]


st.divider()


# -------------------------------------------------
# 10. FILTERED RECORD STATISTICS
# -------------------------------------------------

st.subheader("Filtered Results")

c1, c2, c3 = st.columns(3)

c1.metric(
    "Matching Records",
    f"{len(filtered):,}"
)

c2.metric(
    "Filtered Columns",
    len(filtered.columns)
)

c3.metric(
    "Records Removed",
    f"{len(df) - len(filtered):,}"
)


# -------------------------------------------------
# 11. DATA PREVIEW
# -------------------------------------------------

st.subheader(f"{selected_dataset} Records")

st.caption(
    f"Displaying {len(filtered):,} matching records "
    f"from the {table_name} table."
)


if not filtered.empty:

    st.dataframe(
        filtered,
        use_container_width=True,
        hide_index=True,
        height=450
    )

else:

    st.warning(
        "No records match your selected filters."
    )


# -------------------------------------------------
# 12. DATA QUALITY INFORMATION
# -------------------------------------------------

st.divider()

st.subheader("Data Quality Inspection")

quality_data = pd.DataFrame({

    "Column": df.columns,

    "Data Type": [
        str(df[column].dtype)
        for column in df.columns
    ],

    "Missing Values": [
        int(df[column].isna().sum())
        for column in df.columns
    ],

    "Missing Percentage": [
        round(
            df[column].isna().mean() * 100,
            2
        )
        for column in df.columns
    ],

    "Unique Values": [
        int(df[column].nunique())
        for column in df.columns
    ]

})

st.dataframe(
    quality_data,
    use_container_width=True,
    hide_index=True
)


# -------------------------------------------------
# 13. DOWNLOAD FILTERED DATA
# -------------------------------------------------

st.divider()

st.subheader("Export Records")

csv_data = filtered.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    label="Download Filtered Records CSV",
    data=csv_data,
    file_name=f"railwatch_{table_name}.csv",
    mime="text/csv",
    disabled=filtered.empty
)


# -------------------------------------------------
# 14. DATASET INFORMATION
# -------------------------------------------------

with st.expander("View dataset information"):

    st.write("**Database table:**", table_name)

    st.write("**Original records:**", len(df))

    st.write("**Filtered records:**", len(filtered))

    st.write("**Total columns:**", len(df.columns))

    st.write("**Database:** SQLite (railway.db)")

    st.write(
        "**Storage location:** database/railway.db"
    )


# -------------------------------------------------
# 15. FOOTER
# -------------------------------------------------

st.divider()

st.caption(
    "RAILWATCH | Railway Data Explorer | "
    "Local SQLite Database"
)
