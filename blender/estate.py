"""The Tea Estate station: platform, shelter, tea factory, loose props and a small tin-roofed house.

Axes: x points away from the line, y is up from the rail top, z runs against the travel
direction, and 0,0,0 is the middle of the platform on the line. The game places it from the
station's distance on the track.

Output: public/models/estate.glb with the parts platform, factory, house and chest
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import Model, export, log, morning_light, picture, reset, table, TO_BLENDER  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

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


def lamp_post(m, x, z):
    m.lathe("iron", [(0.13, 0), (0.13, 0.08), (0.07, 0.14), (0.05, 0.3), (0.045, 2.5), (0.09, 2.54), (0.05, 2.6)], x, TOP, z, seg=10)
    m.lathe("iron", [(0.09, 0), (0.17, 0.42), (0.2, 0.44), (0.06, 0.58), (0.03, 0.68), (0, 0.7)], x, TOP + 2.6, z, seg=6)
    m.lathe("panelit", [(0.098, 0.04), (0.166, 0.4)], x, TOP + 2.6, z, seg=6, turn=360)


# ================================================================ platform and its furniture
p = Model("platform", MATERIALS)
p.part("platform")
random.seed(2)
p.box("block", 4.55, 1.35, 25.9, 3.9, -0.03 + 0.05, 0, bevel=0)
p.box("flags", 4.4, 0.06, 25.8, 3.9, TOP - 0.02, 0, bevel=0)
for i in range(13):  # coping stones along the edge, a little uneven
    p.box("coping", 0.52, 0.17, 1.94, 1.8, TOP - 0.07 + random.uniform(-0.008, 0.008), -12 + i * 2, bevel=0.035, seg=2)
for i in range(13):
    p.box("coping", 0.3, 0.14, 1.95, 6.07, TOP - 0.05, -12 + i * 2, bevel=0.03)
for s in (-1, 1):  # ramps
    p.prism("block", [(0, GROUND - 0.2), (0, TOP - 0.02), (2.6, GROUND + 0.02), (2.6, GROUND - 0.2)], 4.4, 3.9, 0, s * 12.95, rot=(0, -90 * s, 0))

# Shelter: one row of posts with curved brackets, exposed rafters and a scalloped edge
Z = 4.2
for z in (-Z, 0, Z):
    p.box("coping", 0.42, 0.22, 0.42, 5.2, TOP + 0.1, z, bevel=0.03)
    p.box("timber", 0.2, 2.8, 0.2, 5.2, TOP + 1.5, z, bevel=0.025)
    p.box("plank", 2.5, 0.16, 0.14, 5.05, TOP + 2.82, z, bevel=0.02)
    for s in (-1, 1):
        for i in range(4):
            a, b = [math.radians(90 * k / 4) for k in (i, i + 1)]
            p.rod("timber", (5.2 + s * (0.8 - 0.75 * math.cos(a)), TOP + 2.0 + 0.75 * math.sin(a), z), (5.2 + s * (0.8 - 0.75 * math.cos(b)), TOP + 2.0 + 0.75 * math.sin(b), z), 0.05, 6)
        if abs(z + s * 0.4) < Z:
            p.rod("beam", (5.2, TOP + 2.2, z), (5.2, TOP + 2.8, z + s * 0.6), 0.05, 6)
for x in (3.85, 5.2, 6.25):
    p.box("beam", 0.13, 0.15, 9.6, x, TOP + 2.95, 0, bevel=0.02)
gable_roof(p, "tinred", 1.5, 0.75, 9.9, 5.05, TOP + 3.0, 0)
for i in range(25):  # scalloped boards
    p.prism("cream", [(-0.17, 0), (0.17, 0), (0.17, -0.2), (0.09, -0.29), (0, -0.32), (-0.09, -0.29), (-0.17, -0.2)], 0.035, 3.53, TOP + 3.04, -4.68 + i * 0.39, rot=(0, -90, 0))

# Bench, clock, notice board, lamps
for z in (-2.1, 2.1):
    for dx in (0, 0.17, 0.34):
        p.box("beam", 0.14, 0.05, 2.3, 4.55 + dx, TOP + 0.52, z, bevel=0.015)
    for dy in (0.78, 0.98):
        p.box("beam", 0.05, 0.14, 2.3, 5.0, TOP + dy, z, bevel=0.015)
    for dz in (-0.95, 0.95):
        p.box("iron", 0.5, 0.05, 0.06, 4.74, TOP + 0.48, z + dz, bevel=0)
        p.box("iron", 0.06, 0.48, 0.06, 4.53, TOP + 0.24, z + dz, bevel=0)
        p.box("iron", 0.06, 1.05, 0.06, 5.04, TOP + 0.53, z + dz, bevel=0)
p.rod("iron", (4.4, TOP + 2.75, 0), (4.4, TOP + 2.45, 0), 0.02, 6)
for s in (-1, 1):
    p.lathe("brass", [(0.27, 0), (0.27, 0.07), (0.23, 0.08), (0.23, 0.05)], 4.4, TOP + 2.2, 0, rot=(90 * s, 0, 0), seg=20)
    p.lathe("cream", [(0.235, 0.05), (0, 0.05)], 4.4, TOP + 2.2, 0, rot=(90 * s, 0, 0), seg=18)
    p.box("ink", 0.02, 0.16, 0.012, 4.4, TOP + 2.27, s * 0.06, bevel=0)
    p.box("ink", 0.12, 0.02, 0.012, 4.4 + 0.05, TOP + 2.2, s * 0.06, bevel=0)
for z in (-7.3, 7.3):
    lamp_post(p, 5.6, z)

# Name boards: raised letters, facing the line
for z in (-10.4, 10.4):
    for dz in (-1.75, 1.75):
        p.box("timber", 0.17, 2.3, 0.17, 5.75, TOP + 1.15, z + dz, bevel=0.02)
        p.lathe("red", [(0.13, 0), (0.13, 0.05), (0.06, 0.1), (0.09, 0.18), (0.06, 0.26), (0, 0.28)], 5.75, TOP + 2.3, z + dz, seg=10)
    p.box("cream", 0.1, 0.95, 3.9, 5.68, TOP + 1.72, z, bevel=0.02)
    for dy in (-0.5, 0.5):
        p.box("red", 0.16, 0.08, 4.0, 5.67, TOP + 1.72 + dy, z, bevel=0.015)
    for dz in (-1.96, 1.96):
        p.box("red", 0.16, 1.08, 0.08, 5.67, TOP + 1.72, z + dz, bevel=0.015)
    p.text("ink", "Tea Estate", 0.68, 5.62, TOP + 1.72, z, rot=(0, -90, 0), depth=0.015)
    pot(p, 5.5, TOP, z - 1.1)
    pot(p, 5.5, TOP, z + 1.1, r=0.17)

# Tea ready to travel
for i, (x, y, z, t) in enumerate([(5.55, 0, -5.4, 6), (5.5, 0, -6.45, -9), (4.55, 0, -5.9, 20), (5.5, 0.87, -5.9, 14)]):
    chest(p, x, TOP + y, z, t, 0.92)
for i, (x, z, t) in enumerate([(5.7, 5.3, 10), (5.55, 5.95, -30), (5.0, 5.6, 70)]):
    sack(p, x, TOP, z, t, i)
basket(p, 5.6, TOP, 8.35)
basket(p, 5.0, TOP, 8.75, 0.27)
barrel(p, 5.75, TOP, 6.6, 0.3, 0.8)
# A two-wheeled hand cart
with p.at(4.5, TOP, -8.6, turn=24):
    p.box("beam", 0.8, 0.07, 1.5, 0, 0.5, 0, bevel=0.015)
    for x in (-0.36, 0.36):
        p.box("beam", 0.07, 0.22, 1.5, x, 0.62, 0, bevel=0.015)
        p.rod("beam", (x, 0.55, 0.7), (x, 0.72, 1.6), 0.035, 6)
        p.lathe("iron", [(0.3, -0.03), (0.33, -0.03), (0.33, 0.03), (0.3, 0.03), (0.3, -0.03)], x * 1.35, 0.33, -0.1, rot=(0, 0, 90), seg=18)
        for i in range(4):
            a = math.pi * i / 4
            p.rod("red", (x * 1.35, 0.33 - 0.31 * math.sin(a), -0.1 - 0.31 * math.cos(a)), (x * 1.35, 0.33 + 0.31 * math.sin(a), -0.1 + 0.31 * math.cos(a)), 0.022, 5)
    p.rod("iron", (-0.52, 0.33, -0.1), (0.52, 0.33, -0.1), 0.03, 6)
    for i, (x, z) in enumerate([(-0.15, -0.35), (0.12, 0.25)]):
        sack(p, x, 0.52, z, i * 50, i + 5)

p.part("chest")
chest(p, 0, 0, 0)

# ================================================================ tea factory and house
f = Model("factory", MATERIALS)
f.part("factory")
X0, X1, L = 7.9, 13.1, 10.0
FLOORS = [(0.35, 1.75), (2.75, 4.0), (5.0, 6.15)]
EAVE = 7.0
random.seed(6)
f.box("block", X1 - X0 + 0.3, 0.6, 2 * L + 0.3, (X0 + X1) / 2, GROUND + 0.1, 0, bevel=0.04)
bays = [-8.8 + i * 2.2 for i in range(9)]


def window(x, s, z, y0, y1, wide, shutters=None, flat=False):
    """s is the side the window faces: -1 towards the line. flat: the wall behind has no hole."""
    deep = -0.015 if flat else 0.1
    f.frame("cream", z - wide / 2, z + wide / 2, y0, y1, x + s * 0.02, w=0.09, d=0.1, bevel=0, sill=True)
    f.box("panelit" if random.random() < 0.22 else "pane", 0.03, y1 - y0, wide, x - s * deep, (y0 + y1) / 2, z, bevel=0)
    f.box("cream", 0.05, y1 - y0, 0.05, x - s * (deep - 0.04), (y0 + y1) / 2, z, bevel=0)
    f.box("cream", 0.05, 0.05, wide, x - s * (deep - 0.04), y0 + (y1 - y0) * 0.62, z, bevel=0)
    if shutters:
        for e in (-1, 1):
            f.box(shutters, 0.05, y1 - y0 + 0.1, wide * 0.46, x + s * 0.05, (y0 + y1) / 2, z + e * (wide * 0.76 + 0.06), bevel=0.01)


front = []
for n, (y0, y1) in enumerate(FLOORS):
    for z in bays:
        if n == 0 and abs(z) < 1.5:
            continue
        front.append((z - 0.55, z + 0.55, y0, y1))
front.append((-1.35, 1.35, GROUND + 0.3, 2.35))
f.wall("wallcream", -L, L, GROUND, EAVE, X0, -0.2, holes=front)
back = [(z - 0.55, z + 0.55, y0, y1) for y0, y1 in FLOORS[1:] for z in bays]
f.wall("wallcream", -L, L, GROUND, EAVE, X1, 0.2, holes=back)
for z0, z1, y0, y1 in front[:-1]:
    window(X0, -1, (z0 + z1) / 2, y0, y1, z1 - z0, "green" if y0 > 4 else None)
for z0, z1, y0, y1 in back:
    window(X1, 1, (z0 + z1) / 2, y0, y1, z1 - z0)
for s in (-1, 1):  # end walls with gables and a round vent
    f.box("wallcream", X1 - X0 - 0.02, EAVE - GROUND, 0.2, (X0 + X1) / 2, (EAVE + GROUND) / 2, s * (L - 0.1), bevel=0)
    f.prism("wallcream", [(-2.6, 0), (2.6, 0), (0, 1.75)], 0.2, (X0 + X1) / 2, EAVE, s * (L - 0.1))
    f.lathe("cream", [(0.42, 0), (0.42, 0.08), (0.32, 0.08), (0.32, 0)], (X0 + X1) / 2, EAVE + 0.65, s * L, rot=(90 * s, 0, 0), seg=18)
    f.lathe("pane", [(0.32, 0.02), (0, 0.02)], (X0 + X1) / 2, EAVE + 0.65, s * L, rot=(90 * s, 0, 0), seg=14)
    for x in (9.2, 11.8):
        for y0, y1 in FLOORS[1:]:
            with f.at(x, 0, s * L, turn=90 * s):
                window(0, -1, 0, y0, y1, 1.0, flat=True)
for y in (2.28, 4.55):  # string courses
    f.box("cream", 0.1, 0.12, 2 * L + 0.1, X0 - 0.03, y, 0, bevel=0.015)
f.box("band", 0.05, 0.62, 2 * L - 0.02, X0 - 0.015, GROUND + 0.62, 0, bevel=0)
for z in (-L, -L / 2 - 0.5, L / 2 + 0.5, L):  # corner piers and downpipes
    f.box("cream", 0.18, EAVE - GROUND, 0.36, X0 - 0.02, (EAVE + GROUND) / 2, z * 0.99, bevel=0.02)
for z in (-3.35, 3.35):
    f.rod("iron", (X0 - 0.12, GROUND, z), (X0 - 0.12, EAVE + 0.1, z), 0.055, 6)
gable_roof(f, "tingrey", 3.05, 1.95, 2 * L + 1.0, (X0 + X1) / 2, EAVE + 0.02, 0)
for i in range(3):  # roof ventilators
    z = -6 + i * 6
    f.box("cream", 1.0, 0.7, 1.7, (X0 + X1) / 2, EAVE + 2.0, z, bevel=0.01)
    for s in (-1, 1):
        for k in range(4):
            f.box("green", 0.05, 0.05, 1.5, (X0 + X1) / 2 + s * 0.5, EAVE + 1.86 + k * 0.13, z, bevel=0)
    gable_roof(f, "tinred", 0.72, 0.4, 2.0, (X0 + X1) / 2, EAVE + 2.34, z)

# Loading door, canopy and dock bridging to the platform
for s in (-1, 1):
    f.box("green", 0.08, 2.35, 1.28, X0 + 0.04, 1.13, s * 0.66, bevel=0.02)
    f.box("cream", 0.03, 0.1, 1.2, X0 - 0.01, 1.7, s * 0.66, bevel=0)
    f.box("cream", 0.03, 0.1, 1.2, X0 - 0.01, 0.55, s * 0.66, bevel=0)
    f.box("cream", 0.03, 0.1, 1.55, X0 - 0.012, 1.12, s * 0.66, rot=(s * 43, 0, 0), bevel=0)
    f.rod("beam", (X0, 2.0, s * 1.7), (X0 - 1.2, 2.72, s * 1.7), 0.05, 6)
f.box("timber", 0.16, 0.2, 3.1, X0 - 0.02, 2.42, 0, bevel=0.02)
f.box("tinred", 1.55, 0.06, 4.0, X0 - 0.72, 2.86, 0, rot=(0, 0, 14), bevel=0)
for i in range(9):
    f.box("plank", 1.75, 0.07, 0.36, 7.08, TOP - 0.05, -1.6 + i * 0.4, bevel=0.015)
for z in (-1.5, 1.5):
    f.box("timber", 0.16, 1.15, 0.16, 7.0, 0.1, z, bevel=0.015)
f.box("cream", 0.08, 0.62, 5.4, X0 - 0.12, 6.62, 0, bevel=0.02)
f.text("red", "TEA FACTORY", 0.54, X0 - 0.17, 6.62, 0, rot=(0, -90, 0), depth=0.03)

# Boiler house and brick chimney at the far end, water tank at the near end
with f.at(10.3, GROUND, 12.4):
    f.wall("brick", -2.3, 2.3, 0, 2.7, -1.9, -0.18, holes=[(-0.6, 0.6, 0.05, 1.9)])
    f.box("brick", 3.8, 2.7, 0.18, 0, 1.35, 2.2, bevel=0)
    f.box("brick", 0.18, 2.7, 4.6, 1.9, 1.35, 0, bevel=0)
    f.box("ink", 0.06, 1.9, 1.3, -1.7, 1.0, 0, bevel=0)
    f.box("tingrey", 4.5, 0.07, 5.0, 0, 2.95, 0.05, rot=(0, 0, 8), bevel=0)
    f.box("brick", 1.15, 1.6, 1.15, 0.6, 3.0, 0.9, bevel=0.03)
    f.box("brick", 0.92, 8.6, 0.92, 0.6, 8.0, 0.9, bevel=0.03, taper=0.72)
    f.box("coping", 0.98, 0.2, 0.98, 0.6, 12.2, 0.9, bevel=0.04)
    f.box("brick", 0.8, 0.25, 0.8, 0.6, 12.42, 0.9, bevel=0.03)
    for y in (5.6, 7.8, 10.0):
        f.box("iron", 0.96 - (y - 4) * 0.028, 0.08, 0.96 - (y - 4) * 0.028, 0.6, y, 0.9, bevel=0)
    for i in range(16):  # firewood
        f.rod("timber", (-2.3, 0.12 + 0.2 * (i // 6), -1.95 + 0.2 * (i % 6) + 0.1 * (i // 6 % 2)), (-3.1, 0.12 + 0.2 * (i // 6), -1.95 + 0.2 * (i % 6) + 0.1 * (i // 6 % 2)), 0.095, 7)
with f.at(8.6, GROUND, -12.0):
    for x in (-0.6, 0.6):
        for z in (-0.6, 0.6):
            f.box("timber", 0.16, 2.6, 0.16, x, 1.3, z, bevel=0.02)
        f.rod("timber", (x, 0.3, -0.6), (x, 2.4, 0.6), 0.04, 5)
        f.rod("timber", (x, 0.3, 0.6), (x, 2.4, -0.6), 0.04, 5)
    f.box("plank", 1.7, 0.12, 1.7, 0, 2.64, 0, bevel=0.02)
    barrel(f, 0, 2.7, 0, 0.8, 1.5)
    f.lathe("tinred_x", [(0.86, 0), (0, 0.5)], 0, 4.18, 0, seg=14)
    f.tube("iron", [(-0.7, 3.0, 0), (-1.3, 3.0, 0), (-1.5, 2.8, 0), (-1.5, 2.4, 0)], 0.06, 7)

f.part("house")
f.box("block", 4.3, 0.7, 5.0, 0, -0.1, 0, bevel=0.05)
DOOR = (-0.5, 0.45, 0.25, 2.1)
WIN = [(1.05, 1.85, 0.95, 1.85), (-2.0, -1.2, 0.95, 1.85)]
f.wall("wallochre", -2.4, 2.4, 0.2, 2.75, -1.5, -0.15, holes=[DOOR, *WIN])
f.wall("wallochre", -2.4, 2.4, 0.2, 2.75, 2.0, 0.15, holes=[(-0.4, 0.4, 1.0, 1.9)])
window(2.0, 1, 0, 1.0, 1.9, 0.8)
for s in (-1, 1):
    f.box("wallochre", 3.48, 2.55, 0.15, 0.25, 1.475, s * 2.33, bevel=0)
    f.prism("wallochre", [(-1.74, 0), (1.74, 0), (0, 0.95)], 0.15, 0.25, 2.75, s * 2.33)
    with f.at(0.25, 0, s * 2.4, turn=90 * s):
        window(0, -1, 0, 1.0, 1.85, 0.8, "green", flat=True)
for h in WIN:
    window(-1.5, -1, (h[0] + h[1]) / 2, h[2], h[3], h[1] - h[0], "green")
f.box("green", 0.07, 1.85, 0.93, -1.44, 1.17, -0.02, bevel=0.02)
f.frame("cream", *DOOR, -1.52, w=0.09, d=0.09, bevel=0)
f.box("band", 0.04, 0.4, 4.8, -1.51, 0.42, 0, bevel=0)
gable_roof(f, "tinred", 2.15, 1.18, 5.5, 0.25, 2.62, 0)
f.box("tingrey", 1.45, 0.06, 5.0, -2.35, 2.3, 0, rot=(0, 0, 13), bevel=0)  # porch
f.box("plank", 1.3, 0.1, 4.7, -2.1, 0.24, 0, bevel=0.02)
for z in (-2.2, -0.75, 0.75, 2.2):
    f.box("timber", 0.11, 2.0, 0.11, -2.9, 1.15, z, bevel=0.015)
for z in (-1.48, 1.48):
    f.box("beam", 0.06, 0.06, 1.4, -2.9, 0.95, z, bevel=0)
    for i in range(6):
        f.box("timber", 0.04, 0.7, 0.04, -2.9, 0.6, z - 0.58 + i * 0.23, bevel=0)
f.box("plank", 0.5, 0.12, 1.1, -3.0, 0.02, 0, bevel=0.02)
f.lathe("iron", [(0.09, 0), (0.09, 0.9), (0.17, 0.95), (0.0, 1.1)], 1.1, 3.2, -1.3, seg=10)
pot(f, -2.6, 0.25, 1.1, r=0.16)
basket(f, -2.0, 0.25, -1.6, 0.26)

reset()
which = [a for a in sys.argv if a in ("platform", "factory")]
parts = {}
parts.update(p.finish(size=2048, ao_samples=20, ao_distance=1.8, spread={"chest": (12, 0, 0)}))
parts.update(f.finish(size=2048, ao_samples=20, ao_distance=2.5, spread={"house": (-14, 0, 0)}))
export("estate", parts.values())

import bpy  # noqa: E402

parts["chest"].matrix_world = Matrix.Translation(TO_BLENDER @ Vector((3.0, TOP, 0)))
parts["house"].matrix_world = Matrix.Translation(TO_BLENDER @ Vector((12, GROUND, 24)))
table(y=GROUND)
morning_light()
# In this preview the line runs along z, and the morning sun is placed to suit the station's side.
sun = bpy.data.objects["sun"]
sun.rotation_euler = (TO_BLENDER.to_3x3() @ Vector((-45, 40, 38))).to_track_quat("Z", "Y").to_euler()
picture("estate", (-15, 9, 17), (6.5, 2.2, 0), fov=46)
picture("estate_near", (-2.2, 3.4, -11.5), (5, 1.6, -4), fov=50)
picture("estate_house", (3.5, 4, 30), (11.5, 1.2, 24), fov=40)
log("done")
