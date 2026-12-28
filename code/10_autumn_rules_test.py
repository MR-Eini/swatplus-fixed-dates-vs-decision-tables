"""Test of the latest dates in autumn (parameter set 1, 2003-2013).

In the test tables the latest dates in autumn are the last days of the farmers' periods
(management/mgt_crops.csv), and maize is harvested at 95 % of the heat units it needs to ripen.

usage: python 10_autumn_rules_test.py build    writes the run folder present/cal01/dtR_period_end
       python 03_run_model.py present/cal01/dtR_period_end
       python 10_autumn_rules_test.py result   writes results/autumn_rules_test.csv
"""

import importlib
import shutil
import sys

import pandas as pd

import scenarios
from config import OUTLET, PRESENT, RESULTS, read_channel
from decision_tables import changed_rules, replace_guard

RUN = PRESENT / "cal01/dtR_period_end"
LAST_YEAR = 2013

# Last day of the farmers' period (day of the year); maize harvest: 334, as in the main tables
PERIOD_END = {
    ("sgbt", "harvest"): 288,
    ("sgbt", "manure+plough"): 288,
    ("crrt", "harvest"): 303,
    ("crrt", "autumn plough"): 303,
    ("lett", "autumn plough"): 303,
    ("barl", "autumn plough"): 298,
    ("mint", "autumn plough"): 303,
    ("onio", "autumn NP"): 283,
    ("onio", "autumn plough"): 284,
    ("wwht", "plough+NP+sow"): 293,
    ("trit", "plough+NP+sow"): 278,
    ("canp", "plough+NP+sow"): 232,
}


def change(crop, rule):
    if (crop, rule.name) in PERIOD_END:
        rule = replace_guard(rule, "L", PERIOD_END[crop, rule.name])
    if (crop, rule.name) == ("corn", "harvest"):
        rule = replace_guard(rule, "M", 0.95)
    return rule


def build():
    step2 = importlib.import_module("02_build_scenarios")
    with changed_rules(change):
        schedule, tables = scenarios.build()["dtR"]
    main_run = PRESENT / "cal01/dtR"
    end = scenarios.model_file("time.sim").replace("2022", str(LAST_YEAR))
    files = {"management.sch": schedule, "lum.dtl": tables, "time.sim": end}
    links = {p.name: p for p in step2.MODEL.iterdir() if p.is_file() and p.suffix != ".xz"}
    for name in ("plants.plt", "print.prt", "object.prt", "calibration.cal"):
        links[name] = main_run / name
    if RUN.exists():
        shutil.rmtree(RUN)
    step2.make_folder(RUN, files, links)
    print(RUN)


def result():
    load = {
        name: read_channel(PRESENT / "cal01" / run, OUTLET).no3
        for name, run in (("fixed_dates", "fixR"), ("main_tables", "dtR"), ("period_end", RUN.name))
    }
    d = pd.DataFrame({n: x.groupby(x.index.year).sum() / 1000 for n, x in load.items()}).dropna()
    d["change_main_tables"] = d.main_tables - d.fixed_dates
    d["change_period_end"] = d.period_end - d.fixed_dates
    d.rename_axis("year").to_csv(RESULTS / "autumn_rules_test.csv", float_format="%.6g")
    print(d.round(1).to_string())


if __name__ == "__main__":
    {"build": build, "result": result}[sys.argv[1]]()
