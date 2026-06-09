import io
import urllib.error
import urllib.request

import altair as alt
import pandas as pd
import streamlit as st

st.title("Berkeley Earth Temperature Data")
st.write(
    "This app imports global temperature data from Berkeley Earth and plots yearly averages. "
    "If the fetch fails, a built-in sample dataset is shown instead."
)

DATA_URL = "https://berkeleyearth.lbl.gov/auto/Global/Land_and_Ocean_summary.txt"

import math

try:
    cache_decorator = st.cache_data
except AttributeError:
    cache_decorator = st.cache


def generate_sample_data() -> str:
    lines = ["% Sample Berkeley Earth format"]
    for year in range(1970, 2021):
        for month in range(1, 13):
            month_decimal = year + (month - 0.5) / 12.0
            temperature = 13.0 + (year - 1970) * 0.04 + 0.5 * math.sin((month - 1) / 12.0 * 2 * math.pi)
            lines.append(
                f"{year} {month} {month_decimal:.4f} {temperature:.2f} 0.00 0.10"
            )
    return "\n".join(lines)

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
        raw_text = generate_sample_data()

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

    chart = alt.Chart(df).mark_line(point=True).encode(
        x=alt.X(
            "Date:T",
            title="Year",
            axis=alt.Axis(format="%Y", tickMinStep=1),
        ),
        y=alt.Y("Monthly_Mean:Q", title="Temperature (°C)"),
        tooltip=["Year", "Month", "Monthly_Mean"],
    ).properties(width=700, height=400)

    st.altair_chart(chart, use_container_width=True)

    if st.checkbox("Show raw data sample"):
        st.dataframe(df.head(50))
except Exception as error:
    st.error(f"Could not load Berkeley Earth data: {error}")
