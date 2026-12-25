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
from pieces import GROUND, MATERIALS, TOP, barrel, basket, bench, chest, cottage, gable_roof, hanging_clock, lamp_post, name_board, platform_base, sack, shelter, window  # noqa: E402

# ================================================================ platform and its furniture
p = Model("platform", MATERIALS)
p.part("platform")
random.seed(2)
platform_base(p)
shelter(p)
for z in (-2.1, 2.1):
    bench(p, z)
hanging_clock(p)
for z in (-7.3, 7.3):
    lamp_post(p, 5.6, z)
for z in (-10.4, 10.4):
    name_board(p, "Tea Estate", z)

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
    window(f, X0, -1, (z0 + z1) / 2, y0, y1, z1 - z0, "green" if y0 > 4 else None)
for z0, z1, y0, y1 in back:
    window(f, X1, 1, (z0 + z1) / 2, y0, y1, z1 - z0)
for s in (-1, 1):  # end walls with gables and a round vent
    f.box("wallcream", X1 - X0 - 0.02, EAVE - GROUND, 0.2, (X0 + X1) / 2, (EAVE + GROUND) / 2, s * (L - 0.1), bevel=0)
    f.prism("wallcream", [(-2.6, 0), (2.6, 0), (0, 1.75)], 0.2, (X0 + X1) / 2, EAVE, s * (L - 0.1))
    f.lathe("cream", [(0.42, 0), (0.42, 0.08), (0.32, 0.08), (0.32, 0)], (X0 + X1) / 2, EAVE + 0.65, s * L, rot=(90 * s, 0, 0), seg=18)
    f.lathe("pane", [(0.32, 0.02), (0, 0.02)], (X0 + X1) / 2, EAVE + 0.65, s * L, rot=(90 * s, 0, 0), seg=14)
    for x in (9.2, 11.8):
        for y0, y1 in FLOORS[1:]:
            with f.at(x, 0, s * L, turn=90 * s):
                window(f, 0, -1, 0, y0, y1, 1.0, flat=True)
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
cottage(f)

reset()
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
