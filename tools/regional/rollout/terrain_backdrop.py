"""Build the R8g distant surface below the two fixed terrain tiles, in UE cm."""
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[3] / 'Saved/regional-rollout/R8g'
TILES = ('C320', 'C314')
STEP = 1000
N = 200000 // STEP
assert N % 4 == 0 and STEP * N == 200000


def load(tile, layer):
    f = np.fromfile(ROOT / (tile + layer + '.bin'), '<f4').reshape(-1, 10)
    return f[:, 1:].reshape(-1, 3, 3).astype(float)


def surfaces(tile):
    # Land has a cutout at the river. Filling its empty samples from a nearby
    # bank can hide the water even while every land clearance test passes.
    layers = ('', 'road', 'riverbed', 'water') if tile == 'C320' else ('', 'road')
    return np.concatenate([load(tile, s) for s in layers])


def crossings(t):
    # Test every original vertex and every edge crossing of the proxy lattice.
    yield t.reshape(-1, 3)
    a = t.reshape(-1, 3)
    b = t[:, [1, 2, 0]].reshape(-1, 3)
    for x, y in ((a[:, 0], b[:, 0]), (a[:, 1], b[:, 1]),
                 (a[:, 0]+a[:, 1], b[:, 0]+b[:, 1])):
        lo, hi = np.minimum(x, y), np.maximum(x, y)
        edge = np.floor(lo)+1
        while (edge < hi).any():
            sel = edge < hi
            f = (edge[sel]-x[sel]) / (y[sel]-x[sel])
            yield a[sel] + (b[sel]-a[sel])*f[:, None]
            edge += 1


def build():
    heights = np.full((N+1, 2*N+1), np.inf)
    # Include the points on the far mesh inside any original triangle as well.
    for i, tile in enumerate(TILES):
        t = surfaces(tile)
        t[:, :, :2] = (t[:, :, :2]+100000)/STEP + [0, i*N]
        a, b, c = t.transpose(1, 0, 2)
        low = np.ceil(t[:, :, :2].min(axis=1)).astype(int)
        high = np.floor(t[:, :, :2].max(axis=1)).astype(int)
        for dx in range(1+max(high[:, 0]-low[:, 0])):
            for dy in range(1+max(high[:, 1]-low[:, 1])):
                p = low + [dx, dy]
                mask = ((p <= high) & (p >= 0) & (p <= [N, 2*N])).all(axis=1)
                v, e, f = a[mask], b[mask]-a[mask], c[mask]-a[mask]
                q = p[mask]-v[:, :2]
                def det(u, w):
                    return u[:, 0]*w[:, 1]-u[:, 1]*w[:, 0]
                with np.errstate(invalid='ignore', divide='ignore'):
                    r, s = det(q, f)/det(e, f), det(e, q)/det(e, f)
                inside = (r >= -1e-7) & (s >= -1e-7) & (r+s <= 1.0000001)
                z = v[inside, 2]+e[inside, 2]*r[inside]+f[inside, 2]*s[inside]
                np.minimum.at(heights, tuple(p[mask][inside].T), z)
    empty = ~np.isfinite(heights)
    valid = np.argwhere(~empty)
    miss = np.argwhere(empty)
    nearest = cKDTree(valid).query(miss)[1]
    heights[empty] = heights[tuple(valid[nearest].T)]

    lower = np.zeros_like(heights)
    for i, tile in enumerate(TILES):
        t = surfaces(tile)
        t[:, :, :2] = (t[:, :, :2]+100000)/STEP + [0, i*N]
        for p in crossings(t):
            sel = ((p[:, :2] >= 0) & (p[:, :2] <= [N, 2*N])).all(axis=1)
            p = p[sel]
            x, y = np.minimum(p[:, :2].astype(int), [N-1, 2*N-1]).T
            r, s = p[:, 0]-x, p[:, 1]-y
            other = (r+s > 1).astype(int)
            sx, sy = x+other, y+other
            h = heights[sx, sy]
            # Across the diagonal the anchor is (1,1). The weight of
            # vertex (1,0) now depends on y and that of (0,1) on x.
            u = np.where(other, 1-s, r)
            v = np.where(other, 1-r, s)
            delta = h+(heights[x+1, y]-h)*u+(heights[x, y+1]-h)*v-p[:, 2]
            for u, v in ((sx, sy), (x+1, y), (x, y+1)):
                np.maximum.at(lower, (u,v), delta)
    print('Proxy lowering (cm) p50/p95/p99/max', np.percentile(lower, [50,95,99,100]))
    heights -= lower + 12.
    for i, tile in enumerate(TILES):
        h = heights[:, i*N:i*N+N+1]
        h.astype('<f4').tofile(ROOT / (tile+'.heights'))


if __name__ == '__main__':
    build()
