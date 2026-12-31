"""Bake trial frames from the same four original transfers as intermediate.py.

Use Python 3.12, NumPy and Pillow. Only writes Saved/Canopy/Sprites.
"""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import intermediate as bake

OUT = bake.ROOT / "Saved/Canopy/Sprites"
TREE = ("BroadTree", "StreetTree", "MatureShade", "TallWood")
SIZE = 128
BAKE = SIZE * 4
BG = (61, 90, 40, 0)


def project(model, textures, az, pitch, center, extent):
    # U and V are image right and down. Facing a camera at local +Y gives
    # the same orientation as the first upright in the existing LOD0.
    u = np.array([np.cos(az), np.sin(az), 0.])
    horizon = np.array([-u[1], u[0], 0.])
    z = np.array([0., 0., 1.])
    v = horizon * np.sin(pitch) - z * np.cos(pitch)
    eye = horizon * np.cos(pitch) + z * np.sin(pitch)
    basis = np.array([u, v, eye])
    image, low, high = bake.raster(model, basis, textures)
    # Preserve the crown and trunk offsets in every view. The mesh always
    # pivots at (0,0,center), never the center of the individual frame.
    bounds = (([low, high] - (basis @ [0., 0., center])[:2]) / extent * .5 + .5) * BAKE
    a, b = np.round(bounds).astype(int)
    assert min(a) >= 12 and max(b) <= BAKE-12, (a, b)
    frame = Image.new("RGBA", (BAKE, BAKE), BG)
    frame.paste(image.resize(tuple(b - a), Image.Resampling.BILINEAR), tuple(a))
    frame = frame.resize((SIZE, SIZE), Image.Resampling.BOX)
    # A single silhouette has fewer overlapping sprays than crossed cards.
    # Reinforce subpixel stems and leaf edges before mip generation.
    alpha = frame.getchannel("A")
    frame.putalpha(Image.blend(alpha, alpha.filter(ImageFilter.MaxFilter(3)), .32))
    bleed = frame.convert("RGBa").filter(ImageFilter.BoxBlur(5)).convert("RGBA")
    rgb = Image.new("RGB", frame.size, BG[:3])
    rgb.paste(bleed, mask=bleed.getchannel("A").point(lambda a: 255 if a > 2 else 0))
    rgb.paste(frame, mask=alpha.point(lambda a: 255 if a else 0))
    rgb.putalpha(frame.getchannel("A"))
    return rgb


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    # Use the original rasterizer with a smaller buffer for distant views.
    bake.BAKE = BAKE
    bake.TILE = BAKE + 2*bake.GUTTER
    textures = [bake.SOURCE / f"T_MSG_{t}.png" for t in ("Bark", "Sprays")]
    inputs = list(textures)
    textures = np.stack([np.asarray(Image.open(p).convert("RGBA")) for p in textures])
    atlas = Image.new("RGBA", (8*SIZE, 16*SIZE), BG)
    shapes = {}
    for row, name in enumerate(TREE):
        folder = "Saved/phase4a1/transfer" if row < 2 else "Saved/regional-rollout/R5a/assets"
        path = bake.ROOT / folder / (name + ".json")
        inputs.append(path)
        mesh, = json.loads(path.read_bytes())["meshes"]
        assert mesh["materials"] == ["MSG_Bark", "MSG_Leaf"] and mesh["name"] == "SM_Fred_" + name
        points = np.array(mesh["vertices"]) * [100, -100, 100]
        model = points, np.array(mesh["faces"]), np.array(mesh["uv0"]), np.array(mesh["slots"])
        height = points[:, 2].max()
        center = .55 * height
        radius = np.linalg.norm(points[:, :2], axis=1).max()
        extent = np.array([1.14 * radius, .64 * height])
        shapes[name] = [center, *extent]
        for j in range(4):
            print(name, j*30, flush=True)
            for i in range(8):
                frame = project(model, textures, np.pi*i/4, np.pi*j/6, center, extent)
                atlas.paste(frame, (SIZE*i, SIZE*(4*row + j)))
    atlas.save(OUT / "T_CanopyViews.png")
    report = dict(shapes=shapes, atlas=digest(OUT / "T_CanopyViews.png"),
                  inputs={p.relative_to(bake.ROOT).as_posix():digest(p) for p in inputs})
    (OUT / "sprites.json").write_text(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
