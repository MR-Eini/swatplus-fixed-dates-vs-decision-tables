"""Management schedules (management.sch) and decision tables (lum.dtl) of the four scenarios."""

from config import (
    FIRST_YEAR,
    LAST_YEAR,
    PERENNIAL,
    ROTATION,
    WINTER,
    day_of_year,
    lines,
    month_day,
    read_landuse,
    read_management,
    read_plants,
    read_rotation,
    read_fields,
)
from decision_tables import (
    HARVEST_BEFORE,
    TOP_DRESSING,
    crop_table,
    permanent_tables,
    reset_table,
)

HEADER = (
    "name                       numb_ops  numb_auto            op_typ       mon       day"
    "        hu_sch          op_data1          op_data2      op_data3"
)
SIMULATED_YEARS = LAST_YEAR - FIRST_YEAR + 1


def operation_line(kind, month, day, item, detail, amount):
    return (
        f"{'':<58}{kind:>6}{month:>10d}{day:>10d}{0.0:>14.5f}{item:>18}{detail:>18}{amount:>14.5f}"
    )


SKIP = operation_line("skip", 0, 0, "null", "null", 0.0)  # next year


def scheduled(doy, op):
    return operation_line(op.kind, *month_day(doy), op.item, op.detail, op.amount)


def schedule_head(name, operations, tables=0):
    return f"{name:<24}{operations:>11}{tables:>11}"


def table_call(name):
    return f"{'':<58}{name}"


def last_year_programme(operations):
    """Land without rotation: operations of the last year, repeated every year."""
    last = max(o.year for o in operations)
    programme = [(day_of_year(o.month, o.day), o) for o in operations if o.year == last]
    return sorted(programme, key=lambda x: x[0])


def yearly_schedule(name, programme):
    return [schedule_head(name, len(programme) + 1)] + [scheduled(*x) for x in programme] + [SKIP]


def last_cycles(operations):
    """crop -> [(years before the harvest, day, operation)] of its last complete cycle.

    A cycle holds all work between the end of the crop before and the end of the crop itself.
    """
    cycles, cycle, first = {}, [], True
    for op in operations:
        cycle.append(op)
        if op.kind == "kill":
            if not (first and op.item in WINTER):
                cycles[op.item] = [
                    (o.year - op.year, day_of_year(o.month, o.day), o) for o in cycle
                ]
            cycle, first = [], False
    return cycles


def top_dressing_ids(cycles):
    """Operations that give nitrogen to the standing crop."""
    ids = set()
    for crop, cycle in cycles.items():
        sowing = max([(y, d) for y, d, o in cycle if o.kind == "plnt"], default=(-9, 0))
        found = [
            o
            for y, d, o in cycle
            if o.kind == "fert" and o.item == "elem_n" and y == 0 and (y, d) > sowing
        ]
        assert len(found) == len(TOP_DRESSING[crop]), crop
        ids |= {id(o) for o in found}
    return ids


def rooting_limit(sequence, plants):
    """Planting and removal of the crop with the shallowest roots in the first warm-up year.

    Scheduled planting lowers the rooting depth of the soil to that of the crop, planting by a
    decision table does not. One scheduled planting gives all scenarios the same soil.
    """
    depth = {c: float(plants[c]["rt_dp_max"]) for c in sorted(set(sequence))}
    crop = min(depth, key=depth.get)
    if depth[crop] >= 1.5:
        return []
    first = 2
    if crop == sequence[0]:
        first = 224 if crop == "canp" else 248 if crop in WINTER else 2
    return [
        (d, operation_line(kind, *month_day(d), crop, "null", 0.0))
        for d, kind in ((first, "plnt"), (first + 1, "kill"))
    ]


def rotation_years(sequence, cycles):
    """[(day, operation)] for each simulated year.

    Every year holds the work on the crop of the year and the autumn work for the next crop.
    Autumn work that would come before the harvest of the standing crop is done the day after it.
    """
    years = []
    for i in range(SIMULATED_YEARS):
        crop, following = sequence[i % ROTATION], sequence[(i + 1) % ROTATION]
        season = [(d, o) for y, d, o in cycles[crop] if y == 0]
        harvest = max(d for d, o in season if o.kind == "kill")
        autumn = [(d if d > harvest else harvest + 1, o) for y, d, o in cycles[following] if y != 0]
        assert [d for d, _ in autumn] == sorted(d for d, _ in autumn)
        years.append(season + autumn)
    return years


def write_years(years, extra):
    """Schedule lines of all years; extra lines belong to the first year."""
    out = []
    for i, year in enumerate(years):
        rows = [(d, scheduled(d, o)) for d, o in year] + (extra if i == 0 else [])
        out += [row for _, row in sorted(rows, key=lambda x: x[0])] + [SKIP]
    return out


def build():
    """{scenario: (management.sch, lum.dtl or None)}; None keeps the lum.dtl of the model."""
    schedules, landuse, plants = read_management(), read_landuse(), read_plants()
    rotation, fields = read_rotation(), read_fields()
    built_up = [
        row
        for use, name in landuse.items()
        if use.startswith("ur") and name in schedules
        for row in yearly_schedule(name, last_year_programme(schedules[name]))
    ]
    out = {s: [f"management.sch: {s}", HEADER] + built_up for s in ("fixR", "dtR", "dtnR", "dtcR")}
    tables = {"all": {}, "top": {}, "crop": {}}
    prefix = {"all": "", "top": "n_", "crop": "c_"}

    for hru, sequence in rotation.items():
        name = landuse[fields.landuse[hru]]
        crop = sequence[0]
        if crop in PERENNIAL:
            programme = last_year_programme(schedules[name])
            top = [
                x
                for x in programme
                if x[1].kind == "fert" and x[1].item == "elem_n" and TOP_DRESSING[crop]
            ]
            rest = [x for x in programme if x not in top]
            out["fixR"] += yearly_schedule(name, programme)
            out["dtR"] += [schedule_head(name, 0, 1), table_call(f"dt_{crop}")]
            if top:
                rows = yearly_schedule(name, rest)
                head = [schedule_head(name, len(rest) + 1, 1), table_call(f"dt_{crop}")]
                out["dtnR"] += head + rows[1:]
            else:
                out["dtnR"] += yearly_schedule(name, programme)
            rows = write_years([top] * SIMULATED_YEARS, [])
            out["dtcR"] += [schedule_head(name, len(rows), 1), table_call(f"dt_{crop}")] + rows
            continue

        cycles = last_cycles(schedules[name])
        extra = rooting_limit(sequence, plants)
        years = rotation_years(sequence, cycles)
        ids = top_dressing_ids(cycles)
        top = [[x for x in y if id(x[1]) in ids] for y in years]
        rest = [[x for x in y if id(x[1]) not in ids] for y in years]
        rows = write_years(years, extra)
        out["fixR"] += [schedule_head(name, len(rows))] + rows

        calls = {part: ["rot_reset"] for part in tables}
        for k, c in enumerate(sequence, 1):
            after_parsley = sequence[k - 2] == "lett"
            latest = HARVEST_BEFORE.get((c, sequence[k % ROTATION]))
            label = f"{c}_y{k}" + ("v" if after_parsley else "") + (f"_{latest}" if latest else "")
            for part, known in tables.items():
                full = prefix[part] + label
                if full not in known:
                    known[full] = crop_table(full, c, k, part, after_parsley, latest)
                if known[full]:
                    calls[part].append(full)
        warm_up = [row for _, row in extra] + [SKIP] * SIMULATED_YEARS
        for scenario, part, rows in (
            ("dtR", "all", warm_up),
            ("dtnR", "top", write_years(rest, extra)),
            ("dtcR", "crop", write_years(top, extra)),
        ):
            out[scenario] += [schedule_head(name, len(rows), len(calls[part]))]
            out[scenario] += [table_call(x) for x in calls[part]] + rows

    files = {"fixR": ("\n".join(out["fixR"]) + "\n", None)}
    for scenario, part in (("dtR", "all"), ("dtnR", "top"), ("dtcR", "crop")):
        used = [reset_table()] + [t for _, t in sorted(tables[part].items()) if t]
        used += permanent_tables(part).values()
        text = [f"lum.dtl: {scenario}", str(len(used))] + [row for t in used for row in t]
        files[scenario] = ("\n".join(out[scenario]) + "\n", "\n".join(text) + "\n")
    return files


def longer(text, years=30):
    """Schedule of 20 years -> 30 years; years 21-30 repeat years 3-12 of the rotation."""
    rows = text.splitlines()
    out, i = rows[:2], 2
    while i < len(rows):
        name, n_operations, n_tables = rows[i].split()
        n_operations, n_tables = int(n_operations), int(n_tables)
        calls = rows[i + 1 : i + 1 + n_tables]
        operations = rows[i + 1 + n_tables : i + 1 + n_tables + n_operations]
        i += 1 + n_tables + n_operations
        blocks, block = [], []
        for row in operations:
            block.append(row)
            if row.split()[0] == "skip":
                blocks.append(block)
                block = []
        if len(blocks) == SIMULATED_YEARS:
            blocks += [blocks[k - 2 * ROTATION] for k in range(SIMULATED_YEARS, years)]
            operations = [row for b in blocks for row in b]
        out += [schedule_head(name, len(operations), n_tables)] + calls + operations
    return "\n".join(out) + "\n"


def set_days_to_maturity(text, days):
    """plants.plt with other values of days_mat: {plant: days}."""
    rows = text.splitlines()
    column = rows[1].split().index("days_mat")
    for i, row in enumerate(rows[2:], 2):
        t = row.split()
        if t and t[0] in days:
            rows[i] = replace_value(row, column, f"{days[t[0]]:.5f}")
    return "\n".join(rows) + "\n"


def replace_value(row, column, value):
    """Puts a value into a column of a line and keeps the width of the line."""
    start = end = 0
    for _ in range(column + 1):
        before = end
        start = len(row) - len(row[end:].lstrip())
        end = start + len(row[start:].split()[0])
    width = end - before
    assert len(value) < width
    return row[:before] + value.rjust(width) + row[end:]


def model_file(name):
    return "\n".join(lines(name)) + "\n"
