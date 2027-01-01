"""Bake continuous, world-projected flow and depth estimates for R18."""

from hashlib import sha256
import json
import sys

from water_plan import ROOT, OUT, SIZES, FRAMES, source

sys.path[:0] = [
    str(ROOT / x)
    for x in ("Saved/regional-rollout/R9/sites/lib", "tools/regional/r16", "tools/regional/r18/canal")
]
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import river
import canal

# Visual centreline estimates from the twelve water batches. East, south.
# The upper split follows the southern arm, with a second guide for the fork.
STEM = [
    (-4900, -2420),
    (-4460, -2480),
    (-4250, -2470),
    (-3920, -2570),
    (-3610, -2535),
    (-3380, -2460),
    (-2790, -2140),
    (-2570, -2050),
    (-2410, -1950),
    (-2200, -1650),
    (-2020, -1495),
    (-1850, -1455),
    (-1740, -1470),
    (-1640, -1570),
    (-1520, -1810),
    (-1360, -1945),
    (-1210, -1950),
    (-1050, -1870),
    (-920, -1805),
    (-770, -1750),
    (-620, -1700),
    (-480, -1595),
    (-365, -1380),
    (-325, -1180),
    (-284, -920),
    (-223, -760),
    (-80, -600),
    (113, -360),
    (205, -190),
    (264, 0),
    (404, 265),
    (546, 630),
    (676, 985),
    (885, 1630),
    (1100, 2050),
    (1230, 2240),
    (1400, 2345),
    (1610, 2320),
    (1750, 2330),
    (1860, 2440),
    (1960, 2670),
    (2030, 3170),
    (2150, 3450),
    (2350, 3670),
    (2510, 3740),
    (2730, 3740),
    (2900, 3870),
    (3100, 4050),
    (3200, 4260),
    (3270, 4500),
]
FORK = [
    (-2540, -2070),
    (-2240, -2020),
    (-1890, -2160),
    (-1780, -2100),
    (-1650, -1900),
    (-1520, -1850),
    (-1360, -1945),
]


def atlas(name, es):
    (a, b), offset, extent = FRAMES[name]
    return (es @ np.array([[a, -b], [b, a]]) + offset) * SIZES[name] / extent


def read(folder, match):
    d = ROOT / "Saved" / folder
    for key, row in json.loads((d / "index.json").read_bytes()).items():
        if not match(key):
            continue
        raw = (d / row["file"]).read_bytes()
        if "sha" in row:
            assert sha256(raw).hexdigest() == row["sha"]
        t = np.frombuffer(raw, "<f8").reshape(-1, 3, 3) * [1, -1, 1]
        assert len(t) == row.get("triangles", len(t)) and np.isfinite(t).all()
        yield key, t, row


def direction(name, paths, radius):
    """Blend segment tangents in a coarse spatial grid, then interpolate."""
    size = SIZES[name]
    step = 8 if name == "RiverFlow" else 4
    w, h = (k // step for k in size)
    y, x = np.mgrid[:h, :w] + 0.5
    field = np.zeros((h, w, 2))
    for path in paths:
        for a, b in zip(path[:-1], path[1:]):
            d = b - a
            n = int(np.ceil(np.linalg.norm(d) / radius * 3))
            for i, j in atlas(name, a + ((np.arange(n) + 0.5) / n)[:, None] * d) / step:
                fall = radius / step * SIZES[name][0] / FRAMES[name][2][0]
                s = np.s_[
                    max(0, int(j - 4 * fall)) : int(j + 4 * fall + 1),
                    max(0, int(i - 4 * fall)) : int(i + 4 * fall + 1),
                ]
                dist2 = (x[s] - i) ** 2 + (y[s] - j) ** 2
                field[s] += np.exp(-0.5 * dist2 / fall**2)[..., None] * (d / n)
    field /= np.maximum(1.0e-6, np.linalg.norm(field, axis=-1, keepdims=True))
    return [
        Image.fromarray(np.uint8(np.rint(128 + c * 126))).resize(size, Image.Resampling.BICUBIC)
        for c in np.moveaxis(field, -1, 0)
    ]


def raster(name, tris):
    """Evaluate triangle heights at texel centres, in bounded batches."""
    w, h = SIZES[name]
    z = np.full((h, w), np.nan, dtype=np.float32)
    xy = atlas(name, tris[:, :, :2])
    assert (xy > 4).all() and (xy < np.array([w, h]) - 4).all()
    for i in range(0, len(xy), 4096):
        tri = xy[i : i + 4096]
        low = np.ceil(tri.min(1) - 0.5).astype(int)
        width = np.floor(tri.max(1) + 0.5).astype(int) - low
        area = width.prod(1)
        k = np.repeat(np.arange(len(tri)), area)
        local = np.arange(len(k)) - (area.cumsum() - area)[k]
        y, x = divmod(local, width[k, 0])
        x += low[k, 0]
        y += low[k, 1]
        a, b, c = tri[k].transpose(1, 0, 2)

        def det(u, v):
            return u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]

        p = np.column_stack([x, y]) + 0.5 - a
        denom = det(b - a, c - a)
        denom[abs(denom) < 1.0e-10] = np.nan
        u, v = det(p, c - a) / denom, det(b - a, p) / denom
        mask = (u >= -1.0e-6) & (v >= -1.0e-6) & (u + v <= 1.000001)
        za, zb, zc = tris[i + k, :, 2].T
        np.fmax.at(z, (y[mask], x[mask]), (za + (zb - za) * u + (zc - za) * v)[mask])
    return z


def blurred(mask, radius):
    return Image.fromarray(np.uint8(np.rint(mask * 255))).filter(ImageFilter.GaussianBlur(radius))


def river_field():
    name = "RiverFlow"
    edited = dict(
        (k, t) for k, t, _ in read("R18River/geo", lambda k: k.endswith("_pass") or "_riverbed_" in k)
    )
    water = []
    for batch, pivot in river.geometry():
        key = batch["name"]
        t = (np.asarray(batch["vertices"]) + pivot)[np.asarray(batch["faces"])] * [1, -1, 1]
        if key in edited:
            assert np.allclose(edited[key][:, :, :2].min((0, 1)), t[:, :, :2].min((0, 1)), atol=0.01)
        water.append(edited.get(key, t))
    assert len(water) == 12 and len(edited) == 10
    level = raster(name, np.concatenate(water))
    ground = raster(name, np.concatenate([t for k, t in edited.items() if "_riverbed_" in k]))
    covered = np.isfinite(level)
    wet = covered & ~(ground >= level)
    fitted = covered & np.isfinite(ground)
    # Beyond the graded tiles the width of the wet neighbourhood estimates
    # shallows. Use a short blend on tile boundaries to avoid a colour seam.
    fallback = np.clip((np.asarray(blurred(wet, 4.5), float) / 255 - 0.5) * 2.0, 0.0, 1.0)
    depth = np.nan_to_num(np.clip((level - ground) / 2.5, 0.0, 1.0))
    blend = np.asarray(blurred(fitted, 3.0), float) / 255
    # Ignore true shorelines when finding the end of the fitted region.
    blend /= np.maximum(0.001, np.asarray(blurred(covered, 3.0), float) / 255)
    blend = np.clip((blend - 0.55) / 0.45, 0.0, 1.0)
    depth = np.where(fitted, depth * blend + fallback * (1 - blend), fallback)
    print("Water, fitted, visible texels", covered.sum(), fitted.sum(), wet.sum())
    assert 150000 < covered.sum() < 180000 and 66000 < fitted.sum() < 72000
    flow = direction(name, [np.array(STEM), np.array(FORK)], 108.0)
    return Image.merge("RGBA", (*flow, blurred(depth, 0.7), blurred(wet, 1.4)))


def canal_field():
    name = "CanalFlow"
    pools = []
    for _, t, row in read("R18Canal/geo", lambda k: "Pool" in k):
        material, count = row["slots"][0]
        assert material == "CanalWater" and count <= len(t)
        pools.append(t[:count])
    assert len(pools) == 2
    water = raster(name, np.concatenate(pools))
    # Existing ground can remain above the designed water at the margins.
    mask = np.isfinite(water)
    (a, b), offset, extent = FRAMES[name]
    xy = (np.argwhere(mask)[:, ::-1] + 0.5) * extent / SIZES[name] - offset
    ground = canal.Grade.existing()(xy @ np.array([[a, -b], [-b, -a]]) / (a * a + b * b))
    depth = np.zeros_like(water)
    depth[mask] = np.clip(np.nan_to_num(water[mask] - ground) / 1.4, 0.0, 1.0)
    center = np.asarray(canal.CONTROLS)[:, 1:3] * [1, -1]
    flow = direction(name, [center], 24.0)
    print("Canal, visible texels", mask.sum(), (depth > 0).sum())
    return Image.merge("RGBA", (*flow, blurred(depth, 1.1), blurred(depth > 0.01, 1.5)))


def contacts():
    """Intersect each ledge flank and crown with the local water height."""
    key = "SM_WP_C320_water_pass"
    ((_, t, row),) = read("R18River/extra", lambda k: k == key)
    ((_, surface, _),) = read("R18River/geo", lambda k: k == key)
    start, parts = 0, []
    for material, count in row["slots"]:
        if material.endswith(("_Waterline", "_Ballast", "_Joint", "_Asphalt")):
            parts.append(t[start : start + count])
        start += count
    rocks = np.concatenate(parts)
    xy = rocks[:, :, :2]
    h = rocks[:, :, 2] - canal.Grade(surface)(xy)
    assert np.isfinite(h).all()
    i, j = np.where((h > 0) != (np.roll(h, -1, axis=1) > 0))
    k = (j + 1) % 3
    fraction = h[i, j] / (h[i, j] - h[i, k])
    return (xy[i, j] + fraction[:, None] * (xy[i, k] - xy[i, j])).reshape(-1, 2, 2)


def ledges():
    """Broken contact lines and short wisps along the local current."""
    name = "Ledges"
    size = SIZES[name]
    rng = np.random.default_rng(18041)
    mask = Image.new("L", tuple(3 * i for i in size))
    draw = ImageDraw.Draw(mask)
    arcs = contacts()
    for a, b in arcs:
        if rng.random() > np.linalg.norm(b - a) * 0.95:
            continue
        direction = np.array([1.0, rng.uniform(0.27, 0.55)])
        side = np.array([-direction[1], 1.0])
        u = np.linspace(0.0, 1.0, 10)[:, None]
        # Keep the wake close to its ledge even at the outer fragments.
        stroke = (a + b) * 0.5 + u * rng.uniform(1.1, 2.55) * direction
        stroke += (0.085 * np.sin(7 * u) + rng.uniform(-0.25, 0.25) * u) * side
        pixels = atlas(name, stroke) * 3
        for i in range(9):
            draw.line(pixels[i : i + 2].flatten().tolist(), fill=218 - i * 16, width=5 - i // 2)
    for segment in atlas(name, arcs) * 3:
        draw.line(segment.flatten().tolist(), fill=255, width=10)

    # Vary the line along each flank to leave short quiet gaps.
    def noise(n):
        field = rng.random((n, n), dtype="float32")
        return np.asarray(Image.fromarray(field).resize(size, Image.Resampling.BICUBIC))

    broken = np.clip(noise(304) * 1.3 + noise(768) * 0.65 - 0.23, 0.0, 1.0)
    wake = np.asarray(mask.resize(size, Image.Resampling.BOX)) * broken
    assert wake.max() > 240 and not wake[[0, -1]].any() and not wake[:, [0, -1]].any()
    m = Image.fromarray(np.uint8(wake))
    return Image.merge("RGB", (m, m, m))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for key, build in (("RiverFlow", river_field), ("CanalFlow", canal_field), ("Ledges", ledges)):
        image = build()
        assert image.size == SIZES[key]
        image.save(source(key))
        print(key, sha256(source(key).read_bytes()).hexdigest())
