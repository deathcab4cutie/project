# Re(a)d Between the Lines

**Syracuse's 1937 redlining map, 89 years later.**

In 1937 the federal Home Owners' Loan Corporation (HOLC) graded Syracuse's neighborhoods from A ("Best") to D ("Hazardous"). Those grades steered who could get a mortgage for decades. This project lays the 1937 map over today's census data, city property records and the National Register of Historic Places to ask one question: **do the 1937 grades still line up with how Syracuse's neighborhoods look today?**

(The results show patterns, not proof that redlining caused them.)

## What it found

Today's census tracts, grouped by the 1937 grade that covers most of their land (ACS 2020-2024):

| 1937 grade | Tracts | Median household income | Owner-occupied homes | People in poverty |
|---|---|---|---|---|
| A | 4 | $84,947 | 67.7% | 19.0% |
| B | 20 | $68,899 | 63.7% | 16.4% |
| C | 25 | $44,288 | 38.7% | 28.8% |
| D | 9 | $35,938 | 15.3% | 42.1% |

- **The ownership gap grew.** In 1937 the appraisers recorded 85% home ownership in A areas and 67.5% in D areas, a gap of 17.5 points (5 and 6 areas). Today it is 67.7% vs. 15.3%, a gap of about 52 points (4 and 9 tracts).
- **Old buildings are recognized unevenly.** Of the buildings standing before 1937, 29.4% in A areas are on the National Register, compared with 2.4% in D areas.
- **The land is used differently.** 83% of properties in A areas are single-family homes, compared with 31% in D areas, where vacant land, vacant commercial lots and parking make up 19%.

## The dashboard

`code/dashboard.py` is a Streamlit app with four pages:

| Page | What you can do |
|---|---|
| **Head to head** | Pick a measure and two grades. See the gap in numbers and on a bar chart, against a citywide or countywide baseline. |
| **1937 vs. today** | Compare what the appraisers recorded in 1937 with today's census, see how each grade's land is used today, and plot any two census measures against each other, colored by 1937 grade. |
| **Area spotlight** | Choose one of the 51 HOLC areas to read its 1937 appraisal notes, see the census tracts that cover it today, and map its buildings. |
| **Layered map** | Draw the 1937 grades (as outlines or stripes) over today's census tracts shaded by any measure, with landmarks, historic parcels and vacant parcels. |

## Data sources

| Source | What it gives | How it's collected |
|---|---|---|
| [Mapping Inequality](https://dsl.richmond.edu/panorama/redlining/) (University of Richmond) | The 1937 HOLC map of Syracuse and the appraisers' area descriptions | GeoJSON and JSON downloads |
| HOLC area data (Markley) | Figures from the 1937 forms: % Black, % foreign-born, prices | GeoJSON download |
| [U.S. Census ACS 5-year, 2020-2024](https://www.census.gov/data/developers/data-sets/acs-5year.html) | Income, home value, ownership, vacancy, poverty and race by tract | Census API with `requests` (needs a free API key) |
| Census TIGER/Line cartographic boundaries | Census tract shapes for Onondaga County | Shapefile download |
| [Syracuse Open Data](https://data.syr.gov/) | Every tax parcel: year built, land use, vacancy, historic status | GeoJSON download |
| [Wikipedia: National Register listings in Syracuse](https://en.wikipedia.org/wiki/National_Register_of_Historic_Places_listings_in_Syracuse,_New_York) | The 127 listed landmarks and their descriptions | `pd.read_html` |

1937 prices are converted to 2024 dollars with the Consumer Price Index (CPI-U).

## How it works

`code/project.py` runs the pipeline in four steps. Each step is a module in `code/redlining/`:

1. **Load** (`data.py`): download each source once and save a raw copy in `data/raw`. Later runs reuse the saved copy.
2. **Clean** (`features.py`): rename columns, parse the 1937 text fields, and work out rates such as % in poverty.
3. **Match** (`geo.py`): find which 1937 area each parcel and landmark sits in, and how much of each census tract each grade covers.
4. **Summarize** (`analysis.py`): group everything by 1937 grade.

The results are saved as Parquet files in `data/clean`, and the dashboard reads only those files. `code/dashboard.py` holds the widgets and text; the charts, tables and maps it shows are built by the functions in `code/redlining/charts.py`.

## How to run it

From the repository root:

```bash
pip install -r requirements.txt

# 1. Build the clean tables (reads the saved files in data/raw)
python code/project.py

# 2. Open the dashboard
streamlit run code/dashboard.py

# 3. Run the tests
pytest
```

The raw data is already saved in `data/raw`, so the pipeline runs without a Census API key. To download fresh census data, delete `data/raw/acs_raw.csv`, copy `.env.example` to `.env`, and add a free key from https://api.census.gov/data/key_signup.html:

```
CENSUS_API_KEY=your-key-here
```

## Folder layout

| Folder / file | What's in it |
|---|---|
| `code/project.py` | Runs the whole pipeline |
| `code/redlining/` | The pipeline steps: `settings.py`, `data.py`, `features.py`, `geo.py`, `analysis.py`; plus `charts.py`, which builds the dashboard's charts and maps |
| `code/dashboard.py` | The Streamlit dashboard |
| `code/dashboard_history/` | Earlier versions of the dashboard |
| `code/explore_sources.py`, `code/explore_loaders.py` | First checks that each source responds and loads |
| `data/raw/` | Raw downloads, saved once |
| `data/manual/` | Hand-copied 1937 notes for areas the scanned forms missed |
| `data/clean/` | Clean tables the dashboard reads |
| `tests/` | Tests for each pipeline step, plus a smoke test that runs the whole pipeline |

## Limits

- Census tracts don't follow the 1937 boundaries. A tract counts toward a grade when that grade covers most of its land and at least 25% of the tract was graded. Some grades have few tracts (A has 4).
- Parcel data covers the City of Syracuse only, so 14 HOLC areas outside today's city limits have no parcels.
- Assessed values and land-use codes are the city's records, not sale prices or site visits.
- These are associations. Many things have shaped Syracuse since 1937, including the I-81 highway through the 15th Ward (area D3).

## Use of AI

I used Claude Code (in VS Code) throughout this project. I came up with the research question and the data sources, then planned the pipeline myself. I began with writing out the functions and the requirements I'd need, using Claude at points to fill in my skeleton when I was stuck. AI was especially useful for teaching me things the course didn't cover, like working with GeoJSON and matching places to the 1937 map. It even helped me work around API barriers, and guided me through the steps of getting a free API key from census.gov.

Most of my AI use came in the Streamlit phase, since it is especially useful in putting out fast iterations with lengthy structure: generating versions of the dashboard for me to compare (saved in code/dashboard_history/), reorganizing the dashboard code, and helping me structure this README. 

While I used Claude to fill in my memory on syntax and to expedite my coding process, the logic flow and ideas were mine. I evaluated which dashboard design to keep, which charts to cut or add, and how the results should be described. I set rules for the AI to stick to course techniques, doing my best to keep the code simple. I checked its work by running the tests and ruff, using the dashboard myself and catching data problems such as stray characters in landmark names. I added my own comments and can explain every line of code.
