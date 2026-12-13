"""Generate the slightly cooler Market Square finishes with Python and NumPy.

Run python tools/phase3i/paving.py. Keep the 3H geometry, scale, brick bonds
and relief. The owner's direction and the museum's undated paving photograph
and Billy Wilson's October 2022 view inform the appearance. These are local
comparisons only. All maps are original procedural surfaces. Color and wear
are art estimates, not observations under calibrated light.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/phase3h"))
import masonry
import pavers
from pavers import np, field, smooth, png, N

OUT = ROOT / "Art/MarketSquare/3I/Surfaces"
# Linear RGB balance and fraction of neutral dust mixed into the clay.
# Granite is already cool. Keep the darker mulch inside the rim untouched.
BALANCE = {
    "Panel": ((.925, .992, 1.078), .078),
    "Soil": ((.925, .992, 1.078), .078),
    "Cobble": ((.959, .985, 1.019), .0),
    "Brick": ((.927, .982, 1.066), .061),
    "Stone": ((.945, .978, 1.025), .0),
    "Walk": ((.940, .980, 1.039), .0),
}


def source(key):
    """Evaluate the original 3H fields with the same seed and sample grid."""
    if key in pavers.SIZE:
        w = h = pavers.SIZE[key]
        rng = np.random.default_rng(220418 + list(pavers.SIZE).index(key))
        u = (np.arange(N) + .5) * (w / N)
        x, y = u[None, :], u[:, None]
        bands = (732, 298, 92, 21, 5)
        surface = getattr(pavers, key.lower())
    else:
        w, h = masonry.SIZE[key]
        rng = np.random.default_rng(9073 + list(masonry.SIZE).index(key))
        x = (np.arange(N) + .5)[None, :] * (w / N)
        y = (N - .5 - np.arange(N))[:, None] * (h / N)
        bands = (512, 235, 68, 14, 4)
        surface = getattr(masonry, key.lower())
    rgb, relief, rough = surface(rng, x, y, *(field(rng, n) for n in bands))
    return rgb, relief, rough, w, h


def finish(key, rgb, relief, rough):
    gain, gray = BALANCE[key]
    rng = np.random.default_rng(31100 + list(BALANCE).index(key))
    # A soft footprint of age and fine grit. All noise wraps at the tile
    # edges. Lower parts of the old relief collect slightly more dirt.
    fleck, dust, patch = (field(rng, n) for n in (232, 43, 11))
    recess = 1 - smooth((relief - .0007) / .0026)
    stain = smooth((.52 * patch + .37 * dust + .24 * fleck - .06) / .62)
    grime = (.056 + .062 * recess) * stain + (.055 + .026 * dust) * recess
    scuff = smooth((.44 * dust - .39 * fleck - .26 * patch - .21) / .57) * (1 - recess)
    intensity = 1.
    if key == "Soil":
        axis = abs(((np.arange(N) + .5) / N - .5) * pavers.SIZE[key])
        intensity = smooth((np.maximum(axis[:, None], axis) - pavers.WELL / 2) / .004)
    neutral = (rgb @ np.array([.2126, .7152, .0722]))[..., None]
    target = rgb * gain * (1 - gray) + neutral * gray
    target *= (1 - grime)[..., None]
    target += (.006 * scuff)[..., None]
    color = rgb + (target - rgb) * np.asarray(intensity)[..., None]
    grain = rough + intensity * (.16 * grime - .021 * scuff)
    return color, grain


def encode(key, rgb, rough):
    high = 1.055 * np.maximum(rgb, .0031308)**(1 / 2.4) - .055
    if key in masonry.SIZE:
        high = np.where(rgb <= .0031308, 12.92 * rgb, high)
        rough = np.minimum(.99, rough)
    return np.dstack((high, rough))


def generate(folder=OUT):
    folder.mkdir(exist_ok=True, parents=True)
    for key in BALANCE:
        rgb, relief, rough, w, h = source(key)
        color, grain = finish(key, rgb, relief, rough)
        assert np.isfinite(color).all() and np.isfinite(grain).all()
        png(folder / f"T_MS_{key}_C.png", encode(key, color, grain))

        def slope(axis, size):
            return (np.roll(relief, 1, axis) - np.roll(relief, -1, axis)) * (N / (2 * size))

        normal = np.dstack((slope(1, w), slope(0, h), np.ones_like(relief)))
        normal /= np.linalg.norm(normal, axis=2, keepdims=True)
        png(folder / f"T_MS_{key}_N.png", normal * .5 + .5)
        print(key, "linear RGB", color.mean(axis=(0, 1)))


if __name__ == "__main__":
    generate()
