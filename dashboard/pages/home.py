"""Overview - one large tile per dashboard; clicking a tile opens it."""
from pathlib import Path

from shiny import reactive, ui

# (nav value, title, introductory paragraph, data source); the thumbnail is www/thumbs/<value>.png
TILES = [
    ("rates", "Population & Rates",
     "See how many people are in IDOC custody, which counties sentenced them and how incarceration "
     "rates differ by race, sex and age. The dashboard maps the rate per 100,000 residents for every "
     "county, compares rates by sex, race, age and holding offense class, and tracks the Black and "
     "Hispanic disparity against the White rate over time.",
     "IDOC prison population data sets and U.S. Census ACS"),
    ("flows", "Admissions & Exits",
     "See how many people enter and leave prison each quarter, why they are admitted and how they "
     "are released. The dashboard compares admissions with exits and the net change, breaks "
     "admissions down by type and exits by reason, and lists every year in a table.",
     "IDOC prison admission and exit data sets, 2018 onward"),
    ("definitions", "Definitions",
     "Look up what each term on the dashboards means, including the admission types, exit reasons, "
     "mandatory supervised release, the rates and the filters.",
     "IDOC data set documentation"),
]


def _thumb(value: str):
    """The tile's thumbnail, if www/thumbs/<value>.png exists (decorative: the title says what it is)."""
    f = Path(__file__).resolve().parents[2] / "www" / "thumbs" / f"{value}.png"
    return ui.img(src=f"/www/thumbs/{value}.png", alt="", class_="tile-thumb") if f.exists() else None


def page_ui():
    tiles = [
        ui.input_action_button(
            f"go_{value}",
            ui.div(
                _thumb(value),
                ui.h2(title, class_="tile-title"),
                ui.p(blurb, class_="tile-blurb"),
                ui.p(ui.span("Data: ", class_="fw-semibold"), source, class_="tile-source"),
                ui.span("Open dashboard →", class_="tile-cta"),
                class_="tile-body",
            ),
            class_="home-tile",
        )
        for value, title, blurb, source in TILES
    ]
    return ui.div(
        ui.div(
            ui.h1("Illinois Prisons", class_="home-heading"),
            ui.p("Explore the population, admissions and releases of the Illinois Department of "
                 "Corrections. Choose a dashboard below to start. Each dashboard has filters in the "
                 "sidebar and a table view of its charts, and the Definitions page explains every "
                 "term.", class_="home-lead"),
            class_="home-intro",
        ),
        ui.layout_column_wrap(*tiles, width=1 / 3, fill=False, heights_equal="all", class_="home-grid"),
        class_="home",
    )


def page_server(input, nav_id: str = "nav"):
    """Wire each tile to its nav panel."""
    for value, *_ in TILES:
        def _make(v):
            @reactive.effect
            @reactive.event(input[f"go_{v}"])
            def _go():
                ui.update_navset(nav_id, selected=v)
        _make(value)
