"""Rules of the decision tables, one set for each crop, and the writer of lum.dtl.

Every operation has a window of base-zero heat units (phu_base0). It is done on the first day on
which phu_base0 is inside the window and all guards are met; if the window has passed, on the
first day on which the guards are met; and on the latest date in any case.

Guards
  R     rain of the day below 1 mm
  W     soil water below field capacity
  G     the crop is growing
  B     the field is bare: the crop of this year was harvested less than 180 days ago
  A     within 25 days after a cut
  J>n   not before day n + 1 of the year
  E=n   from day n + 1 heat units no longer count, only the state of the field
  O>t   second soil layer warmer than t degC (no snow, no frost)
  C<t   second soil layer cooler than t degC
  H>t   second soil layer warmer than t degC
  M>x   heat units of the plant above x (ripe)
  L=n   latest date
"""

from collections import namedtuple
from contextlib import contextmanager

from config import PERENNIAL, ROTATION

Rule = namedtuple("Rule", "name lower upper guards actions")
DRY_DAY = 1.0  # mm


def fertilise(item, amount):
    return ("fertilize", item, amount)


def till(item):
    return ("till", item, 0)


def cut(kind):
    return ("harvest", kind)


def final_harvest(kind):
    return ("harvest_kill", kind)


SOW = ("plant",)
N, P, MANURE = "elem_n", "elem_p", "swine_fr"
PLOUGH, CHISEL, SHALLOW = till("fallplow"), till("cchplow"), till("landlevl")

RULES = {
    "wwht": [
        Rule("N1 regrowth", 0.050, None, "R W G J>73 E=87 O>2 L=120", [fertilise(N, 65)]),
        Rule("N2 stem elong.", 0.220, None, "R W G J>129 E=149 O>2 L=166", [fertilise(N, 45)]),
        Rule("harvest", 0.605, 0.645, "R W G L=243", [final_harvest("grain")]),
        Rule(
            "plough+NP+sow",
            0.820,
            None,
            "R W B J>267 C<10.0 L=319",
            [PLOUGH, fertilise(N, 25), fertilise(P, 25), SOW],
        ),
    ],
    "trit": [
        Rule("N1 regrowth", 0.050, None, "R W G J>73 E=87 O>2 L=120", [fertilise(N, 55)]),
        Rule("N2 stem elong.", 0.220, None, "R W G J>129 E=149 O>2 L=166", [fertilise(N, 35)]),
        Rule("harvest", 0.610, 0.645, "R W G L=243", [final_harvest("grain")]),
        Rule(
            "plough+NP+sow",
            0.820,
            None,
            "R W B J>267 C<12.0 L=311",
            [PLOUGH, fertilise(N, 25), fertilise(P, 25), SOW],
        ),
    ],
    "barl": [
        Rule("seedbed NP", 0.065, 0.085, "R W B J>59", [fertilise(N, 15), fertilise(P, 17)]),
        Rule("sow", 0.085, 0.105, "R W B J>59 L=125", [SOW]),
        Rule("N2 tillering", 0.200, None, "R W G J>129 E=138 O>2 L=155", [fertilise(N, 60)]),
        Rule("N3 booting", 0.255, None, "R W G J>144 E=148 O>2 L=170", [fertilise(N, 20)]),
        Rule("harvest", 0.550, 0.585, "R W G L=243", [final_harvest("grain")]),
        Rule("autumn plough", 0.850, None, "R W B J>287 C<8.5 L=334", [PLOUGH]),
    ],
    "corn": [
        Rule("manure+chisel", 0.070, 0.095, "R W B J>59", [fertilise(MANURE, 30000), CHISEL]),
        Rule(
            "NP+sow",
            0.120,
            0.145,
            "R W B J>79 H>8 L=135",
            [fertilise(N, 46), fertilise(P, 21), SOW],
        ),
        Rule("harvest", 0.945, 1.000, "R W G M>1.0 L=334", [final_harvest("grain")]),
    ],
    "sgbt": [
        Rule("seedbed NP", 0.085, 0.115, "R W B J>59", [fertilise(N, 20), fertilise(P, 25)]),
        Rule("sow", 0.115, 0.140, "R W B J>59 H>6 L=130", [SOW]),
        Rule("N2 4-6 leaves", 0.235, None, "R W G J>139 E=143 O>2 L=155", [fertilise(N, 50)]),
        Rule("N3 canopy close", 0.305, None, "R W G J>155 E=159 O>2 L=176", [fertilise(N, 40)]),
        Rule("harvest", 0.925, 0.955, "R W G J>250 L=319", [final_harvest("tuber")]),
        Rule("stubble tillage", 0.656, 0.715, "R W B", [SHALLOW]),
        Rule(
            "manure+plough",
            0.935,
            1.000,
            "R W B J>273 L=334",
            [fertilise(MANURE, 30000), PLOUGH],
        ),
    ],
    "mint": [
        Rule("seedbed NP", 0.085, 0.115, "R W B J>59", [fertilise(N, 10), fertilise(P, 12)]),
        Rule("sow", 0.120, 0.145, "R W B J>59 H>6 L=130", [SOW]),
        Rule("N2", 0.235, None, "R W G J>139 E=143 O>2 L=160", [fertilise(N, 55)]),
        Rule("cut 1", 0.570, 0.610, "R W G", [cut("hay_cut_low")]),
        Rule("cut 2 + end", 0.615, 0.645, "R W G L=243", [final_harvest("hay_cut_low")]),
        Rule("stubble tillage", 0.695, 0.760, "R W B", [SHALLOW]),
        Rule("autumn plough", 0.850, None, "R W B J>296 C<8.0 L=334", [PLOUGH]),
    ],
    "canp": [
        Rule("N1 regrowth", 0.030, None, "R W G J>59 E=72 O>2 L=115", [fertilise(N, 85)]),
        Rule("N2 stem elong.", 0.085, None, "R W G J>90 E=103 O>2 L=130", [fertilise(N, 45)]),
        Rule("harvest", 0.510, 0.540, "R W G M>0.85 L=222", [final_harvest("grain")]),
        Rule(
            "plough+NP+sow",
            0.690,
            None,
            "R W B J>226 C<18.5 L=263",
            [PLOUGH, fertilise(N, 30), fertilise(P, 40), SOW],
        ),
    ],
    "onio": [
        Rule("P dressing", 0.060, 0.080, "R W B", [fertilise(P, 54)]),
        Rule("sow", 0.085, 0.115, "R W B J>59 L=125", [SOW]),
        Rule("N2", 0.225, None, "R W G J>134 E=143 O>2 L=160", [fertilise(N, 80)]),
        Rule("harvest", 0.705, 0.750, "R W G L=273", [final_harvest("tuber")]),
        Rule("stubble tillage", 0.684, 0.745, "R W B", [SHALLOW]),
        Rule(
            "autumn NP",
            0.820,
            None,
            "R W B J>267 C<12.0 L=327",
            [fertilise(N, 20), fertilise(P, 25)],
        ),
        Rule("autumn plough", 0.820, None, "R W B J>271 C<11.0 L=334", [PLOUGH]),
    ],
    "alfa": [
        Rule("N start", 0.085, None, "R W J>90 E=103 O>2 L=125", [fertilise(N, 35)]),
        Rule("cut 1", 0.510, 0.540, "R W", [cut("hay_cut_low")]),
        Rule("cut 2", 0.690, 0.725, "R W", [cut("hay_cut_low")]),
        Rule("cut 3", 0.885, 0.925, "R W", [cut("hay_cut_low")]),
    ],
    "fesc": [
        Rule("N1 start", 0.060, None, "R W J>78 E=88 O>2 L=120", [fertilise(N, 35)]),
        Rule("cut 1", 0.285, 0.315, "R W", [cut("hay_cut_low")]),
        Rule("N2 after cut 1", 0.375, None, "R W J>165 E=179 O>2 L=196", [fertilise(N, 30)]),
        Rule("cut 2", 0.470, 0.505, "R W", [cut("hay_cut_low")]),
        Rule("cut 3", 0.745, 0.785, "R W", [cut("hay_cut_low")]),
        Rule("cut 4", 0.920, 0.965, "R W L=304", [cut("hay_cut_low")]),
    ],
    "orcd": [
        Rule("fruit harvest", 0.915, 0.955, "R W J>249 L=304", [cut("orchard")]),
    ],
    "crrt": [
        Rule(
            "seedbed",
            0.083,
            0.105,
            "R W J>59",
            [SHALLOW, fertilise(N, 55), fertilise(P, 21)],
        ),
        Rule("sow", 0.091, 0.115, "R W J>59 L=125", [SOW]),
        Rule("N2", 0.225, None, "R W G J>139 E=148 O>2 L=165", [fertilise(N, 55)]),
        Rule("harvest", 0.935, 0.970, "R W G J>258 L=319", [final_harvest("tuber")]),
        Rule("stubble tillage", 0.695, 0.760, "R W B", [SHALLOW]),
        Rule("autumn plough", 0.850, None, "R W B J>296 C<8.0 L=334", [PLOUGH]),
    ],
    "lett": [
        Rule("seedbed N", 0.058, 0.075, "R W J>59", [fertilise(N, 35)]),
        Rule("sow", 0.073, 0.095, "R W J>59 L=115", [SOW]),
        Rule("cut 1", 0.355, 0.390, "R W G L=181", [cut("hay_cut_low")]),
        Rule("N after cut 1", 0.0, None, "R W A J>168 E=169 O>2 L=185", [fertilise(N, 35)]),
        Rule("cut 2", 0.510, 0.545, "R W G L=211", [cut("hay_cut_low")]),
        Rule("N after cut 2", 0.0, None, "R W A J>198 E=199 O>2 L=215", [fertilise(N, 35)]),
        Rule("cut 3", 0.685, 0.720, "R W G L=242", [cut("hay_cut_low")]),
        Rule("N after cut 3", 0.0, None, "R W A J>229 E=230 O>2 L=246", [fertilise(N, 35)]),
        Rule("cut 4 + end", 0.845, 0.885, "R W G L=274", [final_harvest("hay_cut_low")]),
        Rule("stubble tillage", 0.660, 0.720, "R W B", [SHALLOW]),
        Rule("autumn plough", 0.850, None, "R W B J>292 C<8.5 L=334", [PLOUGH]),
    ],
}

# Nitrogen given to the standing crop; all other rules belong to the crop calendar
TOP_DRESSING = {
    "wwht": {"N1 regrowth", "N2 stem elong."},
    "trit": {"N1 regrowth", "N2 stem elong."},
    "canp": {"N1 regrowth", "N2 stem elong."},
    "barl": {"N2 tillering", "N3 booting"},
    "sgbt": {"N2 4-6 leaves", "N3 canopy close"},
    "mint": {"N2"},
    "onio": {"N2"},
    "alfa": {"N start"},
    "fesc": {"N1 start", "N2 after cut 1"},
    "corn": set(),
    "orcd": set(),
    "crrt": {"N2"},
    "lett": {"N after cut 1", "N after cut 2", "N after cut 3"},
}

# Work done in the autumn before the year of the crop
AUTUMN = {"plough+NP+sow", "autumn plough", "manure+plough", "autumn NP", "stubble tillage"}

# Latest harvest of a late crop when a winter crop follows, (crop, next crop): day of the year
HARVEST_BEFORE = {
    ("corn", "wwht"): 314,
    ("corn", "trit"): 314,
    ("corn", "canp"): 284,
    ("sgbt", "canp"): 261,
}


@contextmanager
def changed_rules(change):
    """Tables with other limits inside a with block; change(crop, rule) returns the new rule."""
    main = {crop: list(rules) for crop, rules in RULES.items()}
    try:
        RULES.update({c: [change(c, r) for r in rules] for c, rules in main.items()})
        yield
    finally:
        RULES.update(main)


def replace_guard(rule, letter, value):
    """Rule with another limit of one guard, for example the latest date (L)."""
    guards = [f"{g[:2]}{value}" if g[0] == letter else g for g in rule.guards.split()]
    return rule._replace(guards=" ".join(guards))


def parse_guards(text):
    """'R W J>73 L=120' -> ({'R', 'W'}, {'J': 73.0, 'L': 120.0})."""
    parts = text.split()
    return {x for x in parts if len(x) == 1}, {x[0]: float(x[2:]) for x in parts if len(x) > 1}


def alternatives(rules):
    """Columns of the table: (number of the rule, kind).

    window: phu_base0 inside the window; missed: window has passed; after: end of the period in
    which heat units count; latest: latest date.
    """
    out = []
    for i, rule in enumerate(rules):
        limits = parse_guards(rule.guards)[1]
        out.append((i, "window"))
        if rule.upper:
            out.append((i, "missed"))
        if "E" in limits:
            out.append((i, "after"))
        if "L" in limits:
            out.append((i, "latest"))
    return out


def select(crop, part, latest_harvest=None):
    """Rules of a crop: part = 'all', 'top' (top-dressing) or 'crop' (crop calendar)."""
    rules = [
        r for r in RULES[crop] if part == "all" or (r.name in TOP_DRESSING[crop]) == (part == "top")
    ]
    if latest_harvest:
        for i, r in enumerate(rules):
            if r.name == "harvest":
                rules[i] = replace_guard(r, "L", latest_harvest)
    return rules


def format_table(name, conditions, actions, note):
    """conditions: (variable, limit variable, operator, constant, [symbols], comment);
    actions: (type, name, option, constant, constant 2, fp, [y or n])."""
    n = len(conditions[0][4])
    head = "".join(f"{'alt' + str(i + 1):>7}" for i in range(n))
    out = [
        "",
        f"{'name':<26}{'conds':>8}{'alts':>8}{'acts':>8}       !{note}",
        f"{name:<26}{len(conditions):>8}{n:>8}{len(actions):>8}",
        f"{'var':<24}{'obj':>6}{'obj_num':>9}{'lim_var':>18}{'lim_op':>10}{'lim_const':>14}{head}",
    ]
    for variable, limit, operator, constant, symbols, comment in conditions:
        out.append(
            f"{variable:<24}{'hru':>6}{0:>9}{limit:>18}{operator:>10}{constant:>14.5f}"
            + "".join(f"{s:>7}" for s in symbols)
            + f"     !{comment}"
        )
    out.append(
        f"{'act_typ':<24}{'obj':>6}{'obj_num':>9}{'name':>18}{'option':>18}"
        f"{'const':>14}{'const2':>14}{'fp':>18}  outcome"
    )
    for kind, label, option, constant, constant2, fp, outcome in actions:
        out.append(
            f"{kind:<24}{'hru':>6}{0:>9}{label:>18}{option:>18}{constant:>14.5f}"
            f"{constant2:>14.5f}{fp:>18}" + "".join(f"{x:>4}" for x in outcome)
        )
    return out


def table_actions(crop, rules, columns):
    out = []
    for i, rule in enumerate(rules):
        outcome = ["y" if k == i else "n" for k, _ in columns]
        for action in rule.actions:
            if action[0] == "fertilize":
                out.append(("fertilize", action[1], action[1], action[2], 1, "broadcast", outcome))
            elif action[0] == "till":
                out.append(("till", action[1], action[1], 0, 1, "null", outcome))
            elif action[0] == "plant":
                out.append(("plant", "plant", crop, 0, 1, "null", outcome))
            else:
                out.append((action[0], action[0], crop, 0, 1, action[1], outcome))
    return out


def crop_table(name, crop, year=None, part="all", after_parsley=False, latest_harvest=None):
    """Decision table of one crop as a list of lines, or None if no rule is selected.

    year: year of the rotation in which the crop is harvested; autumn work is done in the year
    before. None for permanent crops, which have no rotation.
    after_parsley: the crop before is leaf parsley, which is cut four times; every cut resets the
    counter of days since harvest, so the field is bare only when no plant is growing.
    """
    rules = select(crop, part, latest_harvest)
    if not rules:
        return None
    columns, rows = alternatives(rules), {}

    def put(column, symbol, comment, variable, constant, limit="null", operator="-"):
        key = (variable, limit, operator, constant, symbol)
        symbols = rows.setdefault(key, (comment, ["-"] * len(columns)))[1]
        assert symbols[column] == "-", (crop, key)
        symbols[column] = symbol

    for a, (i, kind) in enumerate(columns):
        rule = rules[i]
        flags, limit = parse_guards(rule.guards)
        autumn = rule.name in AUTUMN
        if year:
            before = year - 1 if year > 1 else ROTATION
            comment = "autumn before the crop year" if autumn else "crop year"
            put(a, "=", comment, "year_rot", before if autumn else year)
        if kind == "window":
            if rule.lower > 0:
                put(a, ">", f"window opens: {rule.name}", "phu_base0", rule.lower)
            if rule.upper:
                put(a, "<", f"window closes: {rule.name}", "phu_base0", rule.upper)
        if kind == "after":
            put(a, ">", f"heat units no longer count: {rule.name}", "jday", limit["E"])
        if kind in ("window", "after"):
            if "O" in limit:
                put(a, ">", "no snow, no frost (deg C)", "soil_temp2", limit["O"])
            if "R" in flags:
                put(a, "<", "dry day (mm)", "precip_cur", DRY_DAY)
            if "W" in flags:
                put(a, "<", "soil below field capacity", "soil_water", 1.0, "fc", "*")
            if "G" in flags:
                put(a, "=", "crop growing", "plant_name_gro", 1.0, crop)
        if kind == "missed":
            put(a, ">", f"window has passed: {rule.name}", "phu_base0", rule.upper)
        if kind == "latest":
            put(a, ">", f"latest date: {rule.name}", "jday", limit["L"] - 1)
        else:
            if "J" in limit and kind != "after":
                put(a, ">", f"not before: {rule.name}", "jday", limit["J"])
            if "C" in limit:
                put(a, "<", "soil has cooled (deg C)", "soil_temp2", limit["C"])
            if "H" in limit:
                put(a, ">", "soil warm enough (deg C)", "soil_temp2", limit["H"])
            if "M" in limit:
                put(a, ">", "crop ripe", "phu_plant", limit["M"])
        if autumn:
            put(a, ">", "crop of this year harvested", "days_harv", 3 if after_parsley else 0)
            put(a, "<", "crop of this year harvested", "days_harv", 180)
            if after_parsley:
                put(a, "<", "no plant growing", "phu_plant", 0.0001)
        if "A" in flags:
            put(a, ">", "after the cut", "days_harv", 0)
            put(a, "<", "after the cut", "days_harv", 25)

    conditions = [
        (variable, limit, operator, constant, symbols, comment)
        for (variable, limit, operator, constant, _), (comment, symbols) in rows.items()
    ]
    note = f"{crop}, rotation year {year}" if year else crop
    return format_table(name, conditions, table_actions(crop, rules, columns), note)


def reset_table():
    """Starts the rotation again after its last year."""
    condition = [("year_rot", "null", "-", ROTATION + 1, ["="], "rotation complete")]
    action = [("rot_reset", "rot_reset", "null", 1, 1, "null", ["y"])]
    return format_table("rot_reset", condition, action, f"rotation of {ROTATION} years")


def permanent_tables(part="all"):
    tables = {c: crop_table(f"dt_{c}", c, part=part) for c in RULES if c in PERENNIAL}
    return {c: t for c, t in sorted(tables.items()) if t}
