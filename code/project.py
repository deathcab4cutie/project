"""An example module — replace it with your own project code.

It shows the pattern used in the assignments: small functions that are easy
to test, plus a main block so you can also run the file as a program:

    python code/project.py
"""
# ruff: noqa: EXE002

import os

import geopandas as gpd
import pandas as pd
from redlining import analysis, data, features, geo
from redlining.settings import (
    CLEAN_DIR,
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


def main():
    """Load every source, clean it and save the results in data/clean."""
    holc = features.clean_holc(
        data.load_geojson(HOLC_GEOJSON_URL, HOLC_RAW, HOLC_COLUMNS)
    )
    shapes = data.load_geojson(TRACTS_URL, TRACTS_RAW, ["GEOID", "COUNTYFP"])
    tracts = features.build_tracts(shapes, data.fetch_acs())
    tracts = tracts.merge(geo.holc_score_by_tract(tracts, holc), on="GEOID", how="left")
    parcels = features.clean_parcels(
        data.load_geojson(PARCELS_GEOJSON_URL, PARCELS_RAW, PARCEL_COLUMNS)
    )
    parcels = geo.grade_points(
        parcels.set_geometry(parcels.representative_point()), holc
    )
    landmarks = features.clean_nrhp(data.fetch_nrhp())
    landmarks = gpd.GeoDataFrame(
        landmarks,
        geometry=gpd.points_from_xy(landmarks["lon"], landmarks["lat"]),
        crs=4326,
    )
    landmarks = geo.grade_points(landmarks, holc)
    manual = pd.read_csv(MANUAL_NOTES)
    markley = features.clean_markley(data.fetch_holc_notes(), manual)
    descriptions = features.clean_area_descriptions(
        data.fetch_area_descriptions(holc["area_id"].tolist()), manual
    )
    outcomes = analysis.outcomes_by_grade(tracts)
    areas = analysis.areas_1937(holc, markley, descriptions)

    os.makedirs(CLEAN_DIR, exist_ok=True)
    tables = {
        "holc": holc,
        "tracts": tracts,
        "parcels": parcels,
        "landmarks": landmarks,
        "markley": markley,
        "descriptions": descriptions,
        "outcomes": outcomes,
        "recognition": analysis.recognition_by_grade(parcels, landmarks),
        "areas_1937": areas,
        "then_vs_now": analysis.then_vs_now(areas, outcomes),
    }
    for name, table in tables.items():
        table.to_parquet(os.path.join(CLEAN_DIR, f"{name}.parquet"))
        print(f"{name}: {len(table)} rows")
    print("HELLO FROM MY IST356 PROJECT!")


if __name__ == "__main__":
    main()
