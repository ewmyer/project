import pandas as pd

RAW_FILE = "data/raw_inspections.csv"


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


if __name__ == "__main__":
    try:
        raw = load_raw(RAW_FILE)
    except FileNotFoundError:
        print(f"{RAW_FILE} not found, run extract.py first")
        raise SystemExit(1)

    cleaned = clean_inspections(raw)
    print(f"{len(raw)} raw rows -> {len(cleaned)} after cleaning")
