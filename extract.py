import os

import pandas as pd
import requests

API_URL = "https://data.cityofnewyork.us/resource/43nn-pn8j.json"
RAW_FILE = "data/raw_inspections.csv"

# only pull recent inspections, the full dataset goes back years and is huge
START_DATE = "2025-01-01"

# socrata only returns 1000 rows unless you ask for more, so page through it
PAGE_SIZE = 50000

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


def get_page(offset: int) -> list:
    params = {
        "$select": ",".join(COLUMNS),
        "$where": f"inspection_date >= '{START_DATE}'",
        "$order": ":id",
        "$limit": PAGE_SIZE,
        "$offset": offset,
    }

    # app token is optional, it just raises the rate limit. keep it out of the code
    headers = {}
    token = os.getenv("SOCRATA_APP_TOKEN")
    if token:
        headers["X-App-Token"] = token

    response = requests.get(API_URL, params=params, headers=headers, timeout=60)
    response.raise_for_status()
    return response.json()


def get_inspections() -> pd.DataFrame:
    rows = []
    offset = 0
    while True:
        page = get_page(offset)
        rows.extend(page)
        print(f"got {len(page)} rows (total {len(rows)})")

        # a short page means we hit the end
        if len(page) < PAGE_SIZE:
            break
        offset += PAGE_SIZE

    return pd.DataFrame(rows)


if __name__ == "__main__":
    try:
        inspections = get_inspections()
    except requests.exceptions.RequestException as err:
        print("Could not download inspection data:", err)
        raise SystemExit(1)

    if inspections.empty:
        print("API returned no rows, nothing saved")
        raise SystemExit(1)

    os.makedirs("data", exist_ok=True)
    inspections.to_csv(RAW_FILE, index=False)
    print(f"saved {len(inspections)} rows to {RAW_FILE}")
