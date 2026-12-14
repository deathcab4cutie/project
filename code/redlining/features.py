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


def clean_holc(holc):
    """Give the two ungraded areas their category as a grade and build the Markley join key."""
    df = holc.copy()
    df["grade"] = df["grade"].fillna(df["label"])  # "Commercial" / "Industrial"
    df["UNIQUE_ID"] = "NY_Syracuse_" + df["label"]
    return df.drop(columns="category_id")


def clean_year_built(years):
    """Year built, with 0 (unknown) turned into NaN."""
    return years.where(years > 0)


def clean_parcels(parcels):
    """Fix missing years and blanks, and add true/false columns for status."""
    df = parcels.copy()
    df["yr_built"] = clean_year_built(df["yr_built"])
    df["round_year"] = df["yr_built"] % 100 == 0  # 1900, 2000: often a placeholder
    for col in ["NREligible", "LPSS", "IPSVacant"]:
        df[col] = df[col].str.strip().replace("", pd.NA)  # blanks are stored as " "
    df["nr_listed"] = df["NREligible"] == "NR Listed"
    df["local_protected"] = df["LPSS"] == "Local Protected Site or Local District"
    df["is_vacant"] = df["IPSVacant"].notna()
    return df