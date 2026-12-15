"""
redlining: the project's pipeline package. Every function, by step:

settings.py  URLs, column lists, file paths and constants (no functions)
data.py      download each source once and save a raw copy in data/raw
features.py  clean each raw table into readable columns
geo.py       match places to their 1937 HOLC area
analysis.py  summarize by grade
charts.py    build the dashboard's tables, Plotly charts and Folium maps
"""

from redlining.analysis import (
    areas_1937,
    outcomes_by_grade,
    recognition_by_grade,
    then_vs_now,
)
from redlining.charts import (
    add_holc,
    add_landmarks,
    add_parcel_dots,
    add_tracts,
    base_map,
    baseline,
    baseline_phrase,
    building_status,
    by_grade,
    compare_sentence,
    fmt,
    gap_labels,
    grade_bar_figure,
    label_of,
    land_use_figure,
    land_use_shares,
    parcels_with_grades,
    pct,
    recorded_1937,
    scatter_figure,
    scatter_tracts,
    short_name,
    sorted_areas,
    spotlight_map,
    then_now_counts,
    then_now_figure,
    today_table,
    tracts_covering,
    tracts_per_grade,
)
from redlining.data import (
    fetch_acs,
    fetch_area_descriptions,
    fetch_holc_notes,
    fetch_nrhp,
    load_geojson,
)
from redlining.features import (
    add_rates,
    build_tracts,
    clean_acs,
    clean_area_descriptions,
    clean_holc,
    clean_markley,
    clean_nrhp,
    clean_parcels,
    clean_year_built,
    construction_flags,
    parse_coords,
    parse_percent,
    parse_price_range,
    rate,
    split_listing,
)
from redlining.geo import grade_points, holc_score_by_tract
