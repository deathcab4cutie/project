"""
Cleaning: turn each raw table into readable columns.
"""

import pandas as pd

from redlining.settings import ACS_VARS


def clean_acs(acs):
    """Build GEOID, rename Census codes and turn missing-value codes into NaN."""
    df = acs.copy()
    df["GEOID"] = df["state"] + df["county"] + df["tract"]
    df = df.rename(columns=ACS_VARS)
    names = list(ACS_VARS.values())
    df[names] = df[names].apply(pd.to_numeric)
    df[names] = df[names].where(df[names] >= 0)  # Census uses -666666666 for missing
    return df[["GEOID", "NAME"] + names]


def rate(part, whole):
    """Percent of whole, or NaN when whole is 0 or missing."""
    return 100 * part / whole.where(whole > 0)


def add_rates(df):
    """Add the percentage columns used on the outcomes page."""
    df = df.copy()
    df["pct_poverty"] = rate(df["below_poverty"], df["poverty_universe"])
    df["pct_owner"] = rate(df["owner_occupied"], df["occupied_units"])
    df["pct_vacant"] = rate(df["vacant_units"], df["housing_units"])
    df["pct_black"] = rate(df["pop_black"], df["pop_total"])
    df["pct_hispanic"] = rate(df["pop_hispanic"], df["hisp_universe"])
    return df