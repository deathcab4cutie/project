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

# HOLC area descriptions: appraiser notes (Scott Markley's tabulated file, all cities)
MARKLEY_URL = ("https://s3.us-east-2.wasabisys.com/public-geospatial/"
               "dkyajewyh/HOLC_DATA.GeoJSON") # link to the Markley notes GeoJSON file
r = requests.get(MARKLEY_URL, timeout=180)
all_notes = [f["properties"] for f in r.json().get("features", [])]
syr_notes = [p for p in all_notes if "Syracuse" in str(p.values())]
print("Notes:", len(all_notes), "areas total,", len(syr_notes), "mention Syracuse")
if syr_notes:
      print("Fields:", list(syr_notes[0].keys()))
      print("Example:", {k: str(v)[:80] for k, v in syr_notes[0].items()})

'''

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
'''