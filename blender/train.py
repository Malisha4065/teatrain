"""The Tea Train: an engine and a carriage, an original design with a two-leaves-and-a-bud badge.

Output: public/models/train.glb with the parts engine, driver (big wheels on one axle),
pilot (small front wheels), rod, carriage and wheelset. The game places and turns the wheels.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import Model, export, log, morning_light, picture, reset, table, TO_BLENDER  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

MATERIALS = {
    "red": dict(color="#a92f27", rough=0.38, wear=0.5, under="#e0b48c"),
    "darkred": dict(color="#7d231f", rough=0.5, wear=0.4, under="#c98f6c"),
    "cream": dict(color="#efdfbd", rough=0.45, wear=0.35, under="#b59a6d"),
    "roof": dict(color="#b9ad97", rough=0.8, wear=0.3, under="#e3d9c4"),
    "black": dict(color="#33302f", rough=0.55, wear=0.55, under="#8a7f74"),
    "iron": dict(color="#4c4846", rough=0.45, metal=0.6, wear=0.6, under="#b9b0a4"),
    "steel": dict(color="#b8b2a8", rough=0.3, metal=0.9, kind="metal", wear=0.2),
    "brass": dict(color="#d39a3c", rough=0.28, metal=0.9, kind="metal", wear=0.25, under="#ffe3a0"),
    "wood": dict(color="#9a6a41", rough=0.6, kind="wood", grain="z"),
    "woodup": dict(color="#8c5d38", rough=0.6, kind="wood", grain="y"),
    "seat": dict(color="#5d7a55", rough=0.85, wear=0.3),
    "coal": dict(color="#2b2a2c", rough=0.7, wear=0.5, under="#6f6e74"),
    "lamp": dict(color="#ffe9b8", rough=0.25, wear=0),
    "glass": dict(color="#cfe3e2", kind="glass", alpha=0.22, rough=0.08),
}

GAUGE = 1.5
m = Model("train", MATERIALS)


def arc(half, rise, y, steps=10, thick=0.09):
    """Outline of a curved roof: `half` wide each side, `rise` high in the middle."""
    radius = (half * half + rise * rise) / (2 * rise)
    a = math.asin(half / radius)
    top = [(radius * math.sin(-a + 2 * a * i / steps), y + rise - radius + radius * math.cos(-a + 2 * a * i / steps)) for i in range(steps + 1)]
    return top + [(x * 0.985, h - thick) for x, h in reversed(top)]


def leaf_badge(x, y, z, side, size):
    """Two leaves and a bud, in brass."""
    for turn, length in ((52, 1.0), (-52, 1.0), (0, 0.8)):
        half = [(0, 0), (0.16, 0.25), (0.2, 0.5), (0.12, 0.78), (0, 1.0)]
        outline = half + [(-a, b) for a, b in reversed(half[1:-1])]
        t = math.radians(turn)
        pts = [((a * math.cos(t) + b * length * math.sin(t)) * size, (-a * math.sin(t) + b * length * math.cos(t)) * size) for a, b in outline]
        m.prism("brass", pts, 0.03, x, y, z, rot=(0, 90 * side, 0))


def wheel(x, r, spokes, tyre="iron", center="red"):
    s = 1 if x > 0 else -1
    w = 0.13
    m.lathe(tyre, [(r - 0.075, -w / 2), (r - 0.005, -w / 2), (r, -w / 2 + 0.02), (r, w / 2 - 0.045), (r + 0.045, w / 2 - 0.03), (r + 0.045, w / 2), (r - 0.075, w / 2), (r - 0.075, -w / 2)], x, 0, 0, rot=(0, 0, 90 * s), seg=26)
    m.lathe(center, [(0, -0.09), (0.09, -0.09), (0.11, -0.06), (0.11, 0.06), (0, 0.06)], x, 0, 0, rot=(0, 0, 90 * s), seg=12)
    for i in range(spokes):
        a = 2 * math.pi * i / spokes
        reach = r - 0.06
        m.rod(center, (x, 0.07 * math.sin(a), 0.07 * math.cos(a)), (x, reach * math.sin(a), reach * math.cos(a)), 0.042, 5, 0.03)


def axle(r, spokes, crank=0.0):
    m.rod("iron", (-0.7, 0, 0), (0.7, 0, 0), 0.06, 8)
    for x in (-GAUGE / 2, GAUGE / 2):
        wheel(x, r, spokes)
        if crank:
            s = 1 if x > 0 else -1
            m.box("red", 0.06, crank + 0.2, 0.17, x + s * 0.06, crank / 2, 0, bevel=0.03)
            m.rod("steel", (x + s * 0.05, crank, 0), (x + s * 0.21, crank, 0), 0.05, 10)
            # Counterweight opposite the crank
            m.box("darkred", 0.07, 0.17, 0.42, x + s * 0.01, -r + 0.2, 0, bevel=0.03)


CRANK = 0.22
m.part("driver")
axle(0.55, 10, CRANK)
m.part("pilot")
axle(0.36, 8)
m.part("wheelset")
axle(0.42, 8)

# The side rod joins the three big axles. Its middle is the middle axle's crank pin.
m.part("rod")
m.box("steel", 0.05, 0.11, 2.6, 0, 0, 0, bevel=0.015)
m.box("red", 0.02, 0.045, 2.1, 0.028, 0, 0, bevel=0.006)
for z in (-1.25, 0, 1.25):
    m.lathe("steel", [(0, -0.045), (0.105, -0.045), (0.105, 0.045), (0, 0.045)], 0, 0, z, rot=(0, 0, 90), seg=14)
    m.lathe("brass", [(0, 0.045), (0.05, 0.045), (0.04, 0.075), (0, 0.075)], 0, 0, z, rot=(0, 0, -90), seg=10)


def buffers(z, s):
    for x in (-0.62, 0.62):
        m.lathe("black", [(0.13, 0), (0.13, 0.05), (0.085, 0.07), (0.075, 0.2)], x, 0.9, z, rot=(90 * s, 0, 0), seg=12)
        m.lathe("steel", [(0.05, 0.18), (0.05, 0.25), (0.17, 0.26), (0.175, 0.29), (0.1, 0.32), (0, 0.325)], x, 0.9, z, rot=(90 * s, 0, 0), seg=16)
    m.box("iron", 0.12, 0.12, 0.34, 0, 0.88, z + s * 0.15, bevel=0.02)
    m.lathe("iron", [(0.045, -0.09), (0.045, 0.09)], 0, 0.88, z + s * 0.32, seg=8)


# ---------------------------------------------------------------- engine
m.part("engine")
m.box("black", 1.2, 0.3, 5.9, 0, 0.8, 0, bevel=0.03)
for z, s in ((3.02, 1), (-3.02, -1)):
    m.box("red", 2.08, 0.42, 0.12, 0, 0.9, z, bevel=0.03, seg=2)
    m.box("cream", 1.8, 0.03, 0.02, 0, 1.05, z + s * 0.063, bevel=0)
    m.box("cream", 1.8, 0.03, 0.02, 0, 0.75, z + s * 0.063, bevel=0)
    buffers(z + s * 0.05, s)
# Running plate with a cream edge
m.box("darkred", 2.12, 0.07, 5.95, 0, 1.14, 0, bevel=0.02)
for x in (-1.063, 1.063):
    m.box("cream", 0.02, 0.03, 5.8, x, 1.14, 0, bevel=0)
    for z in (1.05, -0.2, -1.45):  # splashers over the big wheels
        m.prism("darkred", [(0.6 * math.cos(math.pi * i / 10), 0.05 + 0.24 * math.sin(math.pi * i / 10)) for i in range(11)], 0.2, x * 0.79, 1.12, z, rot=(0, 90, 0))

# Boiler, smokebox and door
m.lathe("red", [(0, 0), (0.7, 0), (0.7, 2.75), (0, 2.75)], 0, 1.98, -0.98, rot=(90, 0, 0), seg=32)
m.lathe("black", [(0.7, 0), (0.745, 0.01), (0.745, 0.98), (0.725, 1.02), (0.66, 1.04), (0, 1.04)], 0, 1.98, 1.72, rot=(90, 0, 0), seg=32)
m.lathe("black", [(0.58, 0), (0.58, 0.03), (0.5, 0.09), (0.3, 0.14), (0, 0.155)], 0, 1.98, 2.75, rot=(90, 0, 0), seg=28)
for z in (-0.35, 0.35, 1.05, 1.7):
    m.lathe("brass", [(0.7, -0.03), (0.722, -0.025), (0.722, 0.025), (0.7, 0.03)], 0, 1.98, z, rot=(90, 0, 0), seg=32)
m.lathe("iron", [(0.6, -0.01), (0.625, 0.0), (0.625, 0.035), (0.59, 0.045)], 0, 1.98, 2.75, rot=(90, 0, 0), seg=28)
for y in (0.2, -0.2):  # hinge straps
    m.rod("iron", (-0.6, 1.98 + y, 2.8), (-0.3, 1.98 + y, 2.885), 0.03, 6)
    m.rod("iron", (-0.3, 1.98 + y, 2.885), (0.12, 1.98 + y, 2.905), 0.03, 6, 0.018)
m.rod("brass", (0, 1.98, 2.88), (0, 1.98, 2.98), 0.05, 10)
m.rod("brass", (-0.13, 1.98, 2.96), (0.13, 1.98, 2.96), 0.022, 8)
m.rod("brass", (0, 1.85, 2.99), (0, 2.11, 2.99), 0.022, 8)
m.box("black", 1.05, 0.5, 0.95, 0, 1.32, 2.2, bevel=0.04)  # saddle

# Chimney, sandbox, dome, safety valves, whistle
m.lathe("black", [(0.4, -0.14), (0.34, -0.02), (0.235, 0.1), (0.215, 0.5), (0.245, 0.78), (0.24, 0.8)], 0, 2.72, 2.22, seg=24)
m.lathe("brass", [(0.245, 0.76), (0.34, 0.82), (0.36, 0.88), (0.33, 0.94), (0.24, 0.95), (0.21, 0.9), (0.19, 0.5)], 0, 2.72, 2.22, seg=24)
m.lathe("black", [(0.2, 0.55), (0, 0.55)], 0, 2.72, 2.22, seg=16)
m.lathe("red", [(0.36, -0.1), (0.29, 0.0), (0.27, 0.2), (0.24, 0.3), (0.13, 0.37), (0, 0.39)], 0, 2.66, 1.32, seg=22)
m.lathe("brass", [(0.42, -0.12), (0.33, 0.0), (0.31, 0.24), (0.28, 0.37), (0.2, 0.47), (0.09, 0.52), (0, 0.53)], 0, 2.66, 0.42, seg=26)
for x in (-0.12, 0.12):
    m.lathe("brass", [(0.07, -0.08), (0.06, 0.18), (0.085, 0.2), (0.085, 0.27), (0.03, 0.29), (0, 0.33)], x, 2.68, -0.4, seg=12)
m.lathe("brass", [(0.03, -0.1), (0.03, 0.12), (0.06, 0.14), (0.06, 0.3), (0, 0.34)], 0.32, 2.62, -0.62, seg=10)

# Side tanks with a panel line and the badge
for s in (-1, 1):
    m.box("red", 0.36, 0.86, 2.15, s * 0.87, 1.6, 0.12, bevel=0.05, seg=3)
    x = s * 1.053
    for y in (1.27, 1.93):
        m.box("cream", 0.012, 0.024, 1.86, x, y, 0.12, bevel=0)
    for z in (-0.8, 1.04):
        m.box("cream", 0.012, 0.66, 0.024, x, 1.6, z, bevel=0)
    leaf_badge(x, 1.42, 0.12, s, 0.36)
    m.lathe("brass", [(0.1, 0), (0.1, 0.05), (0.05, 0.08), (0, 0.08)], s * 0.87, 2.03, 0.75, seg=12)
    m.rod("brass", (s * 0.74, 2.33, -0.85), (s * 0.74, 2.33, 2.6), 0.022, 6)  # handrail
    for z in (-0.4, 0.6, 1.65, 2.55):
        m.rod("brass", (s * 0.64, 2.28, z), (s * 0.75, 2.33, z), 0.02, 6)
    # Cylinder, piston rod and slide bars
    m.lathe("red", [(0, -0.42), (0.2, -0.42), (0.255, -0.38), (0.255, 0.38), (0.2, 0.42), (0, 0.42)], s * 1.0, 0.72, 2.28, rot=(90, 0, 0), seg=20)
    m.lathe("brass", [(0.13, 0.42), (0.12, 0.47), (0, 0.48)], s * 1.0, 0.72, 2.28, rot=(90, 0, 0), seg=14)
    m.box("black", 0.24, 0.3, 0.72, s * 0.98, 1.0, 2.28, bevel=0.03)
    m.box("steel", 0.06, 0.03, 0.62, s * 1.0, 0.8, 1.56, bevel=0)
    m.rod("steel", (s * 1.0, 0.72, 1.9), (s * 1.0, 0.72, 1.3), 0.03, 8)
    # Pipes and cab steps
    m.tube("brass", [(s * 0.55, 2.44, 1.55), (s * 0.7, 2.26, 1.5), (s * 0.79, 1.98, 1.46), (s * 0.79, 1.16, 1.46)], 0.026, 6)
    m.box("black", 0.05, 0.62, 0.36, s * 0.99, 0.82, -2.25, bevel=0.01)
    for y in (0.52, 0.82):
        m.box("wood", 0.24, 0.04, 0.4, s * 1.02, y, -2.25, bevel=0.01)

# Headlamp
m.box("iron", 0.1, 0.2, 0.1, 0, 1.2, 2.92, bevel=0.01)
m.lathe("brass", [(0, -0.17), (0.13, -0.15), (0.15, -0.1), (0.15, 0.08), (0.185, 0.12), (0.17, 0.13), (0.14, 0.09)], 0, 1.42, 2.95, rot=(90, 0, 0), seg=18)
m.lathe("lamp", [(0.145, 0.085), (0.08, 0.115), (0, 0.125)], 0, 1.42, 2.95, rot=(90, 0, 0), seg=16)

# Cab: side walls with an open window and doorway, front with two round windows
CAB0, CAB1 = -2.62, -0.95
for s in (-1, 1):
    m.wall("red", CAB0, CAB1, 1.17, 2.98, s * 1.05, s * 0.06, holes=[(-2.42, -1.72, 1.17, 2.78), (-1.56, -1.1, 2.12, 2.78)], inside="cream")
    m.frame("wood", -1.56, -1.1, 2.12, 2.78, s * 1.06, w=0.045, d=0.04)
    for z in (-2.47, -1.67):
        m.rod("brass", (s * 1.09, 1.3, z), (s * 1.09, 2.3, z), 0.022, 6)
    m.box("cream", 0.012, 0.024, 0.5, s * 1.056, 1.95, -1.33, bevel=0)
    m.box("cream", 0.012, 0.024, 0.5, s * 1.056, 1.27, -1.33, bevel=0)
    m.box("glass", 0.01, 0.62, 0.42, s * 1.03, 2.45, -1.33, bevel=0)
m.box("red", 2.04, 1.85, 0.06, 0, 2.07, CAB1, bevel=0.01)
for x in (-0.68, 0.68):
    m.lathe("brass", [(0.19, 0), (0.19, 0.045), (0.145, 0.05), (0.145, 0)], x, 2.68, CAB1 + 0.03, rot=(90, 0, 0), seg=20)
    m.lathe("lamp", [(0.145, 0.01), (0, 0.01)], x, 2.68, CAB1 + 0.03, rot=(90, 0, 0), seg=16)
m.box("wood", 2.0, 0.05, 1.6, 0, 1.19, -1.8, bevel=0)
m.lathe("black", [(0, 0), (0.62, 0), (0.62, 0.16), (0, 0.18)], 0, 1.86, -0.98, rot=(-90, 0, 0), seg=20)  # backhead
for x, y in ((-0.25, 2.2), (0.05, 2.28), (0.3, 2.15)):
    m.lathe("brass", [(0.09, 0), (0.09, 0.05), (0, 0.055)], x, y, -1.15, rot=(-90, 0, 0), seg=12)
m.prism("roof", arc(1.2, 0.36, 2.95), 2.0, 0, 0, -1.78, bevel=0)
m.box("cream", 2.1, 0.07, 0.05, 0, 2.95, CAB1 + 0.02, bevel=0.01)
gable = [(x, y) for x, y in arc(1.03, 0.3, 2.94, 8) if y >= 2.94]
m.prism("red", gable + [(1.02, 2.9), (-1.02, 2.9)] if gable[0][0] < 0 else gable, 0.05, 0, 0, CAB1)
for z in (-2.3, -1.3):
    m.prism("roof", arc(1.215, 0.37, 2.955, thick=0.03), 0.06, 0, 0, z)
m.box("roof", 0.6, 0.06, 0.6, 0, 3.34, -1.8, bevel=0.02)

# Bunker with coal
m.box("red", 2.08, 1.0, 0.06, 0, 1.68, -3.0, bevel=0.02)
for s in (-1, 1):
    m.box("red", 0.06, 1.0, 0.44, s * 1.01, 1.68, -2.8, bevel=0.02)
m.box("red", 2.0, 0.7, 0.06, 0, 1.52, -2.6, bevel=0.01)
m.box("coal", 1.92, 0.7, 0.38, 0, 1.6, -2.8, bevel=0)
import random  # noqa: E402

random.seed(4)
for i in range(26):
    m.blob("coal", random.uniform(0.08, 0.15), random.uniform(-0.85, 0.85), random.uniform(1.95, 2.1), random.uniform(-2.93, -2.68), detail=1, rough=0.35, seed=i)

# ---------------------------------------------------------------- carriage
m.part("carriage")
L = 3.0
m.box("black", 1.5, 0.22, 5.9, 0, 0.84, 0, bevel=0.02)
for s in (-1, 1):
    m.box("darkred", 0.1, 0.2, 6.0, s * 0.98, 0.9, 0, bevel=0.02)
    m.box("wood", 0.26, 0.05, 1.7, s * 1.14, 0.62, 0, bevel=0.01)  # footboard under the doors
    for z in (-0.7, 0.7):
        m.box("iron", 0.04, 0.24, 0.05, s * 1.1, 0.74, z, bevel=0)
    m.tube("iron", [(s * 0.72, 0.76, -1.15), (s * 0.72, 0.4, -0.55), (s * 0.72, 0.4, 0.55), (s * 0.72, 0.76, 1.15)], 0.025, 6)
    for z in (-1.9, 1.9):  # bogie frames with axle boxes and springs
        m.box("black", 0.09, 0.14, 1.36, s * 0.9, 0.56, z, bevel=0.03)
        for dz in (-0.4, 0.4):
            m.box("iron", 0.16, 0.22, 0.2, s * 0.92, 0.44, z + dz, bevel=0.03)
            m.lathe("brass", [(0.05, 0), (0.045, 0.03), (0, 0.035)], s * 1.0, 0.44, z + dz, rot=(0, 0, -90 * s), seg=8)
        for dz in (-0.1, 0, 0.1):
            m.lathe("iron", [(0.06, -0.09), (0.06, 0.09)], s * 0.92, 0.7, z + dz, seg=8)
m.box("wood", 1.98, 0.05, 5.9, 0, 0.98, 0, bevel=0)

WINDOWS = [(z - 0.36, z + 0.36, 1.72, 2.36) for z in (-2.42, -1.38, 1.38, 2.42)]
DOORS = [(-0.52, -0.06, 1.72, 2.36), (0.06, 0.52, 1.72, 2.36)]
for s in (-1, 1):
    x = s * 1.05
    m.wall("red", -L, L, 0.98, 1.6, x, s * 0.06, inside="wood")
    m.wall("cream", -L, L, 1.6, 2.55, x, s * 0.06, holes=WINDOWS + DOORS, inside="wood")
    m.box("brass", 0.03, 0.035, 6.0, x, 1.6, 0, bevel=0.006)
    m.box("cream", 0.05, 0.07, 6.02, x, 2.53, 0, bevel=0.01)
    for h in WINDOWS:
        m.frame("woodup", *h, x + s * 0.005, w=0.05, d=0.045, sill=True)
        m.box("glass", 0.01, h[3] - h[2], h[1] - h[0], x - s * 0.035, (h[2] + h[3]) / 2, (h[0] + h[1]) / 2, bevel=0)
        m.box("woodup", 0.03, 0.03, h[1] - h[0], x - s * 0.02, 2.17, (h[0] + h[1]) / 2, bevel=0)
        # Cream panel line below each window
        c = (h[0] + h[1]) / 2
        for y in (1.08, 1.5):
            m.box("cream", 0.012, 0.02, 0.78, x + s * 0.004, y, c, bevel=0)
        for dz in (-0.38, 0.38):
            m.box("cream", 0.012, 0.42, 0.02, x + s * 0.004, 1.29, c + dz, bevel=0)
    # Double doors
    for z in (-0.58, 0, 0.58):
        m.box("woodup", 0.045, 1.42, 0.05, x + s * 0.01, 1.72, z, bevel=0.01)
    m.box("woodup", 0.045, 0.05, 1.2, x + s * 0.01, 2.43, 0, bevel=0.01)
    for h in DOORS:
        m.box("darkred", 0.02, 0.5, 0.4, x + s * 0.004, 1.31, (h[0] + h[1]) / 2, bevel=0.01)
        m.box("glass", 0.01, 0.64, 0.46, x - s * 0.035, 2.04, (h[0] + h[1]) / 2, bevel=0)
    for z in (-0.09, 0.09):
        m.rod("brass", (x + s * 0.05, 1.5, z), (x + s * 0.05, 1.82, z), 0.018, 6)
    for z in (-0.72, 0.72):
        m.rod("brass", (x + s * 0.05, 1.2, z), (x + s * 0.05, 2.1, z), 0.018, 6)
    # Seats facing the windows
    for z in (-2.35, -1.3, 1.3, 2.35):
        m.box("seat", 0.62, 0.12, 0.42, s * 0.62, 1.38, z, bevel=0.04, seg=2)
        m.box("wood", 0.6, 0.62, 0.07, s * 0.62, 1.6, z - 0.26, bevel=0.02)
        m.box("wood", 0.08, 0.36, 0.36, s * 0.36, 1.18, z, bevel=0)
for z, s in ((L, 1), (-L, -1)):
    m.box("cream", 2.08, 0.98, 0.06, 0, 2.05, z - s * 0.03, bevel=0.01)
    m.box("red", 2.08, 0.62, 0.06, 0, 1.29, z - s * 0.03, bevel=0.01)
    m.box("brass", 2.1, 0.035, 0.03, 0, 1.6, z + s * 0.005, bevel=0.005)
    m.box("woodup", 0.72, 1.44, 0.05, 0, 1.72, z + s * 0.01, bevel=0.02)
    m.box("black", 0.5, 0.5, 0.02, 0, 2.06, z + s * 0.04, bevel=0)
    m.prism("cream", [(-1.05, 2.5), (1.05, 2.5), (0.8, 2.72), (0.4, 2.84), (-0.4, 2.84), (-0.8, 2.72)], 0.06, 0, 0, z - s * 0.03)
    for x in (-0.86, 0.86):
        m.lathe("lamp", [(0.07, 0), (0.06, 0.03), (0, 0.04)], x, 1.35, z + s * 0.0, rot=(90 * s, 0, 0), seg=10)
    m.box("darkred", 2.02, 0.22, 0.1, 0, 0.9, z, bevel=0.02)
    buffers(z + s * 0.02, s)
# Roof: curved canvas with ribs, a raised lantern and vents
m.prism("roof", arc(1.2, 0.34, 2.54, 12), 6.3, 0, 0, 0)
for z in (-3.0, -2.0, -1.0, 1.0, 2.0, 3.0):
    m.prism("roof", arc(1.21, 0.35, 2.545, 12, thick=0.03), 0.05, 0, 0, z)
m.box("cream", 0.86, 0.2, 4.3, 0, 2.93, 0, bevel=0.01)
m.prism("roof", arc(0.55, 0.12, 3.02, 8, thick=0.05), 4.6, 0, 0, 0)
for s in (-1, 1):
    for i in range(7):
        m.box("woodup", 0.02, 0.1, 0.42, s * 0.43, 2.95, -1.8 + i * 0.6, bevel=0)
for z in (-1.4, 0, 1.4):
    m.lathe("iron", [(0.06, 0), (0.06, 0.08), (0.14, 0.1), (0.14, 0.15), (0, 0.19)], 0, 3.12, z, seg=12)

reset()
SPREAD = {"driver": (6, 0, 0), "pilot": (6, 0, 3), "wheelset": (6, 0, -3), "rod": (9, 0, 0), "carriage": (-6, 0, 0)}
parts = m.finish(size=2048, ao_samples=20, ao_distance=1.4, spread=SPREAD)
export("train", parts.values())

# ---------------------------------------------------------------- preview, assembled as in the game
import bpy  # noqa: E402


def put(name, x, y, z):
    for key in (name, name + "_glass"):
        if key in parts:
            o = parts[key].copy()
            o.matrix_world = Matrix.Translation(TO_BLENDER @ Vector((x, y, z)))
            bpy.context.scene.collection.objects.link(o)


for o in parts.values():
    o.hide_render = True
for name in list(parts):
    parts[name].hide_render = True


def show(name, x, y, z):
    before = set(bpy.context.scene.objects)
    put(name, x, y, z)
    for o in set(bpy.context.scene.objects) - before:
        o.hide_render = False


show("engine", 0, 0, 0)
show("pilot", 0, 0.36, 2.28)
for z in (1.05, -0.2, -1.45):
    show("driver", 0, 0.55, z)
for x in (-0.92, 0.92):
    show("rod", x, 0.55 + CRANK, -0.2)
for dz in (-6.7, -13.4):
    show("carriage", 0, 0, dz)
    for z in (-2.3, -1.5, 1.5, 2.3):
        show("wheelset", 0, 0.42, dz + z)
table()
morning_light()
picture("train_front", (-7.5, 4.2, 8.5), (0, 1.5, -2.2), fov=38)
picture("train_side", (-13, 3.2, -5.5), (0, 1.5, -5.6), fov=42)
log("done")
