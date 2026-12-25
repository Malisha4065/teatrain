"""Checks that Blender can model, render and export .glb in background mode.
Run: flatpak run org.blender.Blender --background --factory-startup --python blender/check_blender.py -- OUTPUT_DIR
"""
import sys, os, bpy
out = sys.argv[sys.argv.index("--") + 1]
os.makedirs(out, exist_ok=True)
print("BLENDER", bpy.app.version_string)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 8
scene.render.resolution_x = scene.render.resolution_y = 128
scene.render.filepath = os.path.join(out, "check.png")
bpy.ops.render.render(write_still=True)
bpy.ops.export_scene.gltf(filepath=os.path.join(out, "check.glb"), export_format="GLB")
prefs = bpy.context.preferences.addons["cycles"].preferences
for kind in ("CUDA", "OPTIX", "HIP", "ONEAPI"):
    try:
        prefs.compute_device_type = kind
        prefs.get_devices()
        print("GPU", kind, [d.name for d in prefs.devices if d.type == kind])
    except Exception as e:
        print("GPU", kind, "unavailable")
print("CHECK_OK")
