"""Runs SWAT+ in parallel in all folders that have no finished run.

usage: python 03_run_model.py [--workers 12] [present/cal01/fixR climate/rcp85_1/end_dtR ...]
Without names, all folders below the run folder are run.
"""

import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from config import EXE, RUNS


def run(folder):
    start = time.time()
    environment = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    with open(folder / "screen.log", "w") as log:
        p = subprocess.run(
            [str(folder / EXE)], cwd=folder, stdout=log, stderr=subprocess.STDOUT, env=environment
        )
    done = p.returncode == 0 and (folder / "success.fin").exists()
    name = folder.relative_to(RUNS).as_posix()
    print(
        f"{name}: {'finished' if done else 'FAILED'}, {(time.time() - start) / 60:.0f} min",
        flush=True,
    )
    return done


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("runs", nargs="*")
    args = parser.parse_args()
    folders = [RUNS / r for r in args.runs] or sorted(p.parent for p in RUNS.glob("*/*/*/time.sim"))
    folders = [f for f in folders if not (f / "success.fin").exists()]
    with ThreadPoolExecutor(args.workers) as pool:
        done = list(pool.map(run, folders))
    sys.exit(0 if all(done) else 1)


if __name__ == "__main__":
    main()
