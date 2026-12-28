"""Collects the output of all finished climate runs (main runs and tests).

Column test: empty for the main runs, otherwise the name of the test (see step 15).
Writes to results/
  climate_by_year.csv         crop fields, nitrogen pathways, load and flow at the outlet
  climate_crops.csv           yield and nitrogen loss of each crop, mean of 27 years
  climate_dates.csv           mean dates of each crop (winter crops: sowing in the year before)
  climate_date_quantiles.csv  sowing and harvest of all fields and six climate models, RCP8.5
  climate_bare_soil.csv       share of the arable land without a crop on each day, RCP8.5
  climate_gap.csv             days from the harvest to the next autumn sowing
  climate_monthly.csv         flow (L/s) and nitrate load (t N) of each month at the outlet
  climate_heat_units.csv      mean phu_base0 on each day of the year, RCP8.5
"""

import re
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from config import (
    CACHE,
    CLIMATE_MODELS,
    FUTURE,
    MODEL,
    OUTLET,
    PERENNIAL,
    PERIODS,
    RESULTS,
    WARM_UP,
    WEATHER,
    WINTER,
    calendar_day,
    lines,
    read_channel,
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
    read_fields_output,
)
from operation_log import read_log, unify

RUN_NAME = re.compile(r"rcp(\d+)_(\d)/(base|mid|end)_(fixR|dtR)(?:_(\w+))?")
FIRST_NITROGEN = {"wwht": 65.0, "trit": 55.0, "canp": 85.0}
KEYS = ["rcp", "model", "period", "scenario", "test"]


def describe(name):
    rcp, model, period, scenario, test = RUN_NAME.fullmatch(name).groups()
    return dict(zip(KEYS, (int(rcp), int(model), period, scenario, test or "")))


def crop_years(run, rotation, first):
    """Dates of each crop: sowing, first spring nitrogen and harvest, one row for each harvest."""
    keys = ["hru", "year", "crop"]
    log = read_log(run)
    log = log[log.hru.isin(rotation.keys())]
    d = unify(log)
    sowing = d[d.kind == "PLANT"].rename(columns={"doy": "sow", "item": "crop"})
    sowing["year"] += sowing.crop.isin(WINTER) & (sowing.sow > 200)
    sowing = sowing[keys + ["sow"]].drop_duplicates(keys, keep="last")
    spring = log[(log.op == "FERT") & (log.doy <= 200)].rename(columns={"doy": "n1"})
    spring["crop"] = crop_of(rotation, spring.hru, spring.year, first)
    spring = spring[(spring.amount - spring.crop.map(FIRST_NITROGEN)).abs() < 0.01]
    spring = spring[keys + ["n1"]].drop_duplicates(keys, keep="last")
    end = d[(d.kind == "END") & (d.year >= first + WARM_UP)]
    end = end.rename(columns={"doy": "end", "item": "crop"})
    end = end[keys + ["end", "phu_base0", "phu_plant"]]
    return end.merge(sowing, how="left", on=keys).merge(spring, how="left", on=keys)


def collect(name):
    cached = CACHE / f"climate_{name.replace('/', '__')}.pkl"
    if cached.exists():
        return pd.read_pickle(cached)
    run, first = FUTURE / name, PERIODS[describe(name)["period"]]
    rotation, area = read_rotation(), read_fields().area
    d = read_fields_output(run, first + WARM_UP)
    pathways = nitrogen_pathways(d, area).drop(columns=["sediment_to_river", "net_loss"])
    d = d[d.hru.isin(rotation.keys())].copy()
    d["area"] = d.hru.map(area)
    d["crop"] = crop_of(rotation, d.hru, d.year, first)
    river = read_channel(run, OUTLET)
    river = river[river.index.year >= first + WARM_UP]
    year, month = river.index.year.rename("year"), river.index.month.rename("month")
    flow = flow_by_year(river.flow * 1000).add_prefix("flow_").drop(columns="flow_min30")
    by_year = weighted_mean(d, list(VARIABLES) + INPUTS, "area", [d.year])
    by_year = by_year.join(pathways).join(flow)
    by_year["outlet_load"] = river.no3.groupby(year).sum() / 1000
    monthly = pd.DataFrame(
        {
            "flow": river.flow.groupby([year, month]).mean() * 1000,
            "no3_load": river.no3.groupby([year, month]).sum() / 1000,
        }
    )
    dates = crop_years(run, rotation, first)
    dates["area"] = dates.hru.map(area)
    out = {
        "by_year": by_year.reset_index(),
        "crops": weighted_mean(d, ["yield", "nloss"], "area", [d.crop]).reset_index(),
        "monthly": monthly.groupby("month").mean().reset_index(),
        "dates": dates,
    }
    CACHE.mkdir(parents=True, exist_ok=True)
    pd.to_pickle(out, cached)
    return out


def on_calendar(d):
    """Days of a year with 365 days."""
    before = d.crop.isin(WINTER) & (d.sow > 200)
    d = d.assign(sow=calendar_day(d.year - before, d.sow))
    for v in ("n1", "end"):
        d[v] = calendar_day(d.year, d[v])
    return d


def mean_dates(d):
    d, rows = on_calendar(d), []
    for crop, x in d.groupby("crop"):
        row = {"crop": crop}
        for v in ("sow", "n1", "end"):
            known = x[v].notna()
            row[v] = np.average(x[v][known], weights=x.area[known]) if known.any() else np.nan
        row["phu_base0_at_harvest"] = x.phu_base0.mean()
        row["phu_plant_at_harvest"] = x.phu_plant.mean()
        rows.append(row)
    return pd.DataFrame(rows)


def bare_soil(d):
    """Share of the arable land without a crop on each day of the year, and the mean gap (days)
    between a harvest and the next autumn sowing."""
    d = d[~d.crop.isin(PERENNIAL)].sort_values(["hru", "year"])
    following = d.groupby("hru")[["year", "sow", "crop"]].shift(-1)
    known = following.year == d.year + 1
    d, following = d[known], following[known]
    winter = following.crop.isin(WINTER)
    start = d.end.astype(int) + 1
    stop = np.where(winter, following.sow, 365 + following.sow).astype(int)
    change = np.zeros(2 * 367 + 2)  # days after 365 belong to the next year
    np.add.at(change, start.to_numpy(), d.area.to_numpy())
    np.add.at(change, stop, -d.area.to_numpy())
    bare = np.cumsum(change)
    bare = 100 * (bare[1:366] + bare[366:731]) / d.area.sum()
    gap = np.average((following.sow - d.end)[winter], weights=d.area[winter])
    return pd.DataFrame({"doy": np.arange(1, 366), "bare": bare}), gap


def weighted_quantiles(values, weights, quantiles):
    order = np.argsort(values, kind="stable")
    v, w = np.asarray(values)[order], np.asarray(weights)[order]
    return np.interp(np.array(quantiles) * w.sum(), np.cumsum(w) - 0.5 * w, v)


def date_quantiles(parts):
    """RCP8.5, six climate models together."""
    quantiles, rows = [0.05, 0.25, 0.50, 0.75, 0.95], []
    for period in PERIODS:
        for scenario in ("fixR", "dtR"):
            names = [f"rcp85_{m}/{period}_{scenario}" for m in CLIMATE_MODELS]
            d = pd.concat([on_calendar(parts[n]) for n in names if n in parts])
            for crop, x in d.groupby("crop"):
                for v in ("sow", "end"):
                    y = x[x[v].notna()]
                    if len(y):
                        q = weighted_quantiles(y[v], y.area, quantiles)
                        row = {"period": period, "scenario": scenario, "crop": crop, "event": v}
                        row.update({f"q{round(100 * a)}": b for a, b in zip(quantiles, q)})
                        rows.append(row)
    return pd.DataFrame(rows)


def heat_units():
    """phu_base0 in RCP8.5, with the yearly heat units of the present climate as divisor."""
    present = pd.read_csv(RESULTS / "heat_units_by_station.csv.gz")
    present = present[present.year == 2010].groupby("station").phu_base0.max()
    divisor = []
    for line in lines("weather-sta.cli")[2:]:
        t = line.split()
        if t:
            x = np.loadtxt(MODEL / t[3], skiprows=3)
            x = x[x[:, 0] == 2010]
            divisor.append(np.clip(x[:, 2:4].mean(axis=1), 0, None).sum() / present[t[0]])
    rows = []
    for model in CLIMATE_MODELS:
        for period in ("base", "end"):
            stations = []
            for path in sorted((WEATHER / f"rcp85_{model}" / period).glob("*.tmp")):
                x = np.loadtxt(path, skiprows=3)
                x = x[(x[:, 0] >= x[0, 0] + WARM_UP) & (x[:, 1] <= 365)]
                heat = np.clip(x[:, 2:4].mean(axis=1), 0, None)
                stations.append(pd.Series(heat).groupby(x[:, 1].astype(int)).mean().to_numpy())
            total = np.cumsum(np.mean(stations, axis=0))
            row = {"model": model, "period": period, "doy": np.arange(1, 366), "heat": total}
            rows.append(pd.DataFrame(row).assign(phu_base0=total / np.mean(divisor)))
    return pd.concat(rows)


def main():
    folders = [f.parent for f in FUTURE.glob("*/*/success.fin")]
    names = sorted(f.relative_to(FUTURE).as_posix() for f in folders)
    with ProcessPoolExecutor(10) as pool:
        runs = dict(zip(names, pool.map(collect, names)))
    tables = {"by_year": [], "crops": [], "dates": [], "monthly": [], "bare_soil": [], "gap": []}
    for name, x in runs.items():
        about = describe(name)
        for table in ("by_year", "crops", "monthly"):
            tables[table].append(x[table].assign(**about))
        tables["dates"].append(mean_dates(x["dates"]).assign(**about))
        if not about["test"]:
            bare, gap = bare_soil(x["dates"])
            tables["gap"].append(pd.DataFrame([{**about, "gap": gap}]))
            if about["rcp"] == 85:
                tables["bare_soil"].append(bare.assign(**about))
    for name, parts in tables.items():
        d = pd.concat(parts)
        d = d[KEYS + [c for c in d if c not in KEYS]]
        if name in ("gap", "bare_soil", "monthly"):
            d = d[d.test == ""].drop(columns="test")
        d.to_csv(RESULTS / f"climate_{name}.csv", index=False, float_format="%.7g")
        print(name, len(d))
    quantiles = date_quantiles({n: x["dates"] for n, x in runs.items()})
    quantiles.to_csv(RESULTS / "climate_date_quantiles.csv", index=False, float_format="%.6g")
    heat_units().to_csv(RESULTS / "climate_heat_units.csv", index=False, float_format="%.6g")


if __name__ == "__main__":
    main()
