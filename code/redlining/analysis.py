"""Summaries by HOLC grade: today's outcomes for tracts, and historic recognition for parcels."""

from redlining.settings import GRADE_ORDER, MIN_GRADED_SHARE


def outcomes_by_grade(tracts, min_share=MIN_GRADED_SHARE):
    """Median ACS outcomes for tracts at least min_share graded, by dominant grade."""
    graded = tracts[tracts["graded_share"] >= min_share]
    out = graded.groupby("dominant_grade").agg(
        tracts=("GEOID", "count"),
        median_income=("median_income", "median"),
        median_home_value=("median_home_value", "median"),
        pct_owner=("pct_owner", "median"),
        pct_vacant=("pct_vacant", "median"),
        pct_poverty=("pct_poverty", "median"),
        pct_black=("pct_black", "median"),
    )
    return out.reset_index()


def recognition_by_grade(parcels, landmarks):
    """Parcel counts, % listed, % locally protected, % vacant and landmark counts, by grade."""
    parcels = parcels.assign(grade=parcels["grade"].fillna("Not graded"))
    out = parcels.groupby("grade").agg(
        parcels=("SBL", "count"),
        pct_nr_listed=("nr_listed", "mean"),
        pct_local_protected=("local_protected", "mean"),
        pct_vacant=("is_vacant", "mean"),
        median_year_built=("yr_built", "median"),
    )
    out[["pct_nr_listed", "pct_local_protected", "pct_vacant"]] *= 100
    out["landmarks"] = landmarks["grade"].fillna("Not graded").value_counts()
    out["landmarks"] = out["landmarks"].fillna(0).astype(int)
    return out.reindex(GRADE_ORDER).dropna(how="all").reset_index()
