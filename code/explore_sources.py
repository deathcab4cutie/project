'''

Exploration:
confirm each data source responds before building the pipeline.

'''

import os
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

'''

Results (12/13/2026, 10:39 PM):
Portal: 200, key works!!
Census: 142 tracts in Onondaga County. Values came back as strings.

off the website, three things:
1) Tract 14 returns -666666666 (missing) -> needs cleaning in features.py
2) Tracts 101+ are suburbs and 9400 is tribal land; HOLC never graded them, so the overlay drops them

'''