import pandas as pd

from redlining.features import add_rates, clean_acs, rate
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
    df = add_rates(clean_acs(pd.DataFrame(
        {**{code: ["10"] for code in ACS_VARS}, "NAME": ["T"], "state": ["36"], "county": ["067"], "tract": ["000100"]}
    )))
    assert df["pct_owner"][0] == 100