import pandas as pd

from redlining.charts import (
    baseline,
    by_grade,
    compare_sentence,
    fmt,
    gap_labels,
    land_use_shares,
    then_now_counts,
    tracts_per_grade,
)


def test_fmt_dollars_percent_and_missing():
    assert fmt(84947.4, "median_income") == "$84,947"
    assert fmt(42.06, "pct_poverty") == "42.1%"
    assert fmt(float("nan"), "pct_poverty") == "n/a"


def test_by_grade_reads_the_right_table():
    outcomes = pd.DataFrame(
        {"dominant_grade": ["A", "D"], "tracts": [4, 9], "pct_owner": [67.7, 15.3]}
    )
    recognition = pd.DataFrame(
        {"grade": ["A", "D"], "parcels": [100, 50], "pct_nr_listed": [20.0, 2.0]}
    )
    values, counts = by_grade("pct_owner", outcomes, recognition)
    assert values["D"] == 15.3 and counts["D"] == 9
    values, counts = by_grade("nr_listed", outcomes, recognition)
    assert values["A"] == 20.0 and counts["A"] == 100


def test_baseline_tract_median_and_parcel_rate():
    tracts = pd.DataFrame(
        {"graded_share": [0.9, 0.5, None], "pct_poverty": [10.0, 30.0, 99.0]}
    )
    parcels = pd.DataFrame({"is_vacant": [True, False, False, False]})
    # the ungraded tract is left out of the median
    assert baseline("pct_poverty", tracts, parcels) == 20
    assert baseline("is_vacant", tracts, parcels) == 25


def test_gap_labels_and_sentence():
    ratio, gap = gap_labels(40000, 80000, "median_income", "A")
    assert ratio == "0.5× grade A"
    assert gap == "$40,000 less"
    sentence = compare_sentence(
        "median_income", "D", "A", 40000, 80000, 50000, "the median"
    )
    assert "50% lower than grade A" in sentence
    assert "\\$40,000" in sentence  # $ escaped for Markdown


def test_land_use_shares_add_up_per_grade():
    parcels = pd.DataFrame(
        {
            "grade": ["A", "A", "A", "A", "D", "D", None],
            "LU_parcel": [
                "1 Family Res",
                "1 Family Res",
                "1 Family Res",
                "Parking lot",
                "Res vac land",
                "Vacant comm",
                "1 Family Res",
            ],
        }
    )
    shares = land_use_shares(parcels).set_index(["grade", "land_use"])
    assert shares.loc[("A", "Single-family homes"), "pct"] == 75
    assert shares.loc[("D", "Vacant land"), "pct"] == 100  # both vacant codes combined
    assert shares.loc[("A", "Parking lots"), "grade_label"] == "A (4 parcels)"


def test_counts_for_captions():
    then_vs_now = pd.DataFrame({"grade": ["A", "D"], "areas": [5, 6]})
    outcomes = pd.DataFrame({"dominant_grade": ["A", "D"], "tracts": [4, 9]})
    assert then_now_counts(then_vs_now, outcomes) == ("5 / 6", "4 / 9")
    tracts = pd.DataFrame({"dominant_grade": ["A", "D", "D"]})
    assert tracts_per_grade(tracts) == "A 1, B 0, C 0, D 2"
