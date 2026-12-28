"""Reads the operation log of SWAT+ (mgt_out.txt) and connects every operation with its rule."""

import numpy as np
import pandas as pd

from config import FIRST_YEAR, PERENNIAL, ROTATION, WINTER
from decision_tables import AUTUMN, RULES

OPERATIONS = {"FERT", "TILLAGE", "PLANT", "HARVEST", "HARV/KILL", "KILL"}


def read_log(run):
    rows = []
    with open(run / "mgt_out.txt", encoding="latin-1") as f:
        for _ in range(3):
            next(f)
        for line in f:
            t = line.split(None, 14)
            if len(t) < 10:
                continue
            i = 5 if t[5] in OPERATIONS else 4 if t[4] in OPERATIONS else 0  # item can be blank
            if not i:
                continue
            amount = float(t[i + 8]) if t[i] != "TILLAGE" and len(t) > i + 8 else np.nan
            rows.append(
                (
                    *map(int, t[:4]),
                    t[4] if i == 5 else "",
                    t[i],
                    *map(float, t[i + 1 : i + 5]),
                    amount,
                )
            )
    names = "hru year month day item op phu_base0 phu_plant soil_water biomass amount".split()
    d = pd.DataFrame(rows, columns=names)
    d["doy"] = pd.to_datetime(d[["year", "month", "day"]]).dt.dayofyear
    return d


def action_key(crop, action):
    """Name of an action in the log: fertiliser is known by its amount, all else by the item."""
    if action[0] == "fertilize":
        return "FERT", f"{action[2]:g}"
    if action[0] == "till":
        return "TILLAGE", action[1]
    return {"plant": "PLANT", "harvest": "CUT", "harvest_kill": "END"}[action[0]], crop


def unify(log):
    """Same names for scheduled operations and for operations done by a table.

    PLANT, FERT, TILLAGE, CUT (harvest without the end of the crop) and END (harvest and end).
    """
    keys = ["hru", "year", "doy", "item"]
    d = log.assign(order=np.arange(len(log)))
    kill = d.loc[d.op == "KILL", keys].drop_duplicates().assign(end=1)
    d = d.merge(kill, how="left", on=keys).sort_values("order")
    d = d[d.op != "KILL"]
    end = (d.op == "HARV/KILL") | ((d.op == "HARVEST") & (d.end == 1))
    d["kind"] = np.where(end, "END", np.where(d.op == "HARVEST", "CUT", d.op))
    # the log of a table can show the name of another fertiliser, the amount is always right
    d["item"] = np.where(d.kind == "FERT", d.amount.map(lambda x: f"{x:g}"), d["item"])
    return d.drop(columns=["end", "op"])


def rule_index():
    """(crop, autumn work?, kind, item, rank) -> (number of the rule, main action?)."""
    index = {}
    for crop, rules in RULES.items():
        count = {}
        for i, rule in enumerate(rules):
            autumn = rule.name in AUTUMN
            keys = [action_key(crop, a) for a in rule.actions]
            main = next((k for k in keys if k[0] == "PLANT"), keys[0])
            for k in keys:
                rank = count.get((autumn, *k), 0)
                count[(autumn, *k)] = rank + 1
                index[(crop, autumn, *k, rank)] = (i, k == main)
    return index


def label(log, rotation, first_year=FIRST_YEAR):
    """Adds the crop to which each operation belongs and the number of its rule.

    Lines up to the harvest belong to the crop of the year, later lines to the next crop.
    """
    d = unify(log[log.hru.isin(rotation.keys())])
    d = d.sort_values(["hru", "year", "doy", "order"])
    ended = d.assign(e=(d.kind == "END").astype(int)).groupby(["hru", "year"]).e.cumsum()
    autumn = (ended - (d.kind == "END")) > 0
    d["crop"] = [
        (
            rotation[h][0]
            if rotation[h][0] in PERENNIAL
            else rotation[h][(y - first_year + a) % ROTATION]
        )
        for h, y, a in zip(d.hru, d.year, autumn.astype(int))
    ]
    rank = d.assign(a=autumn).groupby(["hru", "year", "a", "kind", "item"]).cumcount()
    index = rule_index()
    found = [index.get(k) for k in zip(d.crop, autumn, d.kind, d["item"], rank)]
    missing = sum(x is None for x in found)
    if missing:
        raise ValueError(f"{missing} operations without a rule")
    d["rule"] = [x[0] for x in found]
    d["main"] = [x[1] for x in found]
    return d.drop(columns="order")


def crop_dates(log):
    """End of the crop of the year, autumn sowing of the next crop and first spring nitrogen."""
    keys = ["hru", "year"]
    d = unify(log)
    end = d[d.kind == "END"].groupby(keys).agg(end=("doy", "max"), crop=("item", "last"))
    sowing = d[(d.kind == "PLANT") & (d.doy > 200) & d["item"].isin(WINTER) & (d.year > FIRST_YEAR)]
    sowing = sowing.groupby(keys).agg(sow=("doy", "max"), next_crop=("item", "last"))
    first = d[(d.kind == "FERT") & (d.doy <= 120) & d["item"].isin(["65", "55", "85"])]
    first = first.groupby(keys).doy.min().rename("n1")
    return end.join(sowing, how="outer").join(first, how="outer").reset_index()
