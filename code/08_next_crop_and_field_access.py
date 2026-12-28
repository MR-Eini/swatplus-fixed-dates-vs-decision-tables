"""Effects inside the rotation, and spring nitrogen on closed fields.

Writes to results/
  next_crop_effect.csv  does a later harvest delay the next autumn sowing, and does the sowing date
                        change yield and nitrogen loss of the next year? Slopes inside one year,
                        crop, next crop and parameter set, so the weather of the year is removed.
  spring_nitrogen_on_closed_fields.csv  share of the area (%) on which the first spring nitrogen
                        was given on a day with snow (more than 1 mm of water) or with a mean air
                        temperature of three days below 0 degC
"""

import numpy as np
import pandas as pd

from config import CACHE, PARAMETER_SETS, PRESENT, RESULTS, WINTER
from model_output import air_temperature, read_catchment_days

LATE_CROPS = ["corn", "sgbt", "crrt"]
KEYS = ["set", "hru", "year", "area", "crop"]


def read_pairs():
    """Same field, year and parameter set with fixed dates (_f) and with tables (_t)."""
    parts = []
    for k in PARAMETER_SETS:
        fixed, tables = (
            pd.read_pickle(CACHE / f"fields_{k}_{s}.pkl").assign(set=k) for s in ("fixR", "dtR")
        )
        parts.append(fixed.merge(tables, on=KEYS, suffixes=("_f", "_t"), validate="1:1"))
    return pd.concat(parts, ignore_index=True)


def slope(d, x, y):
    """Weighted slope of y on x, both as differences from the mean of their group."""
    group = [d[k] for k in ("set", "year", "next_crop_f", "crop")]
    total = d.area.groupby(group).transform("sum")
    u, v = (d[c] - (d[c] * d.area).groupby(group).transform("sum") / total for c in (x, y))
    s = pd.DataFrame({"xy": d.area * u * v, "xx": d.area * u**2, "yy": d.area * v**2})
    s = s.groupby(d.year).sum()
    rng = np.random.default_rng(1)
    sample = [s.iloc[rng.integers(0, len(s), len(s))] for _ in range(4000)]
    slopes = [q.xy.sum() / q.xx.sum() for q in sample]
    return {
        "slope": s.xy.sum() / s.xx.sum(),
        "low": np.percentile(slopes, 2.5),
        "high": np.percentile(slopes, 97.5),
        "correlation": s.xy.sum() / np.sqrt(s.xx.sum() * s.yy.sum()),
    }


def next_crop(pairs):
    names = ["yield", "surqno3", "nloss"]
    following = pairs[["set", "hru", "year"] + [f"{v}_{s}" for v in names for s in "ft"]].copy()
    following["year"] -= 1
    d = pairs[pairs.next_crop_f.isin(WINTER) & (pairs.next_crop_f == pairs.next_crop_t)]
    d = d.merge(following, on=["set", "hru", "year"], suffixes=("", "_next"))
    d["harvest"], d["sowing"] = d.end_t - d.end_f, d.sow_t - d.sow_f
    for v in names:
        d[f"next_{v}"] = d[f"{v}_t_next"] - d[f"{v}_f_next"]
    d = d.dropna(subset=["harvest", "sowing", "next_yield", "next_nloss", "next_surqno3"])
    rows = []
    late = d.crop.isin(LATE_CROPS)
    for before, x in (("other crops", d[~late]), ("maize, sugar beet, carrot", d[late])):
        for a, b in (
            ("harvest", "sowing"),
            ("sowing", "next_yield"),
            ("sowing", "next_surqno3"),
            ("sowing", "next_nloss"),
        ):
            rows.append({"crop_before": before, "x": a, "y": b, "n": len(x), **slope(x, a, b)})
    out = pd.DataFrame(rows)
    out.to_csv(RESULTS / "next_crop_effect.csv", index=False, float_format="%.6g")
    print(out.round(3).to_string(index=False))


def closed_fields(pairs):
    cold, rows = air_temperature() < 0, []
    for k in PARAMETER_SETS:
        snow = read_catchment_days(PRESENT / f"cal{k:02d}/fixR").sno_final > 1
        closed = snow | cold.reindex(snow.index)
        closed = closed[closed].index
        d = pairs[(pairs.set == k) & pairs.crop.isin(WINTER)]
        for (year, crop), x in d.groupby(["year", "crop"]):
            row = {"set": k, "year": year, "crop": crop}
            for name, column in (("fixed_dates", "n1_f"), ("decision_tables", "n1_t")):
                on_closed = [(year, doy) in closed for doy in x[column]]
                row[name] = 100 * np.average(on_closed, weights=x.area)
            row["median_day_fixed"], row["median_day_tables"] = x.n1_f.median(), x.n1_t.median()
            rows.append(row)
    out = pd.DataFrame(rows)
    out.to_csv(RESULTS / "spring_nitrogen_on_closed_fields.csv", index=False, float_format="%.6g")
    print(out.groupby(["crop"])[["fixed_dates", "decision_tables"]].mean().round(1).to_string())


if __name__ == "__main__":
    data = read_pairs()
    next_crop(data)
    closed_fields(data)
