"""Input folders of the climate runs: fixed dates and decision tables, 18 series, three periods.

usage: python 13_build_climate_runs.py [--rcp 26,45,85] [--models 1,2,3,4,5,6]
                                       [--periods base,mid,end]
Then run: python 03_run_model.py climate/rcp85_1/end_fixR ...
"""

import argparse

import pandas as pd

import scenarios
from climate_runs import build_run
from config import RESULTS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rcp", default="26,45,85")
    parser.add_argument("--models", default="1,2,3,4,5,6")
    parser.add_argument("--periods", default="base,mid,end")
    args = parser.parse_args()
    built = scenarios.build()
    d = pd.read_csv(RESULTS / "climate_signal.csv")
    d = d[
        d.rcp.isin(map(int, args.rcp.split(",")))
        & d.model.isin(map(int, args.models.split(",")))
        & d.period.isin(args.periods.split(","))
    ]
    for scenario in ("fixR", "dtR"):
        schedule, tables = scenarios.longer(built[scenario][0]), built[scenario][1]
        for x in d.itertuples():
            days = {"canp": float(x.rapeseed_days)}
            build_run(f"rcp{x.rcp}_{x.model}/{x.period}_{scenario}", schedule, tables, days)


if __name__ == "__main__":
    main()
