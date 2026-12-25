"""The stone arch bridge and the tunnel, bent to follow the shared track curve.

Run `npm run layout` first. Positions are already in world space.

Output: public/models/landmarks.glb with the parts bridge and tunnel
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import Model, export, layout, log, morning_light, picture, reset, table, TO_BLENDER  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import bpy  # noqa: E402

data = layout()
MATERIALS = {
    "masonry": dict(color="#ad9f88", kind="stone", cells=1.15, squash=(1, 1.9, 1), rough=0.9, tint="#949471"),
    "dressed": dict(color="#b9ab92", kind="plaster", rough=0.85, wear=0.7, under="#e6dcc6"),
    "coping": dict(color="#c2b59d", rough=0.85, wear=0.7, under="#ece2cd", scale=2.4),
    "lining": dict(color="#7d6656", kind="stone", cells=1.9, squash=(1, 1.6, 1), rough=0.95, tint="#5d5a4a"),
    "iron": dict(color="#4b4744", rough=0.5, metal=0.5, wear=0.5, under="#a59b90"),
    "brass": dict(color="#cf993f", rough=0.3, metal=0.9, kind="metal", wear=0.2),
    "panelit": dict(color="#e8b566", rough=0.3, wear=0),
}


def follow(piece):
    """Returns bend(v): x across the line (left is positive), y up from the rail top, z along the piece."""
    frames, start = piece["frames"], piece["start"]

    def bend(v):
        t = (v.z + start - frames[0][0]) / 0.25
        i = max(0, min(len(frames) - 2, int(t)))
        a, b = frames[i], frames[i + 1]
        k = t - i
        _, px, py, pz, sx, sz, _, _ = [p + (q - p) * k for p, q in zip(a, b)]
        return Vector((px + sx * v.x, py + v.y, pz + sz * v.x))

    return bend


m = Model("landmarks", MATERIALS)
random.seed(3)

# ================================================================ bridge
m.part("bridge")
LONG = data["bridge"]["end"] - data["bridge"]["start"]
ARCHES, PIER, END = 3, 1.8, 3.0
SPAN = (LONG - 2 * END - PIER * (ARCHES - 1)) / ARCHES
DECK, FOOT, HALF = -0.5, -9.5, 2.65
SPRING = DECK - 1.0 - SPAN / 2
with m.bent(follow(data["bridge"])):
    columns = [(0, FOOT, DECK), (END / 2, FOOT, DECK)]
    for i in range(ARCHES):
        left = END + i * (SPAN + PIER)
        columns.append((left, FOOT, DECK))
        for a in range(17):
            t = math.pi * (1 - a / 16)
            columns.append((left + SPAN / 2 * (1 + math.cos(t)), SPRING + math.sin(t) * SPAN / 2, DECK))
        columns.append((left + SPAN, FOOT, DECK))
    columns += [(LONG - END / 2, FOOT, DECK), (LONG, FOOT, DECK)]
    m.arcade("masonry", columns, HALF, lambda u, y, w: (w, y, u))
    for i in range(ARCHES):  # rings of cut stones around each arch, with a taller keystone
        middle = END + i * (SPAN + PIER) + SPAN / 2
        n = 17
        for k in range(n):
            a, b = math.pi * (k + 0.03) / n, math.pi * (k + 0.97) / n
            key = k == n // 2
            r0, r1 = SPAN / 2 - 0.05, SPAN / 2 + (0.78 if key else 0.55 + 0.05 * (k % 2))
            outline = [(q * math.cos(t), q * math.sin(t)) for q, t in ((r0, a), (r1, a), (r1, b), (r0, b))]
            for s in (-1, 1):
                m.prism("dressed", outline, 0.34 if key else 0.26, s * (HALF - 0.02), SPRING, middle, rot=(0, 90, 0), bevel=0.025)
    for i in range(ARCHES - 1):  # piers: a wider foot, a pointed face to the water and a cap at the springing
        z = END + (i + 1) * SPAN + (i + 0.5) * PIER
        m.box("masonry", 2 * HALF + 1.9, 2.8, PIER + 0.7, 0, FOOT + 1.4, z, bevel=0.06)
        m.box("coping", 2 * HALF + 0.9, 0.2, PIER + 0.32, 0, SPRING - 0.1, z, bevel=0.04)
        for s in (-1, 1):
            m.stack.append(Matrix(((0, s, 0, s * (HALF - 0.02)), (0, 0, s, (SPRING + FOOT) / 2 - 0.1), (1, 0, 0, z), (0, 0, 0, 1))))
            m.prism("masonry", [(-PIER / 2 + 0.05, 0), (PIER / 2 - 0.05, 0), (0, 0.85)], SPRING - FOOT - 0.3)
            m.stack.pop()
            m.box("masonry", 0.5, DECK - SPRING - 0.4, 1.0, s * (HALF + 0.05), (DECK + SPRING) / 2 - 0.15, z, bevel=0.03)
    for z in (0.55, LONG - 0.55):
        for s in (-1, 1):
            m.box("masonry", 0.7, DECK - FOOT + 0.2, 1.3, s * (HALF + 0.05), (DECK + FOOT) / 2 + 0.05, z, bevel=0.05)
            m.box("coping", 0.85, 1.35, 1.0, s * HALF, DECK + 0.6, z, bevel=0.05)
            m.box("coping", 1.02, 0.18, 1.18, s * HALF, DECK + 1.34, z, bevel=0.05)
            m.lathe("coping", [(0.3, 0), (0.18, 0.08), (0.3, 0.22), (0.32, 0.36), (0.2, 0.55), (0, 0.62)], s * HALF, DECK + 1.42, z, seg=12)
    n = 26
    for i in range(n):  # string course, parapet and coping, one stone at a time so they follow the bend
        z = 1.05 + (LONG - 2.1) * (i + 0.5) / n
        l = (LONG - 2.1) / n
        for s in (-1, 1):
            m.box("dressed", 0.36, 0.22, l - 0.015, s * (HALF + 0.08), DECK - 0.08, z, bevel=0.03)
            m.box("masonry", 0.36, 0.72, l + 0.02, s * (HALF - 0.08), DECK + 0.36, z, bevel=0)
            m.box("coping", 0.52, 0.15, l - 0.02, s * (HALF - 0.08), DECK + 0.78 + random.uniform(-0.01, 0.01), z, bevel=0.035)

# ================================================================ tunnel
m.part("tunnel")
BORE, UP = 2.6, 2.6  # matches the game: straight walls, then a round top
long = data["tunnel"]["end"] - data["tunnel"]["start"]
arch = [(-BORE, -1.0), (-BORE, 0.8)] + [(-BORE * math.cos(math.pi * i / 14), UP + BORE * math.sin(math.pi * i / 14)) for i in range(15)] + [(BORE, 0.8), (BORE, -1.0)]
with m.bent(follow(data["tunnel"])):
    import bmesh

    bm = bmesh.new()
    rings = [[bm.verts.new((x, y, 0.5 + (long - 1) * k / 22)) for x, y in arch] for k in range(23)]
    for a, b in zip(rings, rings[1:]):
        for i in range(len(arch) - 1):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    m.add(bm, "lining")
    for z in (3.5, 11, 18.5):  # ribs and lamps
        n = 15
        for k in range(n):
            a, b = math.pi * k / n, math.pi * (k + 1) / n
            outline = [(q * math.cos(t), q * math.sin(t)) for q, t in ((2.42, a), (2.66, a), (2.66, b), (2.42, b))]
            m.prism("dressed", outline, 0.5, 0, UP, z)
        for s in (-1, 1):
            m.box("dressed", 0.2, 3.4, 0.5, s * 2.5, 0.9, z, bevel=0)
            m.rod("iron", (s * 2.45, 2.75, z), (s * 2.12, 2.85, z), 0.025, 5)
            m.lathe("panelit", [(0, 0), (0.08, 0.02), (0.1, 0.22), (0, 0.24)], s * 2.12, 2.55, z, seg=8)
            m.lathe("iron", [(0.13, 0), (0.03, 0.09), (0, 0.1)], s * 2.12, 2.78, z, seg=8)


def top(x):
    """Height of the portal wall: level in the middle, sloping down into the hill."""
    return 7.9 if abs(x) <= 4.7 else 7.9 - (abs(x) - 4.7) * 0.72


for at, way in ((data["tunnel"]["start"], -1), (data["tunnel"]["end"], 1)):
    f = min(data["tunnel"]["frames"], key=lambda q: abs(q[0] - at))
    _, px, py, pz, sx, sz, fx, fz = f
    flat = math.hypot(fx, fz)
    # Local axes: x across the opening, y up, z out towards the arriving train.
    m.stack.append(Matrix(((way * sx, 0, way * fx / flat, px), (0, 1, 0, py), (way * sz, 0, way * fz / flat, pz), (0, 0, 0, 1))))
    columns = [(x, -1.4, top(x)) for x in (-8.7, -6.7, -4.7, -3.6)]
    columns += [(-BORE, -1.4, 7.9)] + [(x, y, 7.9) for x, y in arch[2:17]] + [(BORE, -1.4, 7.9)]
    columns += [(x, -1.4, top(x)) for x in (3.6, 4.7, 6.7, 8.7)]
    m.arcade("masonry", columns, 0.5, lambda u, y, w: (u, y, w))
    n = 17
    for k in range(n):
        a, b = math.pi * (k + 0.03) / n, math.pi * (k + 0.97) / n
        key = k == n // 2
        r1 = 3.55 if key else 3.22 + 0.1 * (k % 2)
        outline = [(q * math.cos(t), q * math.sin(t)) for q, t in ((2.56, a), (r1, a), (r1, b), (2.56, b))]
        m.prism("dressed", outline, 0.5 if key else 0.36, 0, UP, 0.5, bevel=0.035)
    for s in (-1, 1):
        for k in range(5):  # jamb stones, long and short in turn
            w = 0.95 if k % 2 else 0.66
            m.box("dressed", w, 0.62, 0.36, s * (2.56 + w / 2), -0.6 + k * 0.64, 0.5, bevel=0.035)
        m.box("masonry", 1.15, 9.0, 0.5, s * 4.7, 3.1, 0.62, bevel=0.04)  # buttresses
        m.box("coping", 1.4, 0.26, 0.85, s * 4.7, 7.7, 0.6, bevel=0.05)
        m.box("coping", 1.0, 0.5, 1.1, s * 4.7, 8.2, 0.1, bevel=0.06)
        m.lathe("coping", [(0.34, 0), (0.2, 0.08), (0.34, 0.26), (0.36, 0.4), (0.22, 0.6), (0, 0.68)], s * 4.7, 8.45, 0.1, seg=12)
        for k in range(4):  # sloping coping stones
            x = 5.35 + k * 0.92 + 0.42
            m.box("coping", 1.12, 0.24, 1.25, s * x, top(x) + 0.08, 0, rot=(0, 0, -s * math.degrees(math.atan(0.72))), bevel=0.05)
    for k in range(8):
        m.box("coping", 1.03, 0.24, 1.25, -3.64 + k * 1.04, 8.0, 0, bevel=0.05)
    for k in range(8):
        m.box("dressed", 1.0, 0.22, 0.3, -3.6 + k * 1.03, 6.55, 0.55, bevel=0.035)
    m.lathe("dressed", [(0.55, 0), (0.55, 0.12), (0.43, 0.14), (0.43, 0.06), (0, 0.06)], 0, 7.24, 0.5, rot=(90, 0, 0), seg=22)
    for t in (-38, 0, 38):  # tea leaf emblem
        m.box("brass", 0.13, 0.42, 0.06, math.sin(math.radians(t)) * 0.17, 7.1 + math.cos(math.radians(t)) * 0.17, 0.6, rot=(0, 0, -t), bevel=0.02)
    m.stack.pop()

reset()
parts = m.finish(size=2048, ao_samples=20, ao_distance=2.2)
export("landmarks", parts.values())

table(y=-3, size=400)
morning_light()


def spot(piece, d, x, y):
    return tuple(follow(piece)(Vector((x, y, d))))


b, t = data["bridge"], data["tunnel"]
picture("bridge", spot(b, 3, 21, -2), spot(b, LONG / 2, 0, -3.2), fov=52)
picture("bridge_near", spot(b, 1, 7, 2.2), spot(b, 15, 1, -1.5), fov=50)
f = t["frames"][8]
eye = Vector((f[1] - f[6] * 17 - f[4] * 6, f[2] + 4.5, f[3] - f[7] * 17 - f[5] * 6))
picture("tunnel", tuple(eye), (f[1], f[2] + 3, f[3]), fov=48)
log("done")
