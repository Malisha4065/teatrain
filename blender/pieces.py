"""Building pieces shared by all the stations and houses, so they look like one family.

Stations use these axes: x points away from the line, y is up from the rail top, z runs against
the travel direction, and 0,0,0 is the middle of the platform on the line.
"""
import math
import random

TOP = 0.75  # platform height above the rails
GROUND = -0.45

MATERIALS = {
    "flags": dict(color="#b3a68f", kind="stone", cells=1.1, squash=(1, 1, 1), rough=0.85, tint="#a39a80"),
    "block": dict(color="#93887a", kind="stone", cells=1.5, squash=(1, 1.7, 1), rough=0.9),
    "coping": dict(color="#c9bda6", rough=0.8, wear=0.6, under="#efe6d2"),
    "timber": dict(color="#7d5638", kind="wood", grain="y", rough=0.7, wear=0.5),
    "beam": dict(color="#7d5638", kind="wood", grain="z", rough=0.7, wear=0.5),
    "plank": dict(color="#a57e57", kind="wood", grain="x", rough=0.8, wear=0.5),
    "tinred": dict(color="#a14a38", kind="tin", ridges="z", rough=0.55, rust=0.45),
    "tinred_x": dict(color="#a14a38", kind="tin", ridges="x", rough=0.55, rust=0.45),
    "tingrey": dict(color="#93a0a0", kind="tin", ridges="z", rough=0.5, rust=0.6),
    "wallcream": dict(color="#eadcbc", kind="plaster", rough=0.85),
    "wallochre": dict(color="#d6a862", kind="plaster", rough=0.85),
    "band": dict(color="#9c4335", kind="plaster", rough=0.8),
    "cream": dict(color="#f3e8cf", rough=0.55, wear=0.5, under="#a88a62"),
    "red": dict(color="#a5382f", rough=0.5, wear=0.5),
    "green": dict(color="#50705c", rough=0.6, wear=0.6, under="#c8bd9c"),
    "ink": dict(color="#3a302a", rough=0.6, wear=0),
    "pane": dict(color="#4b6169", rough=0.15, wear=0),
    "panelit": dict(color="#e8b566", rough=0.3, wear=0),
    "brick": dict(color="#a65f45", kind="stone", cells=2.6, squash=(1, 2.1, 1), rough=0.9, tint="#8a5a48"),
    "iron": dict(color="#4b4744", rough=0.5, metal=0.5, wear=0.5, under="#a59b90"),
    "brass": dict(color="#cf993f", rough=0.3, metal=0.9, kind="metal", wear=0.2),
    "sack": dict(color="#b89c6f", rough=0.95, wear=0.2, scale=5),
    "wicker": dict(color="#b98d52", kind="wood", grain="x", rough=0.85, wear=0.4),
    "leaves": dict(color="#5c8a3c", kind="leaf", cells=7, rough=0.8, tips="#a9c25a", tip_range=(-0.1, 0.4)),
    "clay": dict(color="#b5674a", rough=0.8, wear=0.4),
    "flower": dict(color="#d9584c", kind="leaf", cells=9, rough=0.8, tips="#f2b04e", tip_range=(-0.1, 0.4)),
}


def gable_roof(m, tin, half, rise, length, x, y, z, thick=0.07, trim="cream"):
    """Two corrugated sheets, a ridge cap and boards along the ends. The ridge runs along z."""
    slope = math.degrees(math.atan2(rise, half))
    sheet = math.hypot(half, rise)
    for s in (-1, 1):
        m.box(tin, sheet + 0.04, thick, length, x + s * half / 2, y + rise / 2, z, rot=(0, 0, -s * slope), bevel=0)
        for e in (-1, 1):
            m.box(trim, sheet + 0.04, 0.17, 0.06, x + s * half / 2, y + rise / 2 - 0.05, z + e * (length / 2 + 0.03), rot=(0, 0, -s * slope), bevel=0.01)
    m.rod(tin, (x, y + rise + 0.02, z - length / 2 - 0.05), (x, y + rise + 0.02, z + length / 2 + 0.05), 0.09, 8)


def barrel(m, x, y, z, r=0.3, h=0.75, wood="timber"):
    m.lathe(wood, [(0, 0), (r * 0.82, 0), (r, h * 0.5), (r * 0.82, h), (r * 0.74, h), (r * 0.74, h - 0.05), (0, h - 0.05)], x, y, z, seg=14)
    for t in (0.18, 0.82):
        k = r * (0.82 + 0.18 * (1 - abs(t - 0.5) * 2)) + 0.012
        m.lathe("iron", [(k, h * t - 0.03), (k, h * t + 0.03)], x, y, z, seg=14)


def chest(m, x, y, z, turn=0, size=1.0):
    """A foil-lined tea chest with metal edges and a leaf stencil."""
    with m.at(x, y, z, turn=turn, scale=size):
        m.box("plank", 0.9, 0.78, 0.9, 0, 0.41, 0, bevel=0.015)
        m.box("plank", 0.95, 0.07, 0.95, 0, 0.83, 0, bevel=0.02)
        for sx in (-1, 1):
            for sz in (-1, 1):
                m.box("iron", 0.09, 0.8, 0.09, sx * 0.425, 0.41, sz * 0.425, bevel=0.01)
        for a in range(4):
            with m.at(0, 0, 0, turn=a * 90):
                m.box("iron", 0.9, 0.06, 0.02, 0, 0.06, 0.455, bevel=0)
                for t in (-38, 0, 38):
                    m.box("green", 0.09, 0.26, 0.012, math.sin(math.radians(t)) * 0.13, 0.36 + math.cos(math.radians(t)) * 0.13, 0.455, rot=(0, 0, -t), bevel=0.03)


def basket(m, x, y, z, r=0.32):
    m.lathe("wicker", [(0, 0), (r * 0.7, 0), (r, 0.42), (r * 1.06, 0.45), (r * 1.06, 0.49), (r * 0.92, 0.49), (r * 0.9, 0.4)], x, y, z, seg=14)
    m.blob("leaves", r * 0.92, x, y + 0.42, z, detail=2, squash=(1, 0.5, 1), rough=0.2, seed=int(x * 7 + z * 3))


def sack(m, x, y, z, turn=0, seed=0):
    with m.at(x, y, z, turn=turn):
        m.blob("sack", 0.34, 0, 0.3, 0, detail=2, squash=(0.95, 1.05, 0.75), rough=0.1, seed=seed, flat_base=-0.28)
        m.lathe("sack", [(0.09, 0), (0.07, 0.06), (0.13, 0.15), (0, 0.13)], 0, 0.62, 0, seg=8)


def pot(m, x, y, z, bloom="flower", r=0.2):
    m.lathe("clay", [(0, 0), (r * 0.7, 0), (r, 0.3), (r * 1.12, 0.31), (r * 1.12, 0.38), (r * 0.9, 0.38), (r * 0.88, 0.3), (0, 0.3)], x, y, z, seg=12)
    m.blob("leaves", r * 1.5, x, y + 0.52, z, detail=2, squash=(1, 0.8, 1), rough=0.25, seed=int(z * 5) + 1)
    for i in range(7):
        a = i * 2.4
        m.blob(bloom, 0.075, x + math.cos(a) * r * (0.6 + 0.1 * i), y + 0.7 - 0.02 * i, z + math.sin(a) * r * (0.6 + 0.1 * i), detail=1, seed=i)


def lamp_post(m, x, z, TOP=TOP):
    m.lathe("iron", [(0.13, 0), (0.13, 0.08), (0.07, 0.14), (0.05, 0.3), (0.045, 2.5), (0.09, 2.54), (0.05, 2.6)], x, TOP, z, seg=10)
    m.lathe("iron", [(0.09, 0), (0.17, 0.42), (0.2, 0.44), (0.06, 0.58), (0.03, 0.68), (0, 0.7)], x, TOP + 2.6, z, seg=6)
    m.lathe("panelit", [(0.098, 0.04), (0.166, 0.4)], x, TOP + 2.6, z, seg=6, turn=360)


def window(m, x, s, z, y0, y1, wide, shutters=None, flat=False, lit=None):
    """s is the side the window faces: -1 towards the line. flat: the wall behind has no hole."""
    deep = -0.015 if flat else 0.1
    if lit is None:
        lit = random.random() < 0.22
    m.frame("cream", z - wide / 2, z + wide / 2, y0, y1, x + s * 0.02, w=0.09, d=0.1, bevel=0, sill=True)
    m.box("panelit" if lit else "pane", 0.03, y1 - y0, wide, x - s * deep, (y0 + y1) / 2, z, bevel=0)
    m.box("cream", 0.05, y1 - y0, 0.05, x - s * (deep - 0.04), (y0 + y1) / 2, z, bevel=0)
    m.box("cream", 0.05, 0.05, wide, x - s * (deep - 0.04), y0 + (y1 - y0) * 0.62, z, bevel=0)
    if shutters:
        for e in (-1, 1):
            m.box(shutters, 0.05, y1 - y0 + 0.1, wide * 0.46, x + s * 0.05, (y0 + y1) / 2, z + e * (wide * 0.76 + 0.06), bevel=0.01)


def platform_base(m):
    """Stone platform with a coping edge and a ramp at each end."""
    m.box("block", 4.55, 1.35, 25.9, 3.9, 0.02, 0, bevel=0)
    m.box("flags", 4.4, 0.06, 25.8, 3.9, TOP - 0.02, 0, bevel=0)
    for i in range(13):  # coping stones along the edge, a little uneven
        m.box("coping", 0.52, 0.17, 1.94, 1.8, TOP - 0.07 + random.uniform(-0.008, 0.008), -12 + i * 2, bevel=0.035, seg=2)
    for i in range(13):
        m.box("coping", 0.3, 0.14, 1.95, 6.07, TOP - 0.05, -12 + i * 2, bevel=0.03)
    for s in (-1, 1):
        m.prism("block", [(0, GROUND - 0.2), (0, TOP - 0.02), (2.6, GROUND + 0.02), (2.6, GROUND - 0.2)], 4.4, 3.9, 0, s * 12.95, rot=(0, -90 * s, 0))


def shelter(m, z0=0.0, reach=4.2, tin="tinred", post="timber", posts=3):
    """One row of posts with curved brackets, exposed rafters and a scalloped edge."""
    for i in range(posts):
        z = z0 - reach + 2 * reach * i / (posts - 1)
        m.box("coping", 0.42, 0.22, 0.42, 5.2, TOP + 0.1, z, bevel=0.03)
        m.box(post, 0.2, 2.8, 0.2, 5.2, TOP + 1.5, z, bevel=0.025)
        m.box("plank", 2.5, 0.16, 0.14, 5.05, TOP + 2.82, z, bevel=0.02)
        for s in (-1, 1):
            for k in range(4):
                a, b = [math.radians(90 * j / 4) for j in (k, k + 1)]
                m.rod(post, (5.2 + s * (0.8 - 0.75 * math.cos(a)), TOP + 2.0 + 0.75 * math.sin(a), z), (5.2 + s * (0.8 - 0.75 * math.cos(b)), TOP + 2.0 + 0.75 * math.sin(b), z), 0.05, 6)
            if abs(z - z0 + s * 0.4) < reach:
                m.rod("beam", (5.2, TOP + 2.2, z), (5.2, TOP + 2.8, z + s * 0.6), 0.05, 6)
    long = 2 * reach + 1.2
    for x in (3.85, 5.2, 6.25):
        m.box("beam", 0.13, 0.15, long, x, TOP + 2.95, z0, bevel=0.02)
    gable_roof(m, tin, 1.5, 0.75, long + 0.3, 5.05, TOP + 3.0, z0)
    count = round((long + 0.15) / 0.39)
    for i in range(count):  # scalloped boards
        m.prism("cream", [(-0.17, 0), (0.17, 0), (0.17, -0.2), (0.09, -0.29), (0, -0.32), (-0.09, -0.29), (-0.17, -0.2)], 0.035, 3.53, TOP + 3.04, z0 + (i - (count - 1) / 2) * 0.39, rot=(0, -90, 0))


def bench(m, z, x=4.55, turn=0):
    with m.at(x, TOP, z, turn=turn):
        for dx in (0, 0.17, 0.34):
            m.box("beam", 0.14, 0.05, 2.3, dx, 0.52, 0, bevel=0.015)
        for dy in (0.78, 0.98):
            m.box("beam", 0.05, 0.14, 2.3, 0.45, dy, 0, bevel=0.015)
        for dz in (-0.95, 0.95):
            m.box("iron", 0.5, 0.05, 0.06, 0.19, 0.48, dz, bevel=0)
            m.box("iron", 0.06, 0.48, 0.06, -0.02, 0.24, dz, bevel=0)
            m.box("iron", 0.06, 1.05, 0.06, 0.49, 0.53, dz, bevel=0)


def hanging_clock(m, z=0.0):
    m.rod("iron", (4.4, TOP + 2.75, z), (4.4, TOP + 2.45, z), 0.02, 6)
    for s in (-1, 1):
        m.lathe("brass", [(0.27, 0), (0.27, 0.07), (0.23, 0.08), (0.23, 0.05)], 4.4, TOP + 2.2, z, rot=(90 * s, 0, 0), seg=20)
        m.lathe("cream", [(0.235, 0.05), (0, 0.05)], 4.4, TOP + 2.2, z, rot=(90 * s, 0, 0), seg=18)
        m.box("ink", 0.02, 0.16, 0.012, 4.4, TOP + 2.27, z + s * 0.06, bevel=0)
        m.box("ink", 0.12, 0.02, 0.012, 4.45, TOP + 2.2, z + s * 0.06, bevel=0)


def name_board(m, name, z, pots=True):
    """Raised letters between two posts, facing the line."""
    for dz in (-1.75, 1.75):
        m.box("timber", 0.17, 2.3, 0.17, 5.75, TOP + 1.15, z + dz, bevel=0.02)
        m.lathe("red", [(0.13, 0), (0.13, 0.05), (0.06, 0.1), (0.09, 0.18), (0.06, 0.26), (0, 0.28)], 5.75, TOP + 2.3, z + dz, seg=10)
    m.box("cream", 0.1, 0.95, 3.9, 5.68, TOP + 1.72, z, bevel=0.02)
    for dy in (-0.5, 0.5):
        m.box("red", 0.16, 0.08, 4.0, 5.67, TOP + 1.72 + dy, z, bevel=0.015)
    for dz in (-1.96, 1.96):
        m.box("red", 0.16, 1.08, 0.08, 5.67, TOP + 1.72, z + dz, bevel=0.015)
    m.text("ink", name, 0.68 if len(name) < 12 else 0.56, 5.62, TOP + 1.72, z, rot=(0, -90, 0), depth=0.015)
    if pots:
        pot(m, 5.5, TOP, z - 1.1)
        pot(m, 5.5, TOP, z + 1.1, r=0.17)


def cottage(m, walls="wallochre", roof="tinred", porch="tingrey", shutters="green", door="green"):
    """A small tin-roofed house with a porch. It faces -x and its middle is on the ground at 0,0,0."""
    m.box("block", 4.3, 0.7, 5.0, 0, -0.1, 0, bevel=0.05)
    way = (-0.5, 0.45, 0.25, 2.1)
    front = [(1.05, 1.85, 0.95, 1.85), (-2.0, -1.2, 0.95, 1.85)]
    m.wall(walls, -2.4, 2.4, 0.2, 2.75, -1.5, -0.15, holes=[way, *front])
    m.wall(walls, -2.4, 2.4, 0.2, 2.75, 2.0, 0.15, holes=[(-0.4, 0.4, 1.0, 1.9)])
    window(m, 2.0, 1, 0, 1.0, 1.9, 0.8)
    for s in (-1, 1):
        m.box(walls, 3.48, 2.55, 0.15, 0.25, 1.475, s * 2.33, bevel=0)
        m.prism(walls, [(-1.74, 0), (1.74, 0), (0, 0.95)], 0.15, 0.25, 2.75, s * 2.33)
        with m.at(0.25, 0, s * 2.4, turn=90 * s):
            window(m, 0, -1, 0, 1.0, 1.85, 0.8, shutters, flat=True)
    for h in front:
        window(m, -1.5, -1, (h[0] + h[1]) / 2, h[2], h[3], h[1] - h[0], shutters)
    m.box(door, 0.07, 1.85, 0.93, -1.44, 1.17, -0.02, bevel=0.02)
    m.frame("cream", *way, -1.52, w=0.09, d=0.09, bevel=0)
    m.box("band", 0.04, 0.4, 4.8, -1.51, 0.42, 0, bevel=0)
    gable_roof(m, roof, 2.15, 1.18, 5.5, 0.25, 2.62, 0)
    m.box(porch, 1.45, 0.06, 5.0, -2.35, 2.3, 0, rot=(0, 0, 13), bevel=0)
    m.box("plank", 1.3, 0.1, 4.7, -2.1, 0.24, 0, bevel=0.02)
    for z in (-2.2, -0.75, 0.75, 2.2):
        m.box("timber", 0.11, 2.0, 0.11, -2.9, 1.15, z, bevel=0.015)
    for z in (-1.48, 1.48):
        m.box("beam", 0.06, 0.06, 1.4, -2.9, 0.95, z, bevel=0)
        for i in range(6):
            m.box("timber", 0.04, 0.7, 0.04, -2.9, 0.6, z - 0.58 + i * 0.23, bevel=0)
    m.box("plank", 0.5, 0.12, 1.1, -3.0, 0.02, 0, bevel=0.02)
    m.lathe("iron", [(0.09, 0), (0.09, 0.9), (0.17, 0.95), (0.0, 1.1)], 1.1, 3.2, -1.3, seg=10)
    pot(m, -2.6, 0.25, 1.1, r=0.16)
    basket(m, -2.0, 0.25, -1.6, 0.26)
