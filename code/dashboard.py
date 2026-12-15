# code/dashboard.py
"""
Re(a)d Between the Lines: dashboard over the pipeline's tables in data/clean.

Run from the repo root:
    streamlit run code/dashboard.py

This file holds the widgets and the text. The tables, charts and maps are
built by the functions in redlining/charts.py.
"""

import os

import geopandas as gpd
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from redlining import charts
from redlining.analysis import recognition_by_grade
from redlining.settings import CLEAN_DIR, GRADE_ORDER


@st.cache_data
def load(name, geo=False):
    """Read one clean table; stop with a clear message if the pipeline hasn't been run."""
    path = os.path.join(CLEAN_DIR, f"{name}.parquet")
    if not os.path.exists(path):
        st.error(f"{path} not found. Run python code/project.py first.")
        st.stop()
    return gpd.read_parquet(path) if geo else pd.read_parquet(path)


st.set_page_config(page_title="Re(a)d Between the Lines", layout="wide")
st.title("Re(a)d Between the Lines")
st.caption("Syracuse's 1937 redlining map, 89 years later")
page = st.sidebar.radio(
    "Page", ["Head to head", "1937 vs. today", "Area spotlight", "Layered map"]
)

# ---------------------------------------------------------------------------
# Page 1. Head to head: compare two grades on one measure
# ---------------------------------------------------------------------------
if page == "Head to head":
    st.header("Head to head")
    pick = st.columns(3)
    col = pick[0].selectbox(
        "Measure", list(charts.MEASURES), format_func=charts.label_of
    )
    first = pick[1].selectbox("Grade", charts.GRADES, index=3)
    second = pick[2].selectbox("Compared with", charts.GRADES, index=0)

    # Parcel measures can be limited to old buildings; tract measures pick a baseline
    level = charts.MEASURES[col][1]
    pre_1937 = False
    scope = charts.BASELINES[0]
    if level == "parcel":
        pre_1937 = st.checkbox("Only buildings standing in 1937 (built before 1937)")
    else:
        scope = st.radio(
            "Baseline",
            charts.BASELINES,
            horizontal=True,
            help="Both use today's census (2020-2024). The first counts only the "
            "tracts that overlap the area HOLC graded in 1937, mostly the city. The "
            "second adds the suburbs and rural towns.",
        )

    parcels = charts.parcels_with_grades(load("parcels", geo=True), pre_1937)
    recognition = load("recognition")
    if pre_1937:
        # the saved table covers all years, so summarize pre-1937 buildings here
        recognition = recognition_by_grade(parcels, load("landmarks"))
    values, counts = charts.by_grade(col, load("outcomes"), recognition)
    base = charts.baseline(col, load("tracts"), parcels, scope)
    base_phrase = charts.baseline_phrase(col, scope)
    x, y = values[first], values[second]
    ratio, gap = charts.gap_labels(x, y, col, second)
    unit = "tracts" if level == "tract" else "parcels"

    cards = st.columns(4)
    cards[0].metric(f"Grade {first} ({counts[first]} {unit})", charts.fmt(x, col))
    cards[1].metric(f"Grade {second} ({counts[second]} {unit})", charts.fmt(y, col))
    cards[2].metric("Gap", ratio, delta=gap, delta_color="off", delta_arrow="off")
    cards[3].metric("Baseline", charts.fmt(base, col), help=base_phrase.capitalize())
    st.markdown(charts.compare_sentence(col, first, second, x, y, base, base_phrase))
    st.plotly_chart(charts.grade_bar_figure(col, values, counts, first, second, base))

    if level == "tract":
        how = (
            "Each bar is the typical (middle) value for today's neighborhoods, "
            "grouped by the grade their land got in 1937."
        )
        if col in ("median_income", "median_home_value"):
            how += " A few neighborhoods are missing this figure."
    else:
        how = (
            "Each bar is the share of today's properties, inside the areas that got "
            "each grade in 1937, that have this status."
        )
    st.caption(
        f"{how} The label on each bar says how many {unit} it's based on. The "
        f"dashed line is {base_phrase}. This shows a pattern, not proof that "
        "redlining caused it."
    )

# ---------------------------------------------------------------------------
# Page 2. 1937 vs. today: how each grade has changed
# ---------------------------------------------------------------------------
elif page == "1937 vs. today":
    st.header("1937 vs. today")
    choice = st.selectbox("Compare", list(charts.THEN_NOW))
    then_vs_now = load("then_vs_now")
    st.plotly_chart(charts.then_now_figure(then_vs_now, choice))
    areas, tracts = charts.then_now_counts(then_vs_now, load("outcomes"))
    st.caption(
        "Tan bars are 1937, from the appraisers' notes on each neighborhood. Blue "
        "bars are today, from the 2020-2024 census, for neighborhoods on land that "
        "got each grade in 1937. Each bar is the typical (middle) value. Prices are "
        "all in 2024 dollars, so 1937 prices are adjusted for inflation. For % Black "
        "in 1937 the bar is an average instead, because almost every area recorded "
        "0% except D3, the 15th Ward, at 95%. Based on "
        f"{areas} HOLC areas in 1937 and {tracts} census tracts today "
        "(A / B / C / D). This shows a pattern, not proof that redlining caused it."
    )

    st.subheader("What the land is used for today")
    shares = charts.land_use_shares(load("parcels"))
    st.plotly_chart(charts.land_use_figure(shares))
    st.caption(
        "Each bar is every property today inside the areas that got that grade in "
        "1937, split by what the city's records say the land is used for. This "
        "shows a pattern, not proof that redlining caused it."
    )

    st.subheader("Today's neighborhoods, colored by their 1937 grade")
    left, right = st.columns(2)
    x = left.selectbox(
        "Across", charts.TRACT_MEASURES, index=5, format_func=charts.label_of
    )
    y = right.selectbox("Up", charts.TRACT_MEASURES, format_func=charts.label_of)
    dots = charts.scatter_tracts(load("tracts"), x, y)
    st.plotly_chart(charts.scatter_figure(dots, x, y))
    st.caption(
        f"Each dot is one of {len(dots)} census tracts (2020-2024), colored by the "
        "grade most of its land got in 1937. Bigger dots have more people. Tracts "
        f"per grade: {charts.tracts_per_grade(dots)}. If the colors bunch together, "
        "the 1937 grade still lines up with life there today. This shows a "
        "pattern, not proof that redlining caused it."
    )

# ---------------------------------------------------------------------------
# Page 3. Area spotlight: one 1937 area, then and now
# ---------------------------------------------------------------------------
elif page == "Area spotlight":
    st.header("Area spotlight")
    areas = charts.sorted_areas(load("areas_1937", geo=True))
    labels = list(areas["label"])
    grade_of = dict(zip(areas["label"], areas["grade"]))
    label = st.selectbox(
        "HOLC area",
        labels,
        index=labels.index("D3") if "D3" in labels else 0,
        format_func=lambda a: f"{a} (grade {grade_of[a]})",
    )
    area = areas[areas["label"] == label]

    st.subheader("What the appraisers recorded in 1937")
    st.dataframe(charts.recorded_1937(area.iloc[0]))

    st.subheader("The same place today: census tracts that cover it")
    tracts = load("tracts", geo=True)
    near = charts.tracts_covering(area, tracts)
    st.dataframe(charts.today_table(near, tracts), hide_index=True)

    st.subheader("Its buildings today")
    parcels = charts.parcels_with_grades(load("parcels", geo=True))
    inside = parcels[parcels["holc_label"] == label]
    old = inside[inside["yr_built"] < 1937]
    if inside.empty:
        st.info(
            "There are no property records for this area. It's most likely "
            "outside today's Syracuse city limits."
        )
    else:
        cards = st.columns(4)
        cards[0].metric("Parcels", f"{len(inside):,}")
        cards[1].metric(
            "On the National Register",
            charts.pct(inside["nr_listed"]),
            delta=f"city: {charts.pct(parcels['nr_listed'])}",
            delta_color="off",
            delta_arrow="off",
        )
        cards[2].metric(
            "Built before 1937, not listed",
            f"{(~old['nr_listed']).sum():,} of {len(old):,}",
            delta_arrow="off",
        )
        cards[3].metric(
            "Vacant parcels",
            charts.pct(inside["is_vacant"]),
            delta=f"city: {charts.pct(parcels['is_vacant'])}",
            delta_color="off",
        )
    m = charts.spotlight_map(area, near, inside)
    st_folium(m, height=500, use_container_width=True, returned_objects=[])
    st.caption(
        f"The shaded shape is {label} as HOLC drew it in 1937. Dashed lines are "
        "today's census tracts that overlap it. Each dot is a property today: blue "
        "is on the National Register of Historic Places, red was built before 1937 "
        "but isn't listed, and gray is everything else."
    )

# ---------------------------------------------------------------------------
# Page 4. Layered map: the 1937 grades over today's census
# ---------------------------------------------------------------------------
elif page == "Layered map":
    st.header("Layered map: 1937 over today")
    today, then = st.columns(2)
    with today:
        st.subheader("Today")
        show_tracts = st.checkbox("Census tracts (2020-2024)", value=True)
        col = st.selectbox(
            "Shade tracts by",
            charts.TRACT_MEASURES,
            index=charts.TRACT_MEASURES.index("pct_poverty"),
            format_func=charts.label_of,
        )
    with then:
        st.subheader("1937 HOLC map")
        holc_style = st.radio(
            "Neighborhoods as HOLC drew and graded them in 1937",
            ["Off", "Outlines", "Striped"],
            index=1,
            horizontal=True,
        )
        grades = st.multiselect(
            "Grades to draw", GRADE_ORDER[:6], default=charts.GRADES
        )
        st.caption(
            'HOLC\'s own labels: 🟩 A "Best" · 🟦 B "Still desirable" · '
            '🟨 C "Declining" · '
            '🟥 D "Hazardous" · 🟪 Commercial (indigo) · 🟣 Industrial (purple)'
        )
    show = st.columns(3)
    show_landmarks = show[0].checkbox("Landmarks", value=True)
    show_listed = show[1].checkbox("Parcels on the National Register")
    show_vacant = show[2].checkbox("Vacant parcels")

    # Build the map one layer at a time, bottom to top
    m = charts.base_map()
    if show_tracts:
        charts.add_tracts(m, load("tracts", geo=True), col)
    if holc_style != "Off":
        charts.add_holc(m, load("holc", geo=True), grades, holc_style)
    if show_listed:
        charts.add_parcel_dots(m, load("parcels", geo=True), "nr_listed", "#3b6e8f")
    if show_vacant:
        charts.add_parcel_dots(m, load("parcels", geo=True), "is_vacant", "#222222")
    if show_landmarks:
        charts.add_landmarks(m, load("landmarks", geo=True))
    st_folium(m, height=600, use_container_width=True, returned_objects=[])
    st.caption(
        "The colored shapes are the neighborhoods HOLC graded in 1937; blank "
        "spaces weren't graded (mostly parks, cemeteries, campuses and rail yards). "
        "Underneath, today's neighborhoods are shaded by the measure you picked. If "
        "the shading changes where the 1937 lines are, the old boundaries still "
        "show up today. White circles are National Register landmarks: hover for "
        "details, click for a description. Blue dots are properties counted as "
        "historic, including every building inside a historic district. Black dots "
        "are vacant properties. This shows a pattern, not proof that redlining "
        "caused it."
    )
