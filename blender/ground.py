"""The whole board: hills, tea terraces, stream banks, paths, and the wooden frame around it.

Run `npm run layout` first, then every other model: they are loaded only to cast soft contact
shading onto the ground. Heights come from the game's own code. The mesh is coarse where the
ground is smooth and three times finer where it is not.

Output: public/models/ground.glb (positions are already in world space) with the parts
ground (in pieces, each with its own texture), hill (over the tunnel), steps and board
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from heights import Heights  # noqa: E402
from kit import FAST, MODELS, Model, Nodes, bake, baked_material, export, layout, log, morning_light, picture, reset, rgb, TO_BLENDER  # noqa: E402

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

data = layout()
H = Heights(data)
xs, zs, height = H.xs, H.zs, H.grid
line, terrace, water, covered = [H.layer(data[k]) for k in ("distance", "terrace", "water", "covered")]
D = data["detail"]
NX, NZ = (len(xs) - 1) // D, (len(zs) - 1) // D
X0, X1, Z0, Z1 = xs[0], xs[-1], zs[0], zs[-1]
reset()
scene = bpy.context.scene

# ---------------------------------------------------------------- mesh
ROUGH = 0.07  # a square is made finer when the real ground leaves the flat square by more than this
t = np.arange(D + 1) / D
fine = np.zeros((NZ, NX), bool)
hole = np.zeros((NZ, NX), bool)
for j in range(NZ):
    for i in range(NX):
        g = height[j * D : j * D + D + 1, i * D : i * D + D + 1]
        flat = (g[0, 0] * (1 - t) + g[0, D] * t)[None] * (1 - t)[:, None] + (g[D, 0] * (1 - t) + g[D, D] * t)[None] * t[:, None]
        fine[j, i] = np.abs(g - flat).max() > ROUGH
        hole[j, i] = covered[j * D, i * D] or covered[j * D, i * D + D] or covered[j * D + D, i * D] or covered[j * D + D, i * D + D]
fine &= ~hole

verts, index, faces, cell_of = [], {}, [], []


def vert(I, J):
    if (I, J) not in index:
        index[I, J] = len(verts)
        verts.append((float(xs[I]), float(-zs[J]), float(height[J, I])))
    return index[I, J]


for j in range(NZ):
    for i in range(NX):
        if hole[j, i]:
            continue
        a, b = i * D, j * D
        before = len(faces)
        if fine[j, i]:
            for q in range(D):
                for p in range(D):
                    I, J = a + p, b + q
                    v00, v10, v01, v11 = vert(I, J), vert(I + 1, J), vert(I, J + 1), vert(I + 1, J + 1)
                    # Split along the flatter diagonal, which keeps the terrace edges crisp.
                    if abs(height[J, I] - height[J + 1, I + 1]) < abs(height[J, I + 1] - height[J + 1, I]):
                        faces += [(v00, v01, v11), (v00, v11, v10)]
                    else:
                        faces += [(v00, v01, v10), (v10, v01, v11)]
        else:
            around = []  # corners, plus the extra points of finer neighbours, so there are no gaps
            for (I, J), (di, dj), (ni, nj) in (((a, b), (0, 1), (i - 1, j)), ((a, b + D), (1, 0), (i, j + 1)), ((a + D, b + D), (0, -1), (i + 1, j)), ((a + D, b), (-1, 0), (i, j - 1))):
                around.append(vert(I, J))
                if 0 <= ni < NX and 0 <= nj < NZ and fine[nj, ni]:
                    around += [vert(I + di * k, J + dj * k) for k in range(1, D)]
            if len(around) == 4:
                faces += [(around[0], around[1], around[3]), (around[3], around[1], around[2])]
            else:
                corners = [verts[index[c]] for c in ((a, b), (a + D, b), (a, b + D), (a + D, b + D))]
                verts.append(tuple(sum(c[k] for c in corners) / 4 for k in range(3)))
                middle = len(verts) - 1
                faces += [(around[k], around[(k + 1) % len(around)], middle) for k in range(len(around))]
        cell_of += [(i, j)] * (len(faces) - before)
log("ground triangles", len(faces), "fine squares", int(fine.sum()), "of", NX * NZ)


def make(name, points, triangles, normals=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], triangles)
    mesh.shade_smooth()
    if normals is not None:
        mesh.normals_split_custom_set_from_vertices(normals)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return obj


def lay_out(obj, x0, x1, z0, z1):
    """Textures lie flat over a piece, a hair inside its edges."""
    mesh = obj.data
    uv = mesh.uv_layers.new(name="UVMap")
    co = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    loops = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", loops)
    u = (co[loops, 0] - x0) / (x1 - x0)
    v = 1 - (-co[loops, 1] - z0) / (z1 - z0)
    uv.data.foreach_set("uv", (np.stack([u, v], -1) * 0.998 + 0.001).ravel())


# Cut the board into pieces, with normals taken from the whole so no seams show.
whole = make("whole", verts, faces)
normals = np.empty(len(verts) * 3, np.float32)
whole.data.vertices.foreach_get("normal", normals)
normals = normals.reshape(-1, 3)
bpy.data.objects.remove(whole)
CUT_X, CUT_Z = [0, 52, 105, NX], [0, 49, 80, NZ]
pieces = []
cells = np.array(cell_of)
triangles = np.array(faces)
for q in range(3):
    for p in range(3):
        mine = triangles[(cells[:, 0] >= CUT_X[p]) & (cells[:, 0] < CUT_X[p + 1]) & (cells[:, 1] >= CUT_Z[q]) & (cells[:, 1] < CUT_Z[q + 1])]
        used, local = np.unique(mine, return_inverse=True)
        obj = make(f"ground_{q * 3 + p}", [verts[k] for k in used], local.reshape(-1, 3).tolist(), normals[used].tolist())
        lay_out(obj, xs[CUT_X[p] * D], xs[CUT_X[p + 1] * D], zs[CUT_Z[q] * D], zs[CUT_Z[q + 1] * D])
        pieces.append((obj, 2048 if (p, q) == (2, 1) else 1536))

points, strip_faces, hill_from = [], [], None
for strip in data["strips"]:  # around and over the tunnel
    base, n = len(points), strip["wide"] + 1
    points += [(x, -z, y) for x, y, z in strip["points"]]
    if strip["hill"]:
        hill_from = len(strip_faces)
    for k in range(strip["long"]):
        for i in range(strip["wide"]):
            a = base + k * n + i
            strip_faces += [(a, a + n, a + 1), (a + 1, a + n, a + n + 1)]
    if strip["hill"]:
        hill_to = len(strip_faces)
tunnel = make("ground_9", points, strip_faces)
if sum(p.normal.z for p in tunnel.data.polygons) < 0:
    tunnel.data.flip_normals()
px, pz = [p[0] for p in points], [-p[1] for p in points]
lay_out(tunnel, min(px), max(px), min(pz), max(pz))
pieces.append((tunnel, 1024))

# ---------------------------------------------------------------- where paths, yards and leaf litter lie
gx, gz = np.meshgrid(xs, zs)


def soft(d, near, far):
    k = np.clip((far - d) / (far - near), 0, 1)
    return k * k * (3 - 2 * k)


def path(a, b, wide):
    """How strongly each spot belongs to a straight path from a to b."""
    ax, az = a
    bx, bz = b
    k = np.clip(((gx - ax) * (bx - ax) + (gz - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2 + 1e-9), 0, 1)
    return soft(np.hypot(gx - ax - k * (bx - ax), gz - az - k * (bz - az)), wide * 0.5, wide * 1.5)


yard = np.zeros_like(height)
ROADS = {  # [(along the line, away from it), ...]
    "town": [([(-24, 21.8), (24, 21.8)], 1.7), ([(15, 7), (13.4, 13), (13.4, 21.8)], 1.5), ([(-14.5, 6), (-13.5, 13), (-13.5, 21.8)], 1.3), ([(-3, 22), (-3, 24)], 1.2), ([(-9, 13), (9, 13)], 2.2)],
    "village": [([(-24, 18.2), (24, 18.2)], 1.3), ([(0, 7), (1.5, 12), (1.5, 18.2)], 1.3), ([(-14, 5), (-16, 11), (-15.5, 18.2)], 1.1), ([(10, 18), (10, 20)], 1.0)],
    "waterfall": [([(14.5, 5), (12, 9), (4, 13), (-4, 14.5), (-10, 19)], 1.0)],
}
where = {s["id"]: s for s in data["stations"]}
for s in data["stations"]:
    (sx, sy, sz), (fx, fz) = s["position"], s["forward"]
    l = math.hypot(fx, fz)
    fx, fz = fx / l, fz / l
    along = (gx - sx) * fx + (gz - sz) * fz
    out = (gz - sz) * fx - (gx - sx) * fz
    s["to"] = lambda a, o, sx=sx, sz=sz, fx=fx, fz=fz: (sx + fx * a - fz * o, sz + fz * a + fx * o)
    deep = {"estate": (15, 17.5), "town": (13.5, 16), "village": (9, 12), "waterfall": (6.5, 8.5)}[s["id"]]
    yard = np.maximum(yard, soft(np.abs(along), 14.5, 19) * soft(out, *deep) * soft(-out, -3, -1.5) * (0.9 if s["id"] in ("estate", "town") else 0.62))
    for corners, wide in ROADS.get(s["id"], []):
        for a, b in zip(corners, corners[1:]):
            yard = np.maximum(yard, path(s["to"](*a), s["to"](*b), wide))
for part, x, y, z, turn in data["houses"]:
    yard = np.maximum(yard, soft(np.hypot(gx - x, gz - z), 3.4, 6.0 if part == "bungalow" else 5.2) * 0.85)
litter = np.zeros_like(height)
for x, y, z, size, turn in data["trees"]:
    I, J = int((x - X0) / (X1 - X0) * (len(xs) - 1)), int((z - Z0) / (Z1 - Z0) * (len(zs) - 1))
    a = (slice(max(0, J - 4), J + 6), slice(max(0, I - 4), I + 6))
    litter[a] = np.maximum(litter[a], soft(np.hypot(gx[a] - x, gz[a] - z), 0.3, 2.3))


def mask(name, r, g, b):
    img = bpy.data.images.new(name, len(xs), len(zs), is_data=True, float_buffer=True)
    out = np.ones((len(zs), len(xs), 4), np.float32)
    for k, layer in enumerate((r, g, b)):
        out[..., k] = layer
    img.pixels.foreach_set(out.ravel())
    img.update()
    return img


# ---------------------------------------------------------------- painted colors
mat = bpy.data.materials.new("ground")
mat.use_nodes = True
mat.node_tree.nodes.clear()
n = Nodes(mat.node_tree)
at = n.new("ShaderNodeNewGeometry")
p = at.outputs["Position"]
xyz = n.new("ShaderNodeSeparateXYZ", {0: p})
up = n.new("ShaderNodeSeparateXYZ", {0: at.outputs["Normal"]}).outputs[2]
w, h = len(xs), len(zs)
u = n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", xyz.outputs[0], X0), (w - 1) / (X1 - X0)), 0.5), 1 / w)
v = n.math("MULTIPLY", n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", n.math("MULTIPLY", xyz.outputs[1], -1), Z0), (h - 1) / (Z1 - Z0)), 0.5), 1 / h)
spot = n.new("ShaderNodeCombineXYZ", {0: u, 1: v}).outputs[0]


def layers(img):
    return n.new("ShaderNodeSeparateColor", {0: n.new("ShaderNodeTexImage", {0: spot}, image=img, interpolation="Cubic", extension="EXTEND").outputs[0]}).outputs


near_line, terraced, wet = layers(mask("mask_a", line, terrace, water))[:3]
trodden, leaves = layers(mask("mask_b", yard, litter, litter))[:2]

big, mid, small = n.noise(p, 0.07, 4), n.noise(p, 0.35, 5), n.noise(p, 1.7, 5, 0.65)
grass = n.mix(n.range(big, 0.35, 0.65), rgb("#86965a"), rgb("#6d8650"))
grass = n.mix(n.math("MULTIPLY", n.range(mid, 0.46, 0.7), 0.7), grass, rgb("#a8a466"))
grass = n.mix(n.math("MULTIPLY", n.range(small, 0.5, 0.72), 0.45), grass, rgb("#5d7746"))
soil = n.mix(small, rgb("#8a6446"), rgb("#a98560"))
wobble = n.math("ADD", up, n.math("MULTIPLY", n.math("SUBTRACT", small, 0.5), 0.22))
# Tea terraces: earth banks with grassy lips, and trodden soil between the bushes.
rows = n.mix(n.range(mid, 0.3, 0.6, 0.35, 0.75), grass, n.mix(0.35, soil, grass))
rows = n.mix(n.range(wobble, 0.93, 0.80), rows, n.mix(n.range(mid, 0.4, 0.65), soil, rgb("#7c6a4c")))
# Everywhere else only really steep ground shows earth and rock.
hills = n.mix(n.math("MULTIPLY", n.range(leaves, 0.1, 0.9), 0.55), grass, rgb("#6b683f"))
bare = n.mix(n.range(mid, 0.38, 0.6), n.mix(0.7, soil, rgb("#8c8670")), rgb("#79805a"))
patchy = n.math("ADD", wobble, n.math("MULTIPLY", n.math("SUBTRACT", mid, 0.5), 0.5))
hills = n.mix(n.math("MULTIPLY", n.range(patchy, 0.74, 0.5), 0.7), hills, bare)
col = n.mix(n.range(terraced, 0.15, 0.6), hills, rows)
# Pebbles and damp earth along the water, darker below it.
shore = n.math("ADD", wet, n.math("MULTIPLY", n.math("SUBTRACT", small, 0.5), 2.2))
col = n.mix(n.range(shore, 1.9, 0.7), col, n.mix(n.range(n.noise(p, 4.5, 3), 0.4, 0.6), rgb("#8d8268"), rgb("#b5a98e")))
col = n.mix(n.range(wet, 0.45, -0.4), col, rgb("#5f6350"))
# Yards, lanes and footpaths of packed earth.
ragged = n.math("ADD", trodden, n.math("MULTIPLY", n.math("SUBTRACT", mid, 0.5), 0.55))
col = n.mix(n.math("MULTIPLY", n.range(ragged, 0.32, 0.62), 0.88), col, n.mix(small, rgb("#a58c69"), rgb("#bda581")))
# Gravel and dust beside the line, fading into the grass with a ragged edge.
dust = n.math("ADD", near_line, n.math("MULTIPLY", n.math("SUBTRACT", small, 0.5), 3.2))
col = n.mix(n.range(dust, 3.6, 2.0), col, n.mix(small, rgb("#94866f"), rgb("#b3a48b")))

bsdf = n.new("ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": 0.95})
bsdf.name = "SURFACE"
end = n.new("ShaderNodeOutputMaterial")
end.name = "OUT"
n.set(end.inputs[0], bsdf.outputs[0])
n.new("ShaderNodeEmission", {0: col}).name = "BAKE_COLOR"
for obj, _ in pieces:
    obj.data.materials.append(mat)

# ---------------------------------------------------------------- things that shade the ground


def load(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, name + ".glb"))
    found = {o.name.split(".")[0]: o for o in set(bpy.data.objects) - before}
    for o in found.values():
        o.hide_render = True
    return found


# glTF parts arrive already turned to Blender's axes, so placing only needs world matrices.
def place(obj, x=0, y=0, z=0, turn=0.0, scale=1.0):
    o = obj.copy()
    o.hide_render = False
    o.parent = None
    o.matrix_world = Matrix.Translation(TO_BLENDER @ Vector((x, y, z))) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Scale(scale, 4)
    scene.collection.objects.link(o)
    return o


models = {}
for name in ("estate", "town", "halts", "houses", "landmarks", "falls", "plants"):
    models.update(load(name))
for id, names in (("estate", ("platform", "factory")), ("town", ("town", "townhall")), ("village", ("village",)), ("waterfall", ("waterfall",))):
    (sx, sy, sz), (fx, fz) = where[id]["position"], where[id]["forward"]
    for name in names:
        place(models[name], sx, sy, sz, math.atan2(-fx, -fz))
for part, x, y, z, turn in data["houses"]:
    place(models[part], x, y, z, turn)
for name in ("bridge", "tunnel", "cliff"):
    place(models[name])
random.seed(4)
for x, y, z, size in data["tea"]:
    turn = random.uniform(0, 6)
    place(models["tea"], x, y, z, turn, size)
    if not FAST:
        place(models["tea_glass"], x, y, z, turn, size)
for i, (x, y, z, size, turn) in enumerate(data["trees"]):
    place(models[f"tree_{'abc'[i % 3]}_far"], x, y, z, turn, size)

# Steps up through the tea
s = Model("steps", {"stone": dict(color="#a99d8a", kind="stone", cells=1.3, squash=(1, 1, 1), rough=0.9)})
s.part("steps")
for i, (x, y, z) in enumerate(data["steps"]):
    s.box("stone", 0.62, 0.34, 1.7 + 0.12 * math.sin(i * 2.3), x, y - 0.1, z + 0.05 * math.sin(i * 1.7), bevel=0.035)
steps = s.finish(size=1024, ao_samples=16, ao_distance=0.8)["steps"]
log("scene ready")



def keep_faces(obj, keep):
    """Deletes every other face, leaving the finished normals alone."""
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_mode(type="FACE")
    bpy.ops.mesh.select_all(action="DESELECT")
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.data.polygons.foreach_set("select", ~keep)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.delete(type="FACE")
    bpy.ops.object.mode_set(mode="OBJECT")


# ---------------------------------------------------------------- the wooden frame
SIZE = 512
yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
rnd = np.random.default_rng(6)
grain = np.zeros((SIZE, SIZE), np.float32)
bend = 0.05 * np.sin(2 * np.pi * (xx + 0.2)) + 0.03 * np.sin(2 * np.pi * (2 * xx + yy))
for k in range(70):
    a, b = rnd.integers(0, 4), rnd.integers(3, 70)
    grain += np.cos(2 * np.pi * (a * xx + b * (yy + bend * 0.25)) + rnd.uniform(0, 6.28)) / (1 + b * 0.03)
grain = (grain - grain.min()) / (grain.max() - grain.min())
wood = np.array(rgb("#6f4a30")) * (1 - grain[..., None]) + np.array(rgb("#a9794f")) * grain[..., None]
out = np.ones((SIZE, SIZE, 4), np.float32)
out[..., :3] = np.where(wood <= 0.0031308, wood * 12.92, 1.055 * wood ** (1 / 2.4) - 0.055)
picture_of_wood = bpy.data.images.new("board", SIZE, SIZE)
picture_of_wood.pixels.foreach_set(out.ravel())
picture_of_wood.update()
picture_of_wood.pack()
WOOD = baked_material("board", picture_of_wood, None, None)
next(x for x in WOOD.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Roughness"].default_value = 0.55

W, L = len(xs) - 1, len(zs) - 1
rim = [(I, 0) for I in range(0, W)] + [(W, J) for J in range(0, L)] + [(I, L) for I in range(W, 0, -1)] + [(0, J) for J in range(L, 0, -1)]
rim = [k for k in rim if k in index]
rim.append(rim[0])
base = data["table"]["top"]
board_verts, board_faces, board_uv, board_side, run = [], [], [], [], 0.0
for k, (I, J) in enumerate(rim):
    if k:
        run += abs(xs[I] - xs[rim[k - 1][0]]) + abs(zs[J] - zs[rim[k - 1][1]])
    ox, oz = (I == W) - (I == 0), (J == L) - (J == 0)
    y = float(height[J, I])
    profile = [(0, y - 0.02), (0.03, y + 0.12), (0.46, y + 0.1), (0.46, y - 0.45), (0.12, y - 0.5), (0.12, base + 0.9), (0.55, base + 0.85), (0.6, base)]
    far = 0.0
    for q, (o, hy) in enumerate(profile):
        if q:
            far += math.dist(profile[q - 1], (o, hy))
        board_verts.append((float(xs[I]) + ox * o, -(float(zs[J]) + oz * o), hy))
        board_uv.append((run / 7, far / 5))
    if k:
        m = len(profile)
        for q in range(m - 1):
            a, b = (k - 1) * m + q, k * m + q
            board_faces.append((a, b, b + 1, a + 1))
            board_side.append(0 if J == 0 and rim[k - 1][1] == 0 else 1 if I == W and rim[k - 1][0] == W else 2 if J == L and rim[k - 1][1] == L else 3)
board = make("board", board_verts, board_faces)
layer = board.data.uv_layers.new(name="UVMap")
for loop in board.data.loops:
    layer.data[loop.index].uv = board_uv[loop.vertex_index]
board.data.materials.append(WOOD)
board.data.set_sharp_from_angle(angle=math.radians(35))
if sum(f.normal.z for f in board.data.polygons if abs(f.normal.z) > 0.9) < 0:
    board.data.flip_normals()

# One piece for each side, so the sides out of view are not drawn.
sides = []
for k in range(4):
    side = board.copy()
    side.data = board.data.copy()
    side.name = side.data.name = f"board_{k}"
    scene.collection.objects.link(side)
    keep_faces(side, np.array(board_side) == k)
    sides.append(side)
bpy.data.objects.remove(board)

# ---------------------------------------------------------------- textures
main = [o for o, _ in pieces[:-1]]
for obj, size in pieces:
    # The strips around the tunnel overlap the ground beside them, so they never shade each other.
    tunnel.hide_render = obj is not tunnel
    for o in main:
        o.hide_render = obj is tunnel
    color, _, _ = bake(obj, [mat], size // 4 if FAST else size, 6 if FAST else 20, 3.0, 0.75, color_only=True)
    final = baked_material(obj.name, color, None, None)
    next(x for x in final.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Roughness"].default_value = 0.95
    obj["final"] = final.name
for obj, _ in pieces:
    obj.hide_render = False
    obj.data.materials.clear()
    obj.data.materials.append(bpy.data.materials[obj["final"]])
    del obj["final"]

# The hill over the tunnel is a part of its own, because it keeps the sun out of the tunnel.
hill = tunnel.copy()
hill.data = tunnel.data.copy()
hill.name = hill.data.name = "hill"
scene.collection.objects.link(hill)
chosen = np.zeros(len(strip_faces), bool)
chosen[hill_from:hill_to] = True
keep_faces(hill, chosen)
keep_faces(tunnel, ~chosen)
export("ground", [*[o for o, _ in pieces], hill, steps, *sides], quality=88)

for name in ("stream", "fall", "spray", "foam"):
    place(models[name])
morning_light()
picture("board", (-10, 175, 215), (-10, 0, 0), fov=48, samples=12)
sx, sy, sz = where["town"]["position"]
picture("board_town", (sx - 30, sy + 16, sz - 26), (sx + 4, sy, sz + 14), fov=52, samples=12)
sx, sy, sz = where["waterfall"]["position"]
picture("board_falls", (sx + 32, sy + 13, sz + 12), (sx - 6, sy - 1, sz - 26), fov=52, samples=12)
sx, sy, sz = where["village"]["position"]
picture("board_village", (sx + 28, sy + 15, sz + 24), (sx - 10, sy, sz - 2), fov=52, samples=12)
log("done")
