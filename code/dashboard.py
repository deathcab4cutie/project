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

# 1937 vs. today: each choice is (1937 column, today's column) in then_vs_now
THEN_NOW = {
    "Owner-occupied homes (%)": ("pct_owner_1937", "pct_owner"),
    "Home price (in 2024 $)": ("price_1937_in_2024_dollars", "median_home_value"),
    "Black residents (%)": ("avg_pct_black_1937", "pct_black"),
}
YEAR_COLORS = {"1937": "#b8a47e", "Today": "#3b6e8f"}

# Group the city's land-use codes into a few plain categories
LAND_USE = {
    "1 Family Res": "Single-family homes",
    "2 Family Res": "2-3 family homes",
    "3 Family Res": "2-3 family homes",
    "Apartment": "Apartments",
    "Res vac land": "Vacant land",
    "Vacant comm": "Vacant land",
    "Parking lot": "Parking lots",
}
LAND_USE_ORDER = [
    "Single-family homes",
    "2-3 family homes",
    "Apartments",
    "Vacant land",
    "Parking lots",
    "Everything else",
]
LAND_USE_COLORS = {
    "Single-family homes": "#3b6e8f",
    "2-3 family homes": "#7fa7c2",
    "Apartments": "#c5d8e6",
    "Vacant land": "#d9533c",
    "Parking lots": "#8c2d1f",
    "Everything else": "#bbbbbb",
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
    cards[2].metric("Gap", ratio, delta=gap, delta_color="off", delta_arrow="off")
    cards[3].metric("Baseline", fmt(base, col), help=base_name.capitalize())
    # The baseline in words, for the sentence
    if level == "parcel":
        base_phrase = "the rate for all city parcels"
    elif scope == BASELINES[0]:
        base_phrase = "the median for all 77 tracts in the 1937 map area"
    else:
        base_phrase = "the median for all 142 tracts in Onondaga County"

    # "58% lower than" reads more easily than "0.4x"
    if y > 0 and x < y:
        compare = f"{1 - x / y:.0%} lower than"
    elif y > 0:
        compare = f"{x / y:.1f}× as high as"
    else:
        compare = "higher than"

    name = label.split(" (")[0]  # drop the unit: "Median household income ($)"
    side = "above" if x > base else "below"
    sentence = (
        f"**{name} in grade {first}: {fmt(x, col)}.** That's {compare} grade "
        f"{second} ({fmt(y, col)}) and {side} {base_phrase} ({fmt(base, col)})."
    )
    # Markdown reads text between two $ signs as a math formula, so escape them
    st.markdown(sentence.replace("$", "\\$"))

    shown = values.reindex(GRADE_ORDER).dropna().round(1).reset_index()
    shown.columns = ["grade", "value"]
    shown["n"] = shown["grade"].map(counts).astype(str) + f" {unit}"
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
            "There are no property records for this area. It's most likely "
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
            delta_arrow="off",
        )
        cards[2].metric(
            "Built before 1937, not listed",
            f"{(~old['nr_listed']).sum():,} of {len(old):,}",
            delta_arrow="off",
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
        f"The shaded shape is {label} as HOLC drew it in 1937. Dashed lines are "
        "today's census tracts that overlap it. Each dot is a property today: blue "
        "is on the National Register of Historic Places, red was built before 1937 "
        "but isn't listed, and gray is everything else."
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
            'HOLC\'s own labels: 🟩 A "Best" · 🟦 B "Still desirable" · '
            '🟨 C "Declining" · '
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
            # Hover: name, year listed and neighborhood; click: the description
            details = f"<b>{row.name}</b><br>Listed {row.date_listed.year}"
            if pd.notna(row.neighborhood):
                details += f" · {row.neighborhood}"
            popup = None
            if pd.notna(row.description):
                popup = folium.Popup(row.description, max_width=300)
            folium.CircleMarker(
                [row.lat, row.lon],
                radius=5,
                color="#222222",
                fill=True,
                fill_color="white",
                fill_opacity=1,
                tooltip=details,
                popup=popup,
            ).add_to(m)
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


def then_now_page():
    st.header("1937 vs. today")
    choice = st.selectbox("Compare", list(THEN_NOW))
    then_col, now_col = THEN_NOW[choice]
    tvn = load("then_vs_now").round(1)

    # One row per grade and year, so Plotly can put the two bars side by side
    long = tvn.melt(
        id_vars="grade",
        value_vars=[then_col, now_col],
        var_name="year",
        value_name="value",
    )
    long["year"] = long["year"].map({then_col: "1937", now_col: "Today"})
    fig = px.bar(
        long,
        x="grade",
        y="value",
        color="year",
        barmode="group",
        color_discrete_map=YEAR_COLORS,
        labels={"grade": "1937 grade", "value": choice, "year": ""},
    )
    st.plotly_chart(fig)
    # How many 1937 areas and today's tracts each grade's bars are based on
    tracts_today = load("outcomes").set_index("dominant_grade")["tracts"]
    areas = " / ".join(tvn["areas"].astype(str))
    tracts = " / ".join(tvn["grade"].map(tracts_today).astype(str))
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

    land_use_chart()
    scatter_chart()


def land_use_chart():
    st.subheader("What the land is used for today")
    p = load("parcels")
    p = p[p["grade"].isin(GRADES)]
    p["land_use"] = p["LU_parcel"].map(LAND_USE).fillna("Everything else")

    # Percent of each grade's parcels in each land use
    counts = p.groupby(["grade", "land_use"]).size().reset_index(name="parcels")
    counts["pct"] = (
        counts["parcels"] / counts.groupby("grade")["parcels"].transform("sum") * 100
    ).round(1)

    # Put the parcel count under each grade's name
    totals = p["grade"].value_counts()
    counts["grade_label"] = (
        counts["grade"]
        + " ("
        + counts["grade"].map(totals).map("{:,}".format)
        + " parcels)"
    )

    fig = px.bar(
        counts.sort_values("grade"),
        x="grade_label",
        y="pct",
        color="land_use",
        text="pct",
        category_orders={"land_use": LAND_USE_ORDER},
        color_discrete_map=LAND_USE_COLORS,
        labels={
            "grade_label": "1937 grade",
            "pct": "Share of parcels (%)",
            "land_use": "",
        },
    )
    st.plotly_chart(fig)
    st.caption(
        "Each bar is every property today inside the areas that got that grade in "
        "1937, split by what the city's records say the land is used for. This "
        "shows a pattern, not proof that redlining caused it."
    )


def scatter_chart():
    st.subheader("Today's neighborhoods, colored by their 1937 grade")
    tract_measures = {
        col: label for col, (label, level) in MEASURES.items() if level == "tract"
    }
    left, right = st.columns(2)
    x = left.selectbox(
        "Across", list(tract_measures), index=5, format_func=tract_measures.get
    )
    y = right.selectbox("Up", list(tract_measures), format_func=tract_measures.get)

    # Same tracts as the rest of the dashboard: mostly covered by the 1937 map
    t = load("tracts")
    t = t[t["graded_share"] >= MIN_GRADED_SHARE].dropna(subset=[x, y])
    t["name"] = t["NAME"].str.split(";").str[0]

    fig = px.scatter(
        t.sort_values("dominant_grade"),
        x=x,
        y=y,
        color="dominant_grade",
        size="pop_total",
        hover_name="name",
        color_discrete_map=GRADE_COLORS,
        labels={
            x: tract_measures[x],
            y: tract_measures[y],
            "dominant_grade": "1937 grade",
            "pop_total": "People",
        },
    )
    st.plotly_chart(fig)
    per_grade = t["dominant_grade"].value_counts().reindex(GRADES).fillna(0).astype(int)
    st.caption(
        f"Each dot is one of {len(t)} census tracts (2020-2024), colored by the grade "
        "most of its land got in 1937. Bigger dots have more people. Tracts per "
        "grade: "
        + ", ".join(f"{g} {n}" for g, n in per_grade.items())
        + ". If the colors bunch together, the 1937 grade still lines up with life "
        "there today. This shows a pattern, not proof that redlining caused it."
    )


def main():
    st.set_page_config(page_title="Re(a)d Between the Lines", layout="wide")
    st.title("Re(a)d Between the Lines")
    st.caption("Syracuse's 1937 redlining map, 89 years later")
    pages = {
        "Head to head": head_to_head_page,
        "1937 vs. today": then_now_page,
        "Area spotlight": spotlight_page,
        "Layered map": layered_map_page,
    }
    page = st.sidebar.radio("Page", list(pages))
    pages[page]()


if __name__ == "__main__":
    main()
