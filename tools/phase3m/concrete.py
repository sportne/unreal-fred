"""Original George sidewalk and formed ramp finishes for 3M.4.

Run with NumPy and Pillow. The owner's sidewalk reference (supplied
2026-12-13, capture date unknown) informs joint layout and wear only.
Slab dimensions are estimates. This generator uses no image inputs.

The linear pigment and roughness factors are twice the decoded sRGB
value and twice the linear alpha, respectively. Normals are DirectX.
"""
from pathlib import Path
import runpy

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / 'Art/MarketSquare/3M4/Surfaces'
shared = runpy.run_path(str(ROOT / 'tools/phase3l/surfaces.py'))
SIZE, U, V, field, ramp = (shared[k] for k in ('SIZE', 'U', 'V', 'field', 'ramp'))
# U along George, V from curb towards buildings. Dimensions in millimeters.
SPANS = {'Slab': (4500, 3500), 'Formed': (1500, 1500)}


def panels(rng):
    """Two staggered courses, with rounded joint shoulders and worn edges."""
    jitter = field(rng, 219) * 1.8 + field(rng, 41) * 1.1
    x = U * 4500 + jitter
    y = (V * 3500 + jitter) % 3500
    row = (y >= 1750).astype(int)
    x = (x - 310 - row * 390) % 4500
    dx = abs((x + 750) % 1500 - 750)
    dy = abs((y + 875) % 1750 - 875)
    dist = np.minimum(dx, dy)
    panel = rng.uniform(-.035, .035, (2, 3)).astype('f')[row, (x // 1500).astype(int)]
    grit = field(rng, 324)
    cut = ramp((12 + 2 * grit - dist) / 7)
    shoulder = ramp((21 - dist) / 16)
    wear = ramp((68 - dist) / 58) * (.68 + .32 * field(rng, 42))
    tone = panel * (1 - cut) - .32 * cut - .067 * shoulder - .096 * wear
    return tone, .052 * shoulder, -3.5 * cut - 1.55 * shoulder


def finish(name):
    slab = name == 'Slab'
    rng = np.random.default_rng(826303 if slab else 826304)
    # Fine grooves across the travel direction, broken up by aggregate
    # and occasional air voids. Keep the large scale variation subdued.
    drag = field(rng, 510, 17 if slab else 9, U + .001 * field(rng, 7, 6))
    grain = field(rng, 392)
    grit = rng.uniform(-1, 1, (SIZE, SIZE)).astype('f')
    pores = ramp((.58 * grain + .42 * grit - .58) * 4.5)
    fines = field(rng, 155 if slab else 76)
    age = field(rng, 10 if slab else 5) * .015 + field(rng, 29) * .012
    tone = age + .021 * drag + .035 * grain + .058 * grit + .022 * fines - .205 * pores
    rough = .026 * drag + .031 * grit + .022 * grain + .052 * pores
    height = .14 * drag + .13 * grain + .087 * grit + .065 * fines - .43 * pores
    if slab:
        edge, matte, groove = panels(rng)
        tone += edge
        rough += matte
        height += groove
    linear = np.clip(.5 + tone - tone.mean(), .066, .8)
    alpha = np.clip(.5 + rough - rough.mean(), .32, .58)
    grey = 1.055 * linear ** (1 / 2.4) - .055
    dx, dy = [(np.roll(height, 1, k) - np.roll(height, -1, k)) * SIZE / (2 * span)
              for k, span in zip((1, 0), SPANS[name])]
    normal = np.dstack((dx, dy, np.ones_like(dx)))
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    return np.dstack((grey, grey, grey, alpha)), normal * .5 + .5


def generate():
    ART.mkdir(parents=True, exist_ok=True)
    for name in SPANS:
        for label, data in zip(('C', 'N'), finish(name)):
            image = Image.fromarray(np.rint(data * 255).astype('uint8'))
            image.save(ART / f'T_{name}_{label}.png')


if __name__ == '__main__':
    generate()
