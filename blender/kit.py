"""Shared tools for every Tea Train model script.

Models are written in the game's own axes (x right, y up, z forward) and turned to Blender's
axes at the end, so a number here is the same number in /src.

A model is a list of parts. All parts share one set of baked textures:
  color  - painted color with soft contact shading and worn edges
  normal - small surface detail such as wood grain and corrugated tin
  orm    - red: contact shading, green: roughness, blue: metal
"""
import json
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(ROOT, "public", "models")
PREVIEW = os.path.join(ROOT, ".preview")
TO_BLENDER = Matrix.Rotation(math.pi / 2, 4, "X")
FAST = "--fast" in sys.argv  # small textures and quick previews while working on shapes
_started = time.time()


def log(*words):
    print(f"[{time.time() - _started:5.1f}s]", *words, flush=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    os.makedirs(PREVIEW, exist_ok=True)
    os.makedirs(MODELS, exist_ok=True)


def rgb(hex_color):
    """'#rrggbb' to linear color."""
    c = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


# ---------------------------------------------------------------- materials


class Nodes:
    """Small helper to keep node set-up readable."""

    def __init__(self, tree):
        self.tree = tree

    def new(self, kind, inputs=None, **props):
        node = self.tree.nodes.new(kind)
        for k, v in props.items():
            setattr(node, k, v)
        for k, v in (inputs or {}).items():
            self.set(node.inputs[k], v)
        return node

    def set(self, socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = value

    def math(self, op, a, b=0.0, clamp=False):
        return self.new("ShaderNodeMath", {0: a, 1: b}, operation=op, use_clamp=clamp).outputs[0]

    def mix(self, t, a, b, blend="MIX"):
        a, b = [v if isinstance(v, bpy.types.NodeSocket) else (*v, 1) for v in (a, b)]
        return self.new("ShaderNodeMix", {0: t, 6: a, 7: b}, data_type="RGBA", blend_type=blend).outputs[2]

    def range(self, v, a, b, c=0.0, d=1.0):
        return self.new("ShaderNodeMapRange", {0: v, 1: a, 2: b, 3: c, 4: d}, interpolation_type="SMOOTHSTEP").outputs[0]

    def noise(self, at, scale, detail=3.0, rough=0.55):
        return self.new("ShaderNodeTexNoise", {"Vector": at, "Scale": scale, "Detail": detail, "Roughness": rough}).outputs[0]


def make_material(name, r):
    """A procedural material from a recipe, ready to bake. See MATERIALS in the model scripts.

    kind: paint, wood, tin, stone, rock, plaster, leaf, metal
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    n = Nodes(tree)
    color = rgb(r["color"])
    kind = r.get("kind", "paint")
    rough = r.get("rough", 0.6)
    metal = r.get("metal", 0.0)
    rest = n.new("ShaderNodeAttribute", attribute_name="rest").outputs["Vector"]
    xyz = n.new("ShaderNodeSeparateXYZ", {0: rest})
    dark = tuple(c * 0.62 for c in color)
    pale = tuple(min(1, c * 1.18 + 0.012) for c in color)

    blotch = n.noise(rest, r.get("scale", 1.6), 4)
    col = n.mix(n.range(blotch, 0.35, 0.68), tuple(c * 0.86 for c in color), pale)
    height = n.noise(rest, 22, 3)
    bump = 0.006
    roughness = n.range(blotch, 0.3, 0.7, rough - 0.07, min(1, rough + 0.07))

    if kind == "wood":
        stretch = {"x": (1.2, 14, 14), "y": (14, 1.2, 14), "z": (14, 14, 1.2)}[r.get("grain", "z")]
        along = n.new("ShaderNodeVectorMath", {0: rest, 1: stretch}, operation="MULTIPLY").outputs[0]
        grain = n.noise(along, 1.3, 5, 0.65)
        col = n.mix(n.range(grain, 0.36, 0.64), dark, pale)
        height, bump = grain, 0.02
    elif kind == "tin":
        axis = {"x": 0, "y": 1, "z": 2}[r.get("ridges", "z")]
        wave = n.math("SINE", n.math("MULTIPLY", xyz.outputs[axis], 2 * math.pi / r.get("pitch", 0.24)))
        height, bump = n.math("ADD", n.math("MULTIPLY", wave, 0.5), 0.5), 0.05
        rust = n.math("MULTIPLY", n.range(n.noise(rest, 0.9, 6, 0.7), 0.5, 0.68), r.get("rust", 0.6))
        col = n.mix(n.math("MULTIPLY", height, 0.35), col, pale)
        col = n.mix(rust, col, rgb("#7a4a32"))
        roughness = n.range(rust, 0, 0.6, rough, 0.9)
    elif kind == "stone":
        scale = r.get("cells", 2.4)
        squash = n.new("ShaderNodeVectorMath", {0: rest, 1: r.get("squash", (1, 1.9, 1))}, operation="MULTIPLY").outputs[0]
        jitter = n.new("ShaderNodeTexNoise", {"Vector": rest, "Scale": 3.0}).outputs[1]
        warped = n.new("ShaderNodeVectorMath", {0: squash, 1: n.new("ShaderNodeVectorMath", {0: jitter, 1: (0.16,) * 3}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0]
        cell = n.new("ShaderNodeTexVoronoi", {"Vector": warped, "Scale": scale})
        edge = n.new("ShaderNodeTexVoronoi", {"Vector": warped, "Scale": scale}, feature="DISTANCE_TO_EDGE").outputs[0]
        tone = n.new("ShaderNodeSeparateColor", {0: cell.outputs["Color"]}).outputs[0]
        col = n.mix(tone, tuple(c * 0.72 for c in color), pale)
        col = n.mix(n.math("MULTIPLY", blotch, 0.4), col, rgb(r.get("tint", "#7d8a62")))
        joint = n.range(edge, 0.015, 0.07)
        col = n.mix(joint, tuple(c * 0.42 for c in color), col)
        height, bump = n.math("ADD", n.math("MULTIPLY", joint, 0.8), n.math("MULTIPLY", n.noise(rest, 12), 0.3)), 0.05
    elif kind == "rock":  # natural rock: soft layers, cracks, and moss where rain settles
        layers = n.noise(n.new("ShaderNodeVectorMath", {0: rest, 1: (0.5, 3.2, 0.5)}, operation="MULTIPLY").outputs[0], 1.1, 6, 0.65)
        col = n.mix(n.range(layers, 0.36, 0.66), tuple(c * 0.62 for c in color), pale)
        jitter = n.new("ShaderNodeTexNoise", {"Vector": rest, "Scale": 1.7, "Detail": 3.0}).outputs[1]
        warped = n.new("ShaderNodeVectorMath", {0: rest, 1: n.new("ShaderNodeVectorMath", {0: jitter, 1: (0.7,) * 3}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0]
        crack = n.range(n.new("ShaderNodeTexVoronoi", {"Vector": warped, "Scale": r.get("cells", 0.9)}, feature="DISTANCE_TO_EDGE").outputs[0], 0.0, 0.05)
        col = n.mix(crack, tuple(c * 0.4 for c in color), col)
        up = n.new("ShaderNodeSeparateXYZ", {0: n.new("ShaderNodeNewGeometry").outputs["Normal"]}).outputs[2]
        moss = n.range(n.math("ADD", up, n.math("MULTIPLY", n.math("SUBTRACT", n.noise(rest, 2.2, 5), 0.5), 1.1)), 0.62, 0.95)
        col = n.mix(n.math("MULTIPLY", moss, r.get("moss", 0.8)), col, n.mix(n.noise(rest, 7, 4), rgb("#5d7340"), rgb("#8c9a56")))
        height = n.math("ADD", n.math("MULTIPLY", layers, 0.7), n.math("MULTIPLY", crack, 0.5))
        bump = 0.12
    elif kind == "plaster":
        stain = n.noise(n.new("ShaderNodeVectorMath", {0: rest, 1: (1.6, 0.35, 1.6)}, operation="MULTIPLY").outputs[0], 1.4, 6, 0.65)
        col = n.mix(n.math("MULTIPLY", n.range(stain, 0.5, 0.75), 0.5), col, rgb("#9d8f75"))
        low = n.range(n.math("ADD", xyz.outputs[1], n.math("MULTIPLY", blotch, 0.9)), 0.4, 1.3)
        col = n.mix(low, n.mix(0.5, col, rgb("#8c7c5e")), col)
        height, bump = n.noise(rest, 9, 5), 0.02
    elif kind == "leaf":
        speck = n.new("ShaderNodeTexVoronoi", {"Vector": rest, "Scale": r.get("cells", 9.0)})
        tone = n.new("ShaderNodeSeparateColor", {0: speck.outputs["Color"]}).outputs[0]
        col = n.mix(tone, dark, pale)
        if "tips" in r:
            top = n.range(xyz.outputs[1], *r["tip_range"])
            col = n.mix(n.math("MULTIPLY", top, n.range(tone, 0.05, 0.75)), col, rgb(r["tips"]))
        height, bump = n.range(speck.outputs["Distance"], 0.0, 0.6, 1, 0), 0.09
    elif kind == "metal":
        bump = 0.002

    wear = r.get("wear", 0.0 if kind in ("leaf", "stone", "rock") else 0.35)
    if wear:
        # Compare the real normal with a rounded one: they differ only along edges.
        rounded = n.new("ShaderNodeBevel", {0: 0.035}, samples=6).outputs[0]
        flat = n.new("ShaderNodeNewGeometry").outputs["Normal"]
        dot = n.new("ShaderNodeVectorMath", {0: rounded, 1: flat}, operation="DOT_PRODUCT").outputs["Value"]
        edge = n.range(n.math("SUBTRACT", 1.0, dot), 0.01, 0.12)
        edge = n.math("MULTIPLY", n.math("MULTIPLY", edge, n.range(n.noise(rest, 5, 4), 0.38, 0.62)), wear)
        col = n.mix(edge, col, rgb(r.get("under", "#d9c7a2")))

    normal = n.new("ShaderNodeBump", {"Height": height, "Distance": r.get("bump", bump), "Strength": 1.0}).outputs[0]
    bsdf = n.new("ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": roughness, "Metallic": metal, "Normal": normal})
    packed = n.new("ShaderNodeCombineColor", {0: 0.0, 1: roughness, 2: metal}).outputs[0]
    out = n.new("ShaderNodeOutputMaterial")
    n.set(out.inputs[0], bsdf.outputs[0])
    n.new("ShaderNodeEmission", {0: col}).name = "BAKE_COLOR"
    n.new("ShaderNodeEmission", {0: packed}).name = "BAKE_ORM"
    bsdf.name = "SURFACE"
    out.name = "OUT"
    return mat


# ---------------------------------------------------------------- shapes


class Model:
    """Collects simple beveled shapes into named parts that share one baked texture set."""

    def __init__(self, name, materials):
        self.name = name
        self.recipes = materials
        self.names = list(materials)
        self.bm = bmesh.new()
        self.rest = self.bm.verts.layers.float_vector.new("rest")
        self.part_id = self.bm.faces.layers.int.new("part")
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.puff = self.bm.verts.layers.float_vector.new("puff")  # soft outward normals for leaf cards
        self.parts = []
        self.stack = [Matrix()]
        self.current = None

    def part(self, name):
        if name not in self.parts:
            self.parts.append(name)
        self.current = self.parts.index(name)

    def at(self, x=0, y=0, z=0, turn=0, tilt=0, roll=0, scale=1):
        """with model.at(...): shapes inside are placed relative to this spot. Angles in degrees."""
        model = self
        m = Matrix.Translation((x, y, z)) @ Euler([math.radians(a) for a in (tilt, turn, roll)]).to_matrix().to_4x4() @ Matrix.Scale(scale, 4)

        class Place:
            def __enter__(self):
                model.stack.append(model.stack[-1] @ m)

            def __exit__(self, *_):
                model.stack.pop()

        return Place()

    def add(self, bm, mat, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True):
        """Copies a small bmesh in. Texture coordinates come from its own shape before placing."""
        local = Matrix.Translation(loc) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()
        m = self.stack[-1] @ local
        flip = m.determinant() < 0
        shift = Vector((len(self.bm.verts) * 0.37 % 7, 0, len(self.bm.verts) * 0.61 % 11))
        verts = {}
        for v in bm.verts:
            new = self.bm.verts.new(m @ v.co)
            new[self.rest] = v.co + (shift if self.recipes[mat].get("kind") not in ("tin", "leaf") else Vector())
            verts[v] = new
        index = self.names.index(mat)
        for f in bm.faces:
            corners = [verts[v] for v in f.verts]
            try:
                face = self.bm.faces.new(corners[::-1] if flip else corners)
            except ValueError:
                continue
            face.material_index = index
            face.smooth = smooth
            face[self.part_id] = self.current
        bm.free()

    @staticmethod
    def _bevel(bm, size, segments, angle=40):
        if size <= 0:
            return
        bm.normal_update()
        edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(angle)]
        bmesh.ops.bevel(bm, geom=edges, offset=size, segments=segments, profile=0.5, affect="EDGES", clamp_overlap=True)

    def box(self, mat, w, h, l, x=0, y=0, z=0, rot=(0, 0, 0), bevel=0.02, seg=1, taper=1.0):
        """Centered on x, y, z. taper narrows the top."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            t = taper if v.co.y > 0 else 1
            v.co = Vector((v.co.x * w * t, v.co.y * h, v.co.z * l * t))
        self._bevel(bm, min(bevel, min(w, h, l) * 0.3), seg)
        self.add(bm, mat, (x, y, z), rot)

    def lathe(self, mat, profile, x=0, y=0, z=0, rot=(0, 0, 0), seg=20, turn=360):
        """Spins [(radius, height), ...] around the y axis. rot=(90,0,0) points it forward."""
        bm = bmesh.new()
        closed = turn == 360
        rings = []
        count = seg if closed else seg + 1
        for r, h in profile:
            if r < 1e-5:
                rings.append([bm.verts.new((0, h, 0))])
            else:
                rings.append([bm.verts.new((r * math.sin(math.radians(turn) * i / seg), h, r * math.cos(math.radians(turn) * i / seg))) for i in range(count)])
        for a, b in zip(rings, rings[1:]):
            for i in range(seg):
                j = (i + 1) % count
                quad = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
                quad = [v for k, v in enumerate(quad) if v not in quad[:k]]
                if len(quad) > 2:
                    bm.faces.new(quad)
        self.add(bm, mat, (x, y, z), rot)

    def rod(self, mat, a, b, r=0.03, seg=8, r2=None):
        """A straight round bar from a to b."""
        a, b = Vector(a), Vector(b)
        d = b - a
        bm = bmesh.new()
        r2 = r if r2 is None else r2
        q = d.to_track_quat("Z", "Y")
        rings = [[bm.verts.new(p + q @ Vector((rr * math.cos(t), rr * math.sin(t), 0))) for t in [2 * math.pi * i / seg for i in range(seg)]] for p, rr in ((a, r), (b, r2))]
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[1])
        self.add(bm, mat)

    def capsule(self, mat, a, b, r=0.05, seg=10, r2=None, caps=3):
        """A bar with round ends: arms, legs, handles."""
        a, b = Vector(a), Vector(b)
        r2 = r if r2 is None else r2
        profile = [(r * math.sin(math.pi / 2 * i / caps), -r * math.cos(math.pi / 2 * i / caps)) for i in range(caps + 1)]
        long = (b - a).length
        profile += [(r2 * math.cos(math.pi / 2 * i / caps), long + r2 * math.sin(math.pi / 2 * i / caps)) for i in range(caps + 1)]
        turn = (b - a).to_track_quat("Y", "Z").to_matrix().to_4x4()
        self.stack.append(self.stack[-1] @ Matrix.Translation(a) @ turn)
        self.lathe(mat, profile, seg=seg)
        self.stack.pop()

    def crag(self, mat, w, h, l, x=0, y=0, z=0, turn=0.0, seed=0, bevel=0.07, points=17):
        """A chunky boulder with flat, softened faces, like carved plaster rock."""
        import random

        rnd = random.Random(seed)
        bm = bmesh.new()
        for _ in range(points):
            d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
            big = max(abs(d.x), abs(d.y), abs(d.z))
            d = d.lerp(d / big, 0.62) * rnd.uniform(0.86, 1.05)  # between a ball and a block
            bm.verts.new((d.x * w / 2, d.y * h / 2, d.z * l / 2))
        hull = bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.delete(bm, geom=[v for v in set(hull["geom_interior"] + hull["geom_unused"]) if isinstance(v, bmesh.types.BMVert)], context="VERTS")
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(14), verts=bm.verts, edges=bm.edges)
        self._bevel(bm, bevel * min(w, h, l), 1, angle=18)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        self.add(bm, mat, (x, y, z), (0, turn, 0))

    def arcade(self, mat, columns, half, place):
        """A thick wall standing on columns [(u, low, high), ...], open where low is raised.

        place(u, y, w) gives the point; w runs from -half to half through the wall."""
        bm = bmesh.new()
        flip = (Vector(place(1, 0, 0)) - Vector(place(0, 0, 0))).cross(Vector(place(0, 1, 0)) - Vector(place(0, 0, 0))).dot(Vector(place(0, 0, 1)) - Vector(place(0, 0, 0))) < 0
        v = [[bm.verts.new(place(u, y, w)) for w in (-half, half) for y in (low, high)] for u, low, high in columns]

        def face(*corners):
            corners = corners[::-1] if flip else corners
            bm.faces.new(corners)

        for i in range(len(v) - 1):
            (al, ah, bl, bh), (cl, ch, dl, dh) = v[i], v[i + 1]  # a, c at the back; b, d at the front
            if columns[i + 1][0] > columns[i][0]:
                face(bl, dl, dh, bh)
                face(cl, al, ah, ch)
                face(ah, bh, dh, ch)
            face(al, cl, dl, bl)
        a, b = v[0], v[-1]
        face(a[0], a[2], a[3], a[1])
        face(b[2], b[0], b[1], b[3])
        self.add(bm, mat)

    def bent(self, way):
        """with model.bent(way): shapes built inside are moved by way(Vector) -> Vector afterwards."""
        model = self

        class Bend:
            def __enter__(self):
                self.first = len(model.bm.verts)

            def __exit__(self, *_):
                for vert in list(model.bm.verts)[self.first :]:
                    vert.co = way(vert.co)

        return Bend()

    def tube(self, mat, points, r=0.03, seg=6):
        for a, b in zip(points, points[1:]):
            self.rod(mat, a, b, r, seg)

    def prism(self, mat, outline, length, x=0, y=0, z=0, rot=(0, 0, 0), bevel=0.0, seg=1):
        """Extrudes an [(x, y), ...] outline along z, centered."""
        bm = bmesh.new()
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1]))
        pts = outline if area > 0 else outline[::-1]
        front = [bm.verts.new((px, py, length / 2)) for px, py in pts]
        back = [bm.verts.new((px, py, -length / 2)) for px, py in pts]
        bm.faces.new(front)
        bm.faces.new(back[::-1])
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            bm.faces.new((front[j], front[i], back[i], back[j]))
        self._bevel(bm, bevel, seg)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        self.add(bm, mat, (x, y, z), rot)

    def wall(self, mat, z0, z1, y0, y1, x, thick, holes=(), inside=None):
        """A wall in the z-y plane at x with rectangular holes [(z0, z1, y0, y1), ...].

        Its outer face is at x and it is `thick` deep towards x - thick (use a negative
        thickness for a wall that faces the other way)."""
        zs = sorted({z0, z1, *[v for h in holes for v in h[:2]]})
        ys = sorted({y0, y1, *[v for h in holes for v in h[2:]]})
        solid = {}
        for i in range(len(zs) - 1):
            for j in range(len(ys) - 1):
                cz, cy = (zs[i] + zs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
                solid[i, j] = not any(h[0] < cz < h[1] and h[2] < cy < h[3] for h in holes)
        for side, material in ((0, mat), (1, inside or mat)):
            bm = bmesh.new()
            cache = {}

            def v(px, i, j):
                key = (px, i, j)
                if key not in cache:
                    cache[key] = bm.verts.new((px, ys[j], zs[i]))
                return cache[key]

            out, inn = x, x - thick
            for (i, j), s in solid.items():
                if not s:
                    continue
                px = inn if side else out
                quad = [v(px, i, j), v(px, i, j + 1), v(px, i + 1, j + 1), v(px, i + 1, j)]
                bm.faces.new(quad[::-1] if (side == 1) == (thick > 0) else quad)
                if side:
                    continue
                for di, dj, a, b in ((-1, 0, (i, j), (i, j + 1)), (1, 0, (i + 1, j + 1), (i + 1, j)), (0, -1, (i + 1, j), (i, j)), (0, 1, (i, j + 1), (i + 1, j + 1))):
                    if solid.get((i + di, j + dj)):
                        continue
                    quad = [v(out, *b), v(out, *a), v(inn, *a), v(inn, *b)]
                    bm.faces.new(quad if thick > 0 else quad[::-1])
            self.add(bm, material)

    def frame(self, mat, z0, z1, y0, y1, x, w=0.05, d=0.05, bevel=0.01, sill=False):
        """A raised border around an opening in a wall()."""
        cy, cz = (y0 + y1) / 2, (z0 + z1) / 2
        for y in (y0 - w / 2, y1 + w / 2):
            self.box(mat, d, w, z1 - z0 + 2 * w, x, y, cz, bevel=bevel)
        for z in (z0 - w / 2, z1 + w / 2):
            self.box(mat, d, y1 - y0, w, x, cy, z, bevel=bevel)
        if sill:
            self.box(mat, d * 2.4, w * 0.8, z1 - z0 + 3 * w, x, y0 - w * 1.1, cz, bevel=bevel)

    def blob(self, mat, r, x=0, y=0, z=0, detail=2, squash=(1, 1, 1), rough=0.12, seed=0, flat_base=None):
        """A lumpy ball: foliage, coal, sacks."""
        from mathutils import noise

        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1)
        for v in bm.verts:
            k = 1 + rough * noise.noise(v.co * 2.1 + Vector((seed * 3.1, seed, 0))) * 2
            v.co = Vector((v.co.x * squash[0], v.co.y * squash[1], v.co.z * squash[2])) * r * k
            if flat_base is not None:
                v.co.y = max(v.co.y, flat_base)
        self.add(bm, mat, (x, y, z))

    def sprays(self, mat, count, size, x, y, z, r, squash=(1, 1, 1), up=0.0, seed=0, lowest=-0.6):
        """Flat leaf sprays standing around a blob, lit as if they were part of a soft ball."""
        import random

        rnd = random.Random(seed)
        center = Vector((x, y, z))
        made = 0
        while made < count:
            d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1) + up, rnd.gauss(0, 1))).normalized()
            if d.y < lowest:
                continue
            made += 1
            at = center + Vector((d.x * squash[0], d.y * squash[1], d.z * squash[2])) * r * rnd.uniform(0.75, 1.0)
            facing = (d + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.75).normalized()
            a = facing.orthogonal().normalized()
            b = facing.cross(a)
            t = rnd.uniform(0, math.pi)
            a, b = a * math.cos(t) + b * math.sin(t), b * math.cos(t) - a * math.sin(t)
            half = size * rnd.uniform(0.8, 1.15) / 2
            m = self.stack[-1]
            verts = []
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = at + (a * u + b * v) * half
                new = self.bm.verts.new(m @ p)
                new[self.puff] = (m.to_3x3() @ (p - center + d * r * 0.6)).normalized()
                verts.append(new)
            face = self.bm.faces.new(verts)
            face.material_index = self.names.index(mat)
            face[self.part_id] = self.current
            for loop, corner in zip(face.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                loop[self.uv].uv = corner

    def text(self, mat, words, size, x, y, z, rot=(0, 0, 0), depth=0.02):
        """Raised lettering that faces +z before rotating, centered."""
        curve = bpy.data.curves.new("text", "FONT")
        curve.body = words
        curve.size = size
        curve.resolution_u = 2
        curve.align_x, curve.align_y = "CENTER", "CENTER"
        curve.extrude = depth
        obj = bpy.data.objects.new("text", curve)
        bpy.context.scene.collection.objects.link(obj)
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bm = bmesh.new()
        bm.from_mesh(mesh)
        self.add(bm, mat, (x, y, z), rot, smooth=False)
        bpy.data.objects.remove(obj)

    # ------------------------------------------------------------ baking

    def _object(self, bm, name, materials):
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        for m in materials:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def finish(self, size=2048, ao_samples=32, ao_distance=1.6, ao_in_color=0.55, spread=None, margin=0.0025):
        """Bakes the textures and returns {part name: object}, each at its own origin.

        spread: {part: (x, y, z)} moves parts apart while baking, so they don't shade each other.
        """
        if FAST:
            size, ao_samples = size // 4, 8
        log(self.name, "faces", len(self.bm.faces))
        plain = [i for i, k in enumerate(self.names) if self.recipes[k].get("kind") in ("glass", "sprays")]
        mats = []
        for k in self.names:
            if self.recipes[k].get("kind") == "glass":
                mats.append(glass_material(k, self.recipes[k]))
            elif self.recipes[k].get("kind") == "sprays":
                mats.append(spray_material(k, self.recipes[k]))
            else:
                mats.append(make_material(k, self.recipes[k]))

        offsets = {self.parts.index(p): Vector(v) for p, v in (spread or {}).items()}
        for v in self.bm.verts:
            part = v.link_faces[0][self.part_id] if v.link_faces else 0
            v.co = v.co + offsets.get(part, Vector())

        def without(faces_to_drop):
            bm = self.bm.copy()
            bm.faces.ensure_lookup_table()
            layer = bm.faces.layers.int["part"]
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if faces_to_drop(f, layer)], context="FACES")
            return bm

        solid = without(lambda f, _: f.material_index in plain)
        solid.transform(TO_BLENDER)
        obj = self._object(solid, self.name, mats)
        obj.data.set_sharp_from_angle(angle=math.radians(38))
        soft = {i for i, k in enumerate(self.names) if self.recipes[k].get("kind") == "leaf"}
        round_edges = {k for p in obj.data.polygons if p.material_index in soft for k in p.edge_keys}
        for e in obj.data.edges:
            if e.key in round_edges:
                e.use_edge_sharp = False
        bpy.ops.object.select_all(action="DESELECT")  # edit mode changes every selected object
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        mod = obj.modifiers.new("n", "WEIGHTED_NORMAL")
        mod.keep_sharp = True
        bpy.ops.object.modifier_apply(modifier="n")

        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=margin, area_weight=0.0)
        bpy.ops.object.mode_set(mode="OBJECT")
        log("unwrapped")

        baked = bake(obj, mats, size, ao_samples, ao_distance, ao_in_color)
        final = baked_material(self.name, *baked)
        obj.data.materials.clear()
        obj.data.materials.append(final)

        result = {}
        source = bmesh.new()
        source.from_mesh(obj.data)
        ids = source.faces.layers.int["part"]
        used = {f[ids] for f in source.faces}
        normals = obj.data
        for index, name in enumerate(self.parts):
            if index in used:
                part = obj.copy()
                part.data = normals.copy()
                part.name = part.data.name = name
                bpy.context.scene.collection.objects.link(part)
                _keep_part(part, index)
                part.data.transform(Matrix.Translation(-(TO_BLENDER @ offsets.get(index, Vector()))))
                result[name] = part
            if plain:
                panes = without(lambda f, layer, i=index: f.material_index not in plain or f[layer] != i)
                if panes.faces:
                    panes.transform(TO_BLENDER)
                    pane = self._object(panes, name + "_glass", mats)
                    pane.data.transform(Matrix.Translation(-(TO_BLENDER @ offsets.get(index, Vector()))))
                    bpy.context.view_layer.objects.active = pane
                    _drop_unused_materials(pane)
                    if pane.data.materials[0].name.startswith("spray"):
                        n = len(pane.data.vertices)
                        puff = np.empty(n * 3, dtype=np.float32)
                        pane.data.attributes["puff"].data.foreach_get("vector", puff)
                        turned = puff.reshape(-1, 3) @ np.array(TO_BLENDER.to_3x3()).T
                        pane.data.normals_split_custom_set_from_vertices(turned.tolist())
                    result[name + "_glass"] = pane
        source.free()
        bpy.data.objects.remove(obj)
        for name, part in result.items():
            part.name = part.data.name = name  # the model itself may have been using this name
        for part in result.values():
            for layer in ("rest", "part", "puff"):
                if layer in part.data.attributes:
                    part.data.attributes.remove(part.data.attributes[layer])
        for name, part in result.items():
            log(f"  {name}: {sum(len(p.vertices) - 2 for p in part.data.polygons)} triangles")
        return result


def _keep_part(obj, index):
    """Deletes every face of other parts, keeping the finished normals."""
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    ids = np.zeros(len(obj.data.polygons), dtype=np.int32)
    obj.data.attributes["part"].data.foreach_get("value", ids)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_mode(type="FACE")
    bpy.ops.mesh.select_all(action="DESELECT")
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.data.polygons.foreach_set("select", ids != index)
    if (ids != index).any():
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.delete(type="FACE")
        bpy.ops.object.mode_set(mode="OBJECT")


def _drop_unused_materials(obj):
    used = sorted({p.material_index for p in obj.data.polygons})
    mats = [obj.data.materials[i] for i in used]
    lookup = {old: new for new, old in enumerate(used)}
    indices = [lookup[p.material_index] for p in obj.data.polygons]
    obj.data.materials.clear()
    for m in mats:
        obj.data.materials.append(m)
    obj.data.polygons.foreach_set("material_index", indices)


def glass_material(name, r):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*rgb(r["color"]), 1)
    bsdf.inputs["Roughness"].default_value = r.get("rough", 0.12)
    bsdf.inputs["Alpha"].default_value = r.get("alpha", 0.35)
    if "glow" in r:
        bsdf.inputs["Emission Color"].default_value = (*rgb(r["color"]), 1)
        bsdf.inputs["Emission Strength"].default_value = r["glow"]
    return mat


def spray_material(name, r):
    """A cut-out spray of small leaves, drawn here so it is entirely our own."""
    size = 256
    rnd = np.random.default_rng(r.get("seed", 1))
    yy, xx = np.mgrid[0:size, 0:size] / size - 0.5
    base = np.array(rgb(r["color"]))
    tip = np.array(rgb(r["tips"]))
    image = np.zeros((size, size, 4), dtype=np.float32)
    image[..., :3] = (base + tip) / 2
    for i in range(r.get("leaves", 60)):
        a = rnd.uniform(0, 2 * np.pi)
        d = 0.40 * np.sqrt(rnd.uniform(0, 1))
        turn = a + rnd.normal(0, 0.5)
        cx, cy = d * np.cos(a), d * np.sin(a)
        u = (xx - cx) * np.cos(turn) + (yy - cy) * np.sin(turn)
        v = -(xx - cx) * np.sin(turn) + (yy - cy) * np.cos(turn)
        long, wide = rnd.uniform(0.055, 0.09), rnd.uniform(0.018, 0.03)
        inside = np.abs(v) < wide * np.clip(1 - (u / long) ** 2, 0, 1)
        tone = base + (tip - base) * np.clip(d / 0.42 * 0.7 + rnd.uniform(-0.2, 0.35), 0, 1)
        image[inside, :3] = tone * (1 - 0.25 * (np.abs(v[inside]) < 0.003))[:, None]
        image[inside, 3] = 1
    srgb = np.where(image[..., :3] <= 0.0031308, image[..., :3] * 12.92, 1.055 * np.clip(image[..., :3], 0, 1) ** (1 / 2.4) - 0.055)
    image[..., :3] = srgb
    img = bpy.data.images.new(name, size, size, alpha=True)
    img.pixels.foreach_set(image.ravel())
    img.update()
    img.pack()
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n = Nodes(mat.node_tree)
    bsdf = next(x for x in mat.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    tex = n.new("ShaderNodeTexImage", image=img)
    n.set(bsdf.inputs["Base Color"], tex.outputs[0])
    n.set(bsdf.inputs["Alpha"], n.math("GREATER_THAN", tex.outputs[1], 0.5))
    mat.node_tree.nodes.active = None  # baking would otherwise paint over this picture
    tex.select = False
    bsdf.inputs["Roughness"].default_value = 0.85
    return mat


def pixels(image):
    data = np.empty(image.size[0] * image.size[1] * 4, dtype=np.float32)
    image.pixels.foreach_get(data)
    return data.reshape(-1, 4)


def bake(obj, mats, size, ao_samples, ao_distance, ao_in_color, color_only=False):
    """Returns the (color, normal, orm) images for an unwrapped object."""
    scene = bpy.context.scene
    world = bpy.data.worlds.new("bake")
    scene.world = world
    world.light_settings.distance = ao_distance
    images = {k: bpy.data.images.new(f"{obj.name}_{k}", *[size // 2 if k == "ao" else size] * 2, is_data=(k != "color")) for k in ("color", "normal", "orm", "ao") if not (color_only and k in ("normal", "orm"))}
    used = [m for m in obj.data.materials if m and "OUT" in m.node_tree.nodes]
    targets = [m.node_tree.nodes.new("ShaderNodeTexImage") for m in used]

    def run(kind, image, samples, source):
        for m, t in zip(used, targets):
            t.image = images[image]
            m.node_tree.nodes.active = t
            out = m.node_tree.nodes["OUT"]
            m.node_tree.links.new(m.node_tree.nodes[source].outputs[0], out.inputs[0])
        scene.cycles.samples = samples
        scene.render.bake.margin = max(4, size // 256)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.bake(type=kind)
        log("baked", image)

    run("EMIT", "color", 4, "BAKE_COLOR")
    if not color_only:
        run("EMIT", "orm", 1, "BAKE_ORM")
        run("NORMAL", "normal", 4, "SURFACE")
    run("AO", "ao", ao_samples, "SURFACE")

    ao = pixels(images["ao"])[:, 0].reshape(size // 2, size // 2)
    ao = np.repeat(np.repeat(ao, 2, 0), 2, 1)  # shading is soft, so it is baked at half size
    ao = ((ao + np.roll(ao, 1, 0)) / 2 + np.roll((ao + np.roll(ao, 1, 0)) / 2, 1, 1)) / 2
    ao = ao.ravel()
    color = pixels(images["color"])
    shade = 1 - ao_in_color * (1 - np.clip(ao, 0, 1) ** (1 / 1.6))
    # Cool the shaded corners a little, like morning shade.
    color[:, 0] *= shade
    color[:, 1] *= shade ** 0.96
    color[:, 2] *= shade ** 0.88
    color[:, 3] = 1
    images["color"].pixels.foreach_set(color.ravel())
    if color_only:
        images["color"].update()
        images["color"].pack()
        bpy.data.images.remove(images["ao"])
        return images["color"], None, None
    orm = pixels(images["orm"])
    orm[:, 0] = ao
    orm[:, 3] = 1
    images["orm"].pixels.foreach_set(orm.ravel())
    for k in ("color", "normal", "orm"):
        images[k].update()
        images[k].pack()
    return images["color"], images["normal"], images["orm"]


def baked_material(name, color, normal, orm):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n = Nodes(mat.node_tree)
    bsdf = next(x for x in mat.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    n.set(bsdf.inputs["Base Color"], n.new("ShaderNodeTexImage", image=color).outputs[0])
    if orm:
        parts = n.new("ShaderNodeSeparateColor", {0: n.new("ShaderNodeTexImage", image=orm).outputs[0]})
        n.set(bsdf.inputs["Roughness"], parts.outputs[1])
        n.set(bsdf.inputs["Metallic"], parts.outputs[2])
    if normal:
        n.set(bsdf.inputs["Normal"], n.new("ShaderNodeNormalMap", {"Color": n.new("ShaderNodeTexImage", image=normal).outputs[0]}).outputs[0])
    return mat


# ---------------------------------------------------------------- output


def export(name, objects, quality=88):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    path = os.path.join(MODELS, name + ".glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_image_format="WEBP", export_image_quality=quality, export_animations=False, export_apply=False)
    log("exported", name, f"{os.path.getsize(path) / 1e6:.2f} MB")


def morning_light(strength=4.0, mist=False):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("morning")
    world.use_nodes = True
    n = Nodes(world.node_tree)
    back = next(x for x in world.node_tree.nodes if x.type == "BACKGROUND")
    up = n.new("ShaderNodeSeparateXYZ", {0: n.new("ShaderNodeTexCoord").outputs["Generated"]}).outputs[2]
    n.set(back.inputs[0], n.mix(n.range(up, -0.05, 0.6), rgb("#f3dcc0"), rgb("#8fb3d6")))
    back.inputs[1].default_value = 0.9
    scene.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = strength
    sun.data.angle = math.radians(2.5)
    sun.data.color = rgb("#ffd6a0")
    sun.rotation_euler = (TO_BLENDER.to_3x3() @ Vector((-55, 40, 30))).to_track_quat("Z", "Y").to_euler()
    scene.collection.objects.link(sun)


def table(size=60, color="#8f9a72", y=0):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size)
    mesh = bpy.data.meshes.new("table")
    bm.to_mesh(mesh)
    mat = bpy.data.materials.new("table")
    mat.use_nodes = True
    next(x for x in mat.node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*rgb(color), 1)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("table", mesh)
    obj.location.z = y
    bpy.context.scene.collection.objects.link(obj)
    return obj


def picture(name, eye, look, width=1120, height=630, fov=40, samples=20):
    """Renders a preview from `eye` towards `look`, both in game axes."""
    scene = bpy.context.scene
    if FAST:
        width, height, samples = width * 2 // 3, height * 2 // 3, 12
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.angle = math.radians(fov)
    cam.data.clip_end = 2000
    a, b = TO_BLENDER @ Vector(eye), TO_BLENDER @ Vector(look)
    cam.location = a
    cam.rotation_euler = (b - a).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.image_settings.file_format = "JPEG"
    scene.render.filepath = os.path.join(PREVIEW, name + ".jpg")
    bpy.ops.render.render(write_still=True)
    log("rendered", name)


def layout():
    """Track and ground data written by tools/export-layout.mjs from the game's own code."""
    with open(os.path.join(ROOT, "blender", ".cache", "layout.json")) as f:
        return json.load(f)
