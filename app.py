import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from transform import score_by_cuisine_and_boro

DATA_FILE = "data/restaurants.csv"

# folium gets really slow with thousands of markers
MAX_PINS = 500

# cuisines with only a handful of restaurants give misleading averages
MIN_RESTAURANTS = 30
TOP_N = 10

GRADE_COLORS = {"A": "green", "B": "orange", "C": "red"}


@st.cache_data
def load_restaurants(path: str) -> pd.DataFrame:
    return pd.read_csv(
        path,
        dtype={"camis": str, "zipcode": str},
        parse_dates=["inspection_date"],
    )


def cuisine_averages(df: pd.DataFrame) -> pd.Series:
    counts = df["cuisine"].value_counts()
    common = counts[counts >= MIN_RESTAURANTS].index
    averages = df[df["cuisine"].isin(common)].groupby("cuisine")["score"].mean()
    return averages.sort_values().round(1)


def make_map(df: pd.DataFrame) -> folium.Map:
    center = (df["latitude"].mean(), df["longitude"].mean())
    restaurant_map = folium.Map(location=center, zoom_start=14)

    for _, row in df.iterrows():
        color = GRADE_COLORS.get(row["grade"], "gray")
        popup = (
            f"<b>{row['name']}</b><br>{row['address']}<br>"
            f"Grade: {row['grade']}<br>Score: {row['score']}<br>"
            f"Critical violations: {row['critical_violations']}"
        )
        folium.Marker(
            (row["latitude"], row["longitude"]),
            popup=popup,
            tooltip=row["name"],
            icon=folium.Icon(color=color),
        ).add_to(restaurant_map)

    return restaurant_map


st.title("NYC Restaurant Health Grades")
st.caption(
    "Data from NYC DOHMH restaurant inspections. Inspection scores are violation points, "
    "so a lower score is better (0-13 is an A)."
)

try:
    restaurants = load_restaurants(DATA_FILE)
except FileNotFoundError:
    st.error(f"Couldn't find {DATA_FILE}. Run extract.py and then transform.py first.")
    st.stop()

# filters
boro_options = ["All"] + sorted(restaurants["boro"].unique())
boro = st.sidebar.selectbox("Borough", boro_options)

cuisine_options = ["All"] + sorted(restaurants["cuisine"].unique())
cuisine = st.sidebar.selectbox("Cuisine", cuisine_options)

zip_code = st.sidebar.text_input("ZIP code (optional)").strip()

filtered = restaurants
if boro != "All":
    filtered = filtered[filtered["boro"] == boro]
if cuisine != "All":
    filtered = filtered[filtered["cuisine"] == cuisine]
if zip_code:
    filtered = filtered[filtered["zipcode"] == zip_code]

if filtered.empty:
    st.warning("No restaurants match those filters.")
    st.stop()

# summary numbers
percent_a = (filtered["grade"] == "A").mean() * 100
col1, col2, col3 = st.columns(3)
col1.metric("Restaurants", f"{len(filtered):,}")
col2.metric("Graded A", f"{percent_a:.0f}%")
col3.metric("Average score", f"{filtered['score'].mean():.1f}")

# cuisine rankings use the borough filter but ignore the cuisine/zip filters,
# otherwise there's nothing to compare
st.subheader("Cuisines by average inspection score")
by_boro = restaurants if boro == "All" else restaurants[restaurants["boro"] == boro]
averages = cuisine_averages(by_boro)

if averages.empty:
    st.write("Not enough restaurants to compare cuisines here.")
else:
    left, right = st.columns(2)
    left.write("Best (lowest scores)")
    left.bar_chart(averages.head(TOP_N))
    right.write("Worst (highest scores)")
    right.bar_chart(averages.tail(TOP_N))

with st.expander("Average score by cuisine and borough"):
    st.dataframe(score_by_cuisine_and_boro(restaurants, MIN_RESTAURANTS))

# map
st.subheader("Map")
if len(filtered) > MAX_PINS:
    st.info(
        f"{len(filtered):,} restaurants match. Narrow it down to {MAX_PINS} or fewer "
        "(pick a cuisine or enter a ZIP code) to see the map."
    )
else:
    # returned_objects=[] stops the app from rerunning every time you pan the map
    st_folium(
        make_map(filtered),
        returned_objects=[],
        use_container_width=True,
    )

st.subheader("Most critical violations")
worst = filtered.sort_values("critical_violations", ascending=False).head(TOP_N)
st.dataframe(
    worst[["name", "address", "cuisine", "grade", "score", "critical_violations"]],
    hide_index=True,
)
