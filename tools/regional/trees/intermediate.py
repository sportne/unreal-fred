"""Bake original Fredericksburg summer trees into 14-triangle crossed cards.

Python 3.12, NumPy and Pillow. Read the two StreetScape transfers produced by
tools/phase4a/export.py and both mature trees produced by build.py. To match
the current local rollout, pass --mature Saved/regional-rollout/R5a/assets.
The only texture inputs are the project's procedural bark and sprays (3I).
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "Art/MarketSquare/3I"
TILE = 512
BAKE = TILE * 2
GUTTER = 12


def raster(model, basis, textures):
    """Orthographic z-buffer with original per-triangle UVs and leaf cutout."""
    points, faces, uv, slots = model
    projected = points @ basis.T
    low, high = projected[:, :2].min(0), projected[:, :2].max(0)
    p = (projected[:, :2] - low) / (high - low) * BAKE
    pixels = np.zeros((BAKE * BAKE, 4), np.uint8)
    depth = np.full(BAKE * BAKE, -np.inf)
    for start in range(0, len(faces), 384):
        tris = faces[start:start + 384]
        projected_tri = p[tris]
        x0, y0 = np.floor(projected_tri.min(1)).astype(int).T
        dx, dy = np.ceil(projected_tri.max(1)).astype(int).T - [x0, y0]
        sizes = dx * dy
        idx = np.repeat(np.arange(len(tris)), sizes)
        offset = np.arange(len(idx)) - (np.cumsum(sizes) - sizes)[idx]
        x = x0[idx] + offset % dx[idx]
        y = y0[idx] + offset // dx[idx]
        a, b, c = projected_tri.transpose(1, 2, 0)
        bx, by = b - a
        cx, cy = c - a
        det = bx * cy - by * cx
        rx, ry = x + .5 - a[0, idx], y + .5 - a[1, idx]
        with np.errstate(divide="ignore", invalid="ignore"):
            u = (rx * cy[idx] - ry * cx[idx]) / det[idx]
            v = (ry * bx[idx] - rx * by[idx]) / det[idx]
        inside = (u >= 0) & (v >= 0) & (u + v <= 1)
        idx = idx[inside]
        pix = y[inside] * BAKE + x[inside]
        weights = np.stack([1 - u[inside] - v[inside], u[inside], v[inside]], axis=1)
        verts = tris[idx]
        z = np.sum(weights * projected[verts, 2], axis=1)
        s, t = np.einsum("ij,ijk->ik", weights, uv[verts]).T
        leaf = slots[idx + start]
        tex = textures[leaf, (t*1024).astype(int) % 1024, (s*1024).astype(int) % 1024]
        valid = tex[:, 3] >= 85
        np.maximum.at(depth, pix[valid], z[valid])
        keep = valid & (depth[pix] == z)
        pixels[pix[keep]] = tex[keep]
    # Approximate ambient shadow by comparing depth to neighbouring samples
    # at two scales. Recessed sprays stay dark even under smooth card normals.
    alpha = np.isfinite(depth).reshape(BAKE, BAKE)
    z = np.where(alpha, depth.reshape(alpha.shape), projected[:, 2].min())
    z = (z - z.min()) / np.ptp(z)
    density = np.zeros_like(z)
    for r in (9, 37):
        smooth = np.asarray(Image.fromarray((z * 255).astype('uint8')).filter(ImageFilter.BoxBlur(r))) / 255
        density += np.clip((smooth - z) * 6 + .5, 0, 1) * .5
    # Elevation tones differentiate the lower scaffold and sunlit tips.
    h = z if basis[2, 2] else 1 - np.arange(BAKE)[:, None] / BAKE
    shade = (.59 + .45 * h) * (1.05 - .51 * density)
    rgba = pixels.reshape(BAKE, BAKE, 4)
    rgba[:, :, :3] = np.clip(rgba[:, :, :3] * shade[:, :, None], 0, 255)
    rgba[:, :, 3] = alpha * 255
    # Downsample premultiplied. Pad masked texels with matching colours for
    # block compression and mips, never with an opaque rectangular border.
    image = Image.fromarray(rgba).resize((TILE - 2 * GUTTER,) * 2, Image.Resampling.BOX)
    colour = Image.new("RGB", image.size, (61, 90, 40))
    for r in (12, 2):
        bleed = image.convert("RGBa").filter(ImageFilter.BoxBlur(r)).convert("RGBA")
        colour.paste(bleed, mask=bleed.getchannel("A").point(lambda a: 255 if a > 2 else 0))
    colour.paste(image, mask=image.getchannel("A").point(lambda a: 255 if a else 0))
    colour.putalpha(image.getchannel("A"))
    return colour, low, high


def bake(path, row, atlas, textures):
    mesh, = json.loads(path.read_bytes())["meshes"]
    assert mesh["materials"] == ["MSG_Bark", "MSG_Leaf"]
    points = np.array(mesh["vertices"]) * [100, -100, 100]
    model = points, np.array(mesh["faces"]), np.array(mesh["uv0"]), np.array(mesh["slots"])
    verts, uv, faces = [], [], []
    for col in range(4):
        cap = col == 3
        theta = np.pi * col / 3
        axis = np.array([np.cos(theta), np.sin(theta), 0])
        basis = np.eye(3) if cap else np.array([axis, [0, 0, -1], [-axis[1], axis[0], 0]])
        image, low, high = raster(model, basis, textures)
        atlas.paste(image, (col * TILE + GUTTER, row * TILE + GUTTER))
        # Three vertical planes meet at the stem. Bend the top card so its
        # border retreats into the crown when viewed obliquely.
        n = 2 if cap else 1
        for j in range(n + 1):
            for i in range(n + 1):
                fraction = np.array([i, j]) / n
                x, y = low + fraction * (high - low)
                z = points[:, 2].max() * (.96 if i == j == 1 else .65) if cap else 0.
                v = np.array([x, y, z]) @ basis
                verts.append(v.round(4).tolist())
                uv.append(((np.array([col, row]) + (GUTTER + fraction * (TILE - 2*GUTTER)) / TILE) / 4).tolist())
                if i and j:
                    d = len(verts) - 1
                    a, b, c = d - n - 2, d - n - 1, d - 1
                    # Fan all four top quads towards the central vertex.
                    faces.extend([[a, b, d], [a, d, c]] if i == j else [[a, b, c], [b, d, c]])
    assert len(verts) == len(uv) == 21 and len(faces) == 14
    print(path.stem, len(mesh["faces"]), "->", len(faces), flush=True)
    return mesh["name"], dict(verts=verts, uv=uv, faces=faces)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mature", type=Path, default=ROOT / "Saved/regional/trees")
    parser.add_argument("--out", type=Path, default=ROOT / "Saved/regional-rollout/R8a/art")
    args = parser.parse_args()
    textures = np.stack([np.asarray(Image.open(SOURCE / f"T_MSG_{t}.png").convert("RGBA"))
                         for t in ("Bark", "Sprays")])
    assert textures.shape == (2, 1024, 1024, 4)
    atlas = Image.new("RGBA", (4 * TILE,) * 2, (61, 90, 40, 0))
    models = {}
    for row, name in enumerate(("BroadTree", "StreetTree", "MatureShade", "TallWood")):
        folder = ROOT / "Saved/phase4a1/transfer" if row < 2 else args.mature
        key, data = bake(folder / f"{name}.json", row, atlas, textures)
        assert key == "SM_Fred_" + name
        models[key] = data
    args.out.mkdir(exist_ok=True, parents=True)
    atlas.save(args.out / "atlas.png")
    (args.out / "meshes.json").write_text(json.dumps(models, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
