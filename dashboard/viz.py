"""
Shared plotly styling: one palette, fixed entity -> color assignments, a base layout.

Colors follow the entity (a race, a category) and never its rank, so filtering
never repaints the survivors. Categorical hues are assigned in a fixed order.
"""
import functools
import html
import uuid
from collections import Counter
from pathlib import Path

import pandas as pd
import plotly
import plotly.graph_objects as go
from shiny import render, ui

PLOTLY_JS_DIR = Path(plotly.__file__).parent / "package_data"   # holds plotly.min.js

# ---------------------------------------------------------------- palette (light surface)
SURFACE = "#fcfcfb"
PAGE = "#f9f9f7"
INK = "#0b0b0b"
INK_2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
AXIS = "#c3c2b7"

# ICJIA brand: navy for chrome (nav, primary tiles, buttons), blue as the first chart hue
NAVY = "#0a3a60"
NAVY_2 = "#0e4471"
BLUE = "#1565c0"
STEEL = "#466c8c"
BLUE_TINT = "#ebf6ff"

SERIES = [BLUE, "#e36209", "#22863a", "#e8a600",
          "#6f42c1", "#d73a49", STEEL, "#8a6d3b"]
SEQ_BLUE = [BLUE_TINT, "#bcd8f5", "#8fbbea", "#5f9bdc", BLUE, NAVY_2, NAVY]
# choropleth fills: white (low) to dark navy (high), one blue hue. The map sits on a grey
# background (MAP_BG) inside a black state line, so the white end never meets the white
# page. Low (light) counties are told apart by dark county borders and high (dark) ones by
# light borders - map_border() picks whichever is at least 3:1 against each fill (WCAG 1.4.11)
MAP_SCALE = ["#ffffff", "#c6dbf3", "#88b2e4", "#4a86cf", "#1d5fae", "#0d3767", "#061f3d"]
MAP_BG = "#d6d5cf"
MAP_OUTLINE = INK
# the selected county: a yellow line over a wider black one. Against every stop of
# MAP_SCALE one of the two is at least 3:1 - black on the five lightest stops (19.7, 13.9,
# 8.9, 5.3, 3.1:1), yellow on the three darkest (4.5, 8.5, 11.7:1) - and yellow on black is 14:1
MAP_HIGHLIGHT = "#ffd60a"
# how strongly the counties that are not selected are veiled while a selection is active
MAP_FADE = 0.7
# plotly's geo maps load a base-map topojson; it is served from here instead of cdn.plot.ly
TOPOJSON_DIR = Path(__file__).resolve().parent.parent / "data" / "topojson"
# marker shapes cycle with the series colors so lines stay apart without color
SYMBOLS = ["circle", "square", "diamond", "triangle-up", "cross", "x", "star", "hexagon"]
DIVERGING = [[0.0, BLUE], [0.5, "#f0efec"], [1.0, "#d73a49"]]

# ---------------------------------------------------------------- fixed entity colors
RACE_ORDER = ["Black", "White", "Hispanic", "Asian", "American Indian", "Bi-Racial", "Other"]
RACE_COLOR = dict(zip(RACE_ORDER, SERIES))

SEX_ORDER = ["Male", "Female"]
SEX_COLOR = dict(zip(SEX_ORDER, SERIES))

# ten-year groups (data.AGE_GROUPS folds the source bands into these); the census bands
# (30-34, 35-44, ...) don't split at decades, so 18-24 / 25-34 / ... is as close as they allow
AGE_ORDER = ['Under 18', '18-24', '25-34', '35-44', '45-54', '55-64', '65+']
AGE_LABEL = {}


def rgba(hex_color: str, alpha: float) -> str:
    """'#rrggbb' -> 'rgba(r,g,b,a)' so a tint also shows in the legend swatch."""
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alpha})"


def luminance(hex_color: str) -> float:
    """WCAG relative luminance of '#rrggbb'."""
    c = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a: str, b: str) -> float:
    """WCAG contrast ratio of two '#rrggbb' colors."""
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def map_border(fill: str) -> str:
    """County border for a MAP_SCALE fill: dark grey on light fills, white on dark ones."""
    return max((INK_2, SURFACE), key=lambda c: contrast(c, fill))


def _ramp(colors: list[str], n: int) -> list[str]:
    """n evenly spaced hex colors interpolated along a list of hex stops."""
    rgb = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in colors]
    out = []
    for k in range(n):
        t = k / (n - 1) * (len(rgb) - 1)
        i = min(int(t), len(rgb) - 2)
        f = t - i
        out.append("#" + "".join(f"{round(a + (b - a) * f):02x}" for a, b in zip(rgb[i], rgb[i + 1])))
    return out


# ordered groups get a sequential ramp so the stacking order reads as a gradient
AGE_COLOR = dict(zip(AGE_ORDER, _ramp(["#bcd8f5", BLUE, NAVY], len(AGE_ORDER))))

CRIME_ORDER = ["Person", "Property", "Drug", "Public Order", "Unknown"]
CRIME_COLOR = dict(zip(CRIME_ORDER, SERIES[:4] + [MUTED]))

ADMTYP_ORDER = ["Court admission", "New sentence violator", "Technical violator", "Other"]
ADMTYP_COLOR = dict(zip(ADMTYP_ORDER, SERIES[:4]))

FLOW_COLOR = {"Admissions": SERIES[0], "Exits": SERIES[1], "Net change": SERIES[2]}

FONT = 'system-ui, -apple-system, "Segoe UI", sans-serif'


# ---------------------------------------------------------------- base layout
def base_layout(height: int = 360, **overrides) -> dict:
    layout = dict(
        height=height,
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        font=dict(family=FONT, size=13, color=INK_2),
        margin=dict(l=8, r=16, t=16, b=8),
        hovermode="closest",
        hoverlabel=dict(bgcolor="#ffffff", bordercolor=GRID,
                        font=dict(family=FONT, size=12, color=INK)),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                    traceorder="normal",
                    font=dict(size=12, color=INK_2), bgcolor="rgba(0,0,0,0)"),
        xaxis=dict(showgrid=False, linecolor=AXIS, linewidth=1, ticks="",
                   tickfont=dict(color=MUTED), title=dict(font=dict(color=MUTED)),
                   zeroline=False),
        yaxis=dict(showgrid=True, gridcolor=GRID, gridwidth=1, linecolor="rgba(0,0,0,0)",
                   ticks="", tickfont=dict(color=MUTED), title=dict(font=dict(color=MUTED)),
                   zeroline=True, zerolinecolor=AXIS, zerolinewidth=1),
        bargap=0.35,
        bargroupgap=0.08,
    )
    for k, v in overrides.items():
        if isinstance(v, dict) and isinstance(layout.get(k), dict):
            layout[k] = {**layout[k], **v}
        else:
            layout[k] = v
    return layout


def figure(height: int = 360, **overrides) -> go.Figure:
    fig = go.Figure()
    fig.update_layout(**base_layout(height, **overrides))
    return fig


def bar_marker(color: str, gap: bool = True) -> dict:
    """Thin fill with a 2px surface gap so adjacent/stacked segments never touch."""
    m = dict(color=color)
    if gap:
        m.update(line=dict(color=SURFACE, width=2))
    return m


def outer_boundary(geojson: dict) -> tuple[list, list]:
    """
    The outline of a set of polygons that tile an area (the state line around the county
    map), as lon / lat lists with None breaks. Every edge shared by two counties appears
    twice and cancels; the edges left over are the outside, chained into loops.
    """
    edges = Counter()
    for feat in geojson["features"]:
        for ring in feat["geometry"]["coordinates"]:
            pts = [tuple(p) for p in ring]
            edges.update(frozenset((a, b)) for a, b in zip(pts[:-1], pts[1:]))
    adj = {}
    for e, n in edges.items():
        if n == 1:
            a, b = tuple(e)
            adj.setdefault(a, []).append(b)
            adj.setdefault(b, []).append(a)
    lons, lats, seen = [], [], set()
    for start in adj:
        if start in seen:
            continue
        prev, cur = None, start
        while cur not in seen:
            seen.add(cur)
            lons.append(cur[0]); lats.append(cur[1])
            nxt = [v for v in adj[cur] if v != prev]
            if not nxt:
                break
            prev, cur = cur, nxt[0]
        lons += [start[0], None]; lats += [start[1], None]     # close the loop
    return lons, lats


def choropleth(geojson: dict, values, *, height: int = 480, tickformat: str = ",.0f",
               hovertemplate: str, customdata=None, highlight=None,
               outline: tuple[list, list] | None = None) -> go.Figure:
    """
    Illinois county map on MAP_SCALE. `values` is a Series keyed by county; `outline`
    (lon / lat lists from outer_boundary) is drawn as a black state line. `highlight` is a
    county name or a list of them: those are outlined and every other county is faded.
    """
    if isinstance(highlight, str):
        highlight = [highlight]
    highlight = [c for c in (highlight or []) if c in values.index]
    n = len(MAP_SCALE) - 1
    lo, hi = values.min(), values.max()
    # each county's border follows its fill's place on the ramp (see map_border)
    pos = ((values - lo) / (hi - lo) * n).round().astype(int) if hi > lo else pd.Series(0, index=values.index)
    fig = go.Figure(go.Choropleth(
        geojson=geojson, featureidkey="properties.name",
        locations=values.index, z=values.values, zmin=lo, zmax=hi,
        colorscale=[[i / n, c] for i, c in enumerate(MAP_SCALE)],
        marker=dict(line=dict(color=[map_border(MAP_SCALE[i]) for i in pos], width=0.8)),
        colorbar=dict(thickness=10, len=0.6, outlinewidth=1, outlinecolor=INK_2,
                      tickfont=dict(color=INK_2), tickformat=tickformat),
        customdata=customdata, hovertemplate=hovertemplate,
    ))
    if outline is not None:
        fig.add_scattergeo(lon=outline[0], lat=outline[1], mode="lines", line=dict(color=MAP_OUTLINE, width=1.5),
                           hoverinfo="skip", showlegend=False)
    if highlight:
        # fade the other counties under a veil of the map background (plotly has no
        # per-county opacity for choropleths), so the selected ones stand out
        rest = [c for c in values.index if c not in highlight]
        veil = rgba(MAP_BG, MAP_FADE)
        fig.add_choropleth(geojson=geojson, featureidkey="properties.name", locations=rest,
                           z=[0] * len(rest), showscale=False, colorscale=[[0, veil], [1, veil]],
                           marker=dict(line=dict(width=0)), hoverinfo="skip")
        for color, width in ((INK, 6), (MAP_HIGHLIGHT, 3.5)):
            fig.add_choropleth(geojson=geojson, featureidkey="properties.name", locations=highlight,
                               z=[0] * len(highlight), showscale=False, colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]],
                               marker=dict(line=dict(color=color, width=width)), hoverinfo="skip")
    fig.update_layout(**base_layout(height, margin=dict(l=0, r=0, t=0, b=0),
                                    paper_bgcolor=MAP_BG, plot_bgcolor=MAP_BG))
    fig.update_geos(fitbounds="locations", visible=False, bgcolor=MAP_BG, projection_type="mercator")
    return fig


def stacked_area(fig: go.Figure, piv: pd.DataFrame, colors: dict, labels=None, *, hover: str = "%{y:,.0f}") -> None:
    """
    Stacked area series with a surface-colored seam between bands and each band's name
    written at its right-hand end, so the stack reads without relying on color alone.
    """
    labels = labels or (lambda c: c)
    cum = piv.cumsum(axis=1)
    for c in piv.columns:
        fig.add_scatter(name=labels(c), x=piv.index, y=piv[c], mode="lines", stackgroup="one",
                        line=dict(width=1.5, color=SURFACE), fillcolor=colors[c], hovertemplate=hover)
    last = piv.index[-1]
    ys = {c: cum.loc[last, c] - piv.loc[last, c] / 2 for c in piv.columns if piv.loc[last, c] > 0}
    gap = 0.045 * float(cum.iloc[-1].max() or 1)             # labels are ~11px; keep them a band apart
    prev = -gap
    for c in sorted(ys, key=ys.get):                          # bottom up: push a label up if it would overlap
        ys[c] = max(ys[c], prev + gap)
        prev = ys[c]
        fig.add_annotation(x=last, y=ys[c], text=labels(c), showarrow=False, xanchor="left", xshift=4,
                           font=dict(size=11, color=INK_2), bgcolor=rgba(SURFACE, 0.85))
    fig.update_layout(margin=dict(r=110))


def describe(fig: go.Figure, text: str) -> go.Figure:
    """Attach alternative text (what the chart shows, not an analysis) for screen readers."""
    fig.update_layout(meta={**(fig.layout.meta or {}), "alt": text})
    return fig


def alt_values(pairs, fmt: str = "{:,.0f}") -> str:
    """'A 1,234; B 567' for the values part of an alt text."""
    return "; ".join(f"{k} {fmt.format(v)}" for k, v in pairs if not pd.isna(v))


def empty_figure(message: str = "No data for this selection", height: int = 360) -> go.Figure:
    fig = figure(height)
    fig.update_layout(xaxis=dict(visible=False), yaxis=dict(visible=False))
    fig.add_annotation(text=message, x=0.5, y=0.5, xref="paper", yref="paper",
                       showarrow=False, font=dict(color=MUTED, size=14))
    return describe(fig, f"Empty chart: {message.lower()}.")


# ---------------------------------------------------------------- rendering
# topojsonURL: the county map's base-map file comes from the app (TOPOJSON_DIR, served at
# /topojson), not cdn.plot.ly - without it the map draws nothing wherever the CDN is unreachable
PLOT_CONFIG = '{"responsive": true, "displayModeBar": false, "scrollZoom": false, "topojsonURL": "/topojson/"}'


def plot_html(fig: go.Figure) -> ui.HTML:
    """
    A figure as a div + Plotly.newPlot call; plotly.min.js is loaded once by the page. The
    alt text set with describe() becomes the div's accessible name (role="img") and a
    visually hidden paragraph after it.
    """
    div_id = f"plot-{uuid.uuid4().hex}"
    height = fig.layout.height or 360
    alt = html.escape((fig.layout.meta or {}).get("alt", "Chart"), quote=True)
    return ui.HTML(
        f'<div id="{div_id}" class="plotly-chart" role="img" aria-label="{alt}" '
        f'style="width:100%;height:{height}px"></div>'
        f'<p class="visually-hidden">{alt}</p>'
        f'<script>(function(){{var f={fig.to_json()};'
        f'Plotly.newPlot("{div_id}", f.data, f.layout, {PLOT_CONFIG});}})();</script>'
    )


def output_plot(id: str):
    return ui.output_ui(id)


def render_plot(fn):
    """Decorator: the function returns a go.Figure; it is rendered as HTML."""
    @render.ui
    @functools.wraps(fn)
    def _wrapped():
        return plot_html(fn())
    return _wrapped


def download_csv(filename):
    """
    Decorator: the function returns the DataFrame behind a chart or table; it becomes a
    CSV download (output id = the function's name, paired with common.download_button).
    `filename` is a string or a function returning one, e.g. to include the selected year.
    Written as UTF-8 with a byte-order mark so Excel reads the dashes and symbols.
    """
    def deco(fn):
        @render.download(filename=filename, media_type="text/csv", encoding="utf-8-sig")
        @functools.wraps(fn)
        def _wrapped():
            yield fn().to_csv(index=False)
        return _wrapped
    return deco


def layer_table(piv: pd.DataFrame, fmt: str | dict = "{:,.0f}", index_name: str = "Period",
                labels=None, summary: str = "Show the chart's values as a table", total: bool = True,
                titles=None) -> ui.Tag:
    """
    A chart's values as a table (rows = x positions or groups, one column per layer or
    measure, plus a total when `total`), inside a collapsed <details> under the chart, so
    every value can be read even where the bars are too thin to see or hover. `fmt` is one
    format for every column or a dict of column -> format. `labels` maps a column to its
    header text and `titles` to a hover tooltip (a definition) for that header.
    """
    labels = labels or (lambda c: c)
    titles = titles or (lambda c: None)
    cols = list(piv.columns)
    f = fmt if isinstance(fmt, dict) else dict.fromkeys(cols, fmt)
    cell = lambda v, spec: "–" if pd.isna(v) else spec.format(v)
    head = ui.tags.tr(ui.tags.th(index_name, scope="col"),
                      *[ui.tags.th(labels(c), scope="col", title=titles(c)) for c in cols],
                      ui.tags.th("Total", scope="col") if total else None)
    rows = [ui.tags.tr(ui.tags.th(str(idx), scope="row"),
                       *[ui.tags.td(cell(row[c], f[c])) for c in cols],
                       ui.tags.td(cell(row.sum(), fmt if isinstance(fmt, str) else "{:,.0f}")) if total else None)
            for idx, row in piv.iterrows()]
    return ui.tags.details(
        ui.tags.summary(summary),
        ui.div(ui.tags.table(ui.tags.thead(head), ui.tags.tbody(*rows),
                             class_="layer-table" if total else "layer-table no-total"),
               class_="layer-wrap"),
        class_="layer-details")


def sortable_table(display: pd.DataFrame, sort_values: pd.DataFrame | None = None,
                   pinned_rows: int = 0, height: str = "400px", select_input: str | None = None,
                   selected=(), skip_rows: int = 0) -> ui.Tag:
    """
    HTML table whose headers sort on click. `display` holds the formatted strings shown;
    `sort_values` (same shape) holds the raw numbers used for ordering, so "1,234" sorts
    numerically. The first `pinned_rows` rows stay on top (e.g. a statewide total).

    With `select_input` (a namespaced Shiny input id), the first cell of each row after the
    first `skip_rows` becomes a toggle button that sends that row's name to the input, so a
    row can be picked with the keyboard. Rows named in `selected` are marked and kept on top.
    """
    sv = display if sort_values is None else sort_values
    head = ui.tags.tr(*[ui.tags.th(c, tabindex="0", title="Click to sort") for c in display.columns])
    rows = []
    first = display.columns[0]
    for i, (_, row) in enumerate(display.iterrows()):
        name = str(row[first])
        selectable = select_input is not None and i >= skip_rows
        is_sel = selectable and name in selected
        cells = []
        for c in display.columns:
            v = sv.iloc[i][c] if c in sv.columns else row[c]
            attrs = {} if isinstance(v, str) else {"data_v": "" if v != v else f"{float(v):.6f}"}
            content = str(row[c])
            if c == first and selectable:
                content = ui.tags.button(content, type="button", class_="row-select", data_value=name,
                                         aria_pressed="true" if is_sel else "false",
                                         title="Remove from selection" if is_sel else "Add to selection")
            cells.append(ui.tags.td(content, **attrs))
        cls = " ".join(c for c in ("pinned" if i < pinned_rows else "", "selected keep-top" if is_sel else "") if c)
        rows.append(ui.tags.tr(*cells, class_=cls or None))
    return ui.div(ui.tags.table(ui.tags.thead(head), ui.tags.tbody(*rows), class_="sortable-table",
                                data_select_input=select_input),
                  class_="sortable-wrap", style=f"max-height:{height}")


# ---------------------------------------------------------------- formatting
def fmt_money(x: float) -> str:
    if x >= 1e9:
        return f"${x / 1e9:,.2f}B"
    if x >= 1e6:
        return f"${x / 1e6:,.1f}M"
    if x >= 1e3:
        return f"${x / 1e3:,.0f}K"
    return f"${x:,.0f}"


def fmt_int(x: float) -> str:
    return f"{x:,.0f}"


def age_label(a: str) -> str:
    return AGE_LABEL.get(a, a)
