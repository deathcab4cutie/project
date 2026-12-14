"""
Loaders: download each source once and save a raw copy in data/raw.
"""

import os

import geopandas as gpd
import pandas as pd
import requests

from redlining.settings import ACS_RAW, ACS_URL, ACS_VARS, CENSUS_API_KEY, COUNTY, STATE


def load_geojson(url, raw_path, columns=None):
    """Read a GeoJSON file from a URL once; later runs reuse the saved Parquet copy."""
    if os.path.exists(raw_path):
        return gpd.read_parquet(raw_path)
    gdf = gpd.read_file(url).to_crs(4326)
    if columns:
        gdf = gdf[columns + ["geometry"]]
    gdf.to_parquet(raw_path)
    return gdf


def fetch_acs(raw_path=ACS_RAW):
    """Download ACS tract data once; later runs reuse the saved CSV."""
    if os.path.exists(raw_path):
        return pd.read_csv(raw_path, dtype=str)
    params = {
        "get": ",".join(["NAME"] + ACS_VARS),
        "for": "tract:*",
        "in": f"state:{STATE} county:{COUNTY}",
        "key": CENSUS_API_KEY,
    }
    resp = requests.get(ACS_URL, params=params, timeout=60)
    resp.raise_for_status()  # a clear error if the key or URL is wrong
    rows = resp.json()
    df = pd.DataFrame(rows[1:], columns=rows[0])
    df.to_csv(raw_path, index=False)
    return df