"""Simple versions of the buildings and landmarks for when they are far away.

Run this after any of those models change. The simple shapes use the same textures as the
detailed ones, so only shapes are saved here.

Output: public/models/far.glb with a part NAME_far for each model
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import MODELS, log, reset  # noqa: E402

import bpy  # noqa: E402

KEEP = {  # share of the triangles that stay
    "estate": {"platform": 0.2, "factory": 0.22, "house": 0.3},
    "town": {"town": 0.2, "townhall": 0.28},
    "halts": {"village": 0.2, "waterfall": 0.22},
    "houses": {"cottage_blue": 0.3, "cottage_cream": 0.3, "townhouse": 0.26, "shop": 0.26, "bungalow": 0.26},
    "landmarks": {"bridge": 0.25, "tunnel": 0.25},
    "falls": {"cliff": 0.3},
}
reset()
made = []
for model, parts in KEEP.items():
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, model + ".glb"), merge_vertices=True)
    for obj in set(bpy.data.objects) - before:
        name = obj.name.split(".")[0]
        if name not in parts:
            bpy.data.objects.remove(obj)
            continue
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        was = len(obj.data.polygons)
        less = obj.modifiers.new("less", "DECIMATE")
        less.ratio = parts[name]
        bpy.ops.object.modifier_apply(modifier="less")
        obj.name = obj.data.name = name + "_far"
        log(name, was, "to", len(obj.data.polygons))
        made.append(obj)
bpy.ops.object.select_all(action="DESELECT")
for obj in made:
    obj.select_set(True)
path = os.path.join(MODELS, "far.glb")
bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_materials="NONE", export_animations=False)
log("exported far", f"{os.path.getsize(path) / 1e6:.2f} MB")
