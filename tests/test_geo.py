import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Point, box

from redlining.geo import grade_points, holc_score_by_tract


def test_holc_score_by_tract_known_answer():
    # One 4 x 1 tract: the left quarter is A, the other three quarters are D
    tracts = gpd.GeoDataFrame({"GEOID": ["t1"]}, geometry=[box(0, 0, 4, 1)], crs=32618)
    holc = gpd.GeoDataFrame(
        {"grade": ["A", "D", "Commercial"]},
        geometry=[box(0, 0, 1, 1), box(1, 0, 4, 1), box(10, 10, 11, 11)],
        crs=32618,
    )
    out = holc_score_by_tract(tracts, holc)
    assert out["graded_share"][0] == pytest.approx(1.0)
    assert out["holc_score"][0] == pytest.approx(0.25 * 1 + 0.75 * 4)  # 3.25
    assert out["dominant_grade"][0] == "D"


def test_grade_points_inside_and_outside():
    holc = gpd.GeoDataFrame(
        {"label": ["A1"], "grade": ["A"]}, geometry=[box(0, 0, 1, 1)], crs=32618
    )
    points = gpd.GeoDataFrame(
        {"name": ["in", "out"]}, geometry=[Point(0.5, 0.5), Point(5, 5)], crs=32618
    )
    out = grade_points(points, holc)
    assert out["grade"][0] == "A"
    assert pd.isna(out["grade"][1])
