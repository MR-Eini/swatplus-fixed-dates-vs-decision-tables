"""Input folders of the four scenarios for the six parameter sets.

fixR  one date for each operation, crop and field, the same whenever the crop comes back
dtR   same crops, operations and amounts, all dates by decision tables
dtnR  only nitrogen top-dressing by table, all else as fixR
dtcR  only the crop calendar by table, top-dressing as fixR

usage: python 02_build_scenarios.py [--sets 1,2,3,4,5,6] [--scenarios fixR,dtR,dtnR,dtcR]
"""

import argparse
import lzma
import os
import shutil

import scenarios
from config import CALIBRATION, EXE, FALISZEWO, MODEL, OUTLET, PRESENT, SAMSZYCE, SCENARIOS, TABLES

OWN = {"management.sch", "lum.dtl", "plants.plt", "print.prt", "object.prt", "calibration.cal"}

# daily, monthly, yearly and mean output
PRINTED = {
    "basin_wb": "ynny",
    "hru_wb": "nnyy",
    "hru_nb": "nnyy",
    "hru_ls": "nnyy",
    "hru_pw": "nnyy",
}


def unpack_management():
    """The farm schedule of the model is stored compressed."""
    target = MODEL / "management.sch"
    if not target.exists():
        with lzma.open(f"{target}.xz") as source, open(target, "wb") as f:
            shutil.copyfileobj(source, f)


def link(source, target):
    """Hard link, or a copy when the run folder is on another disk."""
    try:
        os.link(source, target)
    except OSError:
        shutil.copyfile(source, target)


def print_file():
    out = []
    for line in scenarios.lines("print.prt"):
        t = line.split()
        if t and t[0] in PRINTED:
            line = f"{t[0]:<28}" + "".join(f"{c:>14}" for c in PRINTED[t[0]])
        if t[:4] == ["n"] * 4 and "mgtout" in out[-1]:
            line = f"{'n':<14}{'y':<14}{'n':<14}{'n':<14}"
        out.append(line)
    return "\n".join(out) + "\n"


def object_file():
    rows = [
        "object.prt: daily output of three channels",
        f"{'ID':>12}{'OBJ_TYP':>13}{'OBJ_TYP_NO':>13}{'HYD_TYP':>13}{'FILENAME':>21}",
    ]
    for i, c in enumerate((OUTLET, SAMSZYCE, FALISZEWO), 1):
        rows.append(f"{i:>12}{'sdc':>13}{c:>13}{'tot':>13}{f'cha{c:03d}_day.out':>20}")
    return "\n".join(rows) + "\n"


def make_folder(folder, files, links):
    """New run folder: files = {name: text}, links = {name: path}."""
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    for name, path in links.items():
        if name not in files:
            link(path, folder / name)
    for name, text in files.items():
        (folder / name).write_text(text, encoding="latin-1", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sets", default="1,2,3,4,5,6")
    parser.add_argument("--scenarios", default=",".join(SCENARIOS))
    args = parser.parse_args()
    unpack_management()
    built = scenarios.build()
    TABLES.mkdir(exist_ok=True)
    plants = scenarios.set_days_to_maturity(scenarios.model_file("plants.plt"), {"canp": 95.0})
    links = {p.name: p for p in MODEL.iterdir() if p.is_file() and p.suffix != ".xz"}
    if not (MODEL / EXE).exists():
        print(f"{EXE} is not in {MODEL}: put the program there before running the model")
    for scenario in args.scenarios.split(","):
        schedule, tables = built[scenario]
        files = {
            "management.sch": schedule,
            "lum.dtl": tables or scenarios.model_file("lum.dtl"),
            "plants.plt": plants,
            "print.prt": print_file(),
            "object.prt": object_file(),
        }
        if tables:
            (TABLES / f"lum_{scenario}.dtl").write_text(tables, newline="\n")
        for k in map(int, args.sets.split(",")):
            text = (CALIBRATION / f"calibration_{k}.cal").read_text(encoding="latin-1")
            make_folder(
                PRESENT / f"cal{k:02d}" / scenario, {**files, "calibration.cal": text}, links
            )
            print(f"cal{k:02d}/{scenario}", flush=True)


if __name__ == "__main__":
    main()
