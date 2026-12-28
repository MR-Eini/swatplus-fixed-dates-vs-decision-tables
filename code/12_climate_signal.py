"""Unpacks the climate series and calculates temperature, precipitation and warming of each period.

Warming: mean temperature of a period minus that of the baseline of the same series.
rapeseed_days: days to maturity of winter rapeseed in the runs of this period; with more warming
a later cultivar is needed, because the present one would ripen before winter.
Writes results/climate_signal.csv.
"""

import datetime as dt
import tarfile
from concurrent.futures import ProcessPoolExecutor
from itertools import product

import numpy as np
import pandas as pd

from climate_runs import carbon_dioxide
from config import CLIMATE, CLIMATE_MODELS, PERIODS, RCPS, RESULTS, WARM_UP, WEATHER

SEASONS = {"DJF": (12, 1, 2), "MAM": (3, 4, 5), "JJA": (6, 7, 8), "SON": (9, 10, 11)}


def unpack(name):
    if not (WEATHER / name).exists():
        with tarfile.open(CLIMATE / f"{name}.tar.xz") as archive:
            archive.extractall(WEATHER / name, filter="data")


def signal(job):
    rcp, model, period = job
    row = {"rcp": rcp, "model": model, "period": period}
    for kind in ("tmp", "pcp", "slr", "hmd", "wnd"):
        stations = []
        for path in sorted((WEATHER / f"rcp{rcp}_{model}" / period).glob(f"*.{kind}")):
            x = np.loadtxt(path, skiprows=3)
            x = x[x[:, 0] >= x[0, 0] + WARM_UP]
            value = x[:, 2:4].mean(axis=1) if kind == "tmp" else x[:, 2]
            means = [value.mean()]
            if kind in ("tmp", "pcp"):
                month = np.array(
                    [(dt.date(int(y), 1, 1) + dt.timedelta(int(d) - 1)).month for y, d in x[:, :2]]
                )
                means += [value[np.isin(month, m)].mean() for m in SEASONS.values()]
            stations.append(means)
        mean = np.mean(stations, axis=0)
        if kind == "pcp":  # mm per year and per season
            mean *= 365.25 / np.array([1, 4, 4, 4, 4])
        row[kind] = mean[0]
        row.update({f"{kind}_{s}": v for s, v in zip(SEASONS, mean[1:])})
    row["co2"] = np.mean([v for _, v in carbon_dioxide(rcp, period)][WARM_UP:])
    return row


def main():
    names = [f"rcp{r}_{m}" for r, m in product(RCPS, CLIMATE_MODELS)]
    with ProcessPoolExecutor(12) as pool:
        list(pool.map(unpack, names))
        d = pd.DataFrame(pool.map(signal, product(RCPS, CLIMATE_MODELS, PERIODS)))
    base = d[d.period == "base"].set_index(["rcp", "model"]).tmp
    d["warming"] = d.tmp - base.reindex(pd.MultiIndex.from_frame(d[["rcp", "model"]])).to_numpy()
    d["rapeseed_days"] = np.select([d.warming < 0.7, d.warming <= 2.5], [95, 110], 135)
    d.to_csv(RESULTS / "climate_signal.csv", index=False, float_format="%.6g")
    print(
        d.groupby(["rcp", "period"])[["tmp", "pcp", "warming", "co2"]].mean().round(2).to_string()
    )


if __name__ == "__main__":
    main()
