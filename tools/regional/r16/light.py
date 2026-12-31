"""Original window reflection and interior masks. Run offline with NumPy and Pillow."""

import json
import runpy
import sys

from light_plan import FIELD, OUT, ROOT, inputs

sys.path.insert(0, str(ROOT / "Saved/regional-rollout/R9/sites/lib"))
import numpy as np
from PIL import Image

noise = runpy.run_path(str(ROOT / "tools/phase3l/surfaces.py"))
U, V, ramp, field = (noise[k] for k in ("U", "V", "ramp", "field"))


def distance(x, center):
    return abs((x - center + .5) % 1 - .5)


def street(rng):
    """R/G. Opposite block and small, soft reflected light sources over 36 x 22 m."""
    x, z = U * 36, (1 - V) * 22 - 4
    wall = np.zeros((1024, 1024), dtype="f")
    bulbs = np.zeros_like(wall)
    start = 0
    for width, eave, bays in [(7, 7.9, 3), (6, 6.9, 3), (10, 10.5, 4), (5, 6.2, 2), (8, 8.1, 3)]:
        span = (x >= start) & (x < start + width)
        along = (x - start) / width
        bay = abs((along * bays) % 1 - .5)
        parapet = eave + .13 * (abs(along - .5) < .4)
        cap = span & (((along > .68) & (along < .75) & (z < eave + .76)) | (z < parapet))
        face = rng.uniform(.20, .39) - .075 * ((z > eave - .36) & (z < eave - .15))
        stories = (eave - .65 - z) / 2.87
        window = (stories > 0) & (stories % 1 < .60) & (bay < .21) & (z > 3.1)
        face = np.where(window, .11 + .032 * (bay < .014), face)
        face = np.where((z < 3.1) & (bay < .4), .115, face)
        wall = np.where(cap, face, wall)
        bulbs = np.where(cap & window, .10 + .22 * (bay < .18), bulbs)
        start += width
    crowns = np.zeros_like(wall)
    for pos, h, r in [(1.3, 6.4, 3.1), (11.5, 5.9, 2.4), (25, 6.7, 3.2), (30.1, 4.8, 1.7)]:
        dx = 36 * distance(U, pos / 36)
        crowns = np.maximum(crowns, 1 - (dx / r)**2 - ((z - h) / (1.2*r))**2)
        wall = np.where((dx < .13) & (z < h), .092, wall)
    leaves = .55 * field(rng, 52, 36) + .37 * field(rng, 163, 96) + .32 * field(rng, 270, 220)
    foliage = (crowns > 0) & (crowns + leaves > .14)
    sky = .88 + .10 * field(rng, 6, 7) + .04 * field(rng, 24, 23)
    shade = np.where(foliage, .095 + .058 * leaves, np.where(wall > 0, wall, sky))
    shade = np.where(z < .08, .24 + .03 * field(rng, 5), shade)
    bulbs = np.where(foliage, .0, bulbs)
    for pos in (4.5, 21, 34):
        d = (36 * distance(U, pos / 36))**2 + (z - 3.1)**2
        bulbs += .93 / (1 + 32 * d)
    return shade, bulbs


def interior(rng):
    """B/A. Rippling gauze, deeper cloth, occasional venetians and warm alcoves."""
    tau = 2 * np.pi
    bend = .19 * field(rng, 14, 5) + .37 * field(rng, 39, 2) + .58 * field(rng, 8, 2)
    thread = tau * (117 * U + bend)
    gauze = .69 + .15 * np.sin(thread) - .078 * np.cos(thread * 2 + .8)
    gauze += .045 * field(rng, 334, 18) + .056 * np.sin(tau * (193*U + bend))
    slat = (166 * V + .5 + .033 * field(rng, 4, 26)) % 1
    blinds = .79 - .34 * slat - .06 * (slat < .16)
    # A narrow gap between the drapes can reveal a shade behind. Keep each
    # edge vertical with a slight bow and darken the fabric at the return.
    along = U + .002 * np.sin(tau * V)
    part = ramp(.48 + 3.1 * field(rng, 22, 1, along, V))
    opening = ramp(.52 + 3.7 * field(rng, 9, 1, along, V))
    folds = gauze * (.53 + .47 * part) * (1 - opening) + blinds * opening
    folds *= 1 - .73 * opening * (1 - opening)
    folds += .03 * rng.uniform(-1, 1, folds.shape)
    # Long gradients avoid hard light switches across a pane on batched façades.
    rooms = field(rng, 6, 4)
    lit = ramp(.54 + rooms * .94)
    light = lit * (.57 + .16 * field(rng, 12, 7))
    for x, y in [(.079, .63), (.20, .21), (.49, .55), (.825, .82), (.945, .32)]:
        dx, dy = distance(U, x) * 16, distance(V, y) * 12
        light += .62 / (1 + 2.6 * dx * dx + 3.2 * dy * dy)
    return folds, light


def texture():
    rng = np.random.default_rng(1604)
    masks = np.stack((*street(rng), *interior(rng)), axis=2)
    return np.round(np.clip(masks, 0, 1) * 255).astype("uint8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray(texture()).save(FIELD)
    (OUT / "inputs.json").write_text(json.dumps(inputs(), indent=2) + "\n", encoding="utf8")
    print(FIELD)


if __name__ == "__main__":
    main()
