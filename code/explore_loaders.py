"""
Exploration: run the loaders once and check what they saved in data/raw.
"""

import geopandas as gpd
import pandas as pd
from redlining.data import (
    fetch_acs,
    fetch_area_descriptions,
    fetch_holc_notes,
    fetch_nrhp,
    load_geojson,
)
from redlining.features import (
    add_rates,
    clean_acs,
    clean_area_descriptions,
    clean_holc,
    clean_markley,
    clean_nrhp,
    clean_parcels,
)
from redlining.settings import (
    HOLC_COLUMNS,
    HOLC_GEOJSON_URL,
    HOLC_RAW,
    MANUAL_NOTES,
    PARCEL_COLUMNS,
    PARCELS_GEOJSON_URL,
    PARCELS_RAW,
    TRACTS_RAW,
    TRACTS_URL,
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

print(holc[holc["grade"].isna()][["area_id", "label", "category_id"]])
print(holc["category_id"].value_counts())

print(parcels["yr_built"].describe())
print("yr_built = 0:", (parcels["yr_built"] == 0).sum())
for col in ["NREligible", "LPSS", "IPSVacant", "WTR_ACTIVE"]:
    print(col, parcels[col].value_counts(dropna=False).head(6).to_dict())

print(nrhp.columns.tolist())
print(ads.head(3).to_string())

low_owner = tracts_acs[tracts_acs["pct_owner"] < 10]
print(low_owner[["GEOID", "NAME", "pct_owner", "pop_total"]])

print(clean_holc(holc)["grade"].value_counts())
p = clean_parcels(parcels)
print(
    "Unknown year:", p["yr_built"].isna().sum(), "| round years:", p["round_year"].sum()
)
print(
    "NR listed:",
    p["nr_listed"].sum(),
    "| local protected:",
    p["local_protected"].sum(),
    "| vacant:",
    p["is_vacant"].sum(),
)

n = clean_nrhp(nrhp)
print(n[["lat", "lon", "date_listed"]].isna().sum())
print("Districts:", n["is_district"].sum())
print(n["lat"].describe())

manual = pd.read_csv(MANUAL_NOTES)
markley = clean_markley(notes, manual)
print("Markley + D1:", len(markley), "| hand-copied:", markley["hand_copied"].sum())

desc = clean_area_descriptions(ads, manual)
print("Descriptions:", len(desc))
print(desc[["pct_owner_1937", "occupancy_1937", "price_1937"]].isna().sum())
print(
    desc[
        [
            "label",
            "pct_owner_1937",
            "price_1937",
            "price_1937_in_2024_dollars",
            "style_note",
        ]
    ].head(6)
)

t = gpd.read_parquet("data/clean/tracts.parquet")
print("Tracts with a HOLC score:", t["holc_score"].notna().sum())
print(t["dominant_grade"].value_counts())
print(t["graded_share"].describe())
print("Tracts at least 25% graded:", (t["graded_share"] >= 0.25).sum())

p = gpd.read_parquet("data/clean/parcels.parquet")
lm = gpd.read_parquet("data/clean/landmarks.parquet")
print(p["grade"].value_counts(dropna=False))
print(lm["grade"].value_counts(dropna=False))

print(pd.read_parquet("data/clean/outcomes.parquet").to_string())
print(pd.read_parquet("data/clean/recognition.parquet").to_string())

print(pd.read_parquet("data/clean/then_vs_now.parquet").to_string())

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


***Results (12/14/2026, 6:50 AM):***
    area_id       label  category_id
49    11403  Commercial          205
50    11404  Industrial           16
category_id
2      19
3      19
4       6
1       5
205     1
16      1
Name: count, dtype: int64
count    41218.000000
mean      1703.538017
std        621.649565
min          0.000000
25%       1900.000000
50%       1924.000000
75%       1945.000000
max       2026.000000
Name: yr_built, dtype: float64
yr_built = 0: 4835
NREligible {' ': 36941, 'NR Listed': 3252, 'NR Eligible (SHPO)': 937, 'NR non-contributing': 88}
LPSS {' ': 39987, 'Eligible/Architecturally Significant': 732, 'Local Protected Site or Local District': 499}
IPSVacant {' ': 39695, 'Residential': 1349, 'Commercial': 174}
WTR_ACTIVE {'A': 33175, ' ': 6773, 'I': 1192, 'MULT ACCOUNTS - CONFLICTING ACTIVITY': 78}
['[3]', 'Name on the Register', 'Image', 'Date listed[4]', 'Location', 'Neighborhood', 'Description']
   area_id label home_ownership occupancy                                           construction price_range_dollars_1937
0     5232    A1            80%       95%                          Frame, brick stucco and stone            5,500 - 9,500
1     5225    A2            75%       95%         (Spanish architecture) Stucco and brick veneer           5,000 - 10,000
2     5223    A3            90%       98%  (Colonial type, stucco, stone) Frame - brick - veneer           6,500 - 10,000
          GEOID                                            NAME  pct_owner  pop_total
0   36067000100       Census Tract 1; Onondaga County; New York   7.818411       1225
4   36067000501    Census Tract 5.01; Onondaga County; New York   6.652587       2133
12  36067001600      Census Tract 16; Onondaga County; New York   9.421182       2936
19  36067002300      Census Tract 23; Onondaga County; New York   2.473834       1669
24  36067003200      Census Tract 32; Onondaga County; New York   4.749874       3315
25  36067003400      Census Tract 34; Onondaga County; New York   9.956710       2147
32  36067004200      Census Tract 42; Onondaga County; New York   4.906771       2536
33  36067004301   Census Tract 43.01; Onondaga County; New York   0.000000       1877
34  36067004302   Census Tract 43.02; Onondaga County; New York   0.000000       8028
53  36067006102   Census Tract 61.02; Onondaga County; New York   9.062980       2022
71  36067011102  Census Tract 111.02; Onondaga County; New York   5.331882       3540

HOLC: two ungraded areas
- label = "Commercial"
- label = "Industrial"
-> filling grade from label gives them their own groups

Parcels:
- 4,835 parcels have year built = 0, meaning unknown
- Blank values are a single space " "; not actually empty, so they need stripping
- 3,252 parcels are "NR Listed", compared with 127 entries on Wikipedia
-> Every parcel inside a historic district counts as listed
-> The parcel field measures recognition lot by lot instead of center point
- 11 tracts are under 10% owner-occupied
-> Low ownership is common across the city (not just in one tract) 
-> Tracts 43.01 and 43.02: 0% (SU?)


***Results (12/14/2026, 7:14 AM):***
grade
B             19
C             19
D              6
A              5
Commercial     1
Industrial     1
Name: count, dtype: int64
Unknown year: 4835 | round years: 3596
NR listed: 3252 | local protected: 499 | vacant: 1523


***Results (12/14/2026, 7:25 AM):***
lat            127
lon            127
date_listed      0
dtype: int64
Districts: 12
count    0.0
mean     NaN
std      NaN
min      NaN
25%      NaN
50%      NaN
75%      NaN
max      NaN
Name: lat, dtype: float64

- None of the lat and lon values scraped?


***Results (12/14/2026, 7:31 AM):***
lat            0
lon            0
date_listed    0
dtype: int64
Districts: 12
count    127.000000
mean      43.044196
std        0.013641
min       42.992222
25%       43.038455
50%       43.046667
75%       43.051000
max       43.075036
Name: lat, dtype: float64

- I was using the wrong characters


***Results (12/14/2026, 7:54 AM):***
Markley + D1: 49 | hand-copied: 1
Descriptions: 49
pct_owner_1937    0
occupancy_1937    0
price_1937        0
dtype: int64
  label  pct_owner_1937  price_1937  price_1937_in_2024_dollars                    style_note
0    A1            80.0      7500.0               163379.687500                           NaN
1    A2            75.0      7500.0               163379.687500          Spanish architecture
2    A3            90.0      8250.0               179717.656250  Colonial type, stucco, stone
3    A4            85.0      7500.0               163379.687500                           NaN
4    A5            90.0      7000.0               152487.708333                           NaN
5    B1            75.0      5000.0               108919.791667                           NaN


***Results (12/14/2026, 8:30 AM):***
Tracts with a HOLC score: 77
dominant_grade
C    32
B    27
D    12
A     6
Name: count, dtype: int64
count    77.000000
mean      0.534742
std       0.326812
min       0.000013
25%       0.269647
50%       0.607328
75%       0.817828
max       0.999722
Name: graded_share, dtype: float64


***Results (12/14/2026, 8:38 AM):***
Tracts at least 25% graded: 58


***Results (12/14/2026, 8:55 AM):***
grade
B             14965
C             13174
A              3583
D              3376
NaN            2409
Commercial     2370
Industrial     1341
Name: count, dtype: int64
grade
Commercial    35
B             22
A             20
C             16
Industrial    14
NaN           12
D              8
Name: count, dtype: int64

- ~94% of today's parcels fall inside a 1937 area, so HOLC graded almost the whole city of that time.
- Downtown (Commercial) has the most landmarks (by far)
- A areas have about 4 times the landmark rate of C areas
- D comes out above B and C, but with only 8 landmarks
-> however, each historic district counts only once no matter how many lots it covers
-> will look at parcel data


***Results (12/14/2026, 9:10 AM):***
  dominant_grade  tracts  median_income  median_home_value  pct_owner  pct_vacant  pct_poverty  pct_black
0              A       4        84947.0           229150.0  67.660749    8.278242    18.987554  14.183737
1              B      20        68899.0           155800.0  63.722157    7.788365    16.407817   9.345853
2              C      25        44288.0           115450.0  38.691796   13.562232    28.841871  28.143713
3              D       9        35938.0            94950.0  15.308863   11.136108    42.083675  42.015761

        grade  parcels  pct_nr_listed  pct_local_protected  pct_vacant  median_year_built  landmarks
0           A     3583      18.950600            11.387106    1.255931             1930.0         20
1           B    14965      12.669562             0.133645    2.325426             1928.0         22
2           C    13174       1.616821             0.121451    5.450129             1920.0         16
3           D     3376       2.132701             0.266588    5.213270             1920.0          8
4  Commercial     2370      15.654008             1.518987    5.949367             1930.0         35
5  Industrial     1341       1.118568             0.074571    3.430276             1940.0         14
6  Not graded     2409       0.249066             0.373599    2.034039             1955.0         12

- RESULTS!

Drastic difference from A to D (present day):
- median income: $84,947 (A) -> $35,938 (D), about 2.4 times lower
- home value: $229,150 -> $94,950
- homeownership: 68% -> 15%
- poverty: 19% -> 42%
- % Black: 14% -> 42%

Historically, same pattern:
- National Register listed: A 19%, B 12.7%, C 1.6%, D 2.1%
- Locally protected: A 11.4%, vs under 0.3% in B, C and D
- Age is not a factor: C and D buildings are just as old, so age does not explain the gap
    - Median 1920, vs 1930 in A
    - Similar-age buildings in redlined areas were far less often recognized or protected
- Vacancy: ~4 times higher in C and D (5%+) than in A (1.3%)

Gap Analysis:
- Only 4 A tracts and 9 D tracts -> must show counts with medians, small sample size
- An association, but not necessarily proof that the 1937 grades caused today's gaps
    - HOLC graded areas that were already poorer and more Black
    - Urban renewal and I-81 came later
- D's 15% ownership also reflects public housing and student rentals


***Results (12/14/2026, 9:14 AM):***
  grade  areas  pct_black_1937  pct_owner_1937  price_1937_in_2024_dollars  building_age_1937  pct_black  pct_owner  median_home_value
0     A      5             0.0            85.0               163379.687500              13.50  14.183737  67.660749           229150.0
1     B     19             0.0            80.0               114365.781250              18.75   9.345853  63.722157           155800.0
2     C     19             0.0            75.0                65351.875000              27.50  28.143713  38.691796           115450.0
3     D      6             0.0            67.5                53370.697917              51.00  42.015761  15.308863            94950.0

- % Black shows as 0, must alter collection
- CHange to average

Homeownership from 1937 to now
    - In D: from 67.5% to 15.3% -> 52 point drop in D, 17 point drop in A
    - The ownership gap: from 17.5 points in 1937 to about 52 points today (from A to D)
Building age
    - In 1937: D had the oldest buildings (51 years, built around 1886)
    - Today: parcel data gives D a median year built of 1920
    - Urban renewal, I-81 and public housing -> may have caused D homes to be demolished/replaced
    
"""
 