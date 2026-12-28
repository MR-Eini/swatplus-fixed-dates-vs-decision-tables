"""Collects the output of the 24 runs of the present climate.

Writes to results/
  field_means_by_year.csv        area mean of the crop fields, 31 variables and four inputs
  crop_means_by_year.csv         the same for each crop of the year
  nitrogen_pathways_by_year.csv  nitrogen that leaves the land and load at the outlet, t N
  flow_by_year.csv               measures of the stream flow at the outlet, L/s
  river_daily.csv.gz             daily flow (m3/s) and nitrate load (kg N) of three channels
  catchment_days.csv.gz          daily rain, snow and runoff with fixed dates, mean of the sets
  operations_fixR.csv.gz, operations_dtR.csv.gz   all operations of 2006-2022, parameter set 1
Field data that only the next step needs go to the folder runs/cache.
"""

from concurrent.futures import ProcessPoolExecutor
from itertools import product

import numpy as np
import pandas as pd

from config import (
    CACHE,
    FIRST_YEAR,
    OUTLET,
    PARAMETER_SETS,
    PRESENT,
    RESULTS,
    SCENARIOS,
    YEARS,
    read_fields,
    read_rotation,
    weighted_mean,
)
from model_output import (
    INPUTS,
    VARIABLES,
    crop_of,
    flow_by_year,
    nitrogen_pathways,
    read_catchment_days,
    read_fields_output,
    read_river,
)
from operation_log import crop_dates, label, read_log

GZIP = {"method": "gzip", "mtime": 1}


def collect(job):
    k, scenario = job
    run = PRESENT / f"cal{k:02d}" / scenario
    rotation, area = read_rotation(), read_fields().area
    d = read_fields_output(run)
    pathways = nitrogen_pathways(d, area)
    d = d[d.hru.isin(rotation.keys())].copy()
    d["area"] = d.hru.map(area)
    d["crop"] = crop_of(rotation, d.hru, d.year, FIRST_YEAR)
    columns = list(VARIABLES) + INPUTS
    assert np.isfinite(d[columns].to_numpy()).all(), run
    fields = weighted_mean(d, columns, "area", [d.year])
    crops = weighted_mean(d, columns, "area", [d.crop, d.year])

    log = read_log(run)
    dates = crop_dates(log)
    d = d.merge(
        dates[["hru", "year", "end", "sow", "next_crop", "n1"]], how="left", on=["hru", "year"]
    )
    CACHE.mkdir(parents=True, exist_ok=True)
    keep = "hru year area crop end sow next_crop n1 yield surqno3 nloss".split()
    d[keep].to_pickle(CACHE / f"fields_{k}_{scenario}.pkl")
    if k == 1 and scenario in ("fixR", "dtR"):
        operations = label(log[log.year >= YEARS[0]], rotation)
        names = "hru year doy crop rule main kind item amount".split()
        operations["main"] = operations.main.astype(int)
        operations[names].to_csv(
            RESULTS / f"operations_{scenario}.csv.gz", index=False, compression=GZIP
        )

    river = read_river(run)
    outlet = river.loc[OUTLET]
    pathways["outlet_load"] = outlet.no3.groupby(outlet.index.year).sum() / 1000
    flow = flow_by_year(outlet.flow * 1000)
    out = [
        x.reset_index().assign(set=k, scenario=scenario)
        for x in (fields, crops, pathways, flow, river)
    ]
    days = read_catchment_days(run) if scenario == "fixR" else None
    return out, days


def main():
    jobs = list(product(PARAMETER_SETS, SCENARIOS))
    with ProcessPoolExecutor(8) as pool:
        results = list(pool.map(collect, jobs))
    names = (
        "field_means_by_year.csv",
        "crop_means_by_year.csv",
        "nitrogen_pathways_by_year.csv",
        "flow_by_year.csv",
        "river_daily.csv.gz",
    )
    for i, name in enumerate(names):
        d = pd.concat([r[0][i] for r in results])
        first = [c for c in ("set", "scenario", "channel", "crop", "year", "date") if c in d]
        d = d[first + [c for c in d if c not in first]]
        if name == "river_daily.csv.gz":
            d.to_csv(RESULTS / name, index=False, float_format="%.6g", compression=GZIP)
        else:
            d.to_csv(RESULTS / name, index=False, float_format="%.7g")
    days = pd.concat([r[1] for r in results if r[1] is not None]).groupby(["year", "doy"]).mean()
    days.round(4).to_csv(RESULTS / "catchment_days.csv.gz", compression=GZIP)

    d = pd.read_csv(RESULTS / "field_means_by_year.csv")
    for v in INPUTS:
        p = d.pivot(index=["set", "year"], columns="scenario", values=v)
        print(
            f"{v}: largest difference between the scenarios {p.sub(p.fixR, axis=0).abs().max().max():.4f}"
        )


if __name__ == "__main__":
    main()
