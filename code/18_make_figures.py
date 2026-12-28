"""Figures of the paper (png with 400 dpi and pdf) from the files in results/.

usage: python 18_make_figures.py [1 2 ... 12 S1 S2 S3]
"""

import sys

from figure_flowchart import figure_1
from figure_map import figure_2
from figures_circular import figure_5, figure_10
from figures_climate import figure_11, figure_12
from figures_present import (
    figure_3,
    figure_4,
    figure_6,
    figure_7,
    figure_8,
    figure_9,
    figure_s1,
    figure_s2,
    figure_s3,
)

ALL = {
    "1": figure_1,
    "2": figure_2,
    "3": figure_3,
    "4": figure_4,
    "5": figure_5,
    "6": figure_6,
    "7": figure_7,
    "8": figure_8,
    "9": figure_9,
    "10": figure_10,
    "11": figure_11,
    "12": figure_12,
    "S1": figure_s1,
    "S2": figure_s2,
    "S3": figure_s3,
}

if __name__ == "__main__":
    for name in sys.argv[1:] or ALL:
        ALL[name]()
