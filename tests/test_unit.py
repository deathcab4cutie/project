"""Unit tests — each function on small inputs you can check by hand.

Write tests like these for the functions in your project.
"""
# ruff: noqa: EXE002

import pandas as pd
from redlining.features import build_tracts
from redlining.settings import ACS_VARS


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
