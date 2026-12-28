"""Crop sequence of every field, from the farm schedule of the model.

The sequence starts again after nine years, so the first nine years describe each field. Fields
without a rotation carry one crop. Writes results/rotation_9yr_by_hru.csv.
"""

import pandas as pd

from config import (
    FIRST_YEAR,
    LAST_YEAR,
    RESULTS,
    ROTATION,
    read_fields,
    read_landuse,
    read_management,
)


def main():
    schedules, landuse, fields = read_management(), read_landuse(), read_fields()
    sequences = {}
    for name, operations in schedules.items():
        crops = {}
        for o in operations:
            if o.kind in ("harv", "hvkl", "kill"):
                crops.setdefault(o.year, o.item)
        sequences[name] = [crops.get(y) for y in range(FIRST_YEAR, LAST_YEAR + 1)]
    rows, repeated = [], 0
    for hru, use in fields.landuse.items():
        sequence = sequences.get(landuse[use])
        if sequence is None or use.startswith("ur"):
            continue
        repeated += sequence[ROTATION:] == sequence[:-ROTATION]
        rows.append((hru, *sequence[:ROTATION]))
    d = pd.DataFrame(rows, columns=["hru"] + [f"year{i}" for i in range(1, ROTATION + 1)])
    RESULTS.mkdir(exist_ok=True)
    d.to_csv(RESULTS / "rotation_9yr_by_hru.csv", index=False)
    different = len(d.drop(columns="hru").drop_duplicates())
    print(f"{len(d)} crop fields, {different} sequences, repeated after nine years on {repeated}")


if __name__ == "__main__":
    main()
