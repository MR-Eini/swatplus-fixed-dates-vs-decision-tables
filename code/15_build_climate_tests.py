"""Input folders of the tests for RCP8.5, six climate models, 2069-2098.

Fixed dates moved: each operation is moved by the mean number of days by which the tables move the
same operation between the baseline and the end of the century (same climate model, crop and next
crop). Fields keep their differences and the date is the same in every year.
  shifted_harvest       only the harvests
  shifted_sowing        only the autumn sowing and the work before it
  shifted_all           all operations
Rules, cultivars and CO2
  soil_warmer           autumn work in the tables begins at a soil 2 degC warmer; also baseline
  soil_colder           ... 2 degC colder; also baseline
  cultivar_full         later cultivars of cereals and sugar beet, both methods; the harvest windows
                        of the tables move with the heat units on the fixed harvest dates
  cultivar_half         half of this change
  cultivar_full_soil_warmer   both changes, tables only
  co2_400               CO2 constant at 400 ppm, both methods

Needs the finished main runs (steps 13, 3 and 14).
usage: python 15_build_climate_tests.py [--models 1,2,3,4,5,6] [test ...]
"""

import argparse
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

import scenarios
from climate_runs import build_run
from config import (
    FUTURE,
    PERIODS,
    RESULTS,
    WARM_UP,
    WINTER,
    day_of_year,
    month_day,
    read_rotation,
)
from decision_tables import changed_rules, replace_guard
from model_output import crop_of
from operation_log import read_log, unify

SHIFTED = ("shifted_all", "shifted_sowing", "shifted_harvest")
TESTS = [
    *SHIFTED,
    "soil_warmer",
    "soil_colder",
    "cultivar_full",
    "cultivar_half",
    "cultivar_full_soil_warmer",
    "co2_400",
]
CEREALS_AND_BEET = ("wwht", "trit", "barl", "corn", "sgbt")
RAPESEED = {"canp": 135.0}

# Days to maturity of the later cultivars. full: with the climate of 2072-2098 the cereals are as
# far developed on the fixed harvest date as today's cultivars in the baseline; half: half of the
# additional heat. Sugar beet has the longest season that SWAT+ can give it with the present
# climate file, and maize keeps its cultivar.
LATER = {
    "cultivar_full": {"wwht": 140.6, "trit": 142.6, "barl": 94.5, "sgbt": 210.0},
    "cultivar_half": {"wwht": 116.1, "trit": 117.0, "barl": 84.7, "sgbt": 210.0},
}
LATER["cultivar_full_soil_warmer"] = LATER["cultivar_full"]


# ------------------------------------------------------------------------------ moved fixed dates
def operations(name, rotation, first):
    """Operations of a run with crop, next crop and rank of equal operations in a year."""
    d = unify(read_log(FUTURE / name))
    d = d[d.hru.isin(rotation.keys())]
    d["k"] = d.year - first
    d = d[(d.k >= WARM_UP) & (d.k < 29)]
    d["kind"] = d.kind.replace({"CUT": "HARVEST", "END": "HARVEST"})
    d = d.sort_values(["hru", "k", "doy"], kind="stable")
    d["rank"] = d.groupby(["hru", "k", "kind", "item"]).cumcount()
    d["crop"] = crop_of(rotation, d.hru, d.year, first)
    d["following"] = crop_of(rotation, d.hru, d.year + 1, first)
    return d[["hru", "k", "crop", "following", "kind", "item", "rank", "doy"]]


def shifts(model):
    """Mean shift (days) of each operation in the tables, with and without the next crop."""
    rotation = read_rotation()
    base, end = (
        operations(f"rcp85_{model}/{p}_dtR", rotation, PERIODS[p]) for p in ("base", "end")
    )
    keys = [c for c in base if c != "doy"]
    d = base.merge(end, on=keys, suffixes=("_base", "_end"))
    days = d.doy_end - d.doy_base
    detailed = days.groupby([d[c] for c in ("crop", "following", "kind", "item", "rank")]).mean()
    simple = days.groupby([d[c] for c in ("crop", "kind", "item", "rank")]).mean()
    return detailed.to_dict(), simple.to_dict()


def move_year(rows, known, part):
    """Schedule lines of one year with moved dates."""
    detailed, simple = known
    t = [row.split() for row in rows]
    day = [day_of_year(int(x[1]), int(x[2])) if x[0] != "skip" else None for x in t]
    harvests = [i for i, x in enumerate(t) if x[0] == "harv"]
    if not harvests:
        return rows
    crop, end = t[harvests[-1]][4], harvests[-1]
    # planting and removal in the first warm-up year, see scenarios.rooting_limit
    start = {
        j
        for i, x in enumerate(t)
        if i
        and x[0] == "kill"
        and t[i - 1][0] == "plnt"
        and t[i - 1][4] == x[4]
        and day[i] - day[i - 1] == 1
        for j in (i - 1, i)
    }
    sown = [x[4] for i, x in enumerate(t) if x[0] == "plnt" and day[i] > 200 and i not in start]
    following = sown[-1] if sown else None
    kinds = {"harv": "HARVEST", "till": "TILLAGE", "plnt": "PLANT", "fert": "FERT"}
    out, count, previous, last = [], {}, 1, 0
    for i, x in enumerate(t):
        if x[0] == "skip":
            out.append(rows[i])
            continue
        if i in start:
            new = day[i]
            if new < previous or (x[0] == "kill" and new == previous):
                new = previous + 1
        else:
            if x[0] == "kill":
                shift = last
            else:
                item = f"{float(x[6]):g}" if x[0] == "fert" else x[4]
                key = (kinds[x[0]], item, count.get((x[0], item), 0))
                count[x[0], item] = key[2] + 1
                shift = detailed.get((crop, following, *key), simple.get((crop, *key), 0))
                if x[0] == "harv":
                    last = shift
            autumn = i > end + 1 and following in WINTER
            before_sowing = autumn and x[4] not in ("landlevl", "swine_fr")
            if part == "shifted_sowing" and not before_sowing:
                shift = 0
            if part == "shifted_harvest" and x[0] not in ("harv", "kill"):
                shift = 0
            new = min(max(day[i] + int(round(shift)), 2), 364)
            new = max(new, previous)
        previous = new
        month, date = month_day(new)
        out.append(f"{rows[i][:64]}{month:>10d}{date:>10d}{rows[i][84:]}")
    return out


def move_dates(text, known, part):
    rows, out, i = text.splitlines(), [], 2
    out += rows[:2]
    while i < len(rows):
        name, n, _ = rows[i].split()
        block = rows[i + 1 : i + 1 + int(n)]
        out.append(rows[i])
        i += 1 + int(n)
        year = []
        for row in block:
            year.append(row)
            if row.split()[0] == "skip":
                out += year if name.startswith("ur") else move_year(year, known, part)
                year = []
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- rules and cultivars
def window_factors():
    """Heat units on the fixed harvest date, end of the century divided by the baseline."""
    d = pd.read_csv(RESULTS / "climate_dates.csv", keep_default_na=False)
    d = d[(d.rcp == 85) & (d.scenario == "fixR") & (d.test == "")]
    x = d.pivot(index=["crop", "model"], columns="period", values="phu_base0_at_harvest")
    x = x.astype(float)
    return (x.end / x.base).groupby("crop").mean()


def rule_change(test, factors):
    """Function that changes one rule of the tables."""
    soil = {"soil_warmer": 2.0, "soil_colder": -2.0, "cultivar_full_soil_warmer": 2.0}.get(test, 0)
    weight = {"cultivar_half": 0.5, "cultivar_full": 1, "cultivar_full_soil_warmer": 1}.get(test, 0)

    def change(crop, rule):
        if soil and "C<" in rule.guards:
            limit = next(float(g[2:]) for g in rule.guards.split() if g.startswith("C<"))
            rule = replace_guard(rule, "C", limit + soil)
        if weight and rule.name == "harvest" and crop in CEREALS_AND_BEET:
            f = 1 + weight * (factors[crop] - 1)
            rule = rule._replace(lower=rule.lower * f, upper=rule.upper * f)
        return rule

    return change


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", default="1,2,3,4,5,6")
    parser.add_argument("tests", nargs="*", default=TESTS)
    args = parser.parse_args()
    models = [int(m) for m in args.models.split(",")]
    main_files = scenarios.build()
    fixed = scenarios.longer(main_files["fixR"][0])
    by_table = scenarios.longer(main_files["dtR"][0])

    moved = [t for t in args.tests if t in SHIFTED]
    if moved:
        with ProcessPoolExecutor(min(6, len(models))) as pool:
            known = dict(zip(models, pool.map(shifts, models)))
        for m in models:
            for test in moved:
                schedule = move_dates(fixed, known[m], test)
                build_run(f"rcp85_{m}/end_fixR_{test}", schedule, None, RAPESEED)

    for test in (t for t in args.tests if t not in SHIFTED):
        factors = window_factors() if test.startswith("cultivar") else None
        with changed_rules(rule_change(test, factors)):
            tables = scenarios.build()["dtR"][1]
        days = {**RAPESEED, **LATER.get(test, {})}
        co2 = 400.0 if test == "co2_400" else None
        for m in models:
            build_run(f"rcp85_{m}/end_dtR_{test}", by_table, tables, days, co2)
            if test in ("cultivar_full", "cultivar_half", "co2_400"):
                build_run(f"rcp85_{m}/end_fixR_{test}", fixed, None, days, co2)
            if test.startswith("soil"):
                build_run(f"rcp85_{m}/base_dtR_{test}", by_table, tables, {"canp": 95.0})


if __name__ == "__main__":
    main()
