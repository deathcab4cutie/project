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
from redlining.features import(
    add_rates,
    clean_acs,
)

# Load and display information about each dataset
holc = load_geojson(HOLC_GEOJSON_URL, HOLC_RAW, HOLC_COLUMNS)
print("HOLC:", len(holc), list(holc.columns))

# Load and display information about the parcels dataset
parcels = load_geojson(PARCELS_GEOJSON_URL, PARCELS_RAW, PARCEL_COLUMNS)
print("Parcels:", len(parcels), list(parcels.columns))

# Load and display information about the ACS dataset: tracts
acs = fetch_acs()
print("ACS:", len(acs), "tracts")

# Load and display information about the tracts dataset: shapes in Onondaga County
tracts = load_geojson(TRACTS_URL, TRACTS_RAW, ["GEOID", "COUNTYFP"])
print("Tract shapes:", len(tracts), "| Onondaga:", (tracts["COUNTYFP"] == "067").sum())

# Load and display information about the Markley HOLC notes dataset
notes = fetch_holc_notes()
print("Markley notes:", len(notes))

# Load and display information about the area descriptions dataset
ads = fetch_area_descriptions(holc["area_id"].tolist())
print("Area descriptions:", len(ads))

# Load and display information about the NRHP dataset: quantity
nrhp = fetch_nrhp()
print("NRHP:", len(nrhp))

# missing income
tracts_acs = add_rates(clean_acs(acs))
print(tracts_acs[["GEOID", "median_income", "pct_owner", "pct_black"]].describe())
print("Missing income:", tracts_acs["median_income"].isna().sum())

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


***Results (12/14/2026, 6:40 AM):***
       median_income   pct_owner   pct_black
count     141.000000  142.000000  142.000000
mean    77975.468085   63.789197   13.102400
std     32086.842899   27.196653   18.142761
min     17765.000000    0.000000    0.000000
25%     53614.000000   47.241379    1.139054
50%     77330.000000   71.020416    4.592324
75%    100455.000000   86.343210   18.196393
max    156944.000000  100.000000   85.690423

Missing income: 1
- Tract 14; the -666666666 became NaN as intended
- Only 141 tracts have an income count

Incomes: from $17,765 to $156,944 across the county
- Median: around $77,000

Most high-income tracts are suburbs, which will drop out once I overlay the HOLC map.
pct_owner ranges from 0 to 100
A 0% tract is probably student housing near SU
"""