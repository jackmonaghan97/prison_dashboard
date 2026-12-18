"""
Illinois Department of Corrections dashboard.

Run:   shiny run app.py --reload
Data:  python data/build_data.py   (writes the CSVs in data/ from the DuckDB source)
"""
from pathlib import Path

from shiny import App, ui

from dashboard import data, viz
from dashboard.pages import definitions, flows, home, rates

data.warm_cache()

WWW = Path(__file__).parent / "www"


def asset(name: str) -> str:
    """URL of a www/ file with its modification time attached, so browsers fetch a fresh copy
    whenever the file changes instead of reusing an old cached one."""
    return f"/www/{name}?v={int((WWW / name).stat().st_mtime)}"

# ICJIA logo: drop the file in www/ under one of these names and it shows in the header
LOGO = next((f for f in ("icjia-logo.svg", "icjia-logo.png") if (WWW / f).exists()), None)
TITLE = ui.span(ui.img(src=f"/www/{LOGO}", alt="ICJIA", class_="brand-logo") if LOGO else None,
                "Illinois Prisons", class_="brand")

app_ui = ui.page_navbar(
    ui.nav_panel("Overview", home.page_ui(), value="home"),
    ui.nav_panel("Population & Rates", rates.page_ui("rates"), value="rates"),
    # the same page split in two (trial layout, see notes.docx); each keeps its own filters
    ui.nav_panel("County Level", rates.page_ui("rates_county", view="county"), value="rates_county"),
    ui.nav_panel("Rates & Trends", rates.page_ui("rates_trends", view="trends"), value="rates_trends"),
    ui.nav_panel("Admissions & Exits", flows.page_ui("flows"), value="flows"),
    ui.nav_panel("Definitions", definitions.page_ui(), value="definitions"),
    title=TITLE,
    id="nav",
    navbar_options=ui.navbar_options(bg=viz.NAVY, theme="dark", underline=False),
    header=[ui.tags.script(src="/plotly/plotly.min.js"), ui.tags.link(rel="stylesheet", href=asset("styles.css")),
            ui.tags.script(src=asset("plots.js")), ui.tags.script(src=asset("sortable.js"))],
    fillable=False,
)


def server(input, output, session):
    home.page_server(input, "nav")
    rates.page_server("rates")
    rates.page_server("rates_county")
    rates.page_server("rates_trends")
    flows.page_server("flows")


# plotly.min.js is served from the installed plotly package and the map's base-map topojson
# from data/topojson, so no CDN is needed; the page's own CSS / JS live in www/
app = App(app_ui, server, static_assets={"/plotly": viz.PLOTLY_JS_DIR, "/topojson": viz.TOPOJSON_DIR,
                                         "/www": WWW})
