"""
Exploration:
confirm each data source responds before building the pipeline.

Sources:
Census ACS
tract shapes
the HOLC map
Markley's notes plus D1
the transcribed form fields
the NRHP list
the parcels
"""

import os
from collections import Counter

import geopandas as gpd
import pandas as pd
import requests
from dotenv import load_dotenv

from redlining.settings import HOLC_GEOJSON_URL

load_dotenv()

# CENT portal: prints status code and the first 100 characters of the reply.
r = requests.get(
    "https://portal.app.cent-su.org/api/time/iso8601",
    headers={"X-API-KEY": os.getenv("CENT_API_KEY", "")},
    timeout=30,
)
print("Portal:", r.status_code, r.text[:100])  # 200 = success

# Census ACS: median household income for Onondaga County tracts, taken off government census
r = requests.get(
    "https://api.census.gov/data/2024/acs/acs5",
    params={
        "get": "NAME,B19013_001E",
        "for": "tract:*",
        "in": "state:36 county:067",
        "key": os.getenv("CENSUS_API_KEY", ""),
    },
    timeout=60,
)
rows = r.json()  # list of lists, header is first row
print(
    "Census:", len(rows) - 1, "tracts; first row:", rows[1]
)  # tracts that return, first data row

# HOLC 1937 grades for Syracuse (Mapping Inequality ArcGIS layer)
# (Explored via the ArcGIS API; the pipeline reads Syracuse's GeoJSON download instead)
HOLC_URL = (
    "https://services8.arcgis.com/4eSmkZn4Z1xN6dXf/ArcGIS/rest/services/"
    "mappinginequality/FeatureServer/0/query"
)
r = requests.get(
    HOLC_URL,
    params={
        "where": "city='Syracuse' and state='NY'",
        "outFields": "*",
        "outSR": 4326,
        "f": "geojson",
    },
    timeout=60,
)
features = r.json().get("features", [])
print("HOLC:", len(features), "areas")  # number of areas returned
print(
    "Grades:", Counter(f["properties"]["grade"] for f in features)
)  # counts of each grade
if features:
    print("Example:", features[0]["properties"])

# check the two ungraded areas
ungraded = [f["properties"] for f in features if f["properties"]["grade"] is None]
for p in ungraded:
    print(
        "Ungraded:",
        p["label"],
        p["category"],
        "res/com/ind:",
        p["residential"],
        p["commercial"],
        p["industrial"],
    )

# HOLC area descriptions: appraiser notes (Scott Markley's tabulated file, all cities)
MARKLEY_URL = (
    "https://s3.us-east-2.wasabisys.com/public-geospatial/"
    "dkyajewyh/HOLC_DATA.GeoJSON"
)  # link to the Markley notes GeoJSON file
r = requests.get(MARKLEY_URL, timeout=180)
all_notes = [f["properties"] for f in r.json().get("features", [])]
syr_notes = [p for p in all_notes if "Syracuse" in str(p.values())]
print("Notes:", len(all_notes), "areas total,", len(syr_notes), "mention Syracuse")
if syr_notes:
    print("Fields:", list(syr_notes[0].keys()))
    print("Example:", {k: str(v)[:80] for k, v in syr_notes[0].items()})

# there are 48 Syracuse note rows, but 49 graded areas on the map: check which one is missing
map_ids = {f["properties"]["label"] for f in features if f["properties"]["grade"]}
note_ids = {p["HOLC_ID"] for p in syr_notes if p["CITY"] == "Syracuse"}
print("On map, no notes:", sorted(map_ids - note_ids))
print("In notes, not on map:", sorted(note_ids - map_ids))

# check if there are different forms filled out
print(
    "Form types:", Counter(p["ADS_TYPE"] for p in syr_notes if p["CITY"] == "Syracuse")
)

# check loc of D1: will print lat and lon, which I can enter into Google Maps
holc = gpd.GeoDataFrame.from_features(
    features, crs="EPSG:4326"
)  # turns the HOLC data into a GeoDataFrame
d1 = holc[holc["label"] == "D1"]
point = d1.geometry.representative_point().iloc[0]  # gives a point inside polygon
print("D1:", d1["category"].iloc[0], "| point:", round(point.y, 5), round(point.x, 5))

# print the other Syracuse D areas to match Markley's notes
for p in syr_notes:
    if p["CITY"] == "Syracuse" and p["HOLC_GRADE"] == "D":
        print(
            p["HOLC_ID"],
            p["OCC_CLASS"],
            p["P_FB"],
            p["FB_GROUP"],
            p["P_BLACK"],
            p["MID_AGE"],
            p["REPAIR"],
            p["MORT_AV"],
        )

# check how many are missing fields in the remaining 48 areas from Markley
notes_df = pd.DataFrame([p for p in syr_notes if p["CITY"] == "Syracuse"])
print(notes_df.dtypes)
print("Missing per field:")
print(notes_df.isna().sum())

# attempt to find missing D1 data by analyzing remaining Markley data
print(notes_df["INC_FLAG"].value_counts())
print(notes_df.groupby("OCC_CLASS")["MID_INC"].unique())
print(notes_df.groupby("MORT_AV")["MORT_FHA"].unique())

# Mapping Inequality's transcribed area descriptions; finding extra fields
AD_URL = (
    "https://raw.githubusercontent.com/americanpanorama/"
    "HOLC_Area_Description_Data/refs/heads/master/ad_data.json"
)
ads = requests.get(AD_URL, timeout=180).json()
syr_ids = {f["properties"]["area_id"] for f in features}
syr_ads = [a for a in ads if a.get("area_id") in syr_ids]
print("Area descriptions:", len(ads), "total,", len(syr_ads), "Syracuse")
if syr_ads:
    print("Fields:", list(syr_ads[0].keys()))

# see what the data looks like with A areas
for a in syr_ads[:5]:
    print(
        a["label"],
        "|",
        a["home_ownership"],
        "|",
        a["occupancy"],
        "|",
        a["construction"],
        "|",
        a["price_range_dollars_1937"],
    )

# NRHP landmarks in Syracuse from Wikipedia list
WIKI = (
    "https://en.wikipedia.org/wiki/National_Register_of_Historic_Places_"
    "listings_in_Syracuse,_New_York"
)
tables = pd.read_html(
    WIKI, storage_options={"User-Agent": "IST356 project (ahu116@syr.edu)"}
)  # use my own email
nrhp = next(t for t in tables if "Name on the Register" in t.columns)
print("NRHP:", len(nrhp), "rows; columns:", list(nrhp.columns))
print(nrhp.head(3).to_string())

# quick count to check row issues
print("Decimal coords:", nrhp["Location"].str.contains(" / ").sum(), "of", len(nrhp))
print("Missing neighborhood:", nrhp["Neighborhood"].isna().sum())
print(
    "Districts:", nrhp["Name on the Register"].str.contains("Historic District").sum()
)

# Census tract shapes (cartographic boundary file), matched to ACS rows
TRACTS_URL = "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_36_tract_500k.zip"
tract_shapes = gpd.read_file(TRACTS_URL)
tract_shapes = tract_shapes[tract_shapes["COUNTYFP"] == "067"]
acs_geoids = {r[2] + r[3] + r[4] for r in rows[1:]}
shape_geoids = set(tract_shapes["GEOID"])
print(
    "Tract shapes:",
    len(tract_shapes),
    "| match ACS:",
    len(shape_geoids & acs_geoids),
    "of",
    len(acs_geoids),
)

# # city parcels (GeoJSON download, 2026 Q3): count and field names
# PARCELS_GEOJSON = ("https://data.syr.gov/api/download/v1/items/"
#                    "ffe3f6b2d01448eba3b1b0426055be51/geojson?layers=0")
# parcels = gpd.read_file(PARCELS_GEOJSON)
# print("Parcels:", len(parcels))
# print("Parcel fields:", list(parcels.columns))

# HOLC map from Mapping Inequality's GeoJSON download
holc = gpd.read_file(HOLC_GEOJSON_URL)
print(len(holc), holc.columns.tolist())
print(holc["grade"].value_counts(dropna=False))

"""

***Results (12/13/2026, 10:39 PM):***
Portal: 200, key works!!
Census: 142 tracts in Onondaga County. Values came back as strings.

off the website, three things:
1) Tract 14 returns -666666666 (missing) -> needs cleaning in features.py
2) Tracts 101+ are suburbs and 9400 is tribal land; HOLC never graded them, so the overlay drops them


***Results (12/13/2026, 11:27 PM):***
HOLC: 51 areas
Grades:
    A - 5
    B - 19
    C - 19
    D - 6
    None - 2, probably will leave out of comparison

D has only 6 areas -> small sample; report counts, use medians
- label (e.g. B18) = join key for area descriptions
- Shape__Area is web-mercator, don't use; compute area in EPSG:32618


***Results (12/13/2026, 11:40 PM):***
Ungraded area 1: commercial, probably downtown? might include important landmarks
Ungraded area 2: industrial


***Results (12/14/2026, 12:04 AM):***
48 areas mentioning Syracuse!
Fields:
    'UNIQUE_ID': Markley's ID for each area across the country; built from state, city, and HOLC_ID
    'STATE': state obviously
    'CITY': city
    'METRO': greater metropolitan?
    'HOLC_GRADE': A to D
    'HOLC_ID': A1, the same code as label on the map; possibly my join key?
    'REGION': part of the country the city is in
    'ADS_TYPE'
    'P_BLACK': share of Black residents recorded by the appraiser
    'P_FB': share of foreign-born residents recorded by the appraiser
    'FB_GROUP': the foreign-born group
    'OCC_CLASS': occupation class of residents
    'MID_INC': (estimated) median income of residents
    'MID_AGE': median building age in 1937 (in years)
    'REPAIR': building condition
    'MORT_AV': mortgage availability in general
    'MORT_FHA': probably relates to FHA-insured loans?
    'FB_FLAG': **AI EXPLANATION** The foreign-born share wasn't given as a clean number, so Markley had to interpret or estimate it
    'INC_FLAG': **AI EXPLANATION** The income was estimated, for example from a range like "$1,500 to $3,000" or vague wording
    'AGE_FLAG': **AI EXPLANATION** The building age was estimated the same way

important note: if A areas show Good and 1.0 while D areas show Poor or None and 0.0, it is direct evidence that 1937 grades lined up with real differences in access to credit. This is redlining!


***Results (12/14/2026, 12:34 AM):***
Found the missing area!
D1 missing from notes -> 1937 baseline for D = 5 of 6 areas
Next: try to find D1 on the map and see if it is a mistake

one form type for all 48 areas (x3940), so I can drop ADS_TYPE from the final dataset when I clean the data.

***Results (12/14/2026, 12:53 AM):***
(lat, lon) of D1: (43.05763 -76.11082)
- Hazardous
- D1 is a pretty big area, and it could skew data
- possibly hand copy data off the website to fill in the gap? Mimic CSV format
- website offers csv files of descriptions, and spatial data crosswalked to 2020 and 2010 census tracts as geopackages and geojson on GitHub


***Results (12/14/2026, 1:53 AM):***
D area results:
D1: Hazardous | point: 43.05763 -76.11082
D2 Lower 95.0 Polish 0.0 51.5 Poor Poor
D3 Lower 5.0 Mixed Spanish 95.0 53.0 Poor Poor
D4 Lower 80.0 Polish 0.0 51.5 Poor Poor
D5 Lower 10.0 Mixed 30.0 50.5 Poor Poor
D6 Lower 40.0 Mixed 0.0 19.0 Poor Other_NA


***Results (12/14/2026, 3:00 AM):***
I tested running pandas in the terminal to validate my values in the csv file.


***Results (12/14/2026, 3:06 AM):***
no missing fields, but I realized I already converted to text earlier. Trying again!


***Results (12/14/2026, 3:09 AM):***
Made sure number columns were actually numbers, not 
FB group not applicable for regions without foreign-born groups


***Results (12/14/2026, 3:16 AM):***
all poor neighborhood marked as MORT_FHA=0.0, so I filled it in on the csv file.


***Results (12/14/2026, 3:23 AM):***
**AI SUGGESTED IMPORTANT FIELDS**
- home_ownership
- construction
- price_range_dollars_1937
- occupancy
- clarifying_remarks


***Results (12/14/2026, 3:32 AM):***
A1 | 80% | 95% | Frame, brick stucco and stone | 5,500 - 9,500
A2 | 75% | 95% | (Spanish architecture) Stucco and brick veneer | 5,000 - 10,000
A3 | 90% | 98% | (Colonial type, stucco, stone) Frame - brick - veneer | 6,500 - 10,000
A4 | 85% | 98% | Frame, brick veneer, stucco and stone | 5,000 - 10,000
A5 | 90% | 99% | Frame, brick, brick veneer and stucco | 5,000 - 9,000

- will have to clean data, parse percentage
- material is tricky: true/false material tags (has_brick, has_stucco, etc.)
- extract sentence in parentheses, which tells of architectural style


***Results (12/14/2026, 3:42 AM):***
127 rows
- column names
- image
- date listed
- location
- neighborhood
- description
- districts


***Results (12/14/2026, 3:45 AM):***
Decimal coords: 127 of 127
Missing neighborhood: 25
Districts: 12

- I don't actually need the CENT portal since Wikipedia provides exact locations


***Results (12/14/2026, 3:50 AM):***
All 142 census tracts have both shapes and ACS data, so the join will be clean!


***Results (12/14/2026, 4:22 AM):***
41218 parcels in Syracuse, with 40 fields.
The GeoJSON download is the cleanest source for the city parcels, so I will use that in the pipeline rather than calling an API

**AI Suggested parcels**
SBL: Parcel ID
yr_built: Year built
total_av: Assessed value
LU_parcel: Land use
n_ResUnits: Housing units
IPSVacant: Vacancy
WTR_ACTIVE: Water service
CTID_2020: Census tract	
NREligible, LPSS: Historic status

CTID_2020 indicates every parcel already knows its census tract
Check data dictionary for what NREligible and LPSS mean
No latitude/longitude columns, but I have the shapes
- use parcels.representative_point() for the HOLC grade join

"""
