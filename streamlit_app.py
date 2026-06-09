import io
import urllib.error
import urllib.request

import pandas as pd
import streamlit as st

st.title("Berkeley Earth Temperature Data")
st.write(
    "This app imports global temperature data from Berkeley Earth and plots it on a time-based x-axis. "
    "If the fetch fails, a built-in sample dataset is shown instead."
)

DATA_URL = "https://berkeleyearth.lbl.gov/auto/Global/Land_and_Ocean_summary.txt"

SAMPLE_DATA = """% Sample Berkeley Earth format
1970 1 1970.0417 0.12 0.05 0.09
1970 2 1970.1250 0.10 0.03 0.09
1970 3 1970.2083 0.09 0.02 0.08
1970 4 1970.2917 0.08 0.01 0.08
1970 5 1970.3750 0.11 0.04 0.09
1970 6 1970.4583 0.14 0.07 0.10
1970 7 1970.5417 0.16 0.09 0.10
1970 8 1970.6250 0.15 0.08 0.10
1970 9 1970.7083 0.13 0.06 0.09
1970 10 1970.7917 0.11 0.04 0.09
1970 11 1970.8750 0.09 0.02 0.08
1970 12 1970.9583 0.10 0.03 0.08
"""

try:
    cache_decorator = st.cache_data
except AttributeError:
    cache_decorator = st.cache

@cache_decorator
def load_berkeley_earth(url: str) -> pd.DataFrame:
    try:
        with urllib.request.urlopen(url, timeout=20) as response:
            raw_text = response.read().decode("utf-8")
        st.sidebar.success("Loaded Berkeley Earth data from the official source.")
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as error:
        st.sidebar.warning(
            "Could not load remote Berkeley Earth data. Using built-in sample data instead."
        )
        raw_text = SAMPLE_DATA

    lines = [line for line in raw_text.splitlines() if line and not line.startswith("%")]
    if not lines:
        raise ValueError("No data found in Berkeley Earth file.")

    df = pd.read_csv(
        io.StringIO("\n".join(lines)),
        sep=r"\s+",
        engine="python",
        header=None,
    )
    if df.shape[1] >= 6:
        df = df.iloc[:, :6]
        df.columns = [
            "Year",
            "Month",
            "Month_decimal",
            "Monthly_Mean",
            "Monthly_Anomaly",
            "Uncertainty",
        ]
    elif df.shape[1] == 4:
        df.columns = ["Year", "Month", "Month_decimal", "Monthly_Mean"]
    else:
        raise ValueError("Unexpected Berkeley Earth file format.")

    df["Date"] = pd.to_datetime(
        df["Year"].astype(int).astype(str)
        + "-"
        + df["Month"].astype(int).astype(str).str.zfill(2)
        + "-01"
    )
    return df

st.header("Global Land + Ocean Temperature")

try:
    df = load_berkeley_earth(DATA_URL)
    year_data = (
        df.groupby("Year", as_index=False)["Monthly_Mean"]
        .mean()
        .rename(columns={"Monthly_Mean": "Average_Temperature"})
    )
    year_data = year_data.set_index("Year")

    st.line_chart(year_data)

    if st.checkbox("Show raw data sample"):
        st.dataframe(df.head(50))
except Exception as error:
    st.error(f"Could not load Berkeley Earth data: {error}")
