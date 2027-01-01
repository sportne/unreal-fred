"""Dry Caroline common brick, jointed walks and formed concrete, R19 study only.

Rebuild R16 in memory from the project's 3B and 3M4 PNGs. Keep the original
joint locations, UV periods and linear palette means. All new wear, finish
and relief are artistic estimates. Dimensions and height offsets are in mm.
Use --first to reproduce the first concrete comparison with longer strokes.
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "Saved/R19/finishes"
KEYS = ("BrickField", "Slab", "Formed")
sys.path.insert(0, str(HERE.parent / "r16"))
try:
    import surface_plan as plan
finally:
    sys.path.pop(0)


def filename(name, first=False):
    if not first and not name.startswith("BrickField_"):
        name = name.replace("_", "Soft_")
    return OUT / ("T_R19_" + name + ".png")


def manifest(first=False):
    sources = [p for key in KEYS for p in plan.inputs(key)]
    sources += [HERE / "finishes.py", HERE.parent / "r16/surface.py",
                HERE.parent / "r16/surface_plan.py", ROOT / "tools/phase3l/surfaces.py"]
    return dict(first=first, sources={p.relative_to(ROOT).as_posix(): plan.digest(p) for p in sources},
                textures={name: plan.digest(filename(name, first)) for key in KEYS
                          for name in (key + "_C", key + "_N")})


def brick(np, s, g, rgb):
    # 3B's warm sand mortar has G/R ~0.76, against 0.32–0.39 for clay.
    # Recover the warped joint coverage from hue so it follows every chip.
    joint = np.clip((rgb[:, :, 1] / rgb[:, :, 0] - .38) / .36, 0, 1)
    # 12 stretchers by 36 courses. Restrict kiln variation to the fired
    # face, leaving the staggered edges and the joint tones continuous.
    z = (1 - s.V) * g.h
    row = (z // 68).astype(int)
    x = s.U * g.w + 105 * (row % 2)
    col = (x // 211).astype(int) % 12
    firing = g.rng.uniform(-1, 1, (36, 12)).astype("f")[row, col]
    edge = np.minimum(34 - abs(z % 68 - 34), 105.5 - abs(x % 211 - 105.5))
    face = s.smooth((edge - 3) / 8) * (1 - joint)
    sand = g(5)
    crease = g(34, 9, dy=3 * g(20))
    salt = s.smooth((g(56, 26) + .3 * crease - .37) * 2)
    clay = .136 * firing + .115 * crease + .095 * salt
    # Lighten the lime bedding through shade. The whole tile is rebalanced
    # in linear light to keep the far wall the same color.
    tone = face * clay + joint * (.31 + .135 * sand)
    dry = face * (.057 * firing + .075 * crease) + .04 * joint * sand
    height = face * (.44 * firing + .32 * crease + .19 * salt) + joint * .24 * sand
    return tone, dry, height


def concrete(np, s, g, key, rgb, first):
    # Swept along V, interrupted where the aggregate shows through. Leave
    # formed ramps seamless. Slab offsets match phase3m/concrete.panels.
    sand = g(8)
    if first:
        drag = g(13, 283, dx=6 * g(59, 380))
        float_pass = g(118, 264, 22 * g(64, 120), 44 * g(115))
    else:
        drag = g(11, 68, dx=5 * g(37, 62))
        float_pass = g(103, 114, 21 * g(55), 23 * g(51))
    stone = s.smooth((g(16, 13) + .42 * sand + .45 * float_pass - .62) * 3.3)
    panel, swept = 0., 1.
    if key == "Slab":
        y = s.V * g.h
        row = (y // 1750).astype(int)
        x = (s.U * g.w - 310 - row * 390) % g.w
        distance = np.minimum(abs((x + 750) % 1500 - 750), abs((y + 875) % 1750 - 875))
        swept = s.smooth((distance - 12) / 27)
        panel = np.array([[.033, -.055, .019], [-.032, .047, -.012]], "f")[row, (x // 1500).astype(int)]
    drag *= swept * (.75 + .25 * float_pass) * (1 - stone)
    if not first:
        # The first walk and ramp looked striped in oblique light. Keep the
        # shorter broom strokes mostly in relief. Ease the R16 dark pores
        # on the slab faces only, preserving the recesses along each cut.
        pores = s.smooth((.41 - rgb[:, :, 0]) / .19)
        tone = swept * (.70 * panel + .052 * float_pass + .16 * pores
                        + .048 * sand - .088 * stone) + .023 * drag
        dry = .031 * drag + swept * (.055 * float_pass + .042 * sand - .067 * stone)
        height = .14 * drag + swept * (.26 * float_pass + .09 * sand + .15 * stone)
        return tone, dry, height
    tone = swept * (panel + .09 * float_pass - .23 * stone) + .129 * drag
    dry = .074 * drag + swept * (.067 * float_pass - .10 * stone)
    height = .37 * drag + swept * (.31 * float_pass + .24 * stone)
    return tone, dry, height


def revise(np, s, key, first):
    tile = plan.TILES[key]
    color, normal = s.finish(key)
    rgb = ((color[:, :, :3] + .055) / 1.055) ** 2.4
    g = s.Grain(tile._replace(seed=tile.seed + 300))
    tone, dry, height = (brick(np, s, g, rgb) if key == "BrickField"
                         else concrete(np, s, g, key, rgb, first))
    new = rgb * (1 + tone[:, :, None])
    new *= rgb.mean((0, 1), dtype=float) / new.mean((0, 1), dtype=float)
    encoded = 1.055 * new ** (1 / 2.4) - .055
    rough = np.clip(color[:, :, 3] * tile.gain + dry - dry.mean(), .52, .985)
    # Preserve the original relief by adding slopes in tangent space.
    n = 2 * normal - 1
    du, dv = s.slopes(height, tile)
    n[:, :, 0] += du * n[:, :, 2]
    n[:, :, 1] += dv * n[:, :, 2]
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return np.dstack((encoded, rough / tile.gain)), .5 + .5 * n


def generate(first=False):
    sys.path.append(str(ROOT / "Saved/regional-rollout/R9/sites/lib"))
    import numpy as np
    from PIL import Image
    sys.path.insert(0, str(HERE.parent / "r16"))
    try:
        import surface
    finally:
        sys.path.pop(0)
    assert __debug__ and OUT.resolve() == OUT
    OUT.mkdir(parents=True, exist_ok=True)
    for key in KEYS:
        for suffix, data in zip(("_C", "_N"), revise(np, surface, key, first)):
            assert np.isfinite(data).all() and data.min() >= 0 and data.max() <= 1, (key, data.min(), data.max())
            Image.fromarray(np.rint(data * 255).astype("uint8")).save(filename(key + suffix, first))
    (OUT / "manifest.json").write_text(json.dumps(manifest(first), indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--first"]):
        raise SystemExit("Usage: python -B finishes.py [--first]")
    generate(sys.argv[1:] == ["--first"])
