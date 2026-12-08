"""Definitions - every term the dashboard uses, from dashboard/terms.py."""
from shiny import ui

from ..terms import GLOSSARY


def page_ui():
    sections = [
        ui.card(
            ui.card_header(section),
            ui.tags.dl(*[part for term, text in entries
                         for part in (ui.tags.dt(term), ui.tags.dd(text))],
                       class_="glossary"),
        )
        for section, entries in GLOSSARY
    ]
    return ui.div(
        ui.h1("Definitions", class_="home-heading"),
        ui.p("What each term on the dashboard means. Hover over a bar in a breakdown chart to see "
             "the same definition next to the numbers.", class_="home-lead"),
        *sections,
        class_="home definitions",
    )
