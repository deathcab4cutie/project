"""
Spatial steps: HOLC grades for tracts (area-weighted) and for parcels.

code/redlining/geo.py
"""

import geopandas as gpd
import pandas as pd

GRADE_SCORE = {"A": 1, "B": 2, "C": 3, "D": 4}
UTM = 32618  # UTM zone 18N: meters, so areas are real


def holc_score_by_tract(tracts, holc):
    """For each tract: share covered by A-D areas, area-weighted score (1=A..4=D), dominant grade."""
    graded = holc[holc["grade"].isin(GRADE_SCORE)].to_crs(
        UTM
    )  # leave out Commercial/Industrial
    tracts = tracts.to_crs(UTM)
    tract_area = tracts.set_index("GEOID").area
    pieces = gpd.overlay(
        tracts[["GEOID", "geometry"]], graded[["grade", "geometry"]], how="intersection"
    )
    pieces["share"] = pieces.area / pieces["GEOID"].map(tract_area)
    shares = pieces.pivot_table(
        index="GEOID", columns="grade", values="share", aggfunc="sum", fill_value=0
    )
    out = pd.DataFrame({"graded_share": shares.sum(axis=1)})
    out["holc_score"] = (shares * shares.columns.map(GRADE_SCORE)).sum(axis=1) / out[
        "graded_share"
    ]
    out["dominant_grade"] = shares.idxmax(axis=1)
    return out.reset_index()


def grade_points(points, holc):
    """Add holc_label and grade for the HOLC area each point falls in (missing if none)."""
    joined = gpd.sjoin(
        points, holc[["label", "grade", "geometry"]], how="left", predicate="within"
    )
    joined = joined[
        ~joined.index.duplicated()
    ]  # a point exactly on a shared border can match twice
    return points.assign(holc_label=joined["label"], grade=joined["grade"])
