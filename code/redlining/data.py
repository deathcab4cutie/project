"""
Loaders: download each source once and save a raw copy in data/raw.
"""

import os

import geopandas as gpd
import pandas as pd
import requests

from redlining.settings import (
    ACS_RAW,
    ACS_URL,
    ACS_VARS,
    AD_FIELDS,
    AD_URL,
    AREA_DESC_RAW,
    CENSUS_API_KEY,
    COUNTY,
    HOLC_NOTES_RAW,
    MARKLEY_URL,
    NRHP_RAW,
    NRHP_URL,
    STATE,
    USER_AGENT,
)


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
        "get": ",".join(["NAME"] + list(ACS_VARS)),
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


def fetch_holc_notes(raw_path=HOLC_NOTES_RAW):
    """Markley's coded HOLC area descriptions for Syracuse, downloaded once."""
    if os.path.exists(raw_path):
        return pd.read_parquet(raw_path)
    notes = gpd.read_file(MARKLEY_URL)
    notes = pd.DataFrame(notes[notes["CITY"] == "Syracuse"].drop(columns="geometry"))
    notes.to_parquet(raw_path)
    return notes


def fetch_area_descriptions(area_ids, raw_path=AREA_DESC_RAW):
    """Transcribed HOLC form fields for the given map area_ids, downloaded once."""
    if os.path.exists(raw_path):
        return pd.read_csv(raw_path)
    resp = requests.get(AD_URL, timeout=60)
    resp.raise_for_status()
    rows = [a for a in resp.json() if a.get("area_id") in area_ids]
    df = pd.DataFrame(rows)[AD_FIELDS]
    df.to_csv(raw_path, index=False)
    return df


def fetch_nrhp(raw_path=NRHP_RAW):
    """Syracuse's National Register list from Wikipedia, downloaded once."""
    if os.path.exists(raw_path):
        return pd.read_csv(raw_path)
    tables = pd.read_html(
        NRHP_URL, match="Name on the Register", storage_options=USER_AGENT
    )
    df = tables[0]
    df.to_csv(raw_path, index=False)
    return df
