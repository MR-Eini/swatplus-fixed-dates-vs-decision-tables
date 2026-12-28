"""Dates of all operations, 2006-2022, parameter set 1.

Reads results/operations_fixR.csv.gz and operations_dtR.csv.gz. Writes results/operation_dates.csv:
one row for each scenario, crop, operation and year (year 0: all years together, days of a year
with 365 days), with the median day, the earliest and latest day of all fields, and the share of
the fields on which the work was done on the latest date of the rule.
"""

import numpy as np
import pandas as pd

from config import FIRST_YEAR, RESULTS, ROTATION, calendar_day, read_rotation
from decision_tables import HARVEST_BEFORE, RULES, parse_guards


def latest_dates(d, rotation):
    """Latest date of the rule of each operation (day of the year)."""
    latest = {
        (crop, i): parse_guards(rule.guards)[1].get("L", np.nan)
        for crop, rules in RULES.items()
        for i, rule in enumerate(rules)
    }
    out = []
    for hru, year, crop, rule, kind in zip(d.hru, d.year, d.crop, d.rule, d.kind):
        following = rotation[hru][(year - FIRST_YEAR + 1) % ROTATION]
        day = HARVEST_BEFORE.get((crop, following)) if kind == "END" else None
        out.append(day or latest[crop, rule])
    return np.array(out, float)


def main():
    rotation, parts = read_rotation(), []
    for scenario in ("fixR", "dtR"):
        d = pd.read_csv(RESULTS / f"operations_{scenario}.csv.gz", dtype={"item": str})
        d = d[d.main == 1].copy()
        d["latest"] = latest_dates(d, rotation)
        d["late"] = d.doy == d.latest
        d["calendar"] = calendar_day(d.year, d.doy)
        for by, day in (["crop", "rule", "year"], "doy"), (["crop", "rule"], "calendar"):
            x = d.groupby(by).agg(
                fields=("doy", "size"),
                median=(day, "median"),
                p5=(day, lambda v: v.quantile(0.05)),
                p95=(day, lambda v: v.quantile(0.95)),
                first=(day, "min"),
                last=(day, "max"),
                on_latest_date=("late", "mean"),
                has_latest_date=("latest", lambda v: int(v.notna().any())),
            )
            parts.append(x.reset_index().assign(scenario=scenario))
    d = pd.concat(parts)
    d["year"] = d.year.fillna(0).astype(int)
    d["operation"] = [RULES[c][i].name for c, i in zip(d.crop, d.rule)]
    names = ["scenario", "crop", "rule", "operation", "year"]
    d = d[names + [c for c in d if c not in names]]
    d.to_csv(RESULTS / "operation_dates.csv", index=False, float_format="%.6g")
    print(len(d), "rows")


if __name__ == "__main__":
    main()
