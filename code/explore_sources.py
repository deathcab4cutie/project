'''

Exploration:
confirm each data source responds before building the pipeline.

'''

import os
from collections import Counter

import requests
from dotenv import load_dotenv

load_dotenv()

# CENT portal: prints status code and the first 100 characters of the reply.
r = requests.get("https://portal.app.cent-su.org/api/time/iso8601", 
                 headers={"X-API-KEY": os.getenv("CENT_API_KEY", "")}, timeout=30)
print("Portal:", r.status_code, r.text[:100]) # 200 = success

# Census ACS: median household income for Onondaga Country tracts, taken off government census
r = requests.get("https://api.census.gov/data/2024/acs/acs5", params={
    "get": "NAME,B19013_001E", "for": "tract:*",
    "in": "state:36 county:067", "key": os.getenv("CENSUS_API_KEY", "")}, timeout=60)
rows = r.json() # list of lists, header is first row
print("Census:", len(rows) - 1, "tracts; first row:", rows[1])  # tracts that return, first data row

# HOLC 1937 grades for Syracuse (Mapping Inequality ArcGIS layer)
HOLC_URL = ("https://services8.arcgis.com/4eSmkZn4Z1xN6dXf/ArcGIS/rest/services/"
            "mappinginequality/FeatureServer/0/query")
r = requests.get(HOLC_URL, params={
        "where": "city='Syracuse' and state='NY'", "outFields": "*",
        "outSR": 4326, "f": "geojson"}, timeout=60)
features = r.json().get("features", [])
print("HOLC:", len(features), "areas") # number of areas returned
print("Grades:", Counter(f["properties"]["grade"] for f in features)) # counts of each grade
if features:
        print("Example:", features[0]["properties"])

# check the two ungraded areas
ungraded = [f["properties"] for f in features if f["properties"]["grade"] is None]
for p in ungraded:
    print("Ungraded:", p["label"], p["category"],
          "res/com/ind:", p["residential"], p["commercial"], p["industrial"])


'''

Results (12/13/2026, 10:39 PM):
Portal: 200, key works!!
Census: 142 tracts in Onondaga County. Values came back as strings.

off the website, three things:
1) Tract 14 returns -666666666 (missing) -> needs cleaning in features.py
2) Tracts 101+ are suburbs and 9400 is tribal land; HOLC never graded them, so the overlay drops them


Results (12/13/2026, 11:27 PM):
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

'''