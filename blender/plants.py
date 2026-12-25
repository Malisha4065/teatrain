"""Tall thin trees, tea bushes, grass tufts and rocks, each with a simpler version for far away.

Output: public/models/plants.glb
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import Model, export, morning_light, picture, reset, table, TO_BLENDER  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

MATERIALS = {
    "foliage": dict(color="#557246", kind="leaf", cells=7, rough=0.9, tips="#8fa35c", tip_range=(0.1, 1.0)),
    "foliage2": dict(color="#66814c", kind="leaf", cells=7, rough=0.9, tips="#a3b06a", tip_range=(0.1, 1.0)),
    "spray_green": dict(kind="sprays", color="#4f6e3d", tips="#93a863", seed=1),
    "spray_light": dict(kind="sprays", color="#5f7d45", tips="#abb974", seed=2),
    "spray_tea": dict(kind="sprays", color="#5a8038", tips="#b9cc62", seed=3, leaves=46),
    "bark": dict(color="#8f8272", kind="wood", grain="y", rough=0.9, wear=0),
    "tea": dict(color="#4d7038", kind="leaf", cells=8, rough=0.8, tips="#a5bb52", tip_range=(0.15, 0.62)),
    "grass": dict(color="#8b9a55", kind="leaf", cells=5, rough=0.95, tips="#b9b777", tip_range=(0.1, 0.5)),
    "rock": dict(color="#8f8779", kind="stone", cells=0.9, squash=(1, 1.2, 1), rough=0.9),
}
m = Model("plants", MATERIALS)


def tree(name, leaf, spray, height, clumps, seed):
    """A bare lower trunk with feathery clumps of leaves climbing the upper part."""
    random.seed(seed)
    m.part(name)
    lean = [Vector((random.uniform(-0.09, 0.09) * i, height * i / 4, random.uniform(-0.09, 0.09) * i)) for i in range(5)]
    lean[0] = Vector((0, -0.4, 0))
    for i in range(4):
        m.rod("bark", lean[i], lean[i + 1], 0.13 * (1 - i * 0.2), 6, 0.13 * (0.8 - i * 0.2))

    def middle(t):
        f = min(3.999, t * 4)
        return lean[int(f)].lerp(lean[int(f) + 1], f - int(f))

    spots = []
    for i in range(clumps):
        t = 0.34 + 0.65 * i / (clumps - 1)
        wide = 0.78 * (1 - abs(t - 0.58) * 1.5)
        c = middle(t)
        turn = i * 2.4 + random.uniform(-0.4, 0.4)
        reach = wide * (0.85 if i < clumps - 1 else 0)
        p = c + Vector((reach * math.cos(turn), random.uniform(-0.1, 0.1), reach * math.sin(turn)))
        r = 0.27 + wide * 0.46
        spots.append((p, r))
        if i < clumps - 2:
            m.rod("bark", c - Vector((0, 0.35, 0)), p, 0.045, 4, 0.02)
        squash = (1.15, 0.72, 1.15)
        m.blob(leaf, r * 0.8, *p, detail=1, squash=squash, rough=0.15, seed=seed + i)
        m.sprays(spray, 15, r * 1.5, *p, r * 0.95, squash=squash, up=0.25, seed=seed * 50 + i)

    m.part(name + "_far")
    m.rod("bark", (0, -0.4, 0), lean[3], 0.13, 3, 0.05)
    for k in range(0, clumps, 3):
        group = spots[k : k + 3]
        c = sum((p for p, _ in group), Vector()) / len(group)
        r = max(r for _, r in group) * 1.3
        m.blob(leaf, r * 0.85, *c, detail=1, squash=(1, 1.75, 1), rough=0.15, seed=seed + k)
        m.sprays(spray, 9, r * 1.8, *c, r, squash=(1, 1.7, 1), seed=seed + k)


tree("tree_a", "foliage", "spray_green", 9.0, 11, 3)
tree("tree_b", "foliage2", "spray_light", 7.6, 9, 12)
tree("tree_c", "foliage", "spray_green", 10.8, 13, 21)

m.part("tea")
m.blob("tea", 0.98, detail=2, squash=(1.05, 0.72, 1.05), rough=0.1, seed=5, flat_base=-0.25)
m.sprays("spray_tea", 22, 0.62, 0, 0.02, 0, 0.98, squash=(1.0, 0.72, 1.0), up=1.1, seed=5, lowest=0.05)
m.part("tea_far")
m.blob("tea", 1.08, detail=1, squash=(1.05, 0.76, 1.05), rough=0.08, seed=5, flat_base=-0.25)

m.part("tuft")
random.seed(9)
for i in range(8):
    x, z = random.uniform(-0.16, 0.16), random.uniform(-0.16, 0.16)
    m.rod("grass", (x, -0.05, z), (x * 2.6, random.uniform(0.26, 0.5), z * 2.6), 0.045, 3, 0.004)

m.part("rock")
m.blob("rock", 0.5, detail=2, squash=(1.2, 0.7, 0.95), rough=0.34, seed=2)

reset()
SPREAD = {p: (i % 5 * 5, 0, i // 5 * 5) for i, p in enumerate(m.parts)}
parts = m.finish(size=1024, ao_samples=48, ao_distance=1.2, spread=SPREAD, ao_in_color=0.7)
export("plants", parts.values())

import bpy  # noqa: E402

for o in parts.values():
    o.hide_render = True


def show(name, x, z, turn=0.0, scale=1.0, y=0.0):
    for key in (name, name + "_glass"):
        if key in parts:
            o = parts[key].copy()
            o.hide_render = False
            o.matrix_world = Matrix.Translation(TO_BLENDER @ Vector((x, y, z))) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Scale(scale, 4)
            bpy.context.scene.collection.objects.link(o)


for i, name in enumerate(["tree_a", "tree_b", "tree_c", "tree_a_far", "tree_b_far", "tree_c_far"]):
    show(name, -7.5 + i * 3, -3)
random.seed(1)
for row in range(4):
    for i in range(14):
        show("tea" if i < 8 else "tea_far", -8 + i * 1.35, 1.2 + row * 2.1, random.uniform(0, 6), random.uniform(0.85, 1.05), 0.1)
for i in range(40):
    show("tuft", random.uniform(-9, 9), random.uniform(-2.2, 0), random.uniform(0, 6), random.uniform(0.7, 1.3))
for i in range(4):
    show("rock", 4 + i * 1.3, -1.2, i * 1.7, 0.6 + i * 0.25)
table()
morning_light()
picture("plants", (-3.5, 7.2, 19), (0, 4.3, -1), fov=50)
picture("plants_near", (-5, 2.6, 7), (-3, 0.6, 0), fov=45)
