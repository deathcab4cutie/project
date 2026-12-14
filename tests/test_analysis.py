import pandas as pd
from redlining.analysis import outcomes_by_grade, recognition_by_grade


def test_outcomes_by_grade_drops_slivers_and_takes_medians():
    tracts = pd.DataFrame(
        {
            "GEOID": ["t1", "t2", "t3"],
            "graded_share": [0.9, 0.8, 0.01],
            "dominant_grade": ["D", "D", "A"],
            **{
                col: [10, 30, 99]
                for col in [
                    "median_income",
                    "median_home_value",
                    "pct_owner",
                    "pct_vacant",
                    "pct_poverty",
                    "pct_black",
                ]
            },
        }
    )
    out = outcomes_by_grade(tracts)
    assert list(out["dominant_grade"]) == ["D"]  # the 1% sliver tract is left out
    assert out["tracts"][0] == 2
    assert out["median_income"][0] == 20


def test_recognition_by_grade_percents_and_order():
    parcels = pd.DataFrame(
        {
            "SBL": ["1", "2", "3", "4"],
            "grade": ["D", "D", "A", None],
            "nr_listed": [True, False, False, False],
            "local_protected": [False, False, True, False],
            "is_vacant": [True, True, False, False],
            "yr_built": [1900, 1920, 1930, 1950],
        }
    )
    landmarks = pd.DataFrame({"grade": ["A", "A"]})
    out = recognition_by_grade(parcels, landmarks).set_index("grade")
    assert list(out.index) == ["A", "D", "Not graded"]
    assert out.loc["D", "pct_nr_listed"] == 50
    assert out.loc["D", "pct_vacant"] == 100
    assert out.loc["A", "landmarks"] == 2
