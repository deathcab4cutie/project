# code/dashboard.py
"""Graded, Built, Preserved: Streamlit dashboard over the clean tables in data/clean."""

import os

import folium
import geopandas as gpd
import pandas as pd
import plotly.express as px
import streamlit as st
from streamlit_folium import st_folium

from redlining.settings import CLEAN_DIR, GRADE_ORDER, MIN_GRADED_SHARE

GRADE_COLORS = {
    "A": "#76a865",
    "B": "#7cb5bd",
    "C": "#e3c84b",
    "D": "#d9533c",
    "Commercial": "#9e9e9e",
    "Industrial": "#5f5f5f",
    "Not graded": "#d0d0d0",
}
YEAR_COLORS = {"1937": "#b8a47e", "Today": "#3b6e8f"}

# The three levels the project looks at. Each measure is (label, kind):
# "number" columns can be summarized, spread out or mapped; "yes/no" columns
# can only be counted, so they only get a "% yes" bar chart.
DATASETS = {
    "Census tracts (today)": {
        "table": "tracts",
        "grade": "dominant_grade",
        "id": "GEOID",
        "unit": "census tract",
        "scatter": True,
        "map": True,
        "note": "Census ACS 2020-2024. Each tract is grouped by the 1937 grade "
        "covering most of it.",
        "measures": {
            "median_income": ("Median household income ($)", "number"),
            "median_home_value": ("Median home value ($)", "number"),
            "pct_owner": ("Owner-occupied homes (%)", "number"),
            "pct_vacant": ("Vacant homes (%)", "number"),
            "pct_poverty": ("People in poverty (%)", "number"),
            "pct_black": ("Black residents (%)", "number"),
            "pct_hispanic": ("Hispanic residents (%)", "number"),
            "holc_score": ("HOLC score (1 = all A, 4 = all D)", "number"),
        },
    },
    "HOLC areas (1937)": {
        "table": "areas_1937",
        "grade": "grade",
        "id": "label",
        "unit": "HOLC area",
        "scatter": True,
        "map": True,
        "note": "The appraisers' 1937 forms (Markley; Mapping Inequality). "
        "D1's values were hand-copied from its scan.",
        "measures": {
            "P_BLACK": ("Black residents, 1937 (%)", "number"),
            "P_FB": ("Foreign-born, 1937 (%)", "number"),
            "pct_owner_1937": ("Owner-occupied homes, 1937 (%)", "number"),
            "price_1937_in_2024_dollars": ("Home price, 1937 (in 2024 $)", "number"),
            "MID_INC": ("Family income, 1937 ($, estimate)", "number"),
            "MID_AGE": ("Building age, 1937 (years)", "number"),
            "has_brick": ("Brick construction mentioned", "yes/no"),
            "has_stucco": ("Stucco construction mentioned", "yes/no"),
        },
    },
    "Tax parcels (today)": {
        "table": "parcels",
        "grade": "grade",
        "id": "SBL",
        "unit": "parcel",
        "scatter": False,  # 41,218 dots would be unreadable and slow
        "map": False,
        "note": "City of Syracuse parcels, 2026. Parcels in a historic district "
        "count as listed. Unknown years are left out when you pick before or "
        "after 1937, and many '1900' years are placeholders.",
        "measures": {
            "nr_listed": ("National Register listed", "yes/no"),
            "local_protected": ("Locally protected", "yes/no"),
            "is_vacant": ("Vacant", "yes/no"),
            "yr_built": ("Year built", "number"),
            "total_av": ("Assessed value ($)", "number"),
        },
    },
}

# Each comparison: (1937 column in then_vs_now, today's column, 1937 column in areas_1937)
THEN_NOW = {
    "Owner-occupied homes (%)": ("pct_owner_1937", "pct_owner", "pct_owner_1937"),
    "Home price (2024 $)": (
        "price_1937_in_2024_dollars",
        "median_home_value",
        "price_1937_in_2024_dollars",
    ),
    "Black residents (%)": ("avg_pct_black_1937", "pct_black", "P_BLACK"),
}


@st.cache_data
def load(name, geo=False):
    """Read one clean table; stop with a clear message if the pipeline hasn't been run."""
    path = os.path.join(CLEAN_DIR, f"{name}.parquet")
    if not os.path.exists(path):
        st.error(f"{path} not found. Run python code/project.py first.")
        st.stop()
    return gpd.read_parquet(path) if geo else pd.read_parquet(path)


def chart_choices(dataset, kind):
    """Which charts make sense for this level and this kind of measure."""
    if kind == "yes/no":
        return ["Bar: % yes by grade"]
    choices = ["Bar: summary by grade", "Box: spread within each grade"]
    if dataset["scatter"]:
        choices.append("Scatter: against another measure")
    if dataset["map"]:
        choices.append("Map")
    return choices


def summarize(df, col, kind, stat):
    """One row per grade: how many rows have a value, and their median, mean or % yes."""
    values = df[col].astype(float)
    if kind == "yes/no":
        values, stat = values * 100, "mean"
    out = values.groupby(df["group"]).agg(["count", stat])
    out.columns = ["count", "value"]
    return out.reindex(GRADE_ORDER).dropna(how="all").round(1).reset_index()


def shared_bins(first, second, steps=5):
    """Equal-width color steps covering both columns, so two maps share one scale."""
    low = min(first.min(), second.min())
    high = max(first.max(), second.max())
    return [low + (high - low) * i / steps for i in range(steps + 1)]


def draw_map(shapes, key, col, label, bins=6, height=550, map_key=None):
    """Shade each shape by one column; HOLC boundaries drawn on top."""
    shapes = shapes[[key, col, "geometry"]].round({col: 1})
    m = folium.Map(location=[43.045, -76.15], zoom_start=12, tiles="OpenStreetMap")
    shading = folium.Choropleth(
        geo_data=shapes,
        data=shapes,
        columns=[key, col],
        key_on=f"feature.properties.{key}",
        bins=bins,
        fill_color="YlOrRd",
        nan_fill_color="lightgray",
        legend_name=label,
    ).add_to(m)
    shading.geojson.add_child(folium.GeoJsonTooltip([key, col], aliases=["", label]))
    folium.GeoJson(
        load("holc", geo=True),
        style_function=lambda f: {"fill": False, "color": "#333333", "weight": 1},
    ).add_to(m)
    st_folium(
        m, height=height, key=map_key, use_container_width=True, returned_objects=[]
    )


def overview_page():
    st.header("Did the 1937 grades leave a mark?")
    st.write(
        "In 1937 the Home Owners' Loan Corporation (HOLC) graded Syracuse's "
        'neighborhoods from A ("best") to D ("hazardous"). This project lines that '
        "map up with three kinds of places to see what the grades still match today:"
    )
    st.markdown(
        "- **HOLC areas (51):** what the appraisers recorded in 1937\n"
        "- **Census tracts (58 at least 25% graded):** who lives there and how "
        "they are doing today\n"
        "- **Tax parcels (41,218):** which buildings are recognized as historic"
    )
    outcomes = load("outcomes").set_index("dominant_grade")
    rec = load("recognition").set_index("grade")
    cols = st.columns(3)
    cols[0].metric(
        "Median household income, A vs. D tracts",
        f"${outcomes.loc['A', 'median_income']:,.0f} vs. "
        f"${outcomes.loc['D', 'median_income']:,.0f}",
    )
    cols[1].metric(
        "Owner-occupied homes, A vs. D tracts",
        f"{outcomes.loc['A', 'pct_owner']:.0f}% vs. {outcomes.loc['D', 'pct_owner']:.0f}%",
    )
    cols[2].metric(
        "Parcels on the National Register, A vs. D",
        f"{rec.loc['A', 'pct_nr_listed']:.0f}% vs. {rec.loc['D', 'pct_nr_listed']:.0f}%",
    )

    areas = load("areas_1937", geo=True)
    landmarks = load("landmarks", geo=True)
    m = folium.Map(location=[43.045, -76.15], zoom_start=13, tiles="OpenStreetMap")
    folium.GeoJson(
        areas[["label", "grade", "geometry"]],
        style_function=lambda f: {
            "fillColor": GRADE_COLORS.get(f["properties"]["grade"], "#999999"),
            "color": "#333333",
            "weight": 1,
            "fillOpacity": 0.55,
        },
        tooltip=folium.GeoJsonTooltip(["label", "grade"], aliases=["Area", "Grade"]),
    ).add_to(m)
    for row in landmarks.itertuples():
        folium.CircleMarker(
            [row.lat, row.lon],
            radius=4,
            color="#222222",
            fill=True,
            fill_opacity=0.9,
            tooltip=row.name,
        ).add_to(m)
    st_folium(m, height=500, returned_objects=[])
    st.caption(
        "HOLC areas colored by 1937 grade; dots are National Register listings. "
        "Use Explore to dig into any measure. These are associations, not proof of cause."
    )


def explore_page():
    st.header("Explore by 1937 grade")
    pick = st.columns(3)
    level = pick[0].selectbox("Level", list(DATASETS))
    dataset = DATASETS[level]
    measures = dataset["measures"]
    col = pick[1].selectbox(
        "Measure", list(measures), format_func=lambda c: measures[c][0]
    )
    label, kind = measures[col]
    chart = pick[2].selectbox("Chart", chart_choices(dataset, kind))

    df = load(dataset["table"], geo=dataset["map"]).copy()
    df["group"] = df[dataset["grade"]].fillna("Not graded")
    present = [g for g in GRADE_ORDER if g in set(df["group"])]
    grades = st.multiselect(
        "Grades to include", present, default=[g for g in "ABCD" if g in present]
    )
    df = df[df["group"].isin(grades)]
    if dataset["table"] == "tracts":
        min_share = st.slider(
            "Only tracts at least this share graded", 0.0, 1.0, MIN_GRADED_SHARE, 0.05
        )
        df = df[df["graded_share"] >= min_share]
    if dataset["table"] == "parcels":
        built = st.radio(
            "Built", ["All years", "Before 1937", "1937 or later"], horizontal=True
        )
        if built == "Before 1937":
            df = df[df["yr_built"] < 1937]  # standing when HOLC graded the city
        elif built == "1937 or later":
            df = df[df["yr_built"] >= 1937]
    if df.empty:
        st.warning("Nothing left to show: pick at least one grade.")
        return

    stat = "median"
    if chart == "Bar: summary by grade":
        stat = st.radio("Summary", ["median", "mean"], horizontal=True)
    summary = summarize(df, col, kind, stat)
    df = df.round(1)  # for display only: shorter numbers when hovering
    orders = {"group": GRADE_ORDER}

    if chart.startswith("Bar"):
        summary["n"] = "n = " + summary["count"].astype(int).astype(str)
        y_label = f"% {label.lower()}" if kind == "yes/no" else f"{stat} {label}"
        fig = px.bar(
            summary,
            x="group",
            y="value",
            color="group",
            text="n",
            color_discrete_map=GRADE_COLORS,
            category_orders=orders,
            labels={"group": "HOLC grade", "value": y_label},
        )
        st.plotly_chart(fig.update_layout(showlegend=False))
    elif chart.startswith("Box"):
        fig = px.box(
            df,
            x="group",
            y=col,
            color="group",
            hover_name=dataset["id"],
            points="all" if len(df) < 500 else "outliers",
            color_discrete_map=GRADE_COLORS,
            category_orders=orders,
            labels={"group": "HOLC grade", col: label},
        )
        st.plotly_chart(fig.update_layout(showlegend=False))
    elif chart.startswith("Scatter"):
        others = [c for c in measures if c != col and measures[c][1] == "number"]
        x_col = st.selectbox("Against", others, format_func=lambda c: measures[c][0])
        fig = px.scatter(
            df,
            x=x_col,
            y=col,
            color="group",
            hover_name=dataset["id"],
            color_discrete_map=GRADE_COLORS,
            category_orders=orders,
            labels={"group": "HOLC grade", col: label, x_col: measures[x_col][0]},
        )
        st.plotly_chart(fig)
    else:
        draw_map(df, dataset["id"], col, label)

    st.caption(
        f"One {dataset['unit']} per {'dot' if chart.startswith(('Box', 'Scatter')) else 'row'}. "
        f"{dataset['note']} An association, not proof of cause."
    )
    st.dataframe(summary.drop(columns="n", errors="ignore"), hide_index=True)


def then_now_page():
    st.header("1937 vs. today")
    choice = st.selectbox("Compare", list(THEN_NOW))
    then_col, now_col, area_col = THEN_NOW[choice]
    tvn = load("then_vs_now").round(1)
    long = tvn.melt(
        id_vars="grade",
        value_vars=[then_col, now_col],
        var_name="year",
        value_name="value",
    )
    long["year"] = long["year"].map({then_col: "1937", now_col: "Today"})
    st.plotly_chart(
        px.bar(
            long,
            x="grade",
            y="value",
            color="year",
            barmode="group",
            color_discrete_map=YEAR_COLORS,
            labels={"grade": "HOLC grade", "value": choice, "year": ""},
        )
    )

    areas = load("areas_1937", geo=True)
    tracts = load("tracts", geo=True)
    tracts = tracts[tracts["graded_share"] >= MIN_GRADED_SHARE]
    bins = shared_bins(areas[area_col], tracts[now_col])
    left, right = st.columns(2)
    with left:
        st.subheader("1937: HOLC areas")
        draw_map(areas, "label", area_col, f"{choice}, 1937", bins, 450, "map_1937")
    with right:
        st.subheader("Today: census tracts")
        draw_map(tracts, "GEOID", now_col, f"{choice}, today", bins, 450, "map_today")

    st.caption(
        "Both maps use one color scale, so the same shade means the same value. "
        "Gray areas have no 1937 value (Commercial and Industrial). Tracts shown are at "
        f"least {MIN_GRADED_SHARE:.0%} graded. Bars: 1937 values are medians across HOLC "
        "areas from the appraisers' forms; % Black in 1937 is an average (most areas "
        "recorded 0%, while D3, the 15th Ward, recorded 95%). 1937 prices are appraiser "
        "estimates converted with CPI-U."
    )
    st.dataframe(tvn, hide_index=True)


def main():
    st.set_page_config(page_title="Graded, Built, Preserved", layout="wide")
    st.title("Graded, Built, Preserved")
    pages = {
        "Overview": overview_page,
        "Explore": explore_page,
        "1937 vs. today": then_now_page,
    }
    page = st.sidebar.radio("Page", list(pages))
    pages[page]()


if __name__ == "__main__":
    main()
