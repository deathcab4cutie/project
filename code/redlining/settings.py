"""
Project settings: data source URLs, column lists, file paths and API keys.
"""

import os

from dotenv import load_dotenv

load_dotenv()

# Folders (relative to the repo root; conftest.py runs tests from there too)
CACHE_DIR = "cache"
RAW_DIR = "data/raw"
CLEAN_DIR = "data/clean"
MANUAL_DIR = "data/manual"

# Raw downloads (saved once, reused on later runs)
ACS_RAW = os.path.join(RAW_DIR, "acs_raw.csv")
TRACTS_RAW = os.path.join(RAW_DIR, "tracts_raw.parquet")
HOLC_RAW = os.path.join(RAW_DIR, "holc_raw.parquet")
HOLC_NOTES_RAW = os.path.join(RAW_DIR, "holc_notes_raw.parquet")
AREA_DESC_RAW = os.path.join(RAW_DIR, "area_desc_raw.csv")
PARCELS_RAW = os.path.join(RAW_DIR, "parcels_raw.parquet")
NRHP_RAW = os.path.join(RAW_DIR, "nrhp_raw.csv")
MANUAL_NOTES = os.path.join(MANUAL_DIR, "holc_notes_manual.csv")

# API keys
CENSUS_API_KEY = os.getenv("CENSUS_API_KEY", "")

# Census ACS 2020-2024 for Onondaga County tracts
ACS_URL = "https://api.census.gov/data/2024/acs/acs5"
STATE, COUNTY = "36", "067"
ACS_VARS = {
    "B19013_001E": "median_income",
    "B17001_001E": "poverty_universe",
    "B17001_002E": "below_poverty",
    "B25003_001E": "occupied_units",
    "B25003_002E": "owner_occupied",
    "B25077_001E": "median_home_value",
    "B25002_001E": "housing_units",
    "B25002_003E": "vacant_units",
    "B02001_001E": "pop_total",
    "B02001_003E": "pop_black",
    "B03003_001E": "hisp_universe",
    "B03003_003E": "pop_hispanic",
    "B25035_001E": "median_year_built",
}
TRACTS_URL = "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_36_tract_500k.zip"

# HOLC 1937 map and area descriptions
HOLC_GEOJSON_URL = "https://dsl.richmond.edu/panorama/redlining/static/citiesData/NYSyracuse1937/geojson.json"
HOLC_COLUMNS = [
    "area_id",
    "label",
    "grade",
    "category_id",
    "residential",
    "commercial",
    "industrial",
]
MARKLEY_URL = (
    "https://s3.us-east-2.wasabisys.com/public-geospatial/dkyajewyh/HOLC_DATA.GeoJSON"
)
AD_URL = (
    "https://raw.githubusercontent.com/americanpanorama/"
    "HOLC_Area_Description_Data/refs/heads/master/ad_data.json"
)
AD_TEXT_FIELDS = [
    "home_ownership",
    "occupancy",
    "construction",
    "price_range_dollars_1937",
]
AD_FIELDS = ["area_id", "label"] + AD_TEXT_FIELDS
MARKLEY_COLUMNS = [
    "UNIQUE_ID",
    "HOLC_ID",
    "HOLC_GRADE",
    "P_BLACK",
    "P_FB",
    "FB_GROUP",
    "OCC_CLASS",
    "MID_INC",
    "MID_AGE",
    "REPAIR",
    "MORT_AV",
    "MORT_FHA",
    "FB_FLAG",
    "INC_FLAG",
    "AGE_FLAG",
]
# CPI-U annual averages (BLS, 1982-84=100): 1937 = 14.4, 2024 = 313.689
CPI_1937_TO_2024 = 313.689 / 14.4

# City parcels, 2026 Q3
PARCELS_GEOJSON_URL = (
    "https://data.syr.gov/api/download/v1/items/"
    "ffe3f6b2d01448eba3b1b0426055be51/geojson?layers=0"
)
PARCEL_COLUMNS = [
    "SBL",
    "yr_built",
    "total_av",
    "LU_parcel",
    "n_ResUnits",
    "IPSVacant",
    "WTR_ACTIVE",
    "NREligible",
    "LPSS",
    "CTID_2020",
    "NHOOD",
]

# National Register list
NRHP_URL = (
    "https://en.wikipedia.org/wiki/National_Register_of_Historic_Places_"
    "listings_in_Syracuse,_New_York"
)
USER_AGENT = {"User-Agent": "IST356 project (ahu116@syr.edu)"}

# a tract counts toward a grade only if at least a quarter was graded
MIN_GRADED_SHARE = 0.25
GRADE_ORDER = ["A", "B", "C", "D", "Commercial", "Industrial", "Not graded"]
