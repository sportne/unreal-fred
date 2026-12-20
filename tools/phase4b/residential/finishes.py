"""Original stylised tileable material swatches. Pixel rows go down, UV V goes up."""

import struct
import zlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
C = {
    "cream": "e8d6ab",
    "sage": "95aea0",
    "blue": "7694a7",
    "brick": "974e3f",
    "burgundy": "844537",
    "sand": "d7b984",
    "navy": "41525f",
    "white": "e6e6dc",
    "taupe": "c5b9a6",
    "mist": "bbcfd6",
    "oxblood": "992d29",
    "zinc": "898d90",
    "trim": "f3e9d4",
    "stone": "b5a18a",
    "pine": "24453f",
    "glass": "284453",
    "reflect": "49697a",
    "dark": "19272f",
    "slate": "454c54",
    "iron": "34414a",
    "brass": "d1a252",
    "door": "974931",
    "moss": "3f6359",
    "terra": "9e5542",
    "teal": "215352",
    "linen": "f9dfae",
}
COL = {m: list(bytes.fromhex(h)) for m, h in C.items()}
M = {
    m: {
        "color": c,
        "rough": 0.26
        if m in ("glass", "reflect", "brass")
        else 0.67
        if m in ("iron", "pine", "door", "trim")
        else 0.84,
    }
    for m, c in COL.items()
}
TILE = {"brick": (2.16, 1.92), "slate": (2.4, 2.0)}
for m in ("cream", "sage", "blue", "burgundy", "sand", "navy", "white", "taupe", "mist"):
    TILE[m] = (2.4, 1.92)


def png(path, a):
    a = np.clip(a, 0, 255).astype("uint8")

    def chunk(t, b):
        return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))

    n, w, _c = a.shape
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, n, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(b"".join(b"\0" + r.tobytes() for r in a), 4))
        + chunk(b"IEND", b"")
    )


def textures(directory):
    n = 512
    y, x = np.mgrid[:n, :n] / n
    for mat, (w, h) in TILE.items():
        rng = np.random.default_rng(7712)

        def cloud(nx, ny, rng=rng):
            i = x * nx
            j = y * ny
            f = rng.normal(size=(ny, nx))
            return sum(
                f[(j.astype(int) + b) % ny, (i.astype(int) + a) % nx]
                * abs((1 - a - i % 1) * (1 - b - j % 1))
                for a in (0, 1)
                for b in (0, 1)
            )

        fine = cloud(n, n)
        soft = cloud(39, 41)
        wash = cloud(8, 8)
        base = np.array(COL[mat], dtype=float)
        if mat in ("brick", "slate"):
            masonry = mat == "brick"
            nx, ny = (10, 24) if masonry else (10, 12)
            t = y * ny + 0.013 * soft
            s = x * nx + 0.50 * (np.floor(t) % 2) + 0.006 * soft
            tone = rng.normal(size=(ny, nx))[
                np.floor(t).astype(int) % ny, np.floor(s).astype(int) % nx
            ]
            joint = np.minimum(
                np.minimum(s % 1, 1 - s % 1) * w / nx,
                np.minimum(t % 1, 1 - t % 1) * h / ny,
            )
            face = np.clip((joint - (0.002 if masonry else 0.001)) / 0.004, 0, 1)
            height = face * (0.004 + 0.00055 * tone) + 0.00065 * soft + 0.00028 * fine
            a = (
                base
                + (tone * (11 if masonry else 5) + fine * 4 + soft * 5 + wash * 4)[
                    ..., None
                ]
            )
            if not masonry:
                height += (t % 1) * 0.007
                a += (11 * (t % 1) - 6)[..., None]
            a = a * face[..., None] + (1 - face[..., None]) * (
                [170, 142, 118] if masonry else [27, 31, 39]
            )

        else:
            t = y * 12
            grain = cloud(6, 160)
            tone = rng.normal(size=12)[t.astype(int)]
            height = 0.009 * (t % 1) + grain * 0.0003
            a = (
                base
                + (
                    tone * 3
                    + fine * 1.15
                    + grain * 2
                    + wash * 1.8
                    + 11 * (t % 1)
                    - 6
                    - 31 * np.exp(-30 * (t % 1))
                )[..., None]
            )

        H = np.stack(
            [
                (np.roll(height, 1, k) - np.roll(height, -1, k)) * n / (2 * l)
                for k, l in [(1, w), (0, h)]
            ]
            + [np.ones((n, n))],
            axis=-1,
        )
        H /= np.linalg.norm(H, axis=-1, keepdims=True)
        nm = mat if mat in ("slate", "brick") else "siding"
        png(directory / (mat + ".png"), a)
        png(directory / (nm + "_N.png"), (H + 1) * 127.5)
    return materials(directory)


def materials(directory):
    result = {m: d.copy() for m, d in M.items()}
    for m in TILE:
        nm = m if m in ("slate", "brick") else "siding"
        result[m].update(
            texture=(directory / (m + ".png")).relative_to(ROOT).as_posix(),
            normal=(directory / (nm + "_N.png")).relative_to(ROOT).as_posix(),
        )
        if m != "slate":
            result["d_" + m] = result[m].copy()
    return result
