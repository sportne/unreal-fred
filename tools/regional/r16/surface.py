"""Build R16 walking-scale surface maps offline. Inputs are original project textures.

Run with NumPy and Pillow. Keep the authored pattern, palette, UVs and tangent
orientation. All added noise wraps. Distances and added heights use millimetres.
"""
import json
import runpy

import numpy as np
from PIL import Image

from surface_plan import OUT, ROOT, SIZE, TILES, filename, inputs, manifest, textures

# The original street generator's cubic, periodic noise on texel centers.
_SHARED = runpy.run_path(str(ROOT / "tools/phase3l/surfaces.py"))
assert _SHARED["SIZE"] == SIZE
field, smooth, U, V = (_SHARED[k] for k in ("field", "ramp", "U", "V"))


class Grain:
    """Noise periods in the surface's physical coordinates, with optional domain warp."""

    def __init__(self, tile):
        self.rng = np.random.default_rng(tile.seed)
        self.w, self.h = tile.width, tile.height

    def __call__(self, x, y=None, dx=0., dy=0.):
        nx = min(SIZE, round(self.w / x))
        ny = min(SIZE, round(self.h / (y or x)))
        return field(self.rng, nx, ny, U + dx / self.w, V + dy / self.h)


def read(key):
    color, normal = (np.array(Image.open(path), dtype=np.float32) / 255 for path in inputs(key))
    assert color.shape == (SIZE, SIZE, 4) and normal.shape == (SIZE, SIZE, 3)
    rgb = color[:, :, :3]
    linear = np.where(rgb > .04045, ((rgb + .055) / 1.055) ** 2.4, rgb / 12.92)
    return linear, color[:, :, 3] * TILES[key].gain, normal * 2 - 1


def slopes(height, tile):
    return [(np.roll(height, 1, axis) - np.roll(height, -1, axis)) * (SIZE / (2 * span))
            for axis, span in ((1, tile.width), (0, tile.height))]


def relief(tile, dx, dy):
    """Local millimetres above the surrounding surface, inferred from the existing normals.

    Invert the wrapped central differences used by 3B/3D/3H/3L/3M. Suppress
    undetermined DC and Nyquist modes and long-wave drift from 8-bit decoding.
    This lets abrasion follow the actual joint profiles, including hand-laid
    and warped courses. Only use this field as a mask, keep the old normals.
    """
    u = np.fft.rfftfreq(SIZE)[None, :] * (2 * np.pi)
    v = np.fft.fftfreq(SIZE)[:, None] * (2 * np.pi)
    fx, fy = SIZE / tile.width, SIZE / tile.height
    sx, sy = np.sin(u) * fx, np.sin(v) * fy
    q = (u * fx) ** 2 + (v * fy) ** 2
    band = np.exp(-.5 * 1.8**2 * q) - np.exp(-.5 * 25**2 * q)
    height = 1j * (sx * np.fft.rfft2(dx) + sy * np.fft.rfft2(dy))
    return np.fft.irfft2(height * band / (sx*sx + sy*sy + .0001)).astype("f")


def asphalt(g):
    """Oxidation on a worn binder, fractured aggregate clusters and shallow pits."""
    warp = 23 * g(96) + 6 * g(29)
    wash = g(381, 274, warp, 28 * g(141))
    wear = g(144, 178, 1.5 * warp, 22 * g(71))
    grit = g(10)
    bed = g(42, 52, 5 * grit, 8 * g(23))
    chip = g(17, 14, 3 * grit, 2 * g(6))
    # A packed network of mineral fragments in softer binder. Keep the dark
    # breaks short and variably wide so no repeating crack cuts across a lane.
    shoulder = smooth((chip + .30 * grit + .17 * bed - .08) * 2.5)
    gap = smooth((-chip - .38 * grit - .36 * bed - .48) * 3.4)
    pitted = smooth((.42 * wear - .61 * bed - .59 * chip - .22) * 1.6)
    polish = shoulder * (.58 - .31 * wear - .16 * wash)
    # Keep the broad wash quieter than the chip groups in a 4 m repeat.
    tone = (.096 * wash + .105 * wear + .096 * bed + .047 * grit
            + .19 * polish - .22 * gap - .084 * pitted)
    # Separate binder discoloration from individual chips with a periodic
    # 16 mm Gaussian. Keep 56% of the broad color modulation and lift the
    # smaller fragments slightly. Leave relief and roughness unchanged.
    u = np.fft.rfftfreq(SIZE)[None, :] * (2 * np.pi * SIZE / g.w)
    v = np.fft.fftfreq(SIZE)[:, None] * (2 * np.pi * SIZE / g.h)
    low = np.exp(-.5 * 16**2 * (u*u + v*v))
    broad = np.fft.irfft2(np.fft.rfft2(tone) * low).astype("f")
    tone = .56 * broad + 1.14 * (tone - broad)
    rough = .06 * wash + .066 * wear + .044 * bed - .14 * polish + .13 * gap + .04 * pitted
    height = (1.4 * wash + 1.25 * wear + .94 * bed + .29 * grit
              + .77 * shoulder - 1.04 * gap - .66 * pitted)
    return tone, rough, height


def concrete(g, h, key):
    """Broom drag across the walking line, interrupted by sand and popped stones."""
    scour = g(145, 98, 11 * g(79), 7 * g(33))
    haze = g(342, 267, 42 * scour)
    tooth = g(5)
    grit = g(9, 10, 1.5 * tooth, 1.2 * g(6))
    sand = g(32, 26, 4 * grit, 5 * g(15))
    # Slab and formed ramps are swept along V, 3H Walk along U.
    if key == "Walk":
        drag = g(202, 12, dy=4 * g(189, 49))
    else:
        drag = g(12, 202, dx=4 * g(49, 189))
    dust = smooth((haze + .62 * scour + .34 * sand + .22 * grit - .14) * 1.9)
    pit = smooth((.78 * grit + .43 * tooth + .45 * sand + .28 * scour - .56) * 3.2)
    # Pits expose paler cut aggregate at the shoulder. Suppress drag in joints.
    joint = smooth((-h - .45) / 1.4)
    drag *= (1 - joint) * (.64 + .36 * scour)
    edge = smooth((h - .16) / .55)
    tone = (.078 * haze + .096 * scour + .10 * sand + .087 * drag - .28 * pit
            - .105 * dust + .057 * edge - .055 * joint + .045 * tooth)
    rough = .053 * drag + .062 * scour - .081 * dust + .13 * pit - .061 * edge + .048 * joint
    height = 1.13 * scour + .83 * sand + .54 * drag - .97 * pit + .20 * grit + .30 * edge
    return tone, rough, height


def clay(g, h, key):
    """Fired faces with blunted edges, scuffed high points and granular bedding."""
    wall = key in ("BrickField", "HallBrick", "Flemish")
    fine = g(6)
    fleck = g(12, 16, 2 * fine)
    grain = g(39, 22, 4 * fleck, 2 * g(13))
    burn = g(127, 77, 14 * grain, 11 * g(38))
    pore = smooth((fleck + .58 * fine + .41 * grain - .58) * 2.8)
    joint = smooth((-h - .18) / 1.3)
    rim = smooth((h - .29) / .64)
    face = 1 - joint
    abraded = rim * smooth((grain + .38 * fleck + .26 * burn + .27) * 1.4)
    chip = rim * smooth((.75 * grain + .46 * fleck + .41 * fine - .36) * 3.5)
    temper = .084 * grain + .084 * burn + .069 * fleck
    # Retain mortar color under the accumulated grime. A slightly brighter
    # worn arris surrounds the recessed bedding without baking a light angle.
    tone = (face * (temper - .21 * pore - .17 * chip) + .10 * abraded
            - (.12 if wall else .17) * joint + .035 * fine)
    rough = (face * (.069 * grain + .074 * burn + .079 * pore - .108 * abraded)
             + .11 * joint)
    height = (.45 * grain + .21 * fleck + .12 * fine + .52 * burn
              - face * .67 * pore - .92 * chip - .48 * joint + .13 * abraded)
    return tone, rough, height


def stone(g, h, key):
    """Mineral bedding, scattered nicks and weathered granite crowns."""
    speck = g(9)
    fleck = g(25, 31, 2 * speck, 2 * g(10))
    bed = g(124, 60, 6 * fleck, 17 * g(116) + 3 * speck)
    split = smooth((.72 * bed + .44 * fleck + .37 * speck - .3) * 4.)
    pit = smooth((-speck - .42 * fleck - .26 * bed - .62) * 3.6)
    if key == "Limestone":
        # Cut stone already carries strong pigment variation. Concentrate on relief.
        return (.04 * fleck + .038 * bed + .027 * split - .16 * pit,
                .051 * fleck + .063 * pit - .054 * split,
                .46 * bed + .24 * fleck + .11 * speck - .54 * pit + .25 * split)
    joint = smooth((-h - .48) / 1.45)
    shoulder = smooth((h - .17) / 1.05)
    polish = shoulder * (1 - .64 * pit - .25 * bed)
    tone = .078 * fleck + .082 * bed + .053 * split - .20 * pit - .12 * joint + .040 * polish
    rough = .048 * fleck - .055 * split + .11 * pit + .10 * joint - .077 * polish
    height = .83 * bed + .58 * fleck + .24 * speck - .94 * pit + .41 * split - .32 * joint
    return tone, rough, height


def slate(g, h):
    """Shallow fissile layers across slate courses, catching light at the tail."""
    fleck = g(18)
    ridge = g(125, 35, 7 * fleck, 15 * g(163) + 2 * fleck)
    sheet = smooth((ridge + .31 * fleck - .17) * 4.7)
    scuff = g(198, 129)
    joint = smooth((-h - .61) / 1.65)
    tone = .060 * ridge + .070 * sheet + .080 * scuff - .19 * joint
    rough = -.054 * ridge - .067 * sheet + .048 * scuff + .083 * joint
    height = .42 * ridge + .43 * sheet + .91 * scuff + .30 * fleck - .37 * joint
    return tone, rough, height


def finish(key):
    tile = TILES[key]
    color, rough, normal = read(key)
    dx, dy = (normal[:, :, k] / normal[:, :, 2] for k in (0, 1))
    g = Grain(tile)
    if key == "Asphalt":
        tone, grain, height = asphalt(g)
        matte = .81
    else:
        h = relief(tile, dx, dy)
        if key in ("Slab", "Formed", "Walk"):
            tone, grain, height = concrete(g, h, key)
            matte = .815
        elif key in ("Cobble", "Step", "Limestone"):
            tone, grain, height = stone(g, h, key)
            matte = .775 if key == "Cobble" else .82
        elif key == "Slate":
            tone, grain, height = slate(g, h)
            matte = .76
        else:
            tone, grain, height = clay(g, h, key)
            matte = .84 if key in ("BrickField", "HallBrick", "Flemish") else .805
    # Match each channel's original linear mean, including its neutral multiplier.
    rgb = color * np.clip(1 + tone[:, :, None], .48, 1.50)
    rgb *= color.mean((0, 1), dtype=np.float64) / rgb.mean((0, 1), dtype=np.float64)
    encoded = np.where(rgb > .0031308, 1.055 * rgb ** (1 / 2.4) - .055, 12.92 * rgb)
    alpha = np.clip(matte + .77 * (rough - rough.mean()) + grain - grain.mean(), .54, .985) / tile.gain
    du, dv = slopes(height, tile)
    n = np.dstack((dx + du, dy + dv, np.ones_like(dx)))
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return np.dstack((encoded, alpha)), n * .5 + .5


def generate():
    assert __debug__
    OUT.mkdir(parents=True, exist_ok=True)
    assert OUT.resolve() == OUT
    for key, tile in TILES.items():
        print("Generating", key, flush=True)
        for channel, path, values in zip("CN", textures(key), finish(key)):
            assert np.isfinite(values).all()
            data = np.rint(np.clip(values, 0, 1) * 255).astype(np.uint8)
            if channel == "N" and tile.normal_key:
                assert np.array_equal(data, np.asarray(Image.open(filename(path))))
            else:
                Image.fromarray(data).save(filename(path))
    (OUT / "manifest.json").write_text(json.dumps(manifest(), sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    generate()
