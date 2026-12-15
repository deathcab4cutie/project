"""
Charts: build the tables, Plotly figures and Folium maps the dashboard shows.

Nothing here uses Streamlit, so every function can be tested with pytest.
dashboard.py reads the clean tables and passes them in.
"""

import folium
import pandas as pd
import plotly.express as px
from branca.colormap import LinearColormap
from folium.plugins.pattern import StripePattern

from redlining.settings import GRADE_ORDER, MIN_GRADED_SHARE

# ---------------------------------------------------------------------------
# Shared: colors and measures used by every page
# ---------------------------------------------------------------------------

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
TRACT_MEASURES = [col for col in MEASURES if MEASURES[col][1] == "tract"]


def label_of(col):
    """The readable name of a measure, for dropdowns: 'Median home value ($)'."""
    return MEASURES[col][0]


def fmt(value, col):
    """Dollars or percent, depending on the measure."""
    if pd.isna(value):
        return "n/a"
    return f"${value:,.0f}" if "$" in MEASURES[col][0] else f"{value:.1f}%"


def pct(flags):
    """Percent of True values, as text: 12.3%."""
    return f"{flags.mean() * 100:.1f}%"


def parcels_with_grades(parcels, pre_1937=False):
    """Parcels with blank grades named 'Not graded'; optionally only pre-1937 buildings."""
    parcels = parcels.assign(grade=parcels["grade"].fillna("Not graded"))
    return parcels[parcels["yr_built"] < 1937] if pre_1937 else parcels


def short_name(names):
    """'Census Tract 155; Onondaga County; New York' -> 'Census Tract 155'."""
    return names.str.split(";").str[0]


# ---------------------------------------------------------------------------
# Page 1. Head to head
# ---------------------------------------------------------------------------

# Both baselines use today's census (ACS 2020-2024); they differ in which tracts count.
BASELINES = [
    "Today's tracts in the 1937 map area (77)",
    "Today's tracts across Onondaga County (142)",
]
# Where each parcel measure lives in the recognition table
RECOGNITION_COLUMNS = {
    "nr_listed": "pct_nr_listed",
    "local_protected": "pct_local_protected",
    "is_vacant": "pct_vacant",
}


def by_grade(col, outcomes, recognition):
    """Value and count per grade, from the outcomes or recognition summary table."""
    if MEASURES[col][1] == "tract":
        table = outcomes.set_index("dominant_grade")
        return table[col], table["tracts"]
    table = recognition.set_index("grade")
    return table[RECOGNITION_COLUMNS[col]], table["parcels"]


def baseline(col, tracts, parcels, scope=BASELINES[0]):
    """The value to compare against: a median across tracts, or all city parcels."""
    if MEASURES[col][1] == "parcel":
        return parcels[col].mean() * 100
    if scope == BASELINES[0]:
        tracts = tracts[tracts["graded_share"].notna()]
    return tracts[col].median()


def baseline_phrase(col, scope):
    """The baseline in words, for the sentence and the caption."""
    if MEASURES[col][1] == "parcel":
        return "the rate for all city parcels"
    if scope == BASELINES[0]:
        return "the median for all 77 tracts in the 1937 map area"
    return "the median for all 142 tracts in Onondaga County"


def gap_labels(x, y, col, second):
    """The 'Gap' card: a ratio ('2.4x grade A') and a difference ('$40,000 less')."""
    diff = x - y
    if "$" in MEASURES[col][0]:
        gap = f"${abs(diff):,.0f} {'more' if diff > 0 else 'less'}"
    else:
        gap = f"{abs(diff):.1f} points {'higher' if diff > 0 else 'lower'}"
    ratio = f"{x / y:.1f}× grade {second}" if y > 0 else "n/a"
    return ratio, gap


def compare_sentence(col, first, second, x, y, base, base_phrase):
    """One sentence comparing the two grades and the baseline, in Markdown."""
    # "58% lower than" reads more easily than "0.4x"
    if y > 0 and x < y:
        compare = f"{1 - x / y:.0%} lower than"
    elif y > 0:
        compare = f"{x / y:.1f}× as high as"
    else:
        compare = "higher than"
    name = MEASURES[col][0].split(" (")[0]  # drop the unit: "Median household income"
    side = "above" if x > base else "below"
    sentence = (
        f"**{name} in grade {first}: {fmt(x, col)}.** That's {compare} grade "
        f"{second} ({fmt(y, col)}) and {side} {base_phrase} ({fmt(base, col)})."
    )
    # Markdown reads text between two $ signs as a math formula, so escape them
    return sentence.replace("$", "\\$")


def grade_bar_figure(col, values, counts, first, second, base):
    """Bar per grade, the two chosen grades in color, a dashed baseline line."""
    unit = "tracts" if MEASURES[col][1] == "tract" else "parcels"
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
        labels={"grade": "1937 grade", "value": MEASURES[col][0]},
    )
    fig.add_hline(
        y=base, line_dash="dash", annotation_text=f"Baseline: {fmt(base, col)}"
    )
    return fig.update_layout(showlegend=False)


# ---------------------------------------------------------------------------
# Page 2. 1937 vs. today
# ---------------------------------------------------------------------------

# Each choice is (1937 column, today's column) in the then_vs_now table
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


def then_now_figure(then_vs_now, choice):
    """1937 and today side by side for each grade."""
    then_col, now_col = THEN_NOW[choice]
    # One row per grade and year, so Plotly can put the two bars side by side
    long = then_vs_now.round(1).melt(
        id_vars="grade",
        value_vars=[then_col, now_col],
        var_name="year",
        value_name="value",
    )
    long["year"] = long["year"].map({then_col: "1937", now_col: "Today"})
    return px.bar(
        long,
        x="grade",
        y="value",
        color="year",
        barmode="group",
        color_discrete_map=YEAR_COLORS,
        labels={"grade": "1937 grade", "value": choice, "year": ""},
    )


def then_now_counts(then_vs_now, outcomes):
    """How many 1937 areas and today's tracts each grade's bars use: '5 / 19 / 19 / 6'."""
    tracts_today = outcomes.set_index("dominant_grade")["tracts"]
    areas = " / ".join(then_vs_now["areas"].astype(str))
    tracts = " / ".join(then_vs_now["grade"].map(tracts_today).astype(str))
    return areas, tracts


def land_use_shares(parcels):
    """Percent of each grade's parcels in each land use."""
    parcels = parcels[parcels["grade"].isin(GRADES)]
    land_use = parcels["LU_parcel"].map(LAND_USE).fillna("Everything else")
    shares = (
        parcels.assign(land_use=land_use)
        .groupby(["grade", "land_use"])
        .size()
        .reset_index(name="parcels")
    )
    totals = shares.groupby("grade")["parcels"].transform("sum")
    shares["pct"] = (shares["parcels"] / totals * 100).round(1)
    # Put the parcel count under each grade's name: "A (3,583 parcels)"
    shares["grade_label"] = (
        shares["grade"] + " (" + totals.map("{:,}".format) + " parcels)"
    )
    return shares


def land_use_figure(shares):
    """One 100% bar per grade, split by land use."""
    return px.bar(
        shares.sort_values("grade"),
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


def scatter_tracts(tracts, x, y):
    """The tracts mostly covered by the 1937 map that have both measures."""
    tracts = tracts[tracts["graded_share"] >= MIN_GRADED_SHARE].dropna(subset=[x, y])
    return tracts.assign(name=short_name(tracts["NAME"]))


def scatter_figure(tracts, x, y):
    """One dot per tract, colored by 1937 grade, sized by population."""
    return px.scatter(
        tracts.sort_values("dominant_grade"),
        x=x,
        y=y,
        color="dominant_grade",
        size="pop_total",
        hover_name="name",
        color_discrete_map=GRADE_COLORS,
        labels={
            x: MEASURES[x][0],
            y: MEASURES[y][0],
            "dominant_grade": "1937 grade",
            "pop_total": "People",
        },
    )


def tracts_per_grade(tracts):
    """'A 4, B 20, C 25, D 9' for the scatter's caption."""
    counts = tracts["dominant_grade"].value_counts().reindex(GRADES).fillna(0)
    return ", ".join(f"{g} {n:.0f}" for g, n in counts.items())


# ---------------------------------------------------------------------------
# Page 3. Area spotlight
# ---------------------------------------------------------------------------

# What the appraisers recorded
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
TODAY_COLUMNS = [
    "median_income",
    "pct_poverty",
    "pct_owner",
    "pct_vacant",
    "median_home_value",
]


def sorted_areas(areas):
    """HOLC areas in grade order, then by label: A1, A2, ..., D6."""
    areas = areas.assign(order=areas["grade"].map(GRADE_ORDER.index))
    return areas.sort_values(["order", "label"])


def recorded_1937(row):
    """What the appraisers recorded for one area, as readable text."""
    recorded = {}
    for col, name in AREA_FIELDS.items():
        value = row[col]
        if pd.isna(value):
            recorded[name] = "not recorded"
        elif isinstance(value, float):
            recorded[name] = f"{value:,.1f}"  # 24722.65625 -> 24,722.7
        else:
            recorded[name] = str(value)
    return pd.Series(recorded, name="1937")


def tracts_covering(area, tracts, min_share=5):
    """Today's tracts that cover at least min_share % of the 1937 area."""
    area_m = area.to_crs(UTM).geometry.iloc[0]
    share = tracts.to_crs(UTM).intersection(area_m).area / area_m.area * 100
    near = tracts.assign(share_of_area=share)
    near = near[near["share_of_area"] >= min_share]
    return near.sort_values("share_of_area", ascending=False)


def today_table(near, tracts):
    """The covering tracts' census figures, plus a median row for comparison."""
    today = near[["NAME", "share_of_area"] + TODAY_COLUMNS].copy()
    today["NAME"] = short_name(today["NAME"])
    on_map = tracts[tracts["graded_share"].notna()]
    medians = pd.DataFrame(
        [
            ["Median, tracts on the 1937 map", float("nan")]
            + list(on_map[TODAY_COLUMNS].median())
        ],
        columns=today.columns,
    )
    today = pd.concat([today, medians], ignore_index=True)
    today = today.rename(columns={"NAME": "Tract", "share_of_area": "% of the area"})
    today = today.rename(columns={c: MEASURES[c][0] for c in TODAY_COLUMNS})
    return today.round(1)


def building_status(inside):
    """Label each parcel for the map: listed, old and not listed, or other."""
    inside = inside.assign(status="Other")
    inside.loc[inside["yr_built"] < 1937, "status"] = "Built before 1937, not listed"
    inside.loc[inside["nr_listed"], "status"] = "On the National Register"
    return inside


def spotlight_map(area, near, inside):
    """The 1937 area, the tracts covering it, and its parcels as colored dots."""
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
            building_status(inside)[["SBL", "status", "geometry"]],
            marker=folium.CircleMarker(radius=3),
            style_function=lambda f: {
                "fillColor": STATUS_COLORS[f["properties"]["status"]],
                "color": STATUS_COLORS[f["properties"]["status"]],
                "fillOpacity": 0.9,
                "weight": 0,
            },
            tooltip=folium.GeoJsonTooltip(["status"], aliases=[""]),
        ).add_to(m)
    return m


# ---------------------------------------------------------------------------
# Page 4. Layered map
# ---------------------------------------------------------------------------

# On the layered map these scales run the other way, so darker shading
# means lower income, lower home values and fewer owners.
FLIPPED = {"median_income", "median_home_value", "pct_owner"}


def base_map():
    """An empty street map centered on Syracuse."""
    return folium.Map(location=[43.045, -76.15], zoom_start=13, tiles="OpenStreetMap")


def add_tracts(m, tracts, col):
    """Shade the tracts on the 1937 map by one measure, in grayscale."""
    tracts = tracts[tracts["graded_share"].notna()][["GEOID", "NAME", col, "geometry"]]
    tracts = tracts.round({col: 1})
    # Medium gray to near-black, darker than the built-in "Greys" scale,
    # so the tracts stand out against the street map.
    grays = ["#bdbdbd", "#252525"]
    if col in FLIPPED:
        grays = grays[::-1]
    scale = LinearColormap(
        grays, vmin=tracts[col].min(), vmax=tracts[col].max(), caption=MEASURES[col][0]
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
        tooltip=folium.GeoJsonTooltip(["NAME", col], aliases=["", MEASURES[col][0]]),
    ).add_to(m)


def add_holc(m, holc, grades, style):
    """Draw the chosen 1937 grades as outlines, or as see-through stripes."""
    holc = holc[holc["grade"].isin(grades)][["label", "grade", "geometry"]]
    if holc.empty:
        return
    fill = 1 if style == "Striped" else 0  # "Outlines" hides the stripes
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
        tooltip=folium.GeoJsonTooltip(["label", "grade"], aliases=["Area", "Grade"]),
    ).add_to(m)


def add_parcel_dots(m, parcels, flag, color):
    """A small dot for every parcel where flag is True."""
    folium.GeoJson(
        parcels[parcels[flag]][["SBL", "geometry"]],
        marker=folium.CircleMarker(
            radius=2, color=color, fill_color=color, fill_opacity=0.8, weight=0
        ),
    ).add_to(m)


def add_landmarks(m, landmarks):
    """A white circle per National Register listing, with hover and click details."""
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
