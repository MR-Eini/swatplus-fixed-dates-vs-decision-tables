"""Input folders of the climate runs (parameter set 1).

A run has the schedule, the decision tables and the parameters of the same scenario in the present
climate. Weather and CO2 are different, and winter rapeseed has a later cultivar when the climate
is warmer. The climate file of SWAT+ (weather-wgn.cli) stays that of the present, because it sets
the yearly heat units by which phu_base0 is divided.
"""

import re

import numpy as np
from scipy.optimize import brentq

import scenarios
from config import CALIBRATION, CLIMATE_YEARS, FUTURE, MODEL, PERIODS, WEATHER

# CO2, ppm: Meinshausen et al. (2011), linear between the years given
CO2_YEARS = [1990, 2000, 2005, 2010, 2020, 2030, 2040, 2050, 2060, 2070, 2080, 2090, 2100]
HISTORICAL = [353.855, 368.865, 378.8125]
CO2 = {
    26: HISTORICAL
    + [389.285, 412.068, 430.783, 440.222, 442.700, 441.673, 437.481, 431.617, 426.005, 420.895],
    45: HISTORICAL
    + [389.128, 411.129, 435.046, 460.845, 486.535, 508.871, 524.302, 531.138, 533.741, 538.358],
    85: HISTORICAL
    + [389.324, 415.780, 448.835, 489.435, 540.543, 603.520, 677.078, 758.182, 844.805, 935.874],
}
CO2_LIMIT = 660.0  # ppm; the CO2 equations of SWAT+ are valid from 330 to 660 ppm
CO2_PRESENT = 400.0  # ppm in the runs with observed weather

# Radiation-use efficiency at 660 ppm divided by that at 330 ppm, from the SWAT+ plant database;
# savory (mint) as carrot. The other crops have these values already in plants.plt.
CO2_RESPONSE = {
    "sgbt": 35 / 30,
    "crrt": 35 / 30,
    "lett": 25 / 23,
    "alfa": 35 / 20,
    "fesc": 39 / 30,
    "mint": 35 / 30,
}


def carbon_dioxide(rcp, period, constant=None):
    """[(year, ppm), ...] of a 30-year period."""
    first = PERIODS[period]
    years = range(first, first + CLIMATE_YEARS)
    if constant:
        return [(y, constant) for y in years]
    return [(y, min(CO2_LIMIT, float(np.interp(y, CO2_YEARS, CO2[rcp])))) for y in years]


def efficiency(low, high, co2):
    """Radiation-use efficiency of SWAT+: curve through (330 ppm, low) and (660 ppm, high)."""
    x, y = low / 100, high / 100
    k = np.log(330 / x - 330)
    r = (k - np.log(660 / y - 660)) / 330
    return 100 * co2 / (co2 + np.exp(k + 330 * r - r * co2))


def set_co2_response(text):
    """plants.plt with the response of CO2_RESPONSE and unchanged efficiency at 400 ppm."""
    rows = text.splitlines()
    names = rows[1].split()
    low, high = names.index("bm_e"), names.index("bm_e_hi")
    for i, row in enumerate(rows[2:], 2):
        t = row.split()
        if t and t[0] in CO2_RESPONSE:
            ratio = CO2_RESPONSE[t[0]]
            present = efficiency(float(t[low]), float(t[high]), CO2_PRESENT)
            value = brentq(lambda v: efficiency(v, ratio * v, CO2_PRESENT) - present, 0.5, 50)
            row = scenarios.replace_value(row, low, f"{value:.5f}")
            rows[i] = scenarios.replace_value(row, high, f"{ratio * value:.5f}")
    return "\n".join(rows) + "\n"


def build_run(name, schedule, tables, days_to_maturity, constant_co2=None):
    """Writes the folder climate/<name>, name = rcpNN_M/<period>_<scenario>[_<test>]."""
    from importlib import import_module

    step2 = import_module("02_build_scenarios")
    series, run = name.split("/")
    rcp, period = int(re.match(r"rcp(\d+)_", series)[1]), run.split("_")[0]
    first = PERIODS[period]
    plants = scenarios.set_days_to_maturity(scenarios.model_file("plants.plt"), days_to_maturity)
    time = scenarios.model_file("time.sim").replace("2003", str(first), 1)
    time = time.replace("2022", str(first + CLIMATE_YEARS - 1))
    co2 = carbon_dioxide(rcp, period, constant_co2)
    head = [
        f"co2_yr.dat: {'constant' if constant_co2 else f'RCP{rcp / 10}'}",
        str(len(co2)),
        "yr co2",
    ]
    files = {
        "management.sch": schedule,
        "lum.dtl": tables or scenarios.model_file("lum.dtl"),
        "plants.plt": set_co2_response(plants),
        "time.sim": time,
        "co2_yr.dat": "\n".join(head + [f"{y} {v:.2f}" for y, v in co2]) + "\n",
        "print.prt": step2.print_file(),
        "object.prt": step2.object_file(),
        "calibration.cal": (CALIBRATION / "calibration_1.cal").read_text(encoding="latin-1"),
    }
    links = {p.name: p for p in MODEL.iterdir() if p.is_file() and p.suffix != ".xz"}
    links.update({p.name: p for p in (WEATHER / series / period).iterdir()})
    step2.make_folder(FUTURE / name, files, links)
    print(name, flush=True)
