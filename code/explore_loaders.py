"""
Exploration: run the loaders once and check what they saved in data/raw.
"""

from redlining.data import fetch_acs, load_geojson
from redlining.settings import (
    HOLC_COLUMNS,
    HOLC_GEOJSON_URL,
    HOLC_RAW,
    PARCEL_COLUMNS,
    PARCELS_GEOJSON_URL,
    PARCELS_RAW,
)

holc = load_geojson(HOLC_GEOJSON_URL, HOLC_RAW, HOLC_COLUMNS)
print("HOLC:", len(holc), list(holc.columns))

parcels = load_geojson(PARCELS_GEOJSON_URL, PARCELS_RAW, PARCEL_COLUMNS)
print("Parcels:", len(parcels), list(parcels.columns))

acs = fetch_acs()
print("ACS:", len(acs), "tracts")

"""
***Results (12/14/2026, 5:54 AM):***
Ran the file twice
- First time loaded raw csv and parquet
- Second time was much faster! (read everything from data/raw)
"""