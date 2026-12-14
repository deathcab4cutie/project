# code/dashboard.py
"""Read Between the Lines: dashboard over the pipeline's tables in data/clean."""

import os

import folium
import geopandas as gpd
import pandas as pd
import plotly.express as px
import streamlit as st
from branca.colormap import LinearColormap
from folium.plugins.pattern import StripePattern
from streamlit_folium import st_folium

from redlining.analysis import recognition_by_grade
from redlining.settings import CLEAN_DIR, GRADE_ORDER, MIN_GRADED_SHARE

GRADE_COLORS = {
    "A": "#76a865",
    "B": "#7cb5bd",
    "C": "#e3c84b",
    "D": "#d9533c",
    "Commercial": "#4b0082",  # indigo, stands out from the grayscale tracts
    "Industrial": "#8a2be2",  # a brighter purple
    "Not graded": "#d0d0d0",
}
GRADES = ["A", "B", "C", "D"]
UTM = 32618  # meters, so overlap areas are real

# Today's measures: (label, level). "tract" measures are medians across census
# tracts; "parcel" measures are the percent of tax parcels that are True.
MEASURES = {
    "median_income": ("Median household income ($)", "tract"),
    "median_home_value": ("Median home value ($)", "tract"),
    "pct_owner": ("Owner-occupied homes (%)", "tract"),
    "pct_vacant": ("Vacant homes (%)", "tract"),
    "pct_poverty": ("People in poverty (%)", "tract"),
    "pct_black": ("Black residents (%)", "tract"),
    "nr_listed": ("Parcels on the National Register (%)", "parcel"),
    "local_protected": ("Parcels locally protected (%)", "parcel"),
    "is_vacant": ("Vacant parcels (%)", "parcel"),
}
# On the layered map these scales run the other way, so darker shading
# means lower income, lower home values and fewer owners.
FLIPPED = {"median_income", "median_home_value", "pct_owner"}

# Both baselines use today's census (ACS 2020-2024); they differ in which tracts count.
BASELINES = [
    "Today's tracts in the 1937 map area (77)",
    "Today's tracts across Onondaga County (142)",
]

# What the appraisers recorded, for the area spotlight
AREA_FIELDS = {
    "P_BLACK": "Black residents (%)",
    "P_FB": "Foreign-born (%)",
    "FB_GROUP": "Foreign-born groups",
    "OCC_CLASS": "Occupational class",
    "home_ownership": "Home ownership",
    "occupancy": "Occupancy",
    "construction": "Construction",
    "REPAIR": "Repair",
    "MID_AGE": "Typical building age (years)",
    "price_range_dollars_1937": "Price range (1937 $)",
    "price_1937_in_2024_dollars": "Midpoint price (2024 $)",
    "MORT_AV": "Mortgage availability",
}
STATUS_COLORS = {
    "On the National Register": "#3b6e8f",
    "Built before 1937, not listed": "#d9533c",
    "Other": "#bbbbbb",
}


@st.cache_data
def load(name, geo=False):
    """Read one clean table; stop with a clear message if the pipeline hasn't been run."""
    path = os.path.join(CLEAN_DIR, f"{name}.parquet")
    if not os.path.exists(path):
        st.error(f"{path} not found. Run python code/project.py first.")
        st.stop()
    return gpd.read_parquet(path) if geo else pd.read_parquet(path)


def parcels(pre_1937=False):
    """Parcels with blank grades named 'Not graded'; optionally only pre-1937 buildings."""
    p = load("parcels", geo=True)
    p = p.assign(grade=p["grade"].fillna("Not graded"))
    return p[p["yr_built"] < 1937] if pre_1937 else p


# Where each parcel measure lives in the recognition table
RECOGNITION_COLUMNS = {
    "nr_listed": "pct_nr_listed",
    "local_protected": "pct_local_protected",
    "is_vacant": "pct_vacant",
}


def by_grade(col, pre_1937=False):
    """Value and count per grade, read from the pipeline's summary tables."""
    if MEASURES[col][1] == "tract":
        table = load("outcomes").set_index("dominant_grade")
        return table[col], table["tracts"]
    if pre_1937:
        # the saved table covers all years, so summarize pre-1937 buildings here
        table = recognition_by_grade(parcels(pre_1937=True), load("landmarks"))
    else:
        table = load("recognition")
    table = table.set_index("grade")
    return table[RECOGNITION_COLUMNS[col]], table["parcels"]


def baseline(col, pre_1937=False, scope=BASELINES[0]):
    """The value to compare against: a median across tracts, or all city parcels."""
    if MEASURES[col][1] == "parcel":
        return parcels(pre_1937)[col].mean() * 100
    tracts = load("tracts")
    if scope == BASELINES[0]:
        tracts = tracts[tracts["graded_share"].notna()]
    return tracts[col].median()


def fmt(value, col):
    """Dollars or percent, depending on the measure."""
    if pd.isna(value):
        return "n/a"
    return f"${value:,.0f}" if "$" in MEASURES[col][0] else f"{value:.1f}%"


def head_to_head_page():
    st.header("Head to head")
    pick = st.columns(3)
    col = pick[0].selectbox(
        "Measure", list(MEASURES), format_func=lambda c: MEASURES[c][0]
    )
    first = pick[1].selectbox("Grade", GRADES, index=3)
    second = pick[2].selectbox("Compared with", GRADES, index=0)

    label, level = MEASURES[col]
    pre_1937 = False
    scope = BASELINES[0]
    if level == "parcel":
        pre_1937 = st.checkbox("Only buildings standing in 1937 (built before 1937)")
    else:
        scope = st.radio(
            "Baseline",
            BASELINES,
            horizontal=True,
            help="Both use today's census (2020-2024). The first counts only the "
            "tracts that overlap the area HOLC graded in 1937, mostly the city. The "
            "second adds the suburbs and rural towns.",
        )
    unit = "tracts" if level == "tract" else "parcels"
    values, counts = by_grade(col, pre_1937)
    base = baseline(col, pre_1937, scope)
    base_name = scope.lower() if level == "tract" else "all city parcels"
    x, y = values[first], values[second]

    diff = x - y
    if "$" in label:
        gap = f"${abs(diff):,.0f} {'more' if diff > 0 else 'less'}"
    else:
        gap = f"{abs(diff):.1f} points {'higher' if diff > 0 else 'lower'}"
    ratio = f"{x / y:.1f}× grade {second}" if y > 0 else "n/a"

    cards = st.columns(4)
    cards[0].metric(f"Grade {first} ({counts[first]} {unit})", fmt(x, col))
    cards[1].metric(f"Grade {second} ({counts[second]} {unit})", fmt(y, col))
    cards[2].metric("Gap", ratio, delta=gap, delta_color="off")
    cards[3].metric(f"Baseline: {base_name}", fmt(base, col))
    st.markdown(
        f"**{label} in grade {first} {unit}: {fmt(x, col)}, compared with "
        f"{fmt(y, col)} in grade {second} and {fmt(base, col)} across {base_name}.**"
    )

    shown = values.reindex(GRADE_ORDER).dropna().round(1).reset_index()
    shown.columns = ["grade", "value"]
    shown["n"] = "n = " + shown["grade"].map(counts).astype(str)
    colors = {
        g: GRADE_COLORS[g] if g in (first, second) else "#dddddd"
        for g in shown["grade"]
    }
    fig = px.bar(
        shown,
        x="grade",
        y="value",
        color="grade",
        text="n",
        color_discrete_map=colors,
        labels={"grade": "1937 grade", "value": label},
    )
    fig.add_hline(
        y=base, line_dash="dash", annotation_text=f"Baseline: {fmt(base, col)}"
    )
    st.plotly_chart(fig.update_layout(showlegend=False))
    st.caption(
        "Tract measures use today's census (2020-2024): medians across tracts at "
        f"least {MIN_GRADED_SHARE:.0%} graded, grouped by the 1937 grade covering "
        "most of each tract (n counts every tract in the grade; a few have no "
        "income or home value figure). Parcel measures are the percent of parcels "
        "in each grade's areas. An association, not proof of cause."
    )


def spotlight_page():
    st.header("Area spotlight")
    areas = load("areas_1937", geo=True)
    areas = areas.assign(order=areas["grade"].map(GRADE_ORDER.index))
    areas = areas.sort_values(["order", "label"])
    labels = list(areas["label"])
    grade_of = dict(zip(areas["label"], areas["grade"]))
    label = st.selectbox(
        "HOLC area",
        labels,
        index=labels.index("D3") if "D3" in labels else 0,
        format_func=lambda a: f"{a} (grade {grade_of[a]})",
    )
    area = areas[areas["label"] == label]
    row = area.iloc[0]

    st.subheader("What the appraisers recorded in 1937")
    recorded = {}
    for col, name in AREA_FIELDS.items():
        value = row[col]
        if pd.isna(value):
            recorded[name] = "not recorded"
        elif isinstance(value, float):
            recorded[name] = f"{value:,.1f}"  # 24722.65625 -> 24,722.7
        else:
            recorded[name] = str(value)
    st.dataframe(pd.Series(recorded, name="1937"))

    st.subheader("The same place today: census tracts that cover it")
    tracts = load("tracts", geo=True)
    area_m = area.to_crs(UTM).geometry.iloc[0]
    share = tracts.to_crs(UTM).intersection(area_m).area / area_m.area * 100
    near = tracts.assign(share_of_area=share)
    near = near[near["share_of_area"] >= 5].sort_values(
        "share_of_area", ascending=False
    )
    cols = [
        "median_income",
        "pct_poverty",
        "pct_owner",
        "pct_vacant",
        "median_home_value",
    ]
    today = near[["NAME", "share_of_area"] + cols].copy()
    today["NAME"] = today["NAME"].str.split(";").str[0]
    on_map = tracts[tracts["graded_share"].notna()]
    medians = pd.DataFrame(
        [
            ["Median, tracts on the 1937 map", float("nan")]
            + list(on_map[cols].median())
        ],
        columns=today.columns,
    )
    today = pd.concat([today, medians], ignore_index=True)
    today = today.rename(columns={"NAME": "Tract", "share_of_area": "% of the area"})
    today = today.rename(columns={c: MEASURES[c][0] for c in cols})
    st.dataframe(today.round(1), hide_index=True)

    st.subheader("Its buildings today")
    p = parcels()
    inside = p[p["holc_label"] == label]
    old = inside[inside["yr_built"] < 1937]
    if inside.empty:
        st.info(
            "The city's parcel data has no parcels in this area; it most likely lies "
            "outside today's Syracuse city limits."
        )
    else:
        cards = st.columns(4)
        cards[0].metric("Parcels", f"{len(inside):,}")
        cards[1].metric(
            "On the National Register",
            f"{inside['nr_listed'].mean() * 100:.1f}%",
            delta=f"city: {p['nr_listed'].mean() * 100:.1f}%",
            delta_color="off",
        )
        cards[2].metric(
            "Built before 1937, not listed",
            f"{(~old['nr_listed']).sum():,} of {len(old):,}",
        )
        cards[3].metric(
            "Vacant parcels",
            f"{inside['is_vacant'].mean() * 100:.1f}%",
            delta=f"city: {p['is_vacant'].mean() * 100:.1f}%",
            delta_color="off",
        )

    inside = inside.assign(status="Other")
    inside.loc[inside["yr_built"] < 1937, "status"] = "Built before 1937, not listed"
    inside.loc[inside["nr_listed"], "status"] = "On the National Register"
    center = area.to_crs(UTM).centroid.to_crs(4326).iloc[0]
    m = folium.Map(location=[center.y, center.x], zoom_start=15, tiles="OpenStreetMap")
    folium.GeoJson(
        area[["label", "grade", "geometry"]],
        style_function=lambda f: {
            "fillColor": GRADE_COLORS.get(f["properties"]["grade"], "#999999"),
            "color": "#333333",
            "weight": 1.5,
            "fillOpacity": 0.25,
        },
    ).add_to(m)
    folium.GeoJson(
        near[["NAME", "geometry"]],
        style_function=lambda f: {
            "fill": False,
            "color": "#555555",
            "weight": 1,
            "dashArray": "5 5",
        },
        tooltip=folium.GeoJsonTooltip(["NAME"], aliases=["Tract"]),
    ).add_to(m)
    if not inside.empty:
        folium.GeoJson(
            inside[["SBL", "status", "geometry"]],
            marker=folium.CircleMarker(radius=3),
            style_function=lambda f: {
                "fillColor": STATUS_COLORS[f["properties"]["status"]],
                "color": STATUS_COLORS[f["properties"]["status"]],
                "fillOpacity": 0.9,
                "weight": 0,
            },
            tooltip=folium.GeoJsonTooltip(["status"], aliases=[""]),
        ).add_to(m)
    st_folium(m, height=500, use_container_width=True, returned_objects=[])
    st.caption(
        f"Shaded: {label} as drawn in 1937. Dashed: today's census tracts covering "
        "at least 5% of it. Dots: today's parcels, blue = on the National Register, "
        "red = built before 1937 and not listed, gray = other."
    )


def layered_map_page():
    st.header("Layered map: 1937 over today")
    today, then = st.columns(2)
    with today:
        st.subheader("Today")
        show_tracts = st.checkbox("Census tracts (2020-2024)", value=True)
        tract_measures = [c for c in MEASURES if MEASURES[c][1] == "tract"]
        col = st.selectbox(
            "Shade tracts by",
            tract_measures,
            index=tract_measures.index("pct_poverty"),
            format_func=lambda c: MEASURES[c][0],
        )
    with then:
        st.subheader("1937 HOLC map")
        holc_style = st.radio(
            "Neighborhoods as HOLC drew and graded them in 1937",
            ["Off", "Outlines", "Striped"],
            index=1,
            horizontal=True,
        )
        grades = st.multiselect("Grades to draw", GRADE_ORDER[:6], default=GRADES)
        st.caption(
            '🟩 A "Best" · 🟦 B "Still desirable" · 🟨 C "Declining" · '
            '🟥 D "Hazardous" · 🟪 Commercial (indigo) · 🟣 Industrial (purple)'
        )
    show = st.columns(3)
    show_landmarks = show[0].checkbox("Landmarks", value=True)
    show_listed = show[1].checkbox("Parcels on the National Register")
    show_vacant = show[2].checkbox("Vacant parcels")

    m = folium.Map(location=[43.045, -76.15], zoom_start=13, tiles="OpenStreetMap")
    if show_tracts:
        tracts = load("tracts", geo=True)
        tracts = tracts[tracts["graded_share"].notna()][
            ["GEOID", "NAME", col, "geometry"]
        ].round({col: 1})
        # Medium gray to near-black, darker than the built-in "Greys" scale,
        # so the tracts stand out against the street map.
        grays = ["#bdbdbd", "#252525"]
        if col in FLIPPED:
            grays = grays[::-1]
        scale = LinearColormap(
            grays,
            vmin=tracts[col].min(),
            vmax=tracts[col].max(),
            caption=MEASURES[col][0],
        )
        scale.add_to(m)
        folium.GeoJson(
            tracts,
            style_function=lambda f: {
                "fillColor": "lightgray"
                if f["properties"][col] is None
                else scale(f["properties"][col]),
                "color": "#333333",
                "weight": 0.5,
                "fillOpacity": 0.75,
            },
            tooltip=folium.GeoJsonTooltip(
                ["NAME", col], aliases=["", MEASURES[col][0]]
            ),
        ).add_to(m)
    holc = load("holc", geo=True)
    holc = holc[holc["grade"].isin(grades)][["label", "grade", "geometry"]]
    fill = 1 if holc_style == "Striped" else 0  # "Outlines" hides the stripes
    if holc_style != "Off" and not holc.empty:
        # One stripe pattern per grade, in the grade's color; the gaps between
        # stripes are see-through, so today's shading shows underneath.
        stripes = {}
        for grade in holc["grade"].unique():
            stripes[grade] = StripePattern(
                angle=-45, color=GRADE_COLORS[grade], opacity=0.9, space_opacity=0
            )
            stripes[grade].add_to(m)
        folium.GeoJson(
            holc,
            style_function=lambda f: {
                "fillPattern": stripes[f["properties"]["grade"]],
                "color": GRADE_COLORS[f["properties"]["grade"]],
                "weight": 1.5,
                "fillOpacity": fill,
            },
            tooltip=folium.GeoJsonTooltip(
                ["label", "grade"], aliases=["Area", "Grade"]
            ),
        ).add_to(m)
    if show_listed or show_vacant:
        p = parcels()
        for flag, on, color in [
            ("nr_listed", show_listed, "#3b6e8f"),
            ("is_vacant", show_vacant, "#222222"),
        ]:
            if on:
                folium.GeoJson(
                    p[p[flag]][["SBL", "geometry"]],
                    marker=folium.CircleMarker(
                        radius=2,
                        color=color,
                        fill_color=color,
                        fill_opacity=0.8,
                        weight=0,
                    ),
                ).add_to(m)
    if show_landmarks:
        landmarks = load("landmarks", geo=True)
        for row in landmarks.itertuples():
            folium.CircleMarker(
                [row.lat, row.lon],
                radius=5,
                color="#222222",
                fill=True,
                fill_color="white",
                fill_opacity=1,
                tooltip=row.name,
            ).add_to(m)
    st_folium(m, height=600, use_container_width=True, returned_objects=[])
    st.caption(
        "Blank spaces were not graded in 1937 (for example parks, cemeteries, "
        "campuses, rail yards and land not yet built up). "
        "Tracts shown are the 77 that touch the 1937 map. Use Outlines to see whether "
        "today's shading follows the 1937 boundaries; use Striped to see the 1937 "
        "grades with today's shading still visible between the stripes. "
        "White circles: the 127 National Register listings (one "
        "per building or district). Blue dots: every parcel counted as listed, "
        "including each parcel inside a historic district. Black dots: vacant "
        "parcels. An association, not proof of cause."
    )


def main():
    st.set_page_config(page_title="Re(a)d Between the Lines", layout="wide")
    st.title("Re(a)d Between the Lines")
    st.caption("Syracuse's 1937 redlining map, 89 years later")
    pages = {
        "Head to head": head_to_head_page,
        "Area spotlight": spotlight_page,
        "Layered map": layered_map_page,
    }
    page = st.sidebar.radio("Page", list(pages))
    pages[page]()


if __name__ == "__main__":
    main()
