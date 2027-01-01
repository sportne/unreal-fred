"""Original R19A paint finishes for the isolated study. Run offline with Python -B.

Use the 3L finish master unchanged. Its texture is sRGB times twice the linear
tint, with linear alpha times twice the original roughness. Wood uses a half
grey tint so its existing RGB swatches can carry their own color. Dimensions,
grain, wear and sheen are art estimates, not measurements of local buildings.
"""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "Saved/R19/walls"
WOOD = ("white", "cream", "mist", "sage", "navy", "taupe")
NAMES = ("Paint_C", "Paint_N", *WOOD)
SOFT = {"SoftCream_C": .8, "SoftTint_C": 2 / 3}


def source(key):
    folder = "ElmPilot" if key == "sage" else "GermaniaPilot"
    return ROOT / "Art/World" / folder / (key + ".png")


def filename(key):
    return OUT / ("T_R19_" + key + ".png")


def manifest(soft=False):
    def digest(path):
        return sha256(path.read_bytes()).hexdigest()

    if soft:
        return dict(sources={k: digest(filename(k)) for k in ("Paint_C", "Paint_N")},
                    textures={k: digest(filename(k)) for k in SOFT})
    return dict(sources={k: digest(source(k)) for k in (*WOOD, "siding_N")},
                textures={k: digest(filename(k)) for k in NAMES})


def paint(np, shared):
    """1.60 m UV0 repeat from blocks/buildings.add, including the reveals."""
    rng = np.random.default_rng(19031)
    field, ramp = shared["field"], shared["ramp"]
    u, v = shared["U"], shared["V"]
    assert shared["SIZE"] == 1024

    def grain(mm, warp=0):
        return field(rng, round(1600 / mm), u=u + warp / 1600, v=v - .63 * warp / 1600)

    # Thin, overlapping passes of the float. Keep the larger patches quiet
    # on long elevations, with most of the contrast in the mineral grain.
    tooth = grain(2.8)
    sand = grain(6, 1.4 * tooth)
    fines = grain(17, 3 * sand)
    coat = grain(91, 13 * fines + 14 * grain(54))
    sweep = grain(226, 33 * coat)
    pit = ramp((.72 * sand + .49 * tooth + .34 * fines - .58) * 3.4)
    tone = .034 * sweep + .062 * coat + .081 * fines + .073 * sand + .049 * tooth - .19 * pit
    dry = .057 * coat - .038 * sweep + .059 * fines + .054 * sand + .092 * pit
    height = .49 * coat + .32 * fines + .19 * sand + .11 * tooth - .34 * pit  # mm
    # DirectX tangent normals. UV0 V increases down the wall.
    dx, dy = [(np.roll(height, 1, i) - np.roll(height, -1, i)) * (1024 / 3200)
              for i in (1, 0)]
    normal = np.dstack((dx, dy, np.ones_like(dx)))
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    neutral = .5 * (1 + tone - tone.mean())
    channel = 1.055 * neutral ** (1 / 2.4) - .055
    rough = np.clip(.87 + dry - dry.mean(), .62, .985)
    return np.dstack((channel, channel, channel, rough / 1.74)), .5 + .5 * normal


def siding(np, shared):
    """Twelve 160 mm laps, 2.40 × 1.92 m. Leave Germania/siding_N in place."""
    rng = np.random.default_rng(19032)
    field = shared["field"]
    # Match phase4b/residential/finishes.py's sample phase at row zero.
    t = np.arange(512, dtype="f") / 512
    u, v = t[None, :], t[:, None]
    row = v * 12
    board = rng.uniform(-1, 1, 12).astype("f")[row.astype(int)]
    lip = np.exp(-19 * (row % 1))
    bend = .0035 * field(rng, 5, 17, u, v) + .001 * field(rng, 11, 41, u, v)
    brush = field(rng, 11, 235, u, v + bend)
    streak = field(rng, 7, 74, u, v + bend)
    polish = field(rng, 4, 26, u, v)
    dry = .107 * board + .125 * polish + .092 * streak + .063 * brush + .14 * lip
    # A little gloss along the brush lines breaks up the reflected sky.
    rough = np.clip(.84 + dry - dry.mean(), .49, .985)
    tone = (.053 * streak + .039 * brush + .026 * polish) * (1 - lip)
    return tone, rough / 1.68


def generate(soft=False):
    sys.path.append(str(ROOT / "Saved/regional-rollout/R9/sites/lib"))
    import numpy as np
    from PIL import Image

    assert OUT.resolve() == OUT
    OUT.mkdir(parents=True, exist_ok=True)
    shared = runpy.run_path(str(ROOT / "tools/phase3l/surfaces.py"))

    def write(key, tile):
        assert np.isfinite(tile).all() and tile.min() >= 0 and tile.max() <= 1
        Image.fromarray(np.rint(255 * tile).astype("uint8")).save(filename(key))

    color, normal = paint(np, shared)
    if soft:
        # Second comparison after the full pass. Attenuate linear variation
        # about neutral. Keep the first pass's relief and alpha unchanged.
        assert manifest() == json.loads((OUT / "manifest.json").read_bytes())
        linear = ((color[:, :, 0] + .055) / 1.055) ** 2.4
        for key, gain in SOFT.items():
            level = .5 + gain * (linear - .5)
            color[:, :, :3] = (1.055 * level ** (1 / 2.4) - .055)[:, :, None]
            write(key, color)
        (OUT / "soft_manifest.json").write_text(json.dumps(manifest(True), indent=2) + "\n")
        return
    write("Paint_C", color)
    write("Paint_N", normal)
    tone, alpha = siding(np, shared)
    for key in WOOD:
        rgb = np.asarray(Image.open(source(key)), dtype="f") / 255
        assert rgb.shape == (512, 512, 3)
        # Retain the original lap shadow and each swatch's linear mean.
        linear = ((rgb + .055) / 1.055) ** 2.4
        updated = linear * (1 + tone[:, :, None])
        updated *= linear.mean((0, 1), dtype=float) / updated.mean((0, 1), dtype=float)
        encoded = 1.055 * updated ** (1 / 2.4) - .055
        write(key, np.dstack((encoded, alpha)))
    (OUT / "manifest.json").write_text(json.dumps(manifest(), indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--soft"]):
        raise SystemExit("Usage: python -B walls.py [--soft]")
    generate(sys.argv[1:] == ["--soft"])
