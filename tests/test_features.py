import pandas as pd

from redlining.features import (
    add_rates,
    build_tracts,
    clean_acs,
    clean_holc,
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
from redlining.settings import ACS_VARS


def test_clean_acs_turns_census_codes_into_missing():
    raw = pd.DataFrame({code: ["10"] for code in ACS_VARS})
    raw["B19013_001E"] = "-666666666"
    raw[["NAME", "state", "county", "tract"]] = ["Tract 14", "36", "067", "001400"]
    df = clean_acs(raw)
    assert df["GEOID"][0] == "36067001400"
    assert pd.isna(df["median_income"][0])
    assert df["pop_total"][0] == 10


def test_rate_is_missing_when_whole_is_zero():
    result = rate(pd.Series([5, 0]), pd.Series([10, 0]))
    assert result[0] == 50
    assert pd.isna(result[1])


def test_add_rates_adds_percent_columns():
    df = add_rates(
        clean_acs(
            pd.DataFrame(
                {
                    **{code: ["10"] for code in ACS_VARS},
                    "NAME": ["T"],
                    "state": ["36"],
                    "county": ["067"],
                    "tract": ["000100"],
                }
            )
        )
    )
    assert df["pct_owner"][0] == 100


def test_clean_holc_fills_ungraded_areas():
    holc = pd.DataFrame(
        {"grade": ["D", None], "label": ["D3", "Commercial"], "category_id": [4, 205]}
    )
    df = clean_holc(holc)
    assert list(df["grade"]) == ["D", "Commercial"]
    assert df["UNIQUE_ID"][0] == "NY_Syracuse_D3"


def test_clean_year_built_zero_is_missing():
    result = clean_year_built(pd.Series([0, 1924]))
    assert pd.isna(result[0])
    assert result[1] == 1924


def test_clean_parcels_status_flags():
    parcels = pd.DataFrame(
        {
            "yr_built": [1900, 0],
            "NREligible": ["NR Listed", " "],
            "LPSS": [" ", "Local Protected Site or Local District"],
            "IPSVacant": [" ", "Residential"],
        }
    )
    df = clean_parcels(parcels)
    assert list(df["nr_listed"]) == [True, False]
    assert list(df["local_protected"]) == [False, True]
    assert list(df["is_vacant"]) == [False, True]
    assert df["round_year"][0]


def test_split_listing():
    df = split_listing(pd.Series(["November 16, 1978 (#78001890)"]))
    assert df["date_listed"][0] == pd.Timestamp("1978-11-16")
    assert df["nris"][0] == "78001890"


def test_parse_coords_makes_west_negative():
    df = parse_coords(
        pd.Series(["S. Clinton St. 43°02′49″N 76°09′18″W / 43.046944°N 76.155°W"])
    )
    assert df["lat"][0] == 43.046944
    assert df["lon"][0] == -76.155


def test_parse_percent():
    result = parse_percent(pd.Series(["80%", "95 %", None]))
    assert list(result[:2]) == [80.0, 95.0]
    assert pd.isna(result[2])


def test_parse_price_range_midpoint():
    result = parse_price_range(pd.Series(["5,500 - 9,500", "$1,000-3,000", "4,000"]))
    assert list(result) == [7500.0, 2000.0, 4000.0]


def test_construction_flags():
    df = construction_flags(
        pd.Series(["(Spanish architecture) Stucco and brick veneer"])
    )
    assert df["has_stucco"][0] and df["has_brick"][0]
    assert not df["has_frame"][0]
    assert df["style_note"][0] == "Spanish architecture"


def test_build_tracts_keeps_onondaga_only():
    shapes = pd.DataFrame(
        {"GEOID": ["36067000100", "36001000100"], "COUNTYFP": ["067", "001"]}
    )
    acs = pd.DataFrame(
        {
            **{code: ["10"] for code in ACS_VARS},
            "NAME": ["T"],
            "state": ["36"],
            "county": ["067"],
            "tract": ["000100"],
        }
    )
    df = build_tracts(shapes, acs)
    assert list(df["GEOID"]) == ["36067000100"]
    assert df["pct_owner"][0] == 100


def test_clean_nrhp_drops_wikipedia_w_marker():
    nrhp = pd.DataFrame(
        {
            "Name on the Register": [
                "Ashton HouseW",
                "Lustron House Westchester Deluxe Model 02",
                "Armory Square Historic District",
            ],
            "Date listed[4]": ["November 16, 1978 (#78001890)"] * 3,
            "Location": ["43.05°N 76.15°W"] * 3,
            "Neighborhood": ["Westside"] * 3,
            "Description": ["Text[5]"] * 3,
        }
    )
    df = clean_nrhp(nrhp)
    assert list(df["name"]) == [
        "Ashton House",
        "Lustron House Westchester Deluxe Model 02",
        "Armory Square Historic District",
    ]
    assert list(df["is_district"]) == [False, False, True]
