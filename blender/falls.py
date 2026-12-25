"""The waterfall: carved rocks, three steps of falling water, foam, and the stream down to the pond.

Run `npm run layout` first. Positions are already in world space. Along the stream and the falls
the texture's v runs with the flow, so the game can make the water move by sliding it.

Output: public/models/falls.glb with the parts cliff, stream, fall, spray and foam
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from heights import Heights  # noqa: E402
from kit import Model, Nodes, export, layout, log, morning_light, picture, reset, rgb, TO_BLENDER  # noqa: E402
from mathutils import Vector  # noqa: E402

import bpy  # noqa: E402
import numpy as np  # noqa: E402

data = layout()
ground = Heights(data)
stream = [Vector(p) for p in data["stream"]]
fall, pond = stream[0], stream[-1]
LEVEL = 0.45  # water surface above the stream bed
POOL = fall.y + LEVEL
DROP = ground.at(fall.x, fall.z - 8.5) - POOL
log("drop", round(DROP, 2))


def face(y):
    """How far back the cliff stands at height y above the pool."""
    return -(3.2 + y / 3.2)


# ================================================================ rocks
m = Model("cliff", {"rock": dict(color="#9a8f7e", kind="rock", rough=0.9, moss=0.85), "wet": dict(color="#6c675f", kind="rock", rough=0.45, moss=0.35)})
m.part("cliff")
random.seed(8)


def crag(w, h, l, x, y, z, mat="rock", turn=None):
    m.crag(mat, w, h, l, fall.x + x, POOL + y, fall.z + z, turn=random.uniform(-25, 25) if turn is None else turn, seed=random.randrange(9999))


for row in range(6):  # the wet wall behind the water
    y = DROP * (row + 0.35) / 6
    for k in range(3):
        x = (k - 1) * 2.9 + random.uniform(-0.5, 0.5)
        crag(3.7, DROP / 6 * 1.75, 3.2, x, y, face(y) - 0.35 + random.uniform(-0.3, 0.3), "wet")
for t, w in ((0.63, 6.2), (0.27, 7.6)):  # ledges that break the fall
    for k in range(3):
        crag(w / 2.3, 1.7, 2.9, (k - 1) * w / 3.1, DROP * t - 0.95 - 0.12 * abs(k - 1), face(DROP * t) + 0.75, "wet", 0)
for s, angles in ((1, (38, 52, 66)), (-1, (40, 62, 86, 110, 132))):  # shoulders wrapping round the pool
    for row in range(6):
        for k, angle in enumerate(angles):
            y = DROP * (row + 0.35 + random.uniform(-0.2, 0.2)) / 6.2
            a = math.radians(angle + random.uniform(-7, 7) - row * 3)
            far = 3.4 + y / 3.2 + 0.4 * (row < 1)
            x, z = far * math.sin(a) * (1.0 if s < 0 else 1.25), -far * math.cos(a) - (0.4 if s > 0 else 0)
            top = ground.at(fall.x + s * x, fall.z + z) - POOL
            big = random.uniform(3.0, 4.3) * (1 - 0.05 * k)
            crag(big, big * random.uniform(0.8, 1.2), big, s * x, min(y, top + 0.5) if s > 0 else top - 0.1, z)
for t, x, b in ((0.86, -2.2, 1.7), (0.8, 2.3, 1.9), (0.5, -2.8, 2.0), (0.44, 2.7, 1.8), (0.6, 0.7, 1.1), (0.12, -3.3, 2.0), (0.16, 3.4, 2.1), (0.25, -0.9, 1.2)):  # break up the water's edges
    crag(b * 1.1, b * 1.35, b * 1.2, x, DROP * t, face(DROP * t) + 1.75 + (1.0 if t < 0.65 else 0) + (0.7 if t < 0.3 else 0), "wet")
for x, z, b in ((-3.2, -9.6, 2.4), (3.3, -9.4, 2.6), (-1.6, -12.2, 1.8), (2.2, -12.6, 2.0), (-5.6, -9.8, 2.2), (5.8, -10.2, 2.4)):  # rim
    crag(b, b * 0.8, b, x, ground.at(fall.x + x, fall.z + z) - POOL + b * 0.12, z)
for x, z, b in ((-4.3, -1.6, 1.8), (4.6, -1.4, 2.0), (-2.6, 0.5, 1.0), (3.2, 0.9, 1.25), (0.9, -0.4, 0.8), (-5.4, 1.4, 1.6), (5.6, 2.0, 1.5), (-1.2, 2.9, 0.7), (-4.6, 4.2, 1.1), (4.4, 5.0, 1.2)):
    crag(b * 1.25, b, b * 1.1, x, 0.05 + b * 0.08, z, "wet" if abs(x) < 4 else "rock")
# Boulders along the banks
for i in range(6, len(stream) - 6, 3):
    p, q = stream[i], stream[i + 1]
    d = (q - p).normalized()
    if (p - Vector((37, p.y, -55))).length < 9:  # keep the bridge's feet clear
        continue
    s = random.choice((-1, 1))
    off = random.uniform(2.7, 4.2) * s
    x, z = p.x - d.z * off, p.z + d.x * off
    b = random.uniform(0.5, 1.5)
    m.crag("rock", b * 1.3, b * 0.9, b, x, ground.at(x, z) + b * 0.12, z, turn=random.uniform(0, 180), seed=i)

# ================================================================ water pictures
reset()
SIZE = 512
yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE  # v up, u across


def ripples(seed, across, along, waves=60):
    """Smooth random waves that repeat exactly at the picture's edges."""
    rnd = np.random.default_rng(seed)
    out = np.zeros((SIZE, SIZE), np.float32)
    for _ in range(waves):
        a, b = rnd.integers(-across, across + 1), rnd.integers(-along, along + 1)
        out += np.cos(2 * np.pi * (a * xx + b * yy) + rnd.uniform(0, 6.28)) / (1 + 0.12 * math.hypot(a, b))
    out -= out.min()
    return out / out.max()


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def image(name, color, alpha=None, is_data=False):
    out = np.ones((SIZE, SIZE, 4), np.float32)
    out[..., :3] = np.clip(color, 0, 1) if is_data else srgb(color)
    if alpha is not None:
        out[..., 3] = np.clip(alpha, 0, 1)
    img = bpy.data.images.new(name, SIZE, SIZE, alpha=alpha is not None, is_data=is_data)
    img.pixels.foreach_set(out.ravel())
    img.update()
    img.pack()
    return img


def blend(t, a, b):
    t = np.clip(t, 0, 1)[..., None]
    return np.array(rgb(a)) * (1 - t) + np.array(rgb(b)) * t


def material(name, color, normal=None, alpha=False, rough=0.2):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n = Nodes(mat.node_tree)
    b = next(x for x in mat.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    tex = n.new("ShaderNodeTexImage", image=color)
    n.set(b.inputs["Base Color"], tex.outputs[0])
    if alpha:
        n.set(b.inputs["Alpha"], tex.outputs[1])
    b.inputs["Roughness"].default_value = rough
    if normal:
        n.set(b.inputs["Normal"], n.new("ShaderNodeNormalMap", {"Color": n.new("ShaderNodeTexImage", image=normal).outputs[0]}).outputs[0])
    return mat


waves = ripples(1, 9, 7)
fine = ripples(2, 26, 14, 90)
edge = np.abs(xx - 0.5) * 2
deep = np.clip((1 - edge) * 2.1 + (waves - 0.5) * 0.5, 0, 1)
water = blend(deep, "#9aa98a", "#4f8390")
water = water * (1 - np.clip((waves - 0.62) * 3, 0, 1)[..., None] * 0.25) + np.array(rgb("#c9dcd8")) * np.clip((fine * 0.6 + waves * 0.4 - 0.62) * 2.2, 0, 0.4)[..., None]
h = waves * 0.7 + fine * 0.3
dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 9, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 9
nrm = np.stack([-dx, -dy, np.ones_like(h)], -1)
nrm = nrm / np.linalg.norm(nrm, axis=-1, keepdims=True) * 0.5 + 0.5
WATER = material("water", image("water", water), image("water_normal", nrm, is_data=True), rough=0.12)

threads = ripples(3, 40, 3, 110)
threads2 = ripples(4, 18, 5, 70)
streak = threads * 0.6 + threads2 * 0.4
FALL = material("fall", image("fall", blend((streak - 0.3) * 2.2, "#86b0b8", "#f6fbfa")), rough=0.35)
veil = np.clip((threads * 0.55 + threads2 * 0.45 - 0.47) * 4.5, 0, 1) * np.clip((1 - edge) * 4, 0, 1)
SPRAY = material("spraywater", image("spraywater", blend(veil, "#dbeaea", "#ffffff"), veil * 0.85), alpha=True, rough=0.5)
radius = np.hypot(xx - 0.5, yy - 0.5) * 2
ring = np.clip(1.25 - radius * 1.35 + (ripples(5, 12, 12, 80) - 0.5) * 1.6, 0, 1) * np.clip((1 - radius) * 5, 0, 1)
FOAM = material("foam", image("foam", blend(ring, "#d7e6e4", "#ffffff"), ring * 0.8), alpha=True, rough=0.7)

# ================================================================ water shapes


def sheet(name, mat, rows):
    """rows: [(left to right points), v]. Faces point up or out."""
    mesh = bpy.data.meshes.new(name)
    n = len(rows[0][0])
    verts = [tuple(TO_BLENDER @ Vector(p)) for row, _ in rows for p in row]
    faces = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(rows) - 1) for i in range(n - 1)]
    mesh.from_pydata(verts, [], faces)
    uv = mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        j, i = divmod(loop.vertex_index, n)
        uv.data[loop.index].uv = (i / (n - 1), rows[j][1])
    mesh.materials.append(mat)
    mesh.shade_smooth()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if sum(p.normal.z - p.normal.y * 0.5 for p in mesh.polygons) < 0:
        mesh.flip_normals()
    return obj


# Stream: one ribbon that swells into the pool at the top and the pond at the end
path = [(p.x, p.y + LEVEL, p.z) for p in stream]
first = (stream[1] - stream[0]).normalized()
last = (stream[-1] - stream[-2]).normalized()
STEP = 0.7
POOL_R, POND_R = 5.4, 9.0
head = [(fall.x - first.x * d, POOL, fall.z - first.z * d) for d in np.arange(POOL_R - 0.05, 0, -STEP)]
tail = [(pond.x + last.x * d, pond.y + LEVEL, pond.z + last.z * d) for d in np.arange(STEP, POND_R, STEP)]
path = head + path + tail + [(pond.x + last.x * (POND_R - 0.05), pond.y + LEVEL, pond.z + last.z * (POND_R - 0.05))]
rows, v = [], 0.0
for i, p in enumerate(path):
    a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
    dx_, dz_ = b[0] - a[0], b[2] - a[2]
    l = math.hypot(dx_, dz_)
    half = 0.0 if i < len(head) or i >= len(head) + len(stream) else 3.5
    for c, r in ((fall, POOL_R), (pond, POND_R)):
        half = max(half, math.sqrt(max(0, r * r - (p[0] - c.x) ** 2 - (p[2] - c.z) ** 2)))
    if i:
        v += math.dist(p, path[i - 1]) / 9
    rows.append(([(p[0] - dz_ / l * half * k, p[1], p[2] + dx_ / l * half * k) for k in np.linspace(-1, 1, 7)], v))
objects = [sheet("stream", WATER, rows)]

# Falling water: down the lip, over two ledges and into the pool
KEYS = [(1.0, -3.4, 1.5), (1.01, -1.2, 1.7), (1.0, 0.9, 1.9), (0.93, 1.75, 2.0), (0.68, 1.95, 2.25), (0.645, 2.2, 2.3), (0.635, 2.75, 2.4), (0.55, 3.0, 2.5),
        (0.32, 2.85, 2.8), (0.285, 3.05, 2.85), (0.275, 3.6, 2.95), (0.18, 3.75, 3.1), (0.0, 3.35, 3.3), (-0.03, 3.35, 3.35)]


def falling(name, mat, forward, scale, seed, narrow=1.0):
    rnd = random.Random(seed)
    lumps = [rnd.uniform(-1, 1) for _ in range(12)]
    rows, v, before = [], 0.0, None
    for k in range(len(KEYS) - 1):
        for s in range(3):
            t = s / 3
            f, z, half = [a + (b - a) * t for a, b in zip(KEYS[k], KEYS[k + 1])]
            y = f * DROP
            here = (y, face(max(0, y)) + z)
            if before:
                v += math.dist(here, before) / scale
            before = here
            row = []
            for i in range(11):
                u = i / 10 * 2 - 1
                wob = 0.16 * math.sin(u * 5 + lumps[k % 12] * 3 + k) + 0.1 * math.sin(u * 11 + k * 1.7)
                ragged = 1 + 0.09 * math.sin(k * 2.1 + s * 0.7 + (3 if u < 0 else 0)) * abs(u)
                row.append((fall.x + u * half * narrow * ragged + 0.12 * math.sin(k * 1.3 + seed), POOL + y + 0.12 + 0.08 * wob, fall.z + here[1] + forward + wob - 0.5 * u * u))
            rows.append((row, -v))
    return sheet(name, mat, rows)


objects.append(falling("fall", FALL, 0.0, 7.0, 1))
objects.append(falling("spray", SPRAY, 0.22, 5.0, 2, 1.12))

# Foam where the water lands: a round patch on the pool, and small ones on the ledges
foam = []
for x, y, z, rx, rz in ((0, 0.05, 0.9, 4.3, 2.6), (0.2, 0.635 * DROP + 0.34, face(0.635 * DROP) + 2.5, 2.6, 0.9), (-0.1, 0.275 * DROP + 0.34, face(0.275 * DROP) + 3.35, 3.2, 1.0)):
    foam.append(sheet("foam", FOAM, [([(fall.x + x + (i - 1) * rx, POOL + y, fall.z + z + (j - 1) * rz) for i in range(3)], j / 2) for j in range(3)]))
bpy.ops.object.select_all(action="DESELECT")
for o in foam:
    o.select_set(True)
bpy.context.view_layer.objects.active = foam[0]
bpy.ops.object.join()
foam[0].name = foam[0].data.name = "foam"
objects.append(foam[0])

for o in objects:
    o.hide_render = True
parts = m.finish(size=2048, ao_samples=20, ao_distance=1.6, ao_in_color=0.7)
for o in objects:
    o.hide_render = False
    log(" ", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons), "triangles")
export("falls", [*parts.values(), *objects], quality=90)

# Preview on a rough copy of the hills
step = 1
gx, gz = np.arange(110, 330), np.arange(0, 200)
gx = gx[gx < len(ground.xs)]
verts = [(float(ground.xs[i]), -float(ground.zs[j]), float(ground.grid[j, i])) for j in gz for i in gx]
n = len(gx)
mesh = bpy.data.meshes.new("hills")
mesh.from_pydata(verts, [], [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(len(gz) - 1) for i in range(n - 1)])
mat = bpy.data.materials.new("hills")
mat.use_nodes = True
next(x for x in mat.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*rgb("#7d9155"), 1)
mesh.materials.append(mat)
mesh.shade_smooth()
bpy.context.scene.collection.objects.link(bpy.data.objects.new("hills", mesh))
morning_light()
picture("falls", (-10, 15.5, -40), (fall.x + 1, POOL + 5, fall.z - 3), fov=44)
picture("falls_near", (fall.x + 7, POOL + 4.5, fall.z + 15), (fall.x, POOL + 5.5, fall.z - 3), fov=52)
picture("stream", (28, 24, -40), (12, 3, -73), fov=60)
log("done")
