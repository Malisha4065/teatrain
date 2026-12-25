"""A sleeper with rail chairs, plus tiling stone and grass textures for the ground close to the line.

Output: public/models/sleeper.glb, public/textures/*.webp
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import FAST, Model, export, log, morning_light, picture, reset, rgb, table, ROOT  # noqa: E402

import bpy  # noqa: E402
import numpy as np  # noqa: E402

m = Model("sleeper", {
    "wood": dict(color="#6e4f39", kind="wood", grain="x", rough=0.85, wear=0.6, under="#a98a68"),
    "iron": dict(color="#5a5049", rough=0.6, metal=0.4, wear=0.5, under="#a3988a"),
})
m.part("sleeper")
m.box("wood", 2.5, 0.2, 0.44, 0, -0.28, 0, bevel=0.03)
for x in (-0.75, 0.75):
    m.box("iron", 0.36, 0.06, 0.26, x, -0.16, 0, bevel=0, taper=0.8)
    for s in (-1, 1):
        m.box("iron", 0.07, 0.08, 0.1, x + s * 0.11, -0.11, 0, bevel=0)

reset()
parts = m.finish(size=512, ao_samples=48, ao_distance=0.5, margin=0.01)


def tile_image(name, rgba, size, data=False):
    img = bpy.data.images.new(name, size, size, is_data=data)
    out = np.ones((size, size, 4), dtype=np.float32)
    out[..., :3] = np.clip(rgba, 0, 1)
    img.pixels.foreach_set(out.ravel())
    folder = os.path.join(ROOT, "public", "textures")
    os.makedirs(folder, exist_ok=True)
    img.filepath_raw = os.path.join(folder, name + ".webp")
    img.file_format = "WEBP"
    img.save(quality=90)
    log("texture", name, os.path.getsize(img.filepath_raw) // 1000, "kB")


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def normals(height, strength):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.stack([-dx, -dy, np.ones_like(height)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True) * 0.5 + 0.5


def cells(size, count, seed):
    """Tiling stones: distance to the nearest and second nearest center, and which is nearest."""
    rnd = np.random.default_rng(seed)
    side = int(count**0.5)
    gx, gy = np.meshgrid(np.arange(side), np.arange(side))
    pts = (np.stack([gx.ravel(), gy.ravel()], -1) + rnd.uniform(0.08, 0.92, (side * side, 2))) / side
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size
    first = np.full((size, size), 9.0, np.float32)
    second = first.copy()
    who = np.zeros((size, size), np.int32)
    for i, (px, py) in enumerate(pts):
        dx = np.abs(xx - px)
        dy = np.abs(yy - py)
        d = np.hypot(np.minimum(dx, 1 - dx), np.minimum(dy, 1 - dy)) * side
        closer = d < first
        second = np.where(closer, first, np.minimum(second, d))
        who = np.where(closer, i, who)
        first = np.where(closer, d, first)
    return first, second, who, rnd


SIZE = 256 if FAST else 512
near, far, who, rnd = cells(SIZE, 576, 5)
edge = np.clip((far - near) / 0.45, 0, 1)
stone = edge ** 0.6 * (0.75 + 0.25 * rnd.uniform(0, 1, who.max() + 1)[who])
tone = rnd.uniform(0.62, 1.12, who.max() + 1)[who]
warm = rnd.uniform(0, 1, who.max() + 1)[who][..., None]
base = np.array(rgb("#a99c8b")) * (1 - warm) + np.array(rgb("#8f8a86")) * warm
tile_image("ballast_color", srgb(base * (tone * (0.32 + 0.68 * edge**0.7))[..., None]), SIZE)
tile_image("ballast_normal", normals(stone, SIZE / 512 * 5.0), SIZE, data=True)

# Static grass: thousands of tiny fibers, as grey light and dark that the game mixes over ground colors.
rnd = np.random.default_rng(8)
field = np.full((SIZE, SIZE), 0.3, np.float32)
depth = np.zeros((SIZE, SIZE), np.float32)
for i in range(9000):
    x, y, a = rnd.uniform(0, SIZE), rnd.uniform(0, SIZE), rnd.normal(1.57, 0.9)
    long = rnd.uniform(7, 17) * SIZE / 512
    t = np.linspace(0, 1, 18)
    px = (x + np.cos(a) * long * t).astype(int) % SIZE
    py = (y + np.sin(a) * long * t).astype(int) % SIZE
    shade = rnd.uniform(0.35, 0.95)
    field[py, px] = shade * (0.55 + 0.45 * t)
    depth[py, px] = 0.2 + 0.8 * t * rnd.uniform(0.5, 1)
soft = (field + np.roll(field, 1, 1) + np.roll(field, 1, 0) + np.roll(field, (1, 1), (0, 1))) / 4
soft = soft / soft.mean() * 0.5
tile_image("grass_detail", np.repeat(soft[..., None], 3, -1), SIZE, data=True)
tile_image("grass_normal", normals(depth, 0.7), SIZE, data=True)

export("sleeper", parts.values())
table(y=-0.4)
morning_light()
picture("sleeper", (1.8, 1.5, 1.8), (0, -0.2, 0), fov=40, width=640, height=360)
