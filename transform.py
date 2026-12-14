import pandas as pd

RAW_FILE = "data/raw_inspections.csv"
OUTPUT_FILE = "data/restaurants.csv"

# Z, P and N mean the grade is pending or not given yet, so only keep real letter grades
VALID_GRADES = ["A", "B", "C"]


def load_raw(path: str) -> pd.DataFrame:
    # read these as text, otherwise pandas turns zips into floats like 10001.0
    # and building numbers into ints
    return pd.read_csv(path, dtype={"camis": str, "zipcode": str, "building": str})


def clean_inspections(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["latitude"] = pd.to_numeric(df["latitude"], errors="coerce")
    df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")
    df["score"] = pd.to_numeric(df["score"], errors="coerce")
    df["inspection_date"] = pd.to_datetime(df["inspection_date"], errors="coerce")

    # some restaurants have 0,0 for coordinates which puts them off the coast of Africa
    has_location = (
        df["latitude"].notna()
        & df["longitude"].notna()
        & (df["latitude"] != 0)
        & (df["longitude"] != 0)
    )
    df = df[has_location]
    df = df[df["inspection_date"].notna()]

    # a few rows have boro = "0"
    df = df[df["boro"] != "0"]

    df["name"] = df["dba"].str.strip().str.title()
    df["address"] = (
        df["building"].fillna("").str.strip()
        + " "
        + df["street"].fillna("").str.strip().str.title()
    )
    df["address"] = df["address"].str.strip()
    df["cuisine"] = df["cuisine_description"].fillna("Unknown").str.strip()

    return df


def latest_inspection(df: pd.DataFrame) -> pd.DataFrame:
    # the data has one row per violation, so a single inspection can be many rows.
    # all rows from the same inspection share the score, so keeping the last one is fine
    df = df.sort_values(["camis", "inspection_date"])
    latest = df.drop_duplicates(subset="camis", keep="last")
    keep = [
        "camis",
        "name",
        "address",
        "boro",
        "zipcode",
        "cuisine",
        "latitude",
        "longitude",
        "inspection_date",
        "score",
    ]
    return latest[keep]


def latest_grade(df: pd.DataFrame) -> pd.DataFrame:
    # the newest inspection doesn't always come with a grade (re-inspections pending etc),
    # so look for the most recent real letter grade separately
    graded = df[df["grade"].isin(VALID_GRADES)]
    graded = graded.sort_values(["camis", "inspection_date"])
    graded = graded.drop_duplicates(subset="camis", keep="last")
    return graded[["camis", "grade"]]


def count_critical(df: pd.DataFrame) -> pd.DataFrame:
    critical = df[df["critical_flag"] == "Critical"]
    counts = critical.groupby("camis").size().reset_index(name="critical_violations")
    return counts


def build_restaurants(df: pd.DataFrame) -> pd.DataFrame:
    restaurants = latest_inspection(df)
    restaurants = restaurants.merge(latest_grade(df), on="camis", how="left")
    restaurants = restaurants.merge(count_critical(df), on="camis", how="left")

    # restaurants with no critical violations don't show up in the counts
    restaurants["critical_violations"] = (
        restaurants["critical_violations"].fillna(0).astype(int)
    )
    restaurants["grade"] = restaurants["grade"].fillna("Not graded")
    return restaurants


def score_by_cuisine_and_boro(
    restaurants: pd.DataFrame, min_restaurants: int
) -> pd.DataFrame:
    # small groups make the averages jumpy, so drop cuisines without enough places
    cuisine_counts = restaurants["cuisine"].value_counts()
    common = cuisine_counts[cuisine_counts >= min_restaurants].index
    subset = restaurants[restaurants["cuisine"].isin(common)]

    table = subset.pivot_table(
        index="cuisine", columns="boro", values="score", aggfunc="mean"
    )
    return table.round(1)


# ---- tests (run with: python -m pytest transform.py) ----

def make_sample() -> pd.DataFrame:
    return pd.DataFrame({
        "camis": ["1", "1", "1", "2", "3"],
        "dba": ["JOES PIZZA ", "JOES PIZZA ", "JOES PIZZA ", "TACO SPOT", "NOWHERE CAFE"],
        "boro": ["Manhattan", "Manhattan", "Manhattan", "Queens", "Brooklyn"],
        "building": ["7", "7", "7", "100", "5"],
        "street": ["CARMINE ST", "CARMINE ST", "CARMINE ST", "ROOSEVELT AVE", "MAIN ST"],
        "zipcode": ["10014", "10014", "10014", "11372", "11201"],
        "cuisine_description": ["Pizza", "Pizza", "Pizza", "Mexican", "Coffee/Tea"],
        "inspection_date": ["2025-03-01", "2025-09-15", "2025-09-15", "2025-05-20", "2025-06-01"],
        "critical_flag": ["Critical", "Critical", "Not Critical", "Not Critical", "Critical"],
        "score": ["20", "9", "9", "12", "30"],
        "grade": ["B", None, None, "A", "C"],
        "latitude": ["40.73", "40.73", "40.73", "40.75", "0"],
        "longitude": ["-74.00", "-74.00", "-74.00", "-73.88", "0"],
    })


def test_clean_inspections():
    cleaned = clean_inspections(make_sample())
    # restaurant 3 has 0,0 coordinates and should be dropped
    assert "3" not in cleaned["camis"].values
    assert cleaned["name"].iloc[0] == "Joes Pizza"
    assert cleaned["address"].iloc[0] == "7 Carmine St"
    assert pd.api.types.is_numeric_dtype(cleaned["score"])


def test_latest_inspection():
    latest = latest_inspection(clean_inspections(make_sample()))
    assert len(latest) == 2
    joes = latest[latest["camis"] == "1"].iloc[0]
    assert joes["score"] == 9


def test_latest_grade():
    grades = latest_grade(clean_inspections(make_sample()))
    # joe's newest inspection has no grade, so it should fall back to the B from March
    joes = grades[grades["camis"] == "1"].iloc[0]
    assert joes["grade"] == "B"


def test_build_restaurants():
    restaurants = build_restaurants(clean_inspections(make_sample()))
    joes = restaurants[restaurants["camis"] == "1"].iloc[0]
    tacos = restaurants[restaurants["camis"] == "2"].iloc[0]
    assert joes["critical_violations"] == 2
    assert tacos["critical_violations"] == 0


if __name__ == "__main__":
    try:
        raw = load_raw(RAW_FILE)
    except FileNotFoundError:
        print(f"{RAW_FILE} not found, run extract.py first")
        raise SystemExit(1)

    cleaned = clean_inspections(raw)
    restaurants = build_restaurants(cleaned)
    restaurants.to_csv(OUTPUT_FILE, index=False)

    print(
        f"{len(raw)} raw rows -> {len(cleaned)} after cleaning "
        f"-> {len(restaurants)} restaurants"
    )
    print(f"saved to {OUTPUT_FILE}")
