"""Load the CSVs produced by data/build_data.py once at startup."""
import json
from functools import lru_cache
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


FISCAL_MONTHS = ["Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun"]


def fiscal_year(dt: pd.Series) -> pd.Series:
    """Illinois fiscal year: July-June, named for the calendar year in which it ends."""
    return dt.dt.year + (dt.dt.month >= 7).astype(int)


@lru_cache
def population_snapshots() -> pd.DataFrame:
    df = pd.read_csv(DATA_DIR / "population_snapshots.csv", parse_dates=["record_dt"])
    df["year"] = df["record_dt"].dt.year
    df["fiscal_year"] = fiscal_year(df["record_dt"])
    return df

CRIME_COLS = ["Person", "Property", "Public Order", "Drug"]

# source age bands (data/build_data.py) -> the ten-year groups the dashboard shows (viz.AGE_ORDER)
AGE_GROUPS = {'>18': 'Under 18', '18-19': '18-24', '20-24': '18-24', '25-29': '25-34', '30-34': '25-34',
              '35-44': '35-44', '45-54': '45-54', '55-64': '55-64', '65-74': '65+', '75<': '65+'}

@lru_cache
def rates() -> pd.DataFrame:
    """
    One row per (prison year, county, age, sex, race) with the ACS residents and the June 30
    prison counts (see build_rates in data/build_data.py). `residents` is `gen_population`
    with the Hispanic overlay zeroed, so a total across races counts each person once.
    """
    df = pd.read_csv(DATA_DIR / "rates.csv")
    df["age"] = df["age"].map(AGE_GROUPS)
    keys = ["year", "census_year", "county", "age", "sex", "race"]
    return df.groupby(keys, as_index=False).sum(numeric_only=True)


def census_years() -> tuple[int, int]:
    """First and last ACS year behind the rates."""
    y = rates()["census_year"]
    return int(y.min()), int(y.max())


@lru_cache
def admissions() -> pd.DataFrame:
    df = pd.read_csv(DATA_DIR / "admissions.csv", parse_dates=["month"])
    df["age_group"] = df["age_group"].map(AGE_GROUPS)
    return df

@lru_cache
def exits() -> pd.DataFrame:
    df = pd.read_csv(DATA_DIR / "exits.csv", parse_dates=["month"])
    df["age_group"] = df["age_group"].map(AGE_GROUPS)
    return df

@lru_cache
def il_outline() -> tuple[list, list]:
    """The state line around the county map (lon / lat lists), for the choropleths."""
    from . import viz
    return viz.outer_boundary(il_counties())


@lru_cache
def il_counties() -> dict:
    return json.loads((DATA_DIR / "il_counties.geojson").read_text())


@lru_cache
def county_population() -> pd.DataFrame:
    """Total census population per county per year (from the rates table), each resident once."""
    r = rates()
    return (r.groupby(["county", "year"], as_index=False)["residents"].sum()
             .rename(columns={"residents": "gen_population"}))


def warm_cache() -> None:
    """Read every file once at startup so the first session doesn't pay for parsing."""
    for loader in (population_snapshots, rates, admissions, exits,
                   il_counties, il_outline, county_population):
        loader()
