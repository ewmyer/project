import os

import pandas as pd
import requests

API_URL = "https://data.cityofnewyork.us/resource/43nn-pn8j.json"
RAW_FILE = "data/raw_inspections.csv"

# only pull recent inspections, the full dataset goes back years and is huge
START_DATE = "2025-01-01"

COLUMNS = [
    "camis",
    "dba",
    "boro",
    "building",
    "street",
    "zipcode",
    "cuisine_description",
    "inspection_date",
    "critical_flag",
    "score",
    "grade",
    "latitude",
    "longitude",
]


def get_inspections() -> pd.DataFrame:
    params = {
        "$select": ",".join(COLUMNS),
        "$where": f"inspection_date >= '{START_DATE}'",
    }
    response = requests.get(API_URL, params=params, timeout=60)
    return pd.DataFrame(response.json())


if __name__ == "__main__":
    inspections = get_inspections()

    os.makedirs("data", exist_ok=True)
    inspections.to_csv(RAW_FILE, index=False)
    print(f"saved {len(inspections)} rows to {RAW_FILE}")
