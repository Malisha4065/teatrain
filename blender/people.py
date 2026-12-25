"""Toy passengers: smooth painted wooden figures, about knee-high to a carriage door.

Each stands on 0,0,0 and looks towards z.

Output: public/models/people.glb with the parts person_a to person_e
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import Model, export, log, morning_light, picture, reset, table, TO_BLENDER  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

paint = dict(rough=0.42, wear=0.25, under="#d8b98c", scale=2.2)
MATERIALS = {
    "skin1": dict(paint, color="#a06a48"),
    "skin2": dict(paint, color="#8a5839"),
    "skin3": dict(paint, color="#b77d58"),
    "hair": dict(paint, color="#2c2422", wear=0.1),
    "grey": dict(paint, color="#b9b2a8", wear=0.1),
    "crimson": dict(paint, color="#b6473c"),
    "gold": dict(paint, color="#d9a441"),
    "teal": dict(paint, color="#3f7683"),
    "white": dict(paint, color="#efe6d4"),
    "ochre": dict(paint, color="#cd8f3c"),
    "brown": dict(paint, color="#76503a"),
    "leaf": dict(paint, color="#6f8a4e"),
    "mauve": dict(paint, color="#8d5f82"),
    "rose": dict(paint, color="#d98d86"),
    "navy": dict(paint, color="#3b4a63"),
    "straw": dict(color="#d2b36f", kind="wood", grain="x", rough=0.9, wear=0.2),
    "wicker": dict(color="#b98d52", kind="wood", grain="x", rough=0.85, wear=0.4),
    "ink": dict(color="#241d1b", rough=0.3, wear=0),
    "brass": dict(color="#cf993f", rough=0.3, metal=0.9, kind="metal", wear=0.2),
}
m = Model("people", MATERIALS)
SEG = 18


def ball(mat, r, x, y, z, squash=(1, 1, 1)):
    """A smooth ball with few faces."""
    m.lathe(mat, [(r * squash[0] * math.sin(math.pi * i / 6), -r * squash[1] * math.cos(math.pi * i / 6)) for i in range(7)], x, y, z, seg=10)


def head(skin, y, r=0.27, smile=True):
    m.lathe(skin, [(0.1, y - r - 0.06), (0.1, y - r + 0.03)], seg=12)
    m.lathe(skin, [(r * math.sin(math.pi * i / 9), y - r * 1.04 * math.cos(math.pi * i / 9)) for i in range(10)], seg=SEG)
    for s in (-1, 1):
        a = s * 0.36
        ball("ink", 0.034, math.sin(a) * r * 0.97, y + 0.025, math.cos(a) * r * 0.97, squash=(0.9, 1.25, 0.6))
        ball(skin, 0.055, s * r * 0.98, y - 0.02, 0, squash=(0.55, 1, 0.8))
    ball(skin, 0.036, 0, y - 0.045, r * 1.02)
    if smile:
        pts = [(math.sin(t) * r * 0.985, y - 0.115 - 0.02 * math.cos(t * 5), math.cos(t) * r * 0.955) for t in (-0.26, -0.13, 0, 0.13, 0.26)]
        m.tube("ink", pts, 0.009, 4)


def cap_of_hair(color, y, r=0.285, low=1.55, tilt=-27):
    """Hair as a smooth cap, tipped back off the face."""
    n = 6
    with m.at(0, y, 0, tilt=tilt):
        dome = [(r * math.sin(low * i / n), r * 1.05 * math.cos(low * i / n)) for i in range(n, 0, -1)]
        m.lathe(color, [(r * 0.8 * math.sin(low), r * math.cos(low)), *dome, (0, r * 1.05)], seg=SEG)


def body(mat, profile):
    m.lathe(mat, profile, seg=SEG)


def arm(sleeve, skin, s, shoulder, elbow, hand, r=0.075):
    m.capsule(sleeve, (s * shoulder[0], *shoulder[1:]), (s * elbow[0], *elbow[1:]), r, 10)
    m.capsule(skin, (s * elbow[0], *elbow[1:]), (s * hand[0], *hand[1:]), r * 0.78, 10)
    ball(skin, r * 1.02, s * hand[0], *hand[1:])


def feet(mat, x=0.12, z=0.1):
    for s in (-1, 1):
        ball(mat, 0.1, s * x, 0.05, z, squash=(0.8, 0.55, 1.35))


def drape(mat, a, b, radius, width=0.17):
    """A band of cloth from hip a to shoulder b, (angle in degrees, height), hugging the body."""
    import bmesh

    n = 9
    bm = bmesh.new()
    rows = []
    for i in range(n + 1):
        t = i / n
        ang = math.radians(a[0] + (b[0] - a[0]) * t)
        y = a[1] + (b[1] - a[1]) * t
        r = radius(y)
        rows.append([bm.verts.new((math.sin(ang) * r, y + k, math.cos(ang) * r)) for k in (-width, width)])
    for p, q in zip(rows, rows[1:]):
        bm.faces.new((p[0], q[0], q[1], p[1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(f.normal.x * f.calc_center_median().x + f.normal.z * f.calc_center_median().z for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    m.add(bm, mat)


# A woman in a crimson sari with a gold border and a flower in her hair
m.part("person_a")
feet("skin1")
body("crimson", [(0, 0.03), (0.33, 0.03), (0.345, 0.07), (0.3, 0.45), (0.23, 0.8), (0.215, 0.92)])
body("gold", [(0.348, 0.05), (0.352, 0.08), (0.334, 0.17), (0.327, 0.17)])
body("skin1", [(0.212, 0.9), (0.212, 0.98)])
body("gold", [(0.22, 0.97), (0.245, 1.05), (0.24, 1.18), (0.16, 1.28), (0.09, 1.31), (0, 1.31)])
sari = lambda y: 0.262 if y > 0.9 else 0.262 + (0.9 - y) * 0.12  # noqa: E731
drape("crimson", (75, 0.9), (-42, 1.13), sari, 0.15)
drape("crimson", (-42, 1.13), (-150, 1.0), sari, 0.15)
drape("gold", (75, 0.74), (-42, 0.97), lambda y: sari(y) + 0.006, 0.02)
arm("gold", "skin1", 1, (0.235, 1.18, 0), (0.33, 0.98, 0.03), (0.27, 0.8, 0.2))
arm("gold", "skin1", -1, (0.235, 1.18, 0), (0.33, 0.98, 0.03), (0.3, 0.76, 0.12))
head("skin1", 1.58)
cap_of_hair("hair", 1.58)
m.blob("hair", 0.13, 0, 1.55, -0.32, detail=2, rough=0.03)
for i in range(5):
    ball("white", 0.035, 0.09 + 0.045 * math.cos(i * 1.26), 1.66 + 0.045 * math.sin(i * 1.26), -0.33)
ball("crimson", 0.02, 0, 1.68, 0.255)

# A man in a teal shirt and white sarong with a black umbrella
m.part("person_b")
feet("brown")
body("white", [(0, 0.08), (0.24, 0.08), (0.255, 0.12), (0.26, 0.55), (0.235, 0.88)])
body("navy", [(0.262, 0.15), (0.266, 0.15), (0.266, 0.2), (0.262, 0.2)])
body("teal", [(0.24, 0.8), (0.262, 0.8), (0.265, 0.9), (0.27, 1.12), (0.2, 1.3), (0.09, 1.35), (0, 1.35)])
m.box("white", 0.12, 0.07, 0.04, -0.06, 1.33, 0.12, rot=(-30, 0, 25), bevel=0.012)
m.box("white", 0.12, 0.07, 0.04, 0.06, 1.33, 0.12, rot=(-30, 0, -25), bevel=0.012)
for y in (0.95, 1.07, 1.19):
    ball("white", 0.017, 0, y, 0.268 - max(0, y - 1.1) * 0.35)
arm("teal", "skin2", 1, (0.25, 1.2, 0), (0.36, 0.98, 0.02), (0.34, 0.76, 0.16))
arm("teal", "skin2", -1, (0.25, 1.2, 0), (0.35, 0.97, 0), (0.33, 0.74, 0.05))
m.rod("ink", (0.34, 0.06, 0.2), (0.34, 0.82, 0.16), 0.012, 6)
m.lathe("ink", [(0.012, 0.12), (0.05, 0.3), (0.055, 0.55), (0.02, 0.66)], 0.34, 0.0, 0.18, seg=8)
m.tube("brown", [(0.34, 0.82, 0.16), (0.34, 0.9, 0.16), (0.34, 0.93, 0.2), (0.34, 0.9, 0.24)], 0.02, 6)
head("skin2", 1.62)
cap_of_hair("hair", 1.62, low=1.5, tilt=-26)
m.capsule("hair", (-0.075, 1.555, 0.268), (0.075, 1.555, 0.268), 0.022, 6)

# An older man in an ochre waistcoat and straw hat, with a suitcase
m.part("person_c")
feet("brown", 0.11)
for s in (-1, 1):
    m.lathe("brown", [(0, 0.06), (0.115, 0.06), (0.12, 0.1), (0.13, 0.7), (0, 0.72)], s * 0.115, 0, 0, seg=12)
body("white", [(0.25, 0.66), (0.262, 0.7), (0.285, 0.9), (0.275, 1.12), (0.2, 1.3), (0.09, 1.35), (0, 1.35)])
m.lathe("ochre", [(0.268, 0.64), (0.274, 0.7), (0.297, 0.9), (0.287, 1.1), (0.235, 1.25)], turn=280, seg=14, rot=(0, 40, 0))
for s in (-1, 1):
    m.box("crimson", 0.075, 0.06, 0.035, s * 0.05, 1.32, 0.13, rot=(0, 0, s * 12), bevel=0.012)
arm("white", "skin3", 1, (0.255, 1.2, 0), (0.36, 0.98, 0), (0.37, 0.76, 0.03))
arm("white", "skin3", -1, (0.255, 1.2, 0), (0.35, 1.0, 0.05), (0.24, 0.95, 0.24))
m.box("brown", 0.15, 0.34, 0.46, 0.39, 0.42, 0.03, bevel=0.03, seg=2)
for z in (-0.12, 0.18):
    m.box("straw", 0.158, 0.345, 0.03, 0.39, 0.42, z, bevel=0)
m.tube("ink", [(0.39, 0.59, -0.06), (0.39, 0.66, -0.03), (0.39, 0.66, 0.09), (0.39, 0.59, 0.12)], 0.014, 5)
head("skin3", 1.62)
cap_of_hair("grey", 1.62, r=0.28, low=1.7, tilt=-32)
m.capsule("grey", (-0.08, 1.55, 0.265), (0.08, 1.55, 0.265), 0.028, 6)
with m.at(0, 1.74, -0.01, tilt=-6):
    m.lathe("straw", [(0.25, 0), (0.44, -0.03), (0.45, -0.01), (0.27, 0.025), (0.25, 0.17), (0.2, 0.21), (0, 0.22)], seg=20)
    m.lathe("crimson", [(0.273, 0.025), (0.264, 0.09)], seg=20)

# A schoolgirl with plaits and a satchel
m.part("person_d")
feet("ink", 0.08, 0.06)
for s in (-1, 1):
    m.rod("white", (s * 0.08, 0.05, 0), (s * 0.08, 0.2, 0), 0.052, 9)
    m.rod("skin1", (s * 0.08, 0.2, 0), (s * 0.08, 0.42, 0), 0.05, 9)
body("leaf", [(0.0, 0.34), (0.25, 0.32), (0.262, 0.35), (0.18, 0.66), (0.175, 0.72)])
body("white", [(0.178, 0.7), (0.2, 0.8), (0.195, 0.94), (0.14, 1.04), (0.07, 1.07), (0, 1.07)])
for s in (-1, 1):
    m.tube("leaf", [(s * 0.1, 0.7, 0.17), (s * 0.115, 0.9, 0.175), (s * 0.115, 1.04, 0.06), (s * 0.11, 0.9, -0.17), (s * 0.1, 0.7, -0.165)], 0.025, 5)
m.box("rose", 0.05, 0.13, 0.03, 0, 0.97, 0.165, rot=(-18, 0, 0), bevel=0.01)
arm("white", "skin1", 1, (0.185, 0.97, 0), (0.27, 0.8, 0.02), (0.27, 0.62, 0.1), 0.058)
arm("white", "skin1", -1, (0.185, 0.97, 0), (0.29, 0.9, 0.06), (0.33, 1.1, 0.12), 0.058)  # waving
m.box("brown", 0.3, 0.28, 0.13, 0, 0.78, -0.24, bevel=0.035, seg=2)
m.box("straw", 0.31, 0.1, 0.02, 0, 0.84, -0.31, bevel=0.008)
head("skin1", 1.32, 0.255)
cap_of_hair("hair", 1.32, r=0.27)
for s in (-1, 1):
    for i in range(4):
        ball("hair", 0.06 - i * 0.006, s * (0.25 + 0.012 * i), 1.26 - i * 0.085, -0.08)
    ball("rose", 0.055, s * 0.29, 0.94, -0.08, squash=(1.3, 0.6, 0.7))

# A woman in mauve with a headscarf and a basket of fruit
m.part("person_e")
feet("brown")
body("mauve", [(0, 0.04), (0.35, 0.04), (0.365, 0.08), (0.34, 0.35), (0.255, 0.82), (0.25, 0.9)])
body("rose", [(0.343, 0.36), (0.348, 0.36), (0.36, 0.2), (0.355, 0.2)])
body("rose", [(0.25, 0.86), (0.27, 0.95), (0.275, 1.12), (0.2, 1.27), (0.1, 1.32), (0, 1.32)])
m.lathe("white", [(0.349, 0.34), (0.266, 0.82)], turn=120, seg=6, rot=(0, -60, 0))
arm("rose", "skin2", 1, (0.255, 1.18, 0), (0.37, 0.98, 0.05), (0.2, 0.9, 0.33))
arm("rose", "skin2", -1, (0.255, 1.18, 0), (0.37, 0.98, 0.05), (0.2, 0.9, 0.33))
m.lathe("wicker", [(0, 0), (0.16, 0), (0.22, 0.17), (0.24, 0.18), (0.24, 0.21), (0.2, 0.21), (0.19, 0.14), (0, 0.14)], 0, 0.84, 0.44, seg=14)
for i in range(7):
    a = i * 2.4
    ball(("ochre", "gold", "leaf")[i % 3], 0.07, 0.11 * math.cos(a) * (i > 0), 1.03 + 0.03 * (i == 0), 0.44 + 0.11 * math.sin(a) * (i > 0))
head("skin2", 1.58)
with m.at(0, 1.58, 0, tilt=-34):
    m.lathe("gold", [(0.292 * math.sin(1.9 * i / 6), 0.3 * math.cos(1.9 * i / 6)) for i in range(6, 0, -1)] + [(0, 0.3)], seg=SEG)
m.lathe("gold", [(0.24, 1.26), (0.2, 1.34), (0.27, 1.45)], seg=SEG, turn=230, rot=(0, 65, 0))
ball("gold", 0.07, 0, 1.42, -0.27, squash=(1.5, 0.9, 0.8))

reset()
names = [f"person_{k}" for k in "abcde"]
parts = m.finish(size=1024, ao_samples=48, ao_distance=0.7, spread={k: (i * 3, 0, 0) for i, k in enumerate(names)}, ao_in_color=0.6, margin=0.004)
export("people", parts.values())
for i, k in enumerate(names):
    parts[k].matrix_world = Matrix.Translation(TO_BLENDER @ Vector((-1.9 + i * 0.95, 0, 0))) @ Matrix.Rotation(math.radians((-1.9 + i * 0.95) * 8), 4, "Z")
table()
morning_light()
picture("people", (-0.8, 1.7, 5.4), (0, 0.92, 0), fov=44)
for i, k in enumerate(names):
    parts[k].matrix_world = parts[k].matrix_world @ Matrix.Rotation(math.radians(150), 4, "Z")
picture("people_back", (0.8, 1.7, 5.4), (0, 0.92, 0), fov=44)
log("done")
