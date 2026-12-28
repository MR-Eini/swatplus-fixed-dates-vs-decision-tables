"""Was every operation of the rotation done once on every field in every year?

usage: python 04_check_operations.py [cal01/fixR cal01/dtR ...]
"""

import sys
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from config import (
    FIRST_YEAR,
    LAST_YEAR,
    PARAMETER_SETS,
    PERENNIAL,
    PRESENT,
    ROTATION,
    SCENARIOS,
    WINTER,
    read_plants,
    read_rotation,
)
from decision_tables import AUTUMN, RULES
from operation_log import action_key, read_log, unify
from scenarios import rooting_limit


def planned(crop):
    """Operations in the year of the crop, and in the autumn before."""
    season, autumn = [], []
    for rule in RULES[crop]:
        part = autumn if rule.name in AUTUMN else season
        part += [action_key(crop, a) for a in rule.actions]
    return season, autumn


def check(name):
    rotation = {h: s for h, s in read_rotation().items() if s[0] not in PERENNIAL}
    plants = read_plants()
    log = read_log(PRESENT / name)
    log = log[log.hru.isin(rotation.keys())]

    # planting and removal in the first warm-up year, see scenarios.rooting_limit
    start = []
    for h, s in rotation.items():
        for _, row in rooting_limit(s, plants):
            kind, month, day, _, crop = row.split()[:5]
            start.append(
                (h, FIRST_YEAR, int(month), int(day), crop, {"plnt": "PLANT"}.get(kind, "KILL"))
            )
    keys = ["hru", "year", "month", "day", "item", "op"]
    start = pd.DataFrame(start, columns=keys).assign(start=1)
    log = log.merge(start, how="left", on=keys)
    text = [f"{name}: {int(log.start.sum())} of {len(start)} start operations"]
    d = unify(log[log.start.isna()])

    plan, expected = {c: planned(c) for c in RULES}, {}
    for h, s in rotation.items():
        for year in range(FIRST_YEAR, LAST_YEAR + 1):
            i = year - FIRST_YEAR
            for key in plan[s[i % ROTATION]][0] + plan[s[(i + 1) % ROTATION]][1]:
                expected[(h, year, *key)] = expected.get((h, year, *key), 0) + 1
    expected = pd.Series(expected).rename_axis(["hru", "year", "kind", "item"])
    done = d.groupby(["hru", "year", "kind", "item"]).size()
    q = pd.concat({"done": done, "planned": expected}, axis=1).fillna(0).astype(int)
    difference = q.done - q.planned
    text.append(
        f"  planned {q.planned.sum()}, done {q.done.sum()}, "
        f"missing {-difference.clip(upper=0).sum()}, extra {difference.clip(lower=0).sum()}"
    )
    end = d[d.kind == "END"].groupby(["hru", "year"]).doy.max()
    sowing = d[(d.kind == "PLANT") & d["item"].isin(WINTER)].set_index(["hru", "year"]).doy
    early = (sowing - end.reindex(sowing.index)).dropna() < 0
    text.append(f"  autumn sowings before the harvest of the standing crop: {early.sum()}")
    return "\n".join(text)


def main():
    names = sys.argv[1:] or [f"cal{k:02d}/{s}" for k in PARAMETER_SETS for s in SCENARIOS]
    with ProcessPoolExecutor(min(6, len(names))) as pool:
        for text in pool.map(check, names):
            print(text, flush=True)


if __name__ == "__main__":
    main()
