"""
Exploration: run the loaders once and check what they saved in data/raw.
"""

from redlining.data import (
    fetch_acs,
    fetch_area_descriptions,
    fetch_holc_notes,
    fetch_nrhp,
    load_geojson,
)
from redlining.settings import (
    HOLC_COLUMNS,
    HOLC_GEOJSON_URL,
    HOLC_RAW,
    PARCEL_COLUMNS,
    PARCELS_GEOJSON_URL,
    PARCELS_RAW,
    TRACTS_RAW,
    TRACTS_URL,
)

holc = load_geojson(HOLC_GEOJSON_URL, HOLC_RAW, HOLC_COLUMNS)
print("HOLC:", len(holc), list(holc.columns))

parcels = load_geojson(PARCELS_GEOJSON_URL, PARCELS_RAW, PARCEL_COLUMNS)
print("Parcels:", len(parcels), list(parcels.columns))

acs = fetch_acs()
print("ACS:", len(acs), "tracts")

tracts = load_geojson(TRACTS_URL, TRACTS_RAW, ["GEOID", "COUNTYFP"])
print("Tract shapes:", len(tracts), "| Onondaga:", (tracts["COUNTYFP"] == "067").sum())

notes = fetch_holc_notes()
print("Markley notes:", len(notes))

ads = fetch_area_descriptions(holc["area_id"].tolist())
print("Area descriptions:", len(ads))

nrhp = fetch_nrhp()
print("NRHP:", len(nrhp))

"""
***Results (12/14/2026, 5:54 AM):***
HOLC: 51 ['area_id', 'label', 'grade', 'category_id', 'residential', 'commercial', 'industrial', 'geometry']
Parcels: 41218 ['SBL', 'yr_built', 'total_av', 'LU_parcel', 'n_ResUnits', 'IPSVacant', 'WTR_ACTIVE', 'NREligible', 'LPSS', 'CTID_2020', 'NHOOD', 'geometry']
ACS: 142 tracts

Ran the file twice
- First time loaded raw csv and parquet
- Second time was much faster! (read everything from data/raw)

ls -lh data/raw:
total 2.8M
-rw-r--r-- 1 vscode vscode  17K Dec 14 10:53 acs_raw.csv
-rw-r--r-- 1 vscode vscode  32K Dec 14 10:52 holc_raw.parquet
-rw-r--r-- 1 vscode vscode 2.8M Dec 14 10:53 parcels_raw.parquet


***Results (12/14/2026, 6:15 AM):***
Tract shapes: 5394 | Onondaga: 142
Markley notes: 48
Area descriptions: 48
NRHP: 127

ls -lh data/raw:
total 5.2M
-rw-r--r-- 1 vscode vscode  17K Dec 14 10:53 acs_raw.csv
-rw-r--r-- 1 vscode vscode 2.3K Dec 14 11:15 area_desc_raw.csv
-rw-r--r-- 1 vscode vscode  13K Dec 14 11:15 holc_notes_raw.parquet
-rw-r--r-- 1 vscode vscode  32K Dec 14 10:52 holc_raw.parquet
-rw-r--r-- 1 vscode vscode  36K Dec 14 11:15 nrhp_raw.csv
-rw-r--r-- 1 vscode vscode 2.8M Dec 14 10:53 parcels_raw.parquet
-rw-r--r-- 1 vscode vscode 2.4M Dec 14 11:15 tracts_raw.parquet

All 7 sources extracted, numbers match the numbers found during exploration
"""