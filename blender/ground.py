"""The terraced hills around the Tea Estate, shaped by the game's own ground heights.

Run `npm run layout` first. The station, house, bushes and train line are loaded only to cast
soft contact shading onto the ground; they are not exported here.

Output: public/models/ground.glb (positions are already in world space)
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import FAST, MODELS, Model, Nodes, bake, baked_material, export, layout, log, morning_light, picture, reset, rgb, table, TO_BLENDER  # noqa: E402

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

data = layout()
xs, zs = data["xs"], data["zs"]
nx, nz = len(xs), len(zs)
height = np.array(data["height"])
reset()
scene = bpy.context.scene

# ---------------------------------------------------------------- mesh
mesh = bpy.data.meshes.new("ground")
verts = [(xs[i], -zs[j], float(height[j, i])) for j in range(nz) for i in range(nx)]
faces = []
for j in range(nz - 1):
    for i in range(nx - 1):
        a, b, c, d = j * nx + i, j * nx + i + 1, (j + 1) * nx + i, (j + 1) * nx + i + 1
        # Split each square along the flatter diagonal, which keeps the terrace edges crisp.
        if abs(height[j, i] - height[j + 1, i + 1]) < abs(height[j, i + 1] - height[j + 1, i]):
            faces += [(a, c, d), (a, d, b)]
        else:
            faces += [(a, c, b), (b, c, d)]
mesh.from_pydata(verts, [], faces)
ground = bpy.data.objects.new("ground", mesh)
scene.collection.objects.link(ground)
mesh.shade_smooth()

uv = mesh.uv_layers.new(name="UVMap")
co = np.array(verts, dtype=np.float32)
loops = np.empty(len(mesh.loops), dtype=np.int32)
mesh.loops.foreach_get("vertex_index", loops)
u = (co[loops, 0] - xs[0]) / (xs[-1] - xs[0])
v = (-co[loops, 1] - zs[0]) / (zs[-1] - zs[0])
uv.data.foreach_set("uv", np.stack([u, 1 - v], -1).ravel())

for name in ("distance", "terrace"):
    layer = mesh.attributes.new(name, "FLOAT", "POINT")
    layer.data.foreach_set("value", np.array(data[name], dtype=np.float32).ravel())

# ---------------------------------------------------------------- painted colors
mat = bpy.data.materials.new("ground")
mat.use_nodes = True
mat.node_tree.nodes.clear()
n = Nodes(mat.node_tree)
at = n.new("ShaderNodeNewGeometry")
p = at.outputs["Position"]
up = n.new("ShaderNodeSeparateXYZ", {0: at.outputs["Normal"]}).outputs[2]
line = n.new("ShaderNodeAttribute", attribute_name="distance").outputs["Fac"]
terrace = n.new("ShaderNodeAttribute", attribute_name="terrace").outputs["Fac"]
big, mid, small = n.noise(p, 0.07, 4), n.noise(p, 0.35, 5), n.noise(p, 1.7, 5, 0.65)
grass = n.mix(n.range(big, 0.35, 0.65), rgb("#86965a"), rgb("#6d8650"))
grass = n.mix(n.math("MULTIPLY", n.range(mid, 0.46, 0.7), 0.7), grass, rgb("#a8a466"))
grass = n.mix(n.math("MULTIPLY", n.range(small, 0.5, 0.72), 0.45), grass, rgb("#5d7746"))
soil = n.mix(small, rgb("#8a6446"), rgb("#a98560"))
wobble = n.math("ADD", up, n.math("MULTIPLY", n.math("SUBTRACT", small, 0.5), 0.22))
bank = n.range(wobble, 0.93, 0.80)
# Terrace banks are earth with grassy lips; the flat rows between bushes are trodden soil.
col = n.mix(n.math("MULTIPLY", terrace, n.range(mid, 0.3, 0.6, 0.35, 0.75)), grass, n.mix(0.35, soil, grass))
col = n.mix(bank, col, n.mix(n.range(mid, 0.4, 0.65), soil, rgb("#7c6a4c")))
# Gravel and dust beside the line, fading into the grass with a ragged edge.
near = n.math("ADD", line, n.math("MULTIPLY", n.math("SUBTRACT", small, 0.5), 3.2))
col = n.mix(n.range(near, 3.6, 2.0), col, n.mix(small, rgb("#94866f"), rgb("#b3a48b")))

station = data["station"]
sx, sy, sz = station["position"]
fx, fz = station["forward"][0], station["forward"][2]
xyz = n.new("ShaderNodeSeparateXYZ", {0: p})
# Yard behind the platform: packed earth. `out` is the distance from the line, `along` from the middle.
dx, dz = n.math("SUBTRACT", xyz.outputs[0], sx), n.math("SUBTRACT", n.math("MULTIPLY", xyz.outputs[1], -1), sz)
along = n.math("ABSOLUTE", n.math("ADD", n.math("MULTIPLY", dx, fx), n.math("MULTIPLY", dz, fz)))
out = n.math("SUBTRACT", n.math("MULTIPLY", dz, fx), n.math("MULTIPLY", dx, fz))
rag = n.math("MULTIPLY", n.math("SUBTRACT", mid, 0.5), 5)
yard = n.math("MULTIPLY", n.range(n.math("ADD", along, rag), 19, 15.5), n.math("MULTIPLY", n.range(n.math("ADD", out, rag), 15.5, 13.5), n.range(out, 1.5, 3)))
col = n.mix(n.math("MULTIPLY", yard, 0.85), col, n.mix(small, rgb("#a58c69"), rgb("#bda581")))
hx, hy, hz = data["house"]
home = n.new("ShaderNodeVectorMath", {0: p, 1: (hx, -hz, hy)}, operation="DISTANCE").outputs["Value"]
col = n.mix(n.math("MULTIPLY", n.range(n.math("ADD", home, rag), 5.4, 3.6), 0.8), col, rgb("#ab9270"))

bsdf = n.new("ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": 0.95})
bsdf.name = "SURFACE"
end = n.new("ShaderNodeOutputMaterial")
end.name = "OUT"
n.set(end.inputs[0], bsdf.outputs[0])
n.new("ShaderNodeEmission", {0: col}).name = "BAKE_COLOR"
n.new("ShaderNodeEmission", {0: (0, 0.95, 0, 1)}).name = "BAKE_ORM"
mesh.materials.append(mat)

# ---------------------------------------------------------------- things that shade the ground


def load(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, name + ".glb"))
    return {o.name: o for o in set(bpy.data.objects) - before}


# glTF parts arrive already turned to Blender's axes, so placing only needs world matrices.
def place(obj, x, y, z, turn=0.0, scale=1.0):
    o = obj.copy()
    o.parent = None
    o.matrix_world = Matrix.Translation(TO_BLENDER @ Vector((x, y, z))) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Scale(scale, 4)
    scene.collection.objects.link(o)
    return o


estate, plants = load("estate"), load("plants")
facing = math.atan2(-fx, -fz)  # the station's own z axis runs against the line
for key in ("platform", "factory"):
    place(estate[key], sx, sy, sz, facing)
place(estate["house"], hx, hy, hz, facing + 0.12)
random.seed(4)
for x, y, z, size in data["tea"]:
    turn = random.uniform(0, 6)
    place(plants["tea"], x, y, z, turn, size)
    if not FAST:
        place(plants["tea_glass"], x, y, z, turn, size)
for o in list(estate.values()) + list(plants.values()):
    bpy.data.objects.remove(o)

# Steps up through the tea. These are part of the exported ground.
s = Model("steps", {"stone": dict(color="#a99d8a", kind="stone", cells=1.3, squash=(1, 1, 1), rough=0.9)})
s.part("steps")
for i, (x, y, z) in enumerate(data["steps"]):
    s.box("stone", 0.62, 0.34, 1.7 + 0.12 * math.sin(i * 2.3), x, y - 0.1, z + 0.05 * math.sin(i * 1.7), bevel=0.035)
steps = s.finish(size=1024, ao_samples=16, ao_distance=0.8)["steps"]
log("scene ready")

size = 1024 if FAST else 2048
color, _, _ = bake(ground, [mat], size, 6 if FAST else 24, 3.0, 0.75)
final = baked_material("ground", color, None, None)
next(x for x in final.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Roughness"].default_value = 0.95
mesh.materials.clear()
mesh.materials.append(final)
for name in ("distance", "terrace"):
    mesh.attributes.remove(mesh.attributes[name])
log("ground triangles", len(faces))
export("ground", [ground, steps], quality=90)

table(size=400, y=0, color="#93a474")
morning_light()
picture("ground", (62, 24, 34), (116, 8, -4), fov=50, samples=12)
picture("ground_tea", (103, 13, -26), (124, 10, -4), fov=55, samples=12)
log("done")
