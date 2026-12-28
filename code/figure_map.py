"""Figure 2: land use, streams, monitoring stations and tile-drained land."""

import json
import struct

import matplotlib.patheffects as effects
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PathCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.path import Path

from config import FALISZEWO, MAP, OUTLET, PERENNIAL, SAMSZYCE, lines, read_fields, read_rotation
from figure_style import CROP_CALENDAR, INK, SOFT, WARM, WIDTH, save, title

LAND = {
    "annual": ("Annual crops", "#EBD9A3"),
    "permanent": ("Permanent crops", "#B7BF6A"),
    "fr": ("Forest", "#566B4B"),
    "ur": ("Built-up", "#B3A3A8"),
    "we": ("Wetland", "#8DB5B8"),
}
STREAM, PALE = "#35627F", "#EFEAF3"


def read_shapes(name):
    """Polygons or lines of a shapefile as matplotlib paths (None: empty shape)."""
    data, i, out = (MAP / f"{name}.shp").read_bytes(), 100, []
    while i < len(data):
        length = struct.unpack(">i", data[i + 4 : i + 8])[0] * 2
        record = data[i + 8 : i + 8 + length]
        i += 8 + length
        if struct.unpack("<i", record[:4])[0] == 0:
            out.append(None)
            continue
        n_parts, n_points = struct.unpack("<2i", record[36:44])
        parts = struct.unpack(f"<{n_parts}i", record[44 : 44 + 4 * n_parts])
        points = np.frombuffer(record, "<f8", 2 * n_points, 44 + 4 * n_parts).reshape(-1, 2)
        codes = np.full(n_points, Path.LINETO, np.uint8)
        codes[list(parts)] = Path.MOVETO
        out.append(Path(points, codes))
    return out


def read_points(name):
    data = (MAP / f"{name}.shp").read_bytes()
    n = (len(data) - 100) // 28
    return [struct.unpack("<2d", data[112 + 28 * i : 128 + 28 * i]) for i in range(n)]


def project(lat, lon):
    """ETRS89-LAEA (EPSG:3035), ellipsoidal equations."""
    a, f = 6378137.0, 1 / 298.257222101
    e2 = f * (2 - f)
    e = np.sqrt(e2)
    phi, lam, phi0, lam0 = np.radians([lat, lon, 52.0, 10.0])

    def q(s):
        return (1 - e2) * (s / (1 - e2 * s * s) - np.log((1 - e * s) / (1 + e * s)) / (2 * e))

    qp = q(1.0)
    beta, beta0 = np.arcsin(q(np.sin(phi)) / qp), np.arcsin(q(np.sin(phi0)) / qp)
    radius = a * np.sqrt(qp / 2)
    d = a * np.cos(phi0) / np.sqrt(1 - e2 * np.sin(phi0) ** 2) / (radius * np.cos(beta0))
    b = radius * np.sqrt(
        2 / (1 + np.sin(beta0) * np.sin(beta) + np.cos(beta0) * np.cos(beta) * np.cos(lam - lam0))
    )
    x = 4321000 + b * d * np.cos(beta) * np.sin(lam - lam0)
    y = 3210000 + b / d * (
        np.cos(beta0) * np.sin(beta) - np.sin(beta0) * np.cos(beta) * np.cos(lam - lam0)
    )
    return x, y


def land_classes():
    """Class of every HRU and whether it has tile drains."""
    rotation, landuse = read_rotation(), read_fields().landuse
    rows = [line.split() for line in lines("landuse.lum")]
    column = rows[1].index("tile")
    drained = {t[0]: t[column] != "null" for t in rows[2:] if t}
    kinds = [
        ("permanent" if rotation[h][0] in PERENNIAL else "annual") if h in rotation else use[:2]
        for h, use in landuse.items()
    ]
    return kinds, [drained[use] for use in landuse]


def draw_land(ax, fields, basin, ponds, colors, edge, outline):
    ax.set_facecolor("white")
    ax.add_collection(
        PathCollection(basin, facecolors="none", edgecolors="#D9CFC2", linewidths=edge, zorder=0)
    )
    ax.add_collection(PathCollection(fields, facecolors=colors, edgecolors=colors, linewidths=0.15))
    ax.add_collection(PathCollection(ponds, facecolors=STREAM, edgecolors=STREAM, linewidths=0.3))
    ax.add_collection(PathCollection(basin, facecolors="none", edgecolors=INK, linewidths=outline))


def scale_bar(ax, corner, kilometres, offset):
    x, y = corner[0] + 100, corner[1] - 250
    length = 1000 * kilometres
    ax.plot([x, x + length], [y, y], color=INK, lw=2.4, solid_capstyle="butt")
    ax.text(x + length / 2, y + offset, f"{kilometres} km", ha="center", fontsize=7.5)


def draw_poland(ax, centre):
    with open(MAP / "poland_natural_earth_110m.geojson", encoding="utf-8") as f:
        shape = json.load(f)["features"][0]["geometry"]
    polygons = shape["coordinates"] if shape["type"] == "MultiPolygon" else [shape["coordinates"]]
    ax.set_facecolor("white")
    for ring in (r for p in polygons for r in p):
        ax.fill(*np.array([project(y, x) for x, y in ring]).T, color=PALE, ec=CROP_CALENDAR, lw=1)
    ax.plot(*centre, "o", color=WARM, mec="white", mew=0.8, ms=7)
    place = {"textcoords": "offset points", "ha": "center"}
    ax.annotate("Study area", centre, (0, 8), fontsize=8, fontweight="bold", **place)
    warsaw = project(52.23, 21.01)
    ax.plot(*warsaw, "o", color=INK, ms=2.6)
    ax.annotate("Warsaw", warsaw, (0, -10), fontsize=7.5, **place)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.text(0, 1, "Poland", transform=ax.transAxes, fontsize=8.5, fontweight="bold", va="bottom")


def figure_2():
    fields, basin = read_shapes("hru"), read_shapes("basin")
    streams = [s for s in read_shapes("cha") if s is not None]
    ponds = [s for s in read_shapes("res") if s is not None]
    kinds, drained = land_classes()
    corners = np.vstack([b.vertices for b in basin])
    low, high = corners.min(axis=0), corners.max(axis=0)

    fig = plt.figure(figsize=(WIDTH, 5.1))
    grid = fig.add_gridspec(
        2, 2, width_ratios=[1.72, 1], height_ratios=[1, 1.25], wspace=0.06, hspace=0.16
    )
    a, poland, b = (fig.add_subplot(g) for g in (grid[:, 0], grid[0, 1], grid[1, 1]))
    draw_land(a, fields, basin, ponds, [LAND[k][1] for k in kinds], 5, 1.0)
    a.add_collection(PathCollection(streams, facecolors="none", edgecolors=STREAM, linewidths=0.9))
    draw_land(b, fields, basin, ponds, [CROP_CALENDAR if t else PALE for t in drained], 3, 0.7)
    for ax in (a, b):
        ax.set_xlim(low[0] - 350, high[0] + 350)
        ax.set_ylim(low[1] - 700, high[1] + 350)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
    scale_bar(a, low, 3, 170)
    scale_bar(b, low, 5, 330)

    longitudes, latitudes = (18.60, 18.65, 18.70, 18.75), (52.55, 52.60, 52.65)
    a.set_xticks([project(52.53, x)[0] for x in longitudes])
    a.set_xticklabels([f"{x:.2f}\u00b0 E" for x in longitudes], color=SOFT)
    a.set_yticks([project(y, 18.55)[1] for y in latitudes])
    a.set_yticklabels([f"{y:.2f}\u00b0 N" for y in latitudes], rotation=90, va="center", color=SOFT)
    x, y = high - 250
    north = np.array(project(52.65, 18.70)) - np.array(project(52.55, 18.70))
    north *= 1300 / np.hypot(*north)
    arrow = {"arrowstyle": "-|>", "color": INK, "lw": 1.1}
    a.annotate("", (x + north[0], y - 1300 + north[1]), (x, y - 1300), arrowprops=arrow)
    a.text(
        x + north[0],
        y - 1260 + north[1],
        "N",
        ha="center",
        va="bottom",
        fontsize=9,
        fontweight="bold",
    )

    ends = read_points("cha_pnt_end")
    for channel, name, marker, shift in (
        (SAMSZYCE, "Samszyce", "^", (380, 200)),
        (FALISZEWO, "Faliszewo", "^", (420, -120)),
        (OUTLET, "Outlet", "s", (330, -620)),
    ):
        x, y = ends[channel - 1]
        a.plot(x, y, marker, color=WARM, mec="white", mew=1, ms=9, zorder=6)
        text = a.text(x + shift[0], y + shift[1], name, fontsize=9, fontweight="bold", zorder=7)
        text.set_path_effects([effects.withStroke(linewidth=2.6, foreground="white")])
    draw_poland(poland, (low + high) / 2)

    title(a, "a", "Land use and stations")
    title(b, "b", "Tile-drained land")
    marker = {"ls": "", "color": WARM, "mec": "white"}
    handles = [Patch(color=color, label=name) for name, color in LAND.values()]
    handles += [
        Line2D([], [], color=STREAM, lw=1.4, label="Stream, pond"),
        Line2D([], [], marker="^", ms=8, label="Monitoring station", **marker),
        Line2D([], [], marker="s", ms=7.5, label="Outlet", **marker),
    ]
    small = {"loc": "upper left", "columnspacing": 1.1, "handlelength": 1.2, "handletextpad": 0.5}
    a.legend(handles=handles, ncol=4, bbox_to_anchor=(-0.02, -0.045), **small)
    handles = [
        Patch(color=CROP_CALENDAR, label="With drains"),
        Patch(facecolor=PALE, label="Without drains"),
    ]
    b.legend(handles=handles, ncol=2, bbox_to_anchor=(-0.02, 0), **small)
    save(fig, "2")
