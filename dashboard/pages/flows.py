"""Page 2 - admissions and exits: flows over time, by type and reason."""
import pandas as pd
from shiny import module, reactive, render, ui

from .. import data, terms, viz
from ..common import apply_demo, crime_filter, demo_filters, download_footer, note, reset_button, reset_demo

# always by quarter: months are too granular
GRAIN, PERIOD = "Q", "Quarter"
# the COVID quarter: IDOC's population dropped by a quarter in April-June 2020
COVID_Q = (pd.Timestamp("2020-04-01"), pd.Timestamp("2020-06-30"))
MSR, EXPIRATION, OTHER_EXIT = terms.MSR, terms.EXPIRATION, terms.OTHER_EXIT


def _period(s: pd.Series, grain: str) -> pd.Series:
    return s.dt.to_period(grain).dt.to_timestamp()

def _labels(index: pd.DatetimeIndex, grain: str) -> list[str]:
    if grain == "Q":
        return [f"Q{d.quarter} {d.year}" for d in index]
    return list(index.strftime({"M": "%b %Y", "Y": "%Y"}[grain]))

def _reason_group(reason: pd.Series) -> pd.Series:
    """Every 'MSR: ...' sub-reason is one category; sentence expiration is another."""
    return reason.where(~reason.str.startswith("MSR"), MSR).replace({"Expiration of Sentence": EXPIRATION})


@module.ui
def page_ui():
    
    adm, ex = data.admissions(), data.exits()
    y0 = int(adm["month"].min().year)
    y1 = int(min(adm["month"].max(), ex["month"].max()).year)
    counties = ["All counties"] + sorted(set(adm["county"].dropna()) | set(ex["county"].dropna()))
    
    return ui.layout_sidebar(
        
        ui.sidebar(
            reset_button(),
            ui.input_slider("years", "Years", min=y0, max=y1, value=(y0, y1), step=1, sep=""),
            ui.input_select("county", "Sentencing county", choices=counties, selected="All counties"),
            crime_filter(),
            *demo_filters(),
            note(f"The admission data begin in {y0}, and exits are shown for the same period.\n\n"
                 "County is the county of sentencing.\n\n"
                 "MSR is mandatory supervised release, which replaced parole in Illinois in 1978.\n\n"
                 "Hover over a bar to see its definition. Every term is explained on the "
                 "Definitions page."),
            title="Filter the Data",
            width=300,
        ),
        ui.layout_column_wrap(
            ui.value_box("Admissions", ui.output_text("kpi_adm"), ui.output_text("kpi_range")),
            ui.value_box("Exits", ui.output_text("kpi_ex"), ui.output_text("kpi_range2")),
            ui.value_box("Net Change", ui.output_text("kpi_net"), ui.output_text("kpi_net_sub")),
            fill=False,
        ),
        ui.card(ui.card_header("Admissions, Exits and Net Change"), viz.output_plot("flow_chart"),
                ui.card_footer(note("The chart shows the people admitted to and leaving IDOC each "
                                    "quarter. Blue bars are admissions, orange bars are exits and the "
                                    "green line is the net change for the quarter."))),
        ui.layout_columns(
            
            ui.card(ui.card_header("Admissions by Type"), viz.output_plot("type_chart"),
                    ui.output_ui("type_table"),
                    download_footer(
                        "type_csv", "the admissions by type table", note(
                            "The chart shows the people admitted to IDOC each quarter by admission "
                            "type. Hover over a bar to see the definition of its type."))),
            
            ui.card(ui.card_header("Exits by Reason"), viz.output_plot("reason_chart"),
                    download_footer("reason_csv", "the exits by reason chart", note(
                            "The chart shows the people leaving IDOC by exit reason. Hover over a "
                            "bar to see the definition of its reason."))),
            col_widths={"sm": 12, "xl": [7, 5]},
        ),
        ui.card(ui.card_header("Table View by Year"), ui.output_data_frame("table"),
                download_footer("table_csv", "the yearly table",
                                note("The table shows each year's admissions and exits, with the "
                                     "share of each admission type and exit reason."))),
    )


@module.server
def page_server(input, output, session):
    
    adm_src, ex_src = data.admissions(), data.exits()
    y0 = int(adm_src["month"].min().year)
    y1 = int(min(adm_src["month"].max(), ex_src["month"].max()).year)

    @reactive.effect
    @reactive.event(input.reset)
    def _reset():
        ui.update_slider("years", value=(y0, y1))
        ui.update_select("county", selected="All counties")
        reset_demo(has_crime=True)

    def _in_range(df: pd.DataFrame) -> pd.DataFrame:
        a, b = input.years()
        return df.loc[(df["month"].dt.year >= a) & (df["month"].dt.year <= b)]

    def _county(df: pd.DataFrame) -> pd.DataFrame:
        if input.county() == "All counties":
            return df
        return df.loc[df["county"] == input.county()]

    @reactive.calc
    def adm() -> pd.DataFrame:
        return _county(apply_demo(_in_range(adm_src), input))

    @reactive.calc
    def ex() -> pd.DataFrame:
        return _county(apply_demo(_in_range(ex_src), input))

    @reactive.calc
    def flows() -> pd.DataFrame:
        g = GRAIN
        a = adm().assign(period=lambda d: _period(d["month"], g)).groupby("period")["n"].sum()
        e = ex().assign(period=lambda d: _period(d["month"], g)).groupby("period")["n"].sum()
        out = pd.DataFrame({"Admissions": a, "Exits": e}).fillna(0).sort_index()
        out["Net change"] = out["Admissions"] - out["Exits"]
        return out

    # ---- KPIs
    @render.text
    def kpi_adm():
        return viz.fmt_int(adm()["n"].sum())

    @render.text
    def kpi_ex():
        return viz.fmt_int(ex()["n"].sum())

    @render.text
    def kpi_net():
        net = adm()["n"].sum() - ex()["n"].sum()
        return f"{'+' if net > 0 else ''}{net:,.0f}"

    @render.text
    def kpi_net_sub():
        """How much of the net change happened in the COVID quarter (Q2 2020), when it is in range."""
        a, e = adm(), ex()
        net = a["n"].sum() - e["n"].sum()
        covid = (a.loc[a["month"].between(*COVID_Q), "n"].sum()
                 - e.loc[e["month"].between(*COVID_Q), "n"].sum())
        lo, hi = input.years()
        if not (lo <= 2020 <= hi) or not net:
            return "admissions minus exits"
        return (f"admissions minus exits; {covid / net:.0%} of the change ({covid:+,.0f}) came in "
                "Q2 2020, the COVID quarter")

    @reactive.calc
    def year_label() -> str:
        a, b = input.years()
        return f"{a}–{b}" if a != b else str(a)

    @render.text
    def kpi_range():
        return year_label()

    @render.text
    def kpi_range2():
        return year_label()

    # ---- charts
    @viz.render_plot
    def flow_chart():
        
        f = flows()
        if f.empty:
            return viz.empty_figure()
        labels = _labels(f.index, GRAIN)
        
        fig = viz.figure(380, barmode="relative", bargap=0.25, hovermode="x unified",
                         yaxis=dict(tickformat=",.0f"))
        # admissions above the axis, exits below, net change as a line across both
        fig.add_bar(name="Admissions", x=labels, y=f["Admissions"],
                    marker=dict(color=viz.FLOW_COLOR["Admissions"]),
                    hovertemplate="%{y:,.0f}")
        fig.add_bar(name="Exits", x=labels, y=-f["Exits"], customdata=f["Exits"],
                    marker=dict(color=viz.FLOW_COLOR["Exits"]),
                    hovertemplate="%{customdata:,.0f}")
        fig.add_scatter(name="Net change", x=labels, y=f["Net change"], mode="lines+markers",
                        line=dict(color=viz.FLOW_COLOR["Net change"], width=2),
                        marker=dict(size=6, color=viz.FLOW_COLOR["Net change"],
                                    line=dict(color=viz.SURFACE, width=1.5)),
                        hovertemplate="%{y:+,.0f}")
        fig.update_layout(xaxis=dict(type="category", tickangle=-45 if len(f) > 12 else 0))
        return viz.describe(fig, f"Bar chart of prison admissions (above zero) and exits (below zero) per "
                                 f"{PERIOD.lower()}, {labels[0]} to {labels[-1]}, with a line for net "
                                 f"change. Totals: {f['Admissions'].sum():,.0f} admissions, {f['Exits'].sum():,.0f} "
                                 f"exits, net {f['Net change'].sum():+,.0f}; latest period {labels[-1]}: "
                                 f"{f['Admissions'].iloc[-1]:,.0f} admissions, {f['Exits'].iloc[-1]:,.0f} exits.")

    @reactive.calc
    def type_piv() -> pd.DataFrame:
        """Period x admission type, columns in ADMTYP_ORDER, index labelled for the grain."""
        g = GRAIN
        a = adm().assign(period=lambda d: _period(d["month"], g))
        piv = a.pivot_table(index="period", columns="admtyp", values="n", aggfunc="sum").fillna(0)
        piv = piv[[t for t in viz.ADMTYP_ORDER if t in piv.columns]]
        piv.index = _labels(piv.index, g)
        return piv          # columns keep IDOC's codes; terms.ADMTYP_LABEL names them on screen

    @render.ui
    def type_table():
        piv = type_piv()
        return None if piv.empty else viz.layer_table(piv, index_name=PERIOD, labels=terms.ADMTYP_LABEL.get,
                                                      titles=terms.ADMTYP_DEF.get)

    def _file(what: str) -> str:
        county = "Illinois" if input.county() == "All counties" else input.county()
        return f"{what}_{county}_{year_label()}.csv".replace(" ", "_").replace("–", "-")

    @viz.download_csv(lambda: _file(f"admissions_by_type_per_{PERIOD.lower()}"))
    def type_csv():
        out = type_piv().rename(columns=terms.ADMTYP_LABEL)
        out["Total"] = out.sum(axis=1)
        return out.rename_axis(PERIOD).reset_index()

    @viz.render_plot
    def type_chart():
        g = GRAIN
        piv = type_piv()
        if piv.empty:
            return viz.empty_figure(height=400)
        labels = list(piv.index)
        fig = viz.figure(400, barmode="stack", yaxis=dict(tickformat=",.0f"))
        for t in viz.ADMTYP_ORDER:
            if t in piv.columns:
                name = terms.ADMTYP_LABEL[t]
                fig.add_bar(name=name, x=labels, y=piv[t], marker=viz.bar_marker(viz.ADMTYP_COLOR[t]),
                            hovertemplate=f"<b>{name}</b><br>%{{x}}: %{{y:,.0f}}<br>"
                                          f"<i>{terms.hover(terms.ADMTYP_DEF[t])}</i><extra></extra>")
        fig.update_layout(xaxis=dict(type="category", tickangle=-45 if len(piv) > 12 else 0))
        tot = piv.sum()
        return viz.describe(fig, f"Stacked bar chart of prison admissions by type per {PERIOD.lower()}, "
                                 f"{labels[0]} to {labels[-1]}. Totals over the period: "
                                 f"{viz.alt_values((terms.ADMTYP_LABEL[t], tot[t]) for t in viz.ADMTYP_ORDER if t in tot)}.")

    @reactive.calc
    def reasons() -> pd.Series:
        e = ex()
        return (e.groupby(e["exit_reason"].map(terms.exit_label))["n"].sum()
                 .sort_values(ascending=False))

    @viz.download_csv(lambda: _file("exits_by_reason"))
    def reason_csv():
        g = reasons()
        return pd.DataFrame({"Exit reason": g.index, "Years": year_label(), "Exits": g.values})

    @viz.render_plot
    def reason_chart():
        g = reasons()
        if g.empty:
            return viz.empty_figure(height=400)
        if len(g) > 8:
            g = pd.concat([g.iloc[:8], pd.Series({OTHER_EXIT: g.iloc[8:].sum()})])
        g = g.iloc[::-1]
        fig = viz.figure(400, margin=dict(l=8, r=70, t=8, b=8),
                         xaxis=dict(tickformat=",.0f", showgrid=True, gridcolor=viz.GRID),
                         yaxis=dict(showgrid=False, tickfont=dict(size=11)))
        fig.add_bar(x=g.values, y=g.index, orientation="h", marker=dict(color=viz.FLOW_COLOR["Exits"]),
                    text=[f"{v:,.0f}" for v in g.values], textposition="outside",
                    textfont=dict(color=viz.INK_2, size=11),
                    customdata=[terms.hover(terms.exit_def(r)) for r in g.index],
                    hovertemplate="<b>%{y}</b><br>%{x:,.0f} exits<br><i>%{customdata}</i><extra></extra>")
        fig.update_layout(showlegend=False, xaxis_range=[0, g.max() * 1.25])
        return viz.describe(fig, f"Horizontal bar chart of prison exits by reason, {year_label()}: "
                                 f"{viz.alt_values(g.iloc[::-1].items())}.")

    @reactive.calc
    def yearly() -> pd.DataFrame:
        """Admissions and exits per calendar year with each type's / reason group's share (0-1)."""
        a = adm().assign(year=lambda d: d["month"].dt.year)
        e = ex().assign(year=lambda d: d["month"].dt.year)
        adm_tot = a.groupby("year")["n"].sum()
        adm_typ = a.pivot_table(index="year", columns="admtyp", values="n", aggfunc="sum").fillna(0)
        ex_tot = e.groupby("year")["n"].sum()
        e["group"] = _reason_group(e["exit_reason"])
        e["group"] = e["group"].where(e["group"].isin([MSR, EXPIRATION]), OTHER_EXIT)
        ex_typ = e.pivot_table(index="year", columns="group", values="n", aggfunc="sum").fillna(0)

        years = sorted(set(adm_tot.index) | set(ex_tot.index), reverse=True)
        adm_tot, ex_tot = adm_tot.reindex(years).fillna(0), ex_tot.reindex(years).fillna(0)

        def share(piv, colname, total):
            s = piv[colname].reindex(years).fillna(0) if colname in piv.columns else pd.Series(0.0, index=years)
            return (s / total).values

        return pd.DataFrame({
            "Year": years,
            "Admissions": adm_tot.values,
            "Court admission %": share(adm_typ, "Court admission", adm_tot),
            "New sentence violation %": share(adm_typ, "New sentence violator", adm_tot),
            "Technical violation %": share(adm_typ, "Technical violator", adm_tot),
            "Exits": ex_tot.values,
            "Release to MSR %": share(ex_typ, MSR, ex_tot),
            "Discharge at sentence expiration %": share(ex_typ, EXPIRATION, ex_tot),
            "Other exits %": share(ex_typ, OTHER_EXIT, ex_tot),
        })

    @viz.download_csv(lambda: _file("admissions_and_exits_by_year"))
    def table_csv():
        out = yearly().copy()
        pct = [c for c in out.columns if c.endswith("%")]
        out[pct] = (out[pct] * 100).round(2)                  # percent, as in the table
        return out

    @render.data_frame
    def table():
        out = yearly().copy()
        out["Year"] = out["Year"].astype(str)
        for c in ("Admissions", "Exits"):
            out[c] = out[c].map("{:,.0f}".format)
        for c in [c for c in out.columns if c.endswith("%")]:
            out[c] = out[c].map(lambda v: "–" if pd.isna(v) else f"{v:.1%}")
        return render.DataGrid(out, width="100%")
