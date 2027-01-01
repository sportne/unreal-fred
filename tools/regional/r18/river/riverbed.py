"""Conforming bed refinement and clearance of the coarser C320 backdrop."""

import numpy as np
import shapely as sh


def refine(t, reach, shoals):
    # Keep every original open edge, including 250/500 m tile cuts. Interior
    # edges get the same midpoint on both incident faces. In a narrow channel
    # a single old edge can span both banks without a single wet vertex.
    verts, inv = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
    faces = inv.reshape(-1, 3)
    for pitch in (6.0, 4.9):
        edges, ref, uses = np.unique(
            np.sort(faces[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), axis=1),
            axis=0,
            return_inverse=True,
            return_counts=True,
        )
        length = np.linalg.norm(verts[edges[:, 0], :2] - verts[edges[:, 1], :2], axis=1)
        ids = np.flatnonzero((length > pitch) & (uses == 2))
        x, y = verts[edges[ids], :2].mean(1).T
        pts = sh.points(x, y)
        dist = sh.distance(reach.index.geometries[reach.index.nearest(pts)], pts)
        choose = sh.contains_xy(reach.bank, x, y) & (
            (dist < (6 if pitch == 6 else 3)) | (shoals(x, y) > -0.30)
        )
        ids = ids[choose]
        mids = np.full(len(edges), -1)
        mids[ids] = np.arange(len(ids)) + len(verts)
        verts = np.vstack((verts, verts[edges[ids]].mean(1)))
        mids = mids[ref].reshape(-1, 3)
        cut = (mids >= 0).sum(1)
        pieces = [faces[cut == 0]]
        for count in (1, 2, 3):
            group = cut == count
            # Rotate CCW so the first edge is cut. For two cuts leave CA whole.
            shift = (mids[group] >= 0).argmax(1) if count == 1 else ((mids[group] < 0).argmax(1) + 1) % 3
            order = (shift[:, None] + np.arange(3)) % 3
            a, b, c = np.take_along_axis(faces[group], order, axis=1).T
            d, e, f = np.take_along_axis(mids[group], order, axis=1).T
            if count == 1:
                children = ((a, d, c), (d, b, c))
            elif count == 2:
                children = ((a, d, c), (d, b, e), (d, e, c))
            else:
                children = ((a, d, f), (d, b, e), (f, e, c), (d, e, f))
            pieces.extend(np.stack(k, axis=1) for k in children)
        faces = np.concatenate(pieces)
    return verts[faces]


def crossings(t):
    # All extrema of the difference of two piecewise-linear surfaces occur
    # at vertices or edge crossings. The source fits single 10 m cells.
    a, b = t.reshape(-1, 3), t[:, [1, 2, 0]].reshape(-1, 3)
    yield a
    for x, y in ((a[:, 0], b[:, 0]), (a[:, 1], b[:, 1]), (a[:, :2].sum(1), b[:, :2].sum(1))):
        grid = np.floor(np.minimum(x, y)) + 1
        while (mask := grid < np.maximum(x, y)).any():
            s = (grid[mask] - x[mask]) / (y[mask] - x[mask])
            yield a[mask] + s[:, None] * (b[mask] - a[mask])
            grid += 1


def cell(v):
    p = v.copy()
    p[:, :2] = (p[:, :2] * [1, -1] + [2000, 2000]) / 10
    return p


def clear_backdrop(ground, patches):
    h = np.full((201, 201), np.nan)

    def indices(t):
        return tuple(np.rint(cell(t.reshape(-1, 3))[:, :2]).astype(int).T)

    for patch in patches.values():
        h[indices(patch)] = patch[:, :, 2].ravel()
    lower = np.zeros_like(h)
    for t in ground:
        q = cell(t.reshape(-1, 3)).reshape(-1, 3, 3)
        # No interior lattice vertex can be missed regardless of diagonal.
        assert (np.ceil(q[:, :, :2].max(1)) - np.floor(q[:, :, :2].min(1)) <= 1).all()
        for v in crossings(q):
            i, j = np.minimum(v[:, :2].astype(int), 199).T
            j = np.where((i >= 150) & (j == 150), 149, j)
            r, s = v[:, 0] - i, v[:, 1] - j
            flip = r + s > 1
            a, b = i + flip, j + flip
            p, qw = np.where(flip, 1 - s, r), np.where(flip, 1 - r, s)
            gap = v[:, 2] - (h[a, b] * (1 - p - qw) + h[i + 1, j] * p + h[i, j + 1] * qw)
            assert np.isfinite(gap).all()
            for u, w in ((a, b), (i + 1, j), (i, j + 1)):
                np.maximum.at(lower, (u, w), 0.09 - gap)
    for name, t in patches.items():
        dz = lower[indices(t)].reshape(-1, 3)
        if dz.max() > 0:
            t[:, :, 2] -= dz
            yield name, t
