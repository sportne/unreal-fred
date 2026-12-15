"""3DEP DEM mosaics (UTM 18N, NAVD 88 m) and sampling in the local frame."""
import re
from functools import lru_cache

from common import RAW, np, to_lonlat

NODATA = -9999.0


def read_tif(path):
    from PIL import Image
    im = Image.open(path)
    a = np.array(im, dtype=np.float32)
    return a


@lru_cache(maxsize=4)
def mosaic(cell):
    files = sorted((RAW / "dem").glob(f"dem{cell}m_*.tif"))
    if not files:
        raise FileNotFoundError(f"no {cell} m DEM tiles")
    tiles = []
    for f in files:
        m = re.match(rf"dem{cell}m_(\d+)_(\d+)\.tif", f.name)
        tx, ty = int(m.group(1)), int(m.group(2))
        tiles.append((tx, ty, read_tif(f)))
    n = tiles[0][2].shape[0]
    span = cell * n
    x0 = min(t[0] for t in tiles); y0 = min(t[1] for t in tiles)
    x1 = max(t[0] for t in tiles) + span; y1 = max(t[1] for t in tiles) + span
    W, H = (x1 - x0) // cell, (y1 - y0) // cell
    grid = np.full((H, W), np.nan, np.float32)
    for tx, ty, a in tiles:
        a = a.copy()
        a[(a <= NODATA + 1) | (a < -100) | (a > 2000)] = np.nan
        c = (tx - x0) // cell
        r = (y1 - (ty + span)) // cell     # row 0 is north
        grid[r:r + n, c:c + n] = a
    return dict(grid=grid, x0=x0, y1=y1, cell=cell, files=[f.name for f in files])


_utm = {}


def local_to_utm(xy):
    from pyproj import Transformer
    if "t" not in _utm:
        _utm["t"] = Transformer.from_crs("EPSG:4326", "EPSG:26918", always_xy=True)
    ll = to_lonlat(xy)
    e, n = _utm["t"].transform(ll[..., 0], ll[..., 1])
    return np.stack([e, n], -1)


def sample(xy, cell=4):
    """Bilinear DEM sample at local xy (N,2); NaN outside coverage. Pixel centers at cell/2."""
    m = mosaic(cell)
    en = local_to_utm(np.asarray(xy, float))
    g = m["grid"]
    c = (en[..., 0] - m["x0"]) / cell - 0.5
    r = (m["y1"] - en[..., 1]) / cell - 0.5
    c0 = np.floor(c).astype(int); r0 = np.floor(r).astype(int)
    fc = c - c0; fr = r - r0
    H, W = g.shape
    ok = (c0 >= 0) & (r0 >= 0) & (c0 + 1 < W) & (r0 + 1 < H)
    c0c = np.clip(c0, 0, W - 2); r0c = np.clip(r0, 0, H - 2)
    v = (g[r0c, c0c] * (1 - fc) * (1 - fr) + g[r0c, c0c + 1] * fc * (1 - fr)
         + g[r0c + 1, c0c] * (1 - fc) * fr + g[r0c + 1, c0c + 1] * fc * fr)
    return np.where(ok, v, np.nan)


def best(xy):
    """2 m core where available, else 4 m."""
    v = np.full(np.asarray(xy).shape[:-1], np.nan)
    try:
        v = sample(xy, 2)
    except FileNotFoundError:
        pass
    miss = np.isnan(v)
    if miss.any():
        v[miss] = sample(np.asarray(xy)[miss], 4)
    return v
