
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
# 2. PAGE HEADER
# -------------------------------------------------

st.title("Railway Data Explorer")

st.markdown(
    """
    Explore, search, filter and inspect railway
    operational records stored in the SQLite database.
    """
)

st.caption(
    "Pune Central (Simulated)  |  "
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

st.subheader("Dataset Selection")

col1, col2 = st.columns([2, 1])

with col1:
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


with col2:
    st.markdown("#### Selected Table")
    st.info(f"**{table_name}**")


# -------------------------------------------------
# 5. DATASET OVERVIEW
# -------------------------------------------------

st.divider()

st.subheader("Dataset Overview")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Total Records",
        f"{len(df):,}"
    )

with col2:
    st.metric(
        "Total Columns",
        f"{len(df.columns):,}"
    )

with col3:
    st.metric(
        "Missing Values",
        f"{int(df.isna().sum().sum()):,}"
    )

with col4:
    st.metric(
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

    search_mask = filtered.astype(str).apply(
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

with st.expander("🚉 Platform Filters", expanded=True):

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

    else:
        st.caption("No platform column available in this dataset.")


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

with st.expander("🚆 Train Filters", expanded=False):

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

    else:
        st.caption("No train identifier available in this dataset.")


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

with st.expander("📅 Date Filters", expanded=False):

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

                if len(selected_dates) == 2:
                    start_date, end_date = selected_dates
                elif len(selected_dates) == 1:
                    start_date = end_date = selected_dates[0]
                else:
                    start_date, end_date = min_date, max_date

            else:
                start_date = end_date = selected_dates

            filtered_dates = pd.to_datetime(
                filtered[date_column],
                errors="coerce"
            )

            date_mask = filtered_dates.dt.date.between(
                start_date,
                end_date
            )

            filtered = filtered[date_mask]

        else:
            st.caption("No valid dates available in this dataset.")

    else:
        st.caption("No date column available in this dataset.")


st.divider()


# -------------------------------------------------
# 10. FILTERED RESULTS
# -------------------------------------------------

st.subheader("Filtered Results")

c1, c2, c3 = st.columns(3)

with c1:
    st.metric(
        "Matching Records",
        f"{len(filtered):,}"
    )

with c2:
    st.metric(
        "Filtered Columns",
        f"{len(filtered.columns):,}"
    )

with c3:
    st.metric(
        "Records Removed",
        f"{len(df) - len(filtered):,}"
    )


# -------------------------------------------------
# 11. DATA PREVIEW
# -------------------------------------------------

st.divider()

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
# 12. DATA QUALITY INSPECTION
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

col1, col2 = st.columns([2, 1])

with col1:

    st.caption(
        f"Export {len(filtered):,} filtered records "
        f"from the {table_name} table."
    )

with col2:

    csv_data = filtered.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="📥 Download Filtered CSV",
        data=csv_data,
        file_name=f"railwatch_{table_name}.csv",
        mime="text/csv",
        disabled=filtered.empty,
        use_container_width=True
    )


# -------------------------------------------------
# 14. DATASET INFORMATION
# -------------------------------------------------

with st.expander("View Dataset Information"):

    info_col1, info_col2 = st.columns(2)

    with info_col1:
        st.write("**Database table:**", table_name)
        st.write("**Original records:**", f"{len(df):,}")
        st.write("**Filtered records:**", f"{len(filtered):,}")

    with info_col2:
        st.write("**Total columns:**", len(df.columns))
        st.write("**Database:** SQLite")
        st.write("**Storage location:** database/railway.db")


# -------------------------------------------------
# 15. FOOTER
# -------------------------------------------------

st.divider()

st.caption(
    "🗄️ RAILWATCH | Railway Data Explorer | "
    "Local SQLite Database"
)
