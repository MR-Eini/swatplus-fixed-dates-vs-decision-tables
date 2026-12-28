"""Paths, constants and small readers shared by all scripts."""

import datetime as dt
import os
from collections import namedtuple
from pathlib import Path

import numpy as np
import pandas as pd

# numexpr, which pandas uses when it is installed, can return wrong values without a message when
# many processes run at the same time
pd.set_option("compute.use_numexpr", False)

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "model"  # SWAT+ inputs of the catchment
CALIBRATION = ROOT / "calibration"  # six parameter sets
MANAGEMENT = ROOT / "management"  # periods and amounts from farmers and organisations
CLIMATE = ROOT / "climate"  # 18 climate series, three periods each
OBSERVATIONS = ROOT / "observations"
MAP = ROOT / "map"
TABLES = ROOT / "decision_tables"
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"

# Model runs need 1 to 2 GB each; another disk can be chosen with the variable SWAT_RUNS.
RUNS = Path(os.environ.get("SWAT_RUNS", ROOT / "runs"))
PRESENT = RUNS / "present"  # calNN/<scenario>
FUTURE = RUNS / "climate"  # rcpNN_M/<period>_<scenario><test>
WEATHER = RUNS / "weather"  # unpacked climate series
CACHE = RUNS / "cache"  # field data kept between two steps

EXE = "SWATp_jan_sept.exe"
FIRST_YEAR, LAST_YEAR = 2003, 2022  # 2003-2005 warm-up
YEARS = range(2006, 2023)
ROTATION = 9  # years after which the crop sequence starts again
PARAMETER_SETS = range(1, 7)
OUTLET, SAMSZYCE, FALISZEWO = 43, 52, 126  # channels
CATCHMENT_KM2 = 150.057
OUTLET_MM = 86400 * 365.25 / (CATCHMENT_KM2 * 1e6)  # L/s at the outlet -> mm per year

# fixR: fixed dates; dtR: decision tables; dtnR: only nitrogen top-dressing by table;
# dtcR: only the crop calendar (sowing, harvest, cuts, tillage, seedbed fertiliser) by table
SCENARIOS = ("fixR", "dtR", "dtnR", "dtcR")
WINTER = {"wwht", "trit", "canp"}  # sown in autumn
PERENNIAL = {"alfa", "fesc", "orcd"}

# Climate runs: first year of each 30-year period (3 years warm-up + 27 years)
PERIODS = {"base": 1991, "mid": 2036, "end": 2069}
CLIMATE_YEARS, WARM_UP = 30, 3
RCPS, CLIMATE_MODELS = (26, 45, 85), range(1, 7)

CROP_NAMES = {
    "wwht": "Winter wheat",
    "corn": "Maize",
    "barl": "Spring barley",
    "sgbt": "Sugar beet",
    "trit": "Triticale",
    "alfa": "Alfalfa",
    "canp": "Winter rapeseed",
    "mint": "Savory",
    "fesc": "Grass (fescue)",
    "onio": "Onion",
    "orcd": "Orchard",
    "lett": "Leaf parsley",
    "crrt": "Carrot",
}

Operation = namedtuple("Operation", "year month day kind item detail amount")


def day_of_year(month, day):
    """Day of a year with 365 days."""
    return dt.date(2021, month, day).timetuple().tm_yday


def month_day(doy):
    date = dt.date(2021, 1, 1) + dt.timedelta(days=int(doy) - 1)
    return date.month, date.day


def calendar_day(year, doy):
    """Day of the year -> day of a year with 365 days.

    The same calendar date then has the same number in every year (29 February = 1 March).
    """
    year, doy = np.asarray(year), np.asarray(doy, float)
    leap = (year % 4 == 0) & ((year % 100 != 0) | (year % 400 == 0))
    return doy - (leap & (doy > 60))


def lines(name, folder=MODEL):
    return (folder / name).read_text(encoding="latin-1").splitlines()


def read_management():
    """Farm schedule of the model -> {schedule name: [Operation, ...]}."""
    schedules, name, year = {}, None, None
    for line in lines("management.sch")[2:]:
        t = line.split()
        if not t:
            continue
        if len(t) == 3:
            name, year = t[0], FIRST_YEAR
            schedules[name] = []
        elif t[0] == "skip":
            year += 1
        else:
            schedules[name].append(
                Operation(year, int(t[1]), int(t[2]), t[0], t[4], t[5], float(t[6]))
            )
    return schedules


def read_landuse():
    """landuse.lum -> {land use: name of its management schedule}."""
    rows = [line.split() for line in lines("landuse.lum")]
    column = rows[1].index("mgt")
    return {t[0]: t[column] for t in rows[2:] if t}


def read_plants():
    """plants.plt -> {plant: {parameter: text}}."""
    rows = [line.split() for line in lines("plants.plt")]
    names = rows[1]
    return {t[0]: dict(zip(names[1:], t[1:])) for t in rows[2:] if t}


def read_fields():
    """All HRUs: land use, soil, area (ha) and weather station."""
    use = {int(t[0]): (t[5], t[4]) for t in (x.split() for x in lines("hru-data.hru")[2:]) if t}
    con = {int(t[0]): (float(t[3]), t[8]) for t in (x.split() for x in lines("hru.con")[2:]) if t}
    d = pd.DataFrame(
        [(h, *use[h], *con[h]) for h in use], columns=["hru", "landuse", "soil", "area", "station"]
    )
    return d.set_index("hru")


def read_rotation():
    """Crop sequence of every crop field -> {hru: [crop of rotation year 1, ..., 9]}."""
    d = pd.read_csv(RESULTS / "rotation_9yr_by_hru.csv")
    return {int(r[0]): list(r[1:]) for r in d.itertuples(index=False)}


def read_table(path, columns, first_year=None):
    """Selected columns of a SWAT+ output table (three header lines)."""
    with open(path) as f:
        next(f)
        names = f.readline().split()
    kinds = {c: "float32" for c in columns if c not in ("yr", "unit", "jday", "mon", "day")}
    d = pd.read_csv(
        path, sep=r"\s+", skiprows=3, header=None, names=names, usecols=columns, dtype=kinds
    )
    return d if first_year is None else d[d.yr >= first_year]


def read_channel(run, channel):
    """Daily flow (m3/s) and nitrate load (kg N/day) of one channel."""
    rows = []
    with open(run / f"cha{channel:03d}_day.out", errors="replace") as f:
        for line in f:
            t = line.split()
            if len(t) > 12 and t[0].isdigit() and t[3].isdigit():
                rows.append((int(t[3]), int(t[1]), int(t[2]), float(t[6]) / 86400, float(t[10])))
    d = pd.DataFrame(rows, columns=["year", "month", "day", "flow", "no3"])
    date = pd.to_datetime(d[["year", "month", "day"]])
    return d[["flow", "no3"]].set_index(pd.DatetimeIndex(date, name="date"))


def weighted_mean(d, columns, weight, by):
    """Area-weighted mean of columns for the groups in by."""
    total = d[columns].mul(d[weight], axis=0).groupby(by).sum()
    return total.div(d[weight].groupby(by).sum(), axis=0)
