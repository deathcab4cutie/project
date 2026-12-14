"""
Cleaning: turn each raw table into readable columns.
"""

import pandas as pd

from redlining.settings import (
    ACS_VARS,
    AD_TEXT_FIELDS,
    COUNTY,
    CPI_1937_TO_2024,
    MARKLEY_COLUMNS,
)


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


NRHP_NAMES = {
    "Name on the Register": "name",
    "Date listed[4]": "listing",
    "Location": "location",
    "Neighborhood": "neighborhood",
    "Description": "description",
}


def split_listing(listing):
    """'November 16, 1978 (#78001890)' -> date_listed and nris columns."""
    parts = listing.str.extract(r"^(.*?)\s*\(#(\d+)\)")
    return pd.DataFrame(
        {
            "date_listed": pd.to_datetime(parts[0], format="%B %d, %Y"),
            "nris": parts[1],
        }
    )


def parse_coords(location):
    """Decimal coordinates after ' / ' -> lat and lon columns (west is negative)."""
    parts = location.str.extract(r"([\d.]+)°N\D*([\d.]+)°W")
    return pd.DataFrame({"lat": parts[0].astype(float), "lon": -parts[1].astype(float)})


def clean_nrhp(nrhp):
    """Readable columns, listing date, NRIS number, coordinates and a district flag."""
    df = nrhp.rename(columns=NRHP_NAMES)[list(NRHP_NAMES.values())]
    df = pd.concat(
        [df, split_listing(df["listing"]), parse_coords(df["location"])], axis=1
    )
    df["description"] = df["description"].str.replace(r"\[\d+\]", "", regex=True)
    # Wikipedia marks some listings with a "W" that read_html glues onto the name
    df["name"] = df["name"].str.replace(r"([a-z])W$", r"\1", regex=True)
    df["is_district"] = df["name"].str.contains("Historic District")
    return df.drop(columns=["listing", "location"])


def clean_markley(notes, manual):
    """Markley's 48 coded areas plus D1's hand-copied row, with a flag for D1."""
    df = pd.concat([notes[MARKLEY_COLUMNS], manual[MARKLEY_COLUMNS]], ignore_index=True)
    df["hand_copied"] = df["HOLC_ID"].isin(manual["HOLC_ID"])
    return df


def parse_percent(text):
    """'80%' or '95 %' -> 80.0, 95.0; blank -> NaN."""
    return text.str.extract(r"(\d+)")[0].astype(float)


def parse_price_range(text):
    """'5,500 - 9,500' -> 7500.0 (midpoint); a single price stays as it is."""
    parts = text.str.replace(",", "").str.extract(r"(\d+)(?:\D+(\d+))?").astype(float)
    return parts.mean(axis=1)


def construction_flags(text):
    """True/false columns for each material, plus the style note in parentheses."""
    low = text.str.lower()
    return pd.DataFrame(
        {
            "has_frame": low.str.contains("frame"),
            "has_brick": low.str.contains("brick"),
            "has_stucco": low.str.contains("stucco"),
            "has_stone": low.str.contains("stone"),
            "style_note": text.str.extract(r"\((.*?)\)")[0],
        }
    )


def clean_area_descriptions(ads, manual):
    """The four 1937 form fields for all 49 areas (D1 from the manual CSV), parsed into numbers and flags."""
    d1 = manual.rename(columns={"HOLC_ID": "label"})[["label"] + AD_TEXT_FIELDS]
    df = pd.concat([ads[["label"] + AD_TEXT_FIELDS], d1], ignore_index=True)
    df["pct_owner_1937"] = parse_percent(df["home_ownership"])
    df["occupancy_1937"] = parse_percent(df["occupancy"])
    df["price_1937"] = parse_price_range(df["price_range_dollars_1937"])
    df["price_1937_in_2024_dollars"] = df["price_1937"] * CPI_1937_TO_2024
    return pd.concat([df, construction_flags(df["construction"])], axis=1)


def build_tracts(shapes, acs):
    """Onondaga tract shapes with cleaned ACS columns and rates."""
    onondaga = shapes[shapes["COUNTYFP"] == COUNTY].drop(columns="COUNTYFP")
    return onondaga.merge(add_rates(clean_acs(acs)), on="GEOID")
