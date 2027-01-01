"""R19A ground study. Generate original, periodic microrelief and roughness.

Only the offline builder needs NumPy and Pillow. UE reads the packed PNG as
linear data. R/G encode negative height derivatives in east/south order.
B varies roughness about the installed 0.87. These are artistic estimates.
"""
from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "Saved/R19/detail/T_R19_GroundRelief.png"
SIZE = 1024
PITCH_MM = 4
SLOPE_RANGE = .34


def slopes(height):
    """Centered differences on the torus. A positive height ramp tips the normal back."""
    import numpy as np

    return [(np.roll(height, 1, i) - np.roll(height, -1, i)) / (2 * PITCH_MM) for i in (1, 0)]


def field():
    import numpy as np

    rng = np.random.default_rng(1901)
    # Periodic Gaussian fields. Widths are standard deviations in millimetres.
    x = np.fft.rfftfreq(SIZE, PITCH_MM)[None, :] * (2 * np.pi)
    y = np.fft.fftfreq(SIZE, PITCH_MM)[:, None] * (2 * np.pi)

    def noise(width, length=None, angle=0.):
        c, s = np.cos(angle), np.sin(angle)
        u, v = (x*c + y*s) * width, (y*c - x*s) * (length or width)
        spectrum = np.fft.rfft2(rng.standard_normal((SIZE, SIZE)))
        a = np.fft.irfft2(spectrum * np.exp(-.5 * (u*u + v*v)))
        return (a - a.mean()) / a.std()

    # Low hummocks and mixed clumps of short, crossed fibres. Let the
    # irregular patches of denser cover roughen both the clumps and
    # the response of their highlights.
    cover = np.tanh(.75 * noise(112) + .4 * noise(29))
    clumps = np.tanh(.84 * noise(17) + .21 * noise(7))
    fibres = noise(3.5, 12, .63) + noise(3.5, 14, -1.03)
    height = 2.5 * noise(45) + 2.15 * clumps + (.47 + .15 * cover) * fibres + .19 * noise(2)
    finish = .51 * cover + .38 * clumps + .22 * np.tanh(fibres)
    dx, dy = slopes(height)
    return np.stack((dx / SLOPE_RANGE, dy / SLOPE_RANGE, finish), axis=-1)


def tile():
    import numpy as np
    from PIL import Image

    rgb = np.clip(127.5 * (field() + 1), 0, 255).round().astype("uint8")
    return Image.fromarray(rgb)


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "Saved/regional-rollout/R9/sites/lib"))
    SOURCE.parent.mkdir(exist_ok=True, parents=True)
    tile().save(SOURCE)
    print(SOURCE, sha256(SOURCE.read_bytes()).hexdigest())
