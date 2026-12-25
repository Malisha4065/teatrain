"""Main Town, Hill Village and the Waterfall Stop, plus the houses that stand behind them.

Axes are explained in pieces.py. Houses face -x with their middle on the ground at 0,0,0.

Output: public/models/town.glb    parts town, townhall
        public/models/halts.glb   parts village, waterfall
        public/models/houses.glb  parts cottage_blue, cottage_cream, townhouse, shop, bungalow
Add a model name to build only that one, for example: blender/run.sh stations town --fast
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import Model, export, log, morning_light, picture, reset, table, TO_BLENDER  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from pieces import GROUND, MATERIALS, TOP, barrel, basket, bench, chest, cottage, gable_roof, hanging_clock, lamp_post, name_board, platform_base, pot, sack, shelter, window  # noqa: E402

import bpy  # noqa: E402

NAMES = ("town", "halts", "houses")
wanted = [n for n in NAMES if n in sys.argv] or list(NAMES)
MATERIALS = {
    **MATERIALS,
    "wallblue": dict(color="#a3bdbd", kind="plaster", rough=0.85),
    "wallrose": dict(color="#d9a58c", kind="plaster", rough=0.85),
    "tingreen": dict(color="#6f8c7c", kind="tin", ridges="z", rough=0.55, rust=0.5),
    "blue": dict(color="#4c7285", rough=0.6, wear=0.6, under="#c8bd9c"),
    "leather": dict(color="#8a5535", rough=0.6, wear=0.6, under="#c79a6c"),
    "cloth": dict(color="#cf7f3f", rough=0.95, wear=0.1),
    "banana": dict(color="#dcb644", rough=0.7, wear=0.2),
    "milk": dict(color="#b9bdb8", rough=0.35, metal=0.7, kind="metal", wear=0.2),
}


def arch(m, x, z, y, r, frame="cream", fill="pane"):
    """A half-round window over a door or window, on a wall that faces -x."""
    m.prism(fill, [(r * math.cos(math.pi * i / 10), r * math.sin(math.pi * i / 10)) for i in range(11)], 0.03, x - 0.02, y, z, rot=(0, -90, 0))
    for i in range(8):
        a, b = math.pi * i / 8, math.pi * (i + 1) / 8
        outline = [(k * math.cos(t), k * math.sin(t)) for k, t in ((r - 0.02, a), (r + 0.12, a), (r + 0.12, b), (r - 0.02, b))]
        m.prism(frame, outline, 0.1, x - 0.05, y, z, rot=(0, -90, 0))
    for t in (45, 90, 135):
        m.rod(frame, (x - 0.045, y, z), (x - 0.045, y + r * math.sin(math.radians(t)), z + r * math.cos(math.radians(t))), 0.02, 4)


def door(m, x, z, y, h, w, color="green"):
    """A double door with raised panels, on a wall that faces -x."""
    for s in (-1, 1):
        m.box(color, 0.07, h, w / 2 - 0.02, x - 0.02, y + h / 2, z + s * w / 4, bevel=0.015)
        for k in (0.27, 0.72):
            m.box(color, 0.04, h * 0.34, w / 2 - 0.22, x - 0.06, y + h * k, z + s * w / 4, bevel=0.012)
        m.lathe("brass", [(0.035, 0), (0, 0.03)], x - 0.055, y + h * 0.48, z + s * 0.07, rot=(0, 0, 90), seg=8)
    m.frame("cream", z - w / 2, z + w / 2, y, y + h, x - 0.02, w=0.1, d=0.1, bevel=0)


def suitcase(m, x, y, z, w, h, l, turn=0, color="leather"):
    with m.at(x, y, z, turn=turn):
        m.box(color, w, h, l, 0, h / 2, 0, bevel=0.035, seg=2)
        for s in (-1, 1):
            m.box("brass", w + 0.01, 0.05, 0.05, 0, h * 0.82, s * l * 0.28, bevel=0)
            m.box("leather", w + 0.015, h + 0.012, 0.035, 0, h / 2, s * l * 0.28, bevel=0)
        m.tube("ink", [(0, h, -0.09), (0, h + 0.06, -0.07), (0, h + 0.06, 0.07), (0, h, 0.09)], 0.014, 5)


def churn(m, x, y, z, s=1.0):
    m.lathe("milk", [(0, 0), (0.17 * s, 0), (0.18 * s, 0.03), (0.18 * s, 0.4 * s), (0.1 * s, 0.52 * s), (0.1 * s, 0.6 * s), (0.13 * s, 0.61 * s), (0.13 * s, 0.67 * s), (0, 0.69 * s)], x, y, z, seg=14)
    for t in (-1, 1):
        m.tube("milk", [(x, y + 0.44 * s, z + t * 0.15 * s), (x, y + 0.52 * s, z + t * 0.21 * s), (x, y + 0.36 * s, z + t * 0.19 * s)], 0.014, 5)


def fence(m, x, z0, z1, y=TOP, posts=9, color="cream"):
    for i in range(posts):
        z = z0 + (z1 - z0) * i / (posts - 1)
        m.box("timber", 0.12, 1.05, 0.12, x, y + 0.52, z, bevel=0.015)
        m.box(color, 0.17, 0.05, 0.17, x, y + 1.06, z, bevel=0.012)
    for h in (0.42, 0.88):
        m.box("beam", 0.05, 0.09, z1 - z0, x, y + h, (z0 + z1) / 2, bevel=0.01)


def striped_awning(m, x, y, z, reach, long, slope=22, colors=("red", "cream")):
    n = round(long / 0.36)
    for i in range(n):
        c = colors[i % 2]
        dz = z + (i - (n - 1) / 2) * long / n
        run = reach / math.cos(math.radians(slope))
        m.box(c, run, 0.03, long / n, x - reach / 2, y - reach / 2 * math.tan(math.radians(slope)), dz, rot=(0, 0, slope), bevel=0)
        m.box(c, 0.025, 0.17, long / n, x - reach, y - reach * math.tan(math.radians(slope)) - 0.08, dz, bevel=0)


# ================================================================ Main Town
def build_town():
    m = Model("town", MATERIALS)
    random.seed(11)
    m.part("town")
    platform_base(m)
    shelter(m, 0, 5.4, "tingreen", "iron", 4)
    for z in (-3.6, 0.2, 3.6):
        bench(m, z, 4.75)
    hanging_clock(m, 1.8)
    for z in (-7.4, 7.4):
        lamp_post(m, 5.6, z)
    for z in (-10.4, 10.4):
        name_board(m, "Main Town", z)
    # Luggage waiting on a flat trolley, a post box and a weighing scale
    with m.at(5.2, TOP, 8.35, turn=8):
        m.box("beam", 0.85, 0.07, 1.6, 0, 0.36, 0, bevel=0.015)
        for x in (-0.36, 0.36):
            for z in (-0.55, 0.55):
                m.lathe("iron", [(0, -0.03), (0.16, -0.03), (0.16, 0.03), (0, 0.03)], x, 0.16, z, rot=(0, 0, 90), seg=14)
            m.rod("iron", (x, 0.38, 0.76), (x, 1.0, 0.95), 0.022, 6)
        m.rod("iron", (-0.36, 1.0, 0.95), (0.36, 1.0, 0.95), 0.022, 6)
        suitcase(m, 0.05, 0.4, -0.3, 0.6, 0.26, 0.85)
        suitcase(m, -0.05, 0.66, -0.32, 0.5, 0.2, 0.66, 12, "blue")
        suitcase(m, 0.05, 0.4, 0.5, 0.42, 0.3, 0.55, 80, "red")
        m.lathe("cloth", [(0, 0), (0.15, 0), (0.15, 0.16), (0, 0.16)], 0.02, 0.7, 0.5, seg=14)
    m.lathe("red", [(0.24, 0), (0.24, 0.1), (0.2, 0.12), (0.2, 1.1), (0.25, 1.13), (0.25, 1.2), (0.15, 1.32), (0, 1.36)], 5.75, TOP, -8.45, seg=18)
    m.box("ink", 0.03, 0.045, 0.24, 5.55, TOP + 0.98, -8.45, bevel=0)
    m.box("cream", 0.02, 0.2, 0.18, 5.548, TOP + 0.72, -8.45, bevel=0)
    suitcase(m, 5.45, TOP, -5.6, 0.26, 0.5, 0.75, 6)
    suitcase(m, 5.4, TOP, -6.3, 0.24, 0.4, 0.55, -8, "blue")

    # Station building: long hall with an arched front, a cross gable and a clock tower
    m.part("townhall")
    x0, x1, half, eave = 7.0, 11.4, 6.6, 4.3
    m.box("block", x1 - x0 + 0.35, 1.3, 2 * half + 0.35, (x0 + x1) / 2, TOP - 0.62, 0.6, bevel=0.04)
    holes = []
    ways = [-4.6, 0.6, 5.8]
    glass = [-2.0, 3.2]
    for z in ways:
        holes.append((z - 0.75, z + 0.75, TOP, TOP + 2.3))
    for z in glass:
        holes.append((z - 0.7, z + 0.7, TOP + 0.75, TOP + 2.3))
    m.wall("wallochre", 0.6 - half, 0.6 + half, GROUND + 0.3, eave, x0, -0.2, holes=holes)
    backs = [(z - 0.5, z + 0.5, TOP + 0.8, TOP + 2.3) for z in (-4.4, -1.9, 0.6, 3.1, 5.6)]
    m.wall("wallochre", 0.6 - half, 0.6 + half, GROUND, eave, x1, 0.2, holes=backs)
    for h in backs:
        window(m, x1, 1, (h[0] + h[1]) / 2, h[2], h[3], 1.0)
    for z in ways:
        door(m, x0 + 0.06, z, TOP, 2.25, 1.44)
        arch(m, x0, z, TOP + 2.36, 0.7, fill="panelit" if z > 0 else "pane")
        m.box("coping", 0.6, 0.12, 1.9, x0 - 0.25, TOP - 0.02, z, bevel=0.03)
    for z in glass:
        window(m, x0, -1, z, TOP + 0.75, TOP + 2.3, 1.4, lit=z > 0)
        arch(m, x0, z, TOP + 2.36, 0.66, fill="panelit" if z > 0 else "pane")
    for s in (-1, 1):
        m.box("wallochre", x1 - x0 - 0.02, eave - GROUND, 0.2, (x0 + x1) / 2, (eave + GROUND) / 2, 0.6 + s * (half - 0.1), bevel=0)
        m.prism("wallochre", [(-2.2, 0), (2.2, 0), (0, 1.5)], 0.2, (x0 + x1) / 2, eave, 0.6 + s * (half - 0.1))
        with m.at((x0 + x1) / 2, 0, 0.6 + s * half, turn=90 * s):
            window(m, 0, -1, 0, TOP + 0.8, TOP + 2.3, 1.1, flat=True)
            m.lathe("cream", [(0.36, 0), (0.36, 0.07), (0.27, 0.07), (0.27, 0)], 0, eave + 0.55, 0, rot=(0, 0, 90), seg=16)
            m.lathe("pane", [(0.27, 0.02), (0, 0.02)], 0, eave + 0.55, 0, rot=(0, 0, 90), seg=12)
    m.box("band", 0.06, 0.55, 2 * half, x0 - 0.01, TOP + 0.26, 0.6, bevel=0)
    m.box("cream", 0.12, 0.14, 2 * half + 0.1, x0 - 0.03, eave - 0.32, 0.6, bevel=0.015)
    for z in (0.6 - half, -3.3, 1.9 + 2.6, 0.6 + half, -0.7):
        m.box("cream", 0.14, eave - GROUND, 0.3, x0 - 0.02, (eave + GROUND) / 2, z * 0.995, bevel=0.02)
    gable_roof(m, "tinred", 2.75, 1.8, 2 * half + 0.9, (x0 + x1) / 2, eave - 0.05, 0.6)
    # Cross gable over the middle door, with the town's name
    with m.at(0, 0, 0.6):
        m.prism("wallochre", [(-1.7, 0), (1.7, 0), (0, 1.25)], 0.2, x0 + 0.02, eave - 0.02, 0, rot=(0, 90, 0))
        with m.at(x0 + 1.0, eave - 0.03, 0, turn=90):
            gable_roof(m, "tinred", 1.95, 1.4, 2.5, 0, 0, 0)
        m.lathe("cream", [(0.33, 0), (0.33, 0.08), (0.25, 0.08), (0.25, 0)], x0 - 0.08, eave + 0.42, 0, rot=(0, 0, 90), seg=18)
        m.lathe("green", [(0.25, 0.04), (0, 0.04)], x0 - 0.08, eave + 0.42, 0, rot=(0, 0, 90), seg=16)
        for t in (-38, 0, 38):
            m.box("brass", 0.03, 0.2, 0.07, x0 - 0.14, eave + 0.36 + math.cos(math.radians(t)) * 0.09, math.sin(math.radians(t)) * 0.1, rot=(t, 0, 0), bevel=0.01)
    for z in (-2.6, 3.9):  # chimneys
        m.box("brick", 0.55, 1.3, 0.7, 10.0, eave + 1.5, z, bevel=0.03)
        m.box("coping", 0.68, 0.12, 0.83, 10.0, eave + 2.15, z, bevel=0.02)
        for s in (-1, 1):
            m.lathe("clay", [(0.1, 0), (0.12, 0.3), (0.09, 0.3)], 10.0, eave + 2.2, z + s * 0.17, seg=10)

    # Clock tower
    with m.at(9.2, 0, -7.6):
        w = 2.7
        m.box("block", w + 0.3, 1.4, w + 0.3, 0, TOP - 0.62, 0, bevel=0.05)
        m.box("wallcream", w, 8.6, w, 0, 4.3 + 0.5, 0, bevel=0.03)
        for a in range(4):
            with m.at(0, 0, 0, turn=90 * a):
                for z in (-1, 1):
                    m.box("cream", 0.12, 8.5, 0.34, -w / 2 - 0.02, 4.75, z * (w / 2 - 0.13), bevel=0.02)
                for y in (3.4, 6.1, 8.95):
                    m.box("cream", 0.2, 0.16, w + 0.22, -w / 2 - 0.04, y, 0, bevel=0.02)
                window(m, -w / 2, -1, 0, 4.05, 5.45, 0.7, "green", flat=True)
                # Clock face: brass rim, twelve marks, two hands at ten past seven
                with m.at(-w / 2, 7.5, 0, tilt=0, roll=90):
                    m.lathe("brass", [(0.98, 0), (0.98, 0.1), (0.86, 0.12), (0.86, 0.06)], seg=28)
                    m.lathe("cream", [(0.87, 0.06), (0, 0.06)], seg=24)
                for i in range(12):
                    t = math.radians(30 * i)
                    m.box("ink", 0.02, 0.15, 0.045, -w / 2 - 0.07, 7.5 + 0.7 * math.cos(t), 0.7 * math.sin(t), rot=(30 * i, 0, 0), bevel=0)
                for turn, long, wide in ((215, 0.42, 0.08), (60, 0.62, 0.055)):
                    t = math.radians(turn)
                    m.box("ink", 0.02, long, wide, -w / 2 - 0.09, 7.5 + long * 0.42 * math.cos(t), long * 0.42 * math.sin(t), rot=(turn, 0, 0), bevel=0)
                if a == 0:
                    door(m, -w / 2, 0, TOP, 2.1, 1.0, "blue")
        # Open belfry and a four-sided roof
        for sx in (-1, 1):
            for sz in (-1, 1):
                m.box("cream", 0.3, 1.0, 0.3, sx * 0.95, 9.55, sz * 0.95, bevel=0.02)
        m.lathe("brass", [(0, 0.55), (0.12, 0.52), (0.2, 0.3), (0.34, 0.02), (0.36, 0), (0.3, 0.02), (0, 0.4)], 0, 9.25, 0, seg=16)
        m.box("timber", 0.12, 0.12, 2.0, 0, 9.86, 0, bevel=0.01)
        m.box("cream", w + 0.1, 0.16, w + 0.1, 0, 10.1, 0, bevel=0.02)
        with m.at(0, 10.15, 0, turn=45):
            m.lathe("tinred", [(2.25, -0.03), (2.25, 0.03), (0.1, 1.85), (0, 1.85)], seg=4)
        m.lathe("brass", [(0.1, 0), (0.12, 0.1), (0.04, 0.2), (0.09, 0.32), (0.03, 0.42), (0.012, 0.9), (0, 0.9)], 0, 11.95, 0, seg=10)
    return m


# ================================================================ Hill Village and the Waterfall Stop
def build_halts():
    m = Model("halts", MATERIALS)
    random.seed(5)
    m.part("village")
    platform_base(m)
    shelter(m, -3.6, 3.1, "tinred", "timber", 3)
    bench(m, -5.0)
    bench(m, -2.2)
    for z in (-7.8, 7.6):
        lamp_post(m, 5.6, z)
    for z in (-10.6, 10.4):
        name_board(m, "Hill Village", z)
    for x, z, s in ((5.55, 1.0, 1.0), (5.7, 1.5, 1.0), (5.2, 1.4, 0.8)):
        churn(m, x, TOP, z, s)
    basket(m, 5.6, TOP, 8.4)
    basket(m, 5.1, TOP, 8.8, 0.27)
    # Tea kiosk behind the platform, its counter facing the line
    with m.at(7.6, TOP, 4.4):
        m.box("block", 2.6, 1.25, 3.6, 0.05, -0.62, 0, bevel=0.04)
        m.box("plank", 2.5, 0.08, 3.5, 0, 0.03, 0, bevel=0.01)
        for x in (-1.05, 1.05):
            for z in (-1.55, 1.55):
                m.box("timber", 0.14, 2.5, 0.14, x, 1.25, z, bevel=0.015)
        for i in range(9):  # board walls
            m.box("blue", 0.06, 2.2, 0.35, 1.07, 1.15, -1.43 + i * 0.357, bevel=0.008)
        for s in (-1, 1):
            for i in range(6):
                m.box("blue", 0.34, 2.2, 0.06, -0.87 + i * 0.35, 1.15, s * 1.57, bevel=0.008)
        for i in range(9):
            m.box("blue", 0.05, 0.85, 0.35, -1.07, 0.48, -1.43 + i * 0.357, bevel=0.008)
        m.box("plank", 0.55, 0.07, 3.4, -1.15, 0.95, 0, bevel=0.015)
        m.box("plank", 0.35, 0.05, 3.0, 0.85, 1.45, 0, bevel=0.01)
        m.box("ink", 0.03, 1.2, 3.0, 1.03, 1.6, 0, bevel=0)
        for i in range(7):  # jars and tins on the shelf
            c = ("red", "brass", "green", "cloth")[i % 4]
            m.lathe(c, [(0, 0), (0.1, 0), (0.1, 0.22), (0.05, 0.25), (0, 0.26)], 0.83, 1.48, -1.2 + i * 0.4, seg=10)
        gable_roof(m, "tingrey", 1.55, 0.75, 3.9, 0, 2.45, 0)
        striped_awning(m, -1.1, 2.5, 0, 1.15, 3.6)
        m.lathe("brass", [(0, 0), (0.15, 0), (0.17, 0.12), (0.1, 0.24), (0.04, 0.27), (0, 0.32)], -1.1, 0.99, 0.95, seg=14)
        m.tube("brass", [(-1.24, 1.08, 0.95), (-1.36, 1.14, 0.95), (-1.4, 1.24, 0.95)], 0.022, 6)
        for i in range(4):
            m.lathe("cream", [(0, 0), (0.045, 0), (0.06, 0.09), (0.05, 0.09), (0, 0.02)], -1.22, 0.99, 0.1 + i * 0.17, seg=10)
        m.box("wicker", 0.3, 0.12, 0.45, -1.15, 1.04, -0.75, bevel=0.03)
        for i in range(6):
            m.blob("cloth", 0.07, -1.22 + (i % 2) * 0.13, 1.13, -0.9 + (i // 2) * 0.14, detail=1, seed=i)
        for i in range(9):  # a hand of bananas hanging from the beam
            a = i * 0.75
            m.tube("banana", [(-0.98, 2.1 - i * 0.03, -1.3), (-0.98 + 0.13 * math.cos(a), 1.95 - i * 0.045, -1.3 + 0.13 * math.sin(a)), (-0.98 + 0.12 * math.cos(a), 1.82 - i * 0.045, -1.3 + 0.12 * math.sin(a))], 0.03, 5)
        m.box("cream", 0.05, 0.36, 1.7, -1.75, 2.62, 0, bevel=0.015)
        m.text("red", "TEA", 0.36, -1.785, 2.61, 0, rot=(0, -90, 0), depth=0.012)
        for s in (-1, 1):
            m.rod("iron", (-1.72, 2.45, s * 0.7), (-1.4, 2.2, s * 0.7), 0.015, 5)
    for z in (3.3, 5.5):  # stools
        m.lathe("plank", [(0, 0.4), (0.19, 0.4), (0.19, 0.46), (0, 0.46)], 5.6, TOP, z, seg=12)
        for i in range(3):
            a = i * 2.1
            m.rod("timber", (5.6 + 0.07 * math.cos(a), TOP + 0.42, z + 0.07 * math.sin(a)), (5.6 + 0.17 * math.cos(a), TOP, z + 0.17 * math.sin(a)), 0.02, 5)

    # Waterfall Stop: a timber deck on stone piers with a viewing rail
    m.part("waterfall")
    for i in range(7):
        z = -12.2 + i * 4.066
        for x in (2.1, 5.7):
            m.box("block", 0.7, 1.15, 0.7, x, GROUND + 0.4, z, bevel=0.05, taper=0.85)
        m.box("timber", 4.5, 0.22, 0.24, 3.88, TOP - 0.24, z, bevel=0.02)
    for x in (1.75, 3.9, 6.0):
        m.box("beam", 0.18, 0.2, 25.9, x, TOP - 0.17, 0, bevel=0.015)
    for i in range(66):
        m.box("plank", 4.55 + random.uniform(-0.03, 0.03), 0.08, 0.36, 3.88, TOP - 0.03 + random.uniform(-0.006, 0.006), -12.8 + i * 0.394, bevel=0.012)
    m.box("cream", 0.07, 0.2, 25.95, 1.58, TOP - 0.12, 0, bevel=0.015)
    for s in (-1, 1):
        m.prism("block", [(0, GROUND - 0.2), (0, TOP - 0.03), (2.6, GROUND + 0.02), (2.6, GROUND - 0.2)], 4.4, 3.9, 0, s * 12.98, rot=(0, -90 * s, 0))
    fence(m, 6.05, -12.85, 12.85, posts=14)
    for i in range(13):  # crossed braces
        z = -12.85 + (i + 0.5) * 25.7 / 13
        for s in (-1, 1):
            m.rod("timber", (6.05, TOP + 0.45, z - s * 0.9), (6.05, TOP + 0.86, z + s * 0.9), 0.025, 4)
    shelter(m, 6.0, 2.6, "tingreen", "timber", 3)
    bench(m, 6.0)
    for z in (-1.6, -4.4):  # these two look out at the falls
        bench(m, z, 5.0, 180)
    for z in (-7.9, 1.4):
        lamp_post(m, 5.65, z)
    for z in (-10.4, 10.9):
        name_board(m, "Waterfall Stop", z)
    m.lathe("iron", [(0.18, 0), (0.18, 0.05), (0.05, 0.1), (0.045, 1.05), (0.09, 1.1), (0, 1.12)], 5.75, TOP, -3.0, seg=12)  # spyglass
    m.rod("brass", (5.55, TOP + 1.2, -3.0), (6.05, TOP + 1.28, -3.0), 0.055, 10, 0.075)
    m.rod("leather", (5.35, TOP + 1.17, -3.0), (5.56, TOP + 1.2, -3.0), 0.045, 10)
    barrel(m, 5.7, TOP, 2.3, 0.28, 0.7)
    pot(m, 5.6, TOP, -6.6, r=0.22)
    return m


# ================================================================ houses
def bungalow(m):
    """Long and low, with a veranda along the whole front."""
    long = 4.4
    m.box("block", 5.6, 0.8, 2 * long + 0.3, -0.3, -0.05, 0, bevel=0.05)
    ways = [(-2.65, -1.65, 0.35, 2.3), (1.65, 2.65, 0.35, 2.3)]
    glass = [(-3.95, -3.1, 1.1, 2.1), (-1.0, -0.15, 1.1, 2.1), (0.15, 1.0, 1.1, 2.1), (3.1, 3.95, 1.1, 2.1)]
    m.wall("wallcream", -long, long, 0.3, 2.95, -1.5, -0.15, holes=ways + glass)
    m.wall("wallcream", -long, long, 0.3, 2.95, 2.3, 0.15, holes=[(z - 0.45, z + 0.45, 1.1, 2.1) for z in (-2.8, 0, 2.8)])
    for z in (-2.8, 0, 2.8):
        window(m, 2.3, 1, z, 1.1, 2.1, 0.9)
    for h in glass:
        window(m, -1.5, -1, (h[0] + h[1]) / 2, h[2], h[3], h[1] - h[0], None)
    for h in ways:
        m.box("red", 0.07, 1.95, 0.98, -1.44, 1.32, (h[0] + h[1]) / 2, bevel=0.02)
        m.frame("cream", *h, -1.52, w=0.09, d=0.09, bevel=0)
    for s in (-1, 1):
        m.box("wallcream", 3.78, 2.65, 0.15, 0.4, 1.625, s * (long - 0.075), bevel=0)
        m.prism("wallcream", [(-1.9, 0), (1.9, 0), (0, 1.15)], 0.15, 0.4, 2.95, s * (long - 0.075))
        with m.at(0.4, 0, s * long, turn=90 * s):
            window(m, 0, -1, 0, 1.1, 2.1, 0.9, "red", flat=True)
    m.box("band", 0.04, 0.45, 2 * long - 0.02, -1.51, 0.55, 0, bevel=0)
    gable_roof(m, "tingrey", 2.4, 1.45, 2 * long + 0.8, 0.4, 2.78, 0)
    m.box("tingrey", 1.65, 0.06, 2 * long + 0.5, -2.35, 2.42, 0, rot=(0, 0, 14), bevel=0)
    m.box("plank", 1.55, 0.08, 2 * long, -2.25, 0.34, 0, bevel=0.015)
    for i in range(7):
        z = -long + 0.1 + (2 * long - 0.2) * i / 6
        m.lathe("cream", [(0.13, 0), (0.13, 0.12), (0.08, 0.16), (0.07, 1.65), (0.12, 1.72), (0.12, 1.8)], -2.95, 0.36, z, seg=10)
        if i in (1, 4):
            continue
        if i < 6:
            m.box("beam", 0.07, 0.06, 1.35, -2.95, 1.02, z + 0.71, bevel=0)
            for k in range(5):
                m.box("cream", 0.04, 0.62, 0.04, -2.95, 0.7, z + 0.2 + k * 0.26, bevel=0)
    for z in (-2.15, 2.15):
        m.box("coping", 0.45, 0.18, 1.2, -3.2, 0.08, z, bevel=0.03)
    for z in (-1.4, 1.4):
        m.box("brick", 0.5, 1.1, 0.5, 1.2, 3.9, z, bevel=0.03)
        m.box("coping", 0.6, 0.1, 0.6, 1.2, 4.45, z, bevel=0.02)
    pot(m, -2.6, 0.38, -0.6, r=0.17)
    pot(m, -2.6, 0.38, 0.6, r=0.17)


def two_storey(m, shop):
    """A town house with a balcony, or a shop with an awning and a gable to the street."""
    walls, trim, long = ("wallblue", "red", 3.0) if shop else ("wallrose", "green", 2.7)
    x0, x1, floor, eave = -1.9, 2.1, 2.95, 5.5
    m.box("block", x1 - x0 + 0.3, 0.7, 2 * long + 0.3, 0.1, -0.1, 0, bevel=0.05)
    way = (-0.6, 0.6, 0.22, 2.35) if shop else (-0.5, 0.5, 0.22, 2.35)
    low = [(1.0, 2.6, 0.95, 2.3), (-2.6, -1.0, 0.95, 2.3)] if shop else [(1.15, 2.05, 1.0, 2.2), (-2.05, -1.15, 1.0, 2.2)]
    high = [(z - 0.45, z + 0.45, 3.75, 4.85) for z in ((-1.9, 0, 1.9) if shop else (-1.7, 1.7))]
    if not shop:
        high.append((-0.45, 0.45, floor + 0.1, 4.95))
    m.wall(walls, -long, long, 0.2, eave, x0, -0.15, holes=[way, *low, *high])
    backs = [(z - 0.4, z + 0.4, y, y + 1.0) for y in (1.1, 3.8) for z in (-1.5, 1.5)]
    m.wall(walls, -long, long, 0.2, eave, x1, 0.15, holes=backs)
    for h in backs:
        window(m, x1, 1, (h[0] + h[1]) / 2, h[2], h[3], 0.8)
    for h in low:
        window(m, x0, -1, (h[0] + h[1]) / 2, h[2], h[3], h[1] - h[0], None if shop else trim, lit=shop)
    for h in high:
        if h[2] < 3.5:
            m.box(trim, 0.07, h[3] - h[2], 0.9, x0 + 0.06, (h[2] + h[3]) / 2, 0, bevel=0.02)
            m.frame("cream", *h, x0 - 0.02, w=0.09, d=0.1, bevel=0)
        else:
            window(m, x0, -1, (h[0] + h[1]) / 2, h[2], h[3], 0.9, trim)
    if shop:
        door(m, x0 + 0.06, 0, 0.22, 2.1, 1.14, "red")
    else:
        m.box("green", 0.07, 2.1, 0.98, x0 + 0.06, 1.28, 0, bevel=0.02)
        m.frame("cream", *way, x0 - 0.02, w=0.1, d=0.1, bevel=0)
    for s in (-1, 1):
        m.box(walls, x1 - x0 - 0.02, eave - 0.2, 0.15, 0.1, (eave + 0.2) / 2, s * (long - 0.075), bevel=0)
        with m.at(0.1, 0, s * long, turn=90 * s):
            window(m, 0, -1, 0, 3.8, 4.8, 0.8, trim, flat=True)
            window(m, 0, -1, 0, 1.1, 2.1, 0.8, trim, flat=True)
    m.box("cream", 0.12, 0.13, 2 * long + 0.05, x0 - 0.02, floor, 0, bevel=0.015)
    m.box("band", 0.04, 0.42, 2 * long - 0.02, x0 - 0.01, 0.43, 0, bevel=0)
    for z in (-long, long):
        m.box("cream", 0.14, eave - 0.2, 0.26, x0 - 0.02, (eave + 0.2) / 2, z * 0.985, bevel=0.015)
    m.box("coping", 0.5, 0.16, 1.5, x0 - 0.35, 0.06, 0, bevel=0.03)
    if shop:
        for s in (-1, 1):  # the ridge runs back from the street
            m.prism(walls, [(-long + 0.02, 0), (long - 0.02, 0), (0, 1.75)], 0.15, x0 + 0.075 if s < 0 else x1 - 0.075, eave, 0, rot=(0, 90, 0))
        with m.at(0.1, eave - 0.06, 0, turn=90):
            gable_roof(m, "tinred", long + 0.4, 1.95, x1 - x0 + 0.9, 0, 0, 0)
        window(m, x0, -1, 0, eave + 0.3, eave + 1.0, 0.7, flat=True, lit=False)
        striped_awning(m, x0 - 0.02, floor - 0.12, 0, 1.3, 2 * long - 0.2, 20)
        for s in (-1, 1):
            m.rod("iron", (x0, 1.75, s * 2.75), (x0 - 1.26, 2.3, s * 2.75), 0.02, 5)
        m.box("cream", 0.07, 0.5, 3.2, x0 - 0.07, floor + 0.42, 0, bevel=0.015)
        m.text("red", "TEA ROOM", 0.42, x0 - 0.12, floor + 0.42, 0, rot=(0, -90, 0), depth=0.012)
        basket(m, x0 - 0.5, 0.0, 1.5, 0.28)
        basket(m, x0 - 0.55, 0.0, 2.1, 0.24)
        barrel(m, x0 - 0.45, 0, -2.0, 0.26, 0.7)
        sack(m, x0 - 0.5, 0, -1.35, 20, 3)
    else:
        for s in (-1, 1):
            m.prism(walls, [(-2.0, 0), (2.0, 0), (0, 1.3)], 0.15, 0.1, eave, s * (long - 0.075))
        gable_roof(m, "tinred", 2.6, 1.65, 2 * long + 0.8, 0.1, eave - 0.22, 0)
        m.box("plank", 1.05, 0.1, 3.6, x0 - 0.5, floor + 0.04, 0, bevel=0.015)  # balcony
        for z in (-1.7, 1.7):
            m.box("timber", 0.12, 2.75, 0.12, x0 - 0.95, 1.55, z, bevel=0.015)
            m.box("beam", 0.05, 0.06, 0.06, x0 - 0.5, floor + 0.85, z, bevel=0)
            m.box("plank", 1.0, 0.06, 0.06, x0 - 0.48, floor + 0.88, z, bevel=0)
            for k in range(4):
                m.box("cream", 0.04, 0.8, 0.04, x0 - 0.82 + k * 0.22, floor + 0.47, z, bevel=0)
        m.box("beam", 0.07, 0.07, 3.5, x0 - 0.97, floor + 0.9, 0, bevel=0.01)
        for k in range(15):
            m.box("cream", 0.04, 0.8, 0.04, x0 - 0.97, floor + 0.47, -1.6 + k * 3.2 / 14, bevel=0)
        for z in (-1.2, 1.2):
            pot(m, x0 - 0.7, floor + 0.09, z, r=0.15)
    m.box("brick", 0.5, 1.4, 0.5, 1.1, eave + 1.2, -1.2, bevel=0.03)
    m.box("coping", 0.6, 0.1, 0.6, 1.1, eave + 1.9, -1.2, bevel=0.02)


def build_houses():
    m = Model("houses", MATERIALS)
    random.seed(21)
    m.part("cottage_blue")
    cottage(m, "wallblue", "tinred", "tinred", "red", "red")
    m.part("cottage_cream")
    cottage(m, "wallcream", "tingreen", "tingrey", "blue", "blue")
    m.part("townhouse")
    two_storey(m, False)
    m.part("shop")
    two_storey(m, True)
    m.part("bungalow")
    bungalow(m)
    return m


reset()
parts = {}


def keep(made):
    """Puts finished models out of sight, so they never shade the next bake or picture."""
    parts.update(made)
    for o in made.values():
        o.hide_render = True


if "town" in wanted:
    made = build_town().finish(size=2048, ao_samples=20, ao_distance=2.0)
    export("town", made.values())
    keep(made)
if "halts" in wanted:
    made = build_halts().finish(size=2048, ao_samples=20, ao_distance=1.8, spread={"waterfall": (30, 0, 0)})
    export("halts", made.values())
    keep(made)
if "houses" in wanted:
    keys = ["cottage_blue", "cottage_cream", "townhouse", "shop", "bungalow"]
    made = build_houses().finish(size=2048, ao_samples=20, ao_distance=2.2, spread={k: (0, 0, i * 16) for i, k in enumerate(keys)})
    export("houses", made.values())
    keep(made)

table(y=GROUND, size=200)
morning_light()
sun = bpy.data.objects["sun"]
sun.rotation_euler = (TO_BLENDER.to_3x3() @ Vector((-45, 40, 38))).to_track_quat("Z", "Y").to_euler()


def show(name, x, z, turn=0.0):
    o = parts[name]
    o.hide_render = False
    o.matrix_world = Matrix.Translation(TO_BLENDER @ Vector((x, GROUND if name in keys else 0, z))) @ Matrix.Rotation(turn, 4, "Z")


keys = ["cottage_blue", "cottage_cream", "townhouse", "shop", "bungalow"]
if "town" in wanted:
    show("town", 0, 0)
    show("townhall", 0, 0)
    picture("town", (-19, 8, 15), (6.5, 4.6, -1.5), fov=48)
if "halts" in wanted:
    show("village", 0, 100)
    show("waterfall", 0, -100)
    picture("village", (-9, 6.5, 114), (6, 1.6, 100), fov=50)
    picture("waterfall", (-9, 6.5, -86), (5, 1.4, -100), fov=50)
if "houses" in wanted:
    for i, k in enumerate(keys):
        show(k, 60, -16 + i * 8)
    picture("houses", (40, 8, 14), (60, 2.2, 0), fov=52)
log("done")
