"""Offline corner normals for the R19A terrain trial. No geometry writes."""

from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "Saved/regional-rollout/R9/sites/lib"))
import numpy as np


# World-coordinate roundoff at a boundary between independently placed meshes.
SEAM_CM = 0.1
MIN_UP = np.cos(np.deg2rad(65))
MIN_DOT = np.cos(np.deg2rad(45))


def _components(n, a, b):
    """Connect pairs of indices and return one representative for each set."""
    parent = np.arange(n)
    while len(a):
        left, right = parent[a], parent[b]
        np.minimum.at(parent, np.maximum(left, right), np.minimum(left, right))
        while np.any(parent != parent[parent]):
            parent = parent[parent]
        pending = parent[a] != parent[b]
        a, b = a[pending], b[pending]
    return parent


def _vertices(points):
    """Group exact duplicates first, then match seams across rounding boundaries."""
    unique, index = np.unique(points, axis=0, return_inverse=True)
    # A pair less than one tolerance apart shares a bin in at least one
    # shifted grid. Only candidate IDs are merged here. Check both actual
    # endpoint distances below before sharing shading on any edge.
    bins = np.floor(unique / SEAM_CM).astype(np.int64)
    pairs = []
    for shift in product((0, 1), repeat=3):
        cell = (bins + shift) // 2
        order = np.lexsort(cell.T)
        same = (cell[order[1:]] == cell[order[:-1]]).all(1)
        pairs.append(np.stack((order[1:][same], order[:-1][same])))
    a, b = np.concatenate(pairs, axis=1)
    near = np.linalg.norm(unique[a] - unique[b], axis=1) <= SEAM_CM
    group = _components(len(unique), a[near], b[near])
    # Clipping can leave a real triangle narrower than the seam tolerance.
    # Fall back to exact IDs wherever grouping would collapse its short edge.
    ids = group[index.reshape(-1, 3)]
    collapsed = ids[ids == np.roll(ids, -1, axis=1)]
    if len(collapsed):
        restore = np.flatnonzero(np.isin(group, collapsed))
        group[restore] = restore
    return group[index.ravel()]


def _fans(points, normals):
    """Connect corners through soft, manifold edges only, never a point contact."""
    start = _vertices(points)
    following = np.roll(np.arange(len(points)).reshape(-1, 3), -1, axis=1).ravel()
    end = start[following]
    keys = np.minimum(start, end) * len(points) + np.maximum(start, end)
    order = keys.argsort()
    bounds = np.flatnonzero(np.r_[True, np.diff(keys[order]) != 0, True])
    pairs = bounds[:-1][np.diff(bounds) == 2]
    i, j = order[pairs], order[pairs + 1]
    # Exactly two opposite traversals. Coincident copies have the same
    # winding, and an extra overlay makes an interior edge non-manifold.
    good = (i // 3 != j // 3) & (start[i] != end[i]) & (start[i] == end[j])
    good &= np.linalg.norm(points[i] - points[following[j]], axis=1) <= SEAM_CM
    good &= np.linalg.norm(points[j] - points[following[i]], axis=1) <= SEAM_CM
    good &= (normals[i // 3] * normals[j // 3]).sum(1) > MIN_DOT
    a = np.concatenate((i, j))
    b = following[np.concatenate((j, i))]
    soft = np.tile(good, 2)
    fan = _components(len(points), a[soft], b[soft])
    # A ring can connect around the other side of an explicit crease.
    # Keep that endpoint untouched when it cannot be split unambiguously.
    blocked = fan[a[~soft & (fan[a] == fan[b])]]
    return fan, blocked


def smooth(triangles):
    """Return float32 UE normals in input order. Zero means retain that corner.

    Concatenate all natural ground batches first. Each row contains the three
    clockwise vertices of a triangle in UE world centimetres, Z up. The caller
    owns material selection and can split the result at the same offsets.
    """
    t = np.asarray(triangles, dtype=np.float64)
    if t.ndim != 3 or t.shape[1:] != (3, 3) or not np.isfinite(t).all():
        raise ValueError("Expected finite (n, 3, 3) UE world positions")
    result = np.zeros(t.shape, dtype="<f4")
    a, b, c = t.transpose(1, 0, 2)
    cross = np.cross(c - a, b - a)
    area2 = np.linalg.norm(cross, axis=1)
    keep = cross[:, 2] > MIN_UP * area2
    if not keep.any():
        return result
    t = t[keep]
    flat = cross[keep] / area2[keep, None]
    fan, blocked = _fans(t.reshape(-1, 3), flat)

    # Interior angle weighting makes a subdivision of a planar neighbour
    # contribute the same amount as its unsplit triangle (R18 bank_light).
    u = np.roll(t, -1, axis=1) - t
    v = np.roll(t, 1, axis=1) - t
    angles = np.arctan2(area2[keep, None], (u * v).sum(2))
    weighted = angles[:, :, None] * flat[:, None]
    normals = np.zeros((len(fan), 3))
    np.add.at(normals, fan, weighted.reshape(-1, 3))
    shared = np.bincount(fan, minlength=len(fan)) > 1
    normals[shared] /= np.linalg.norm(normals[shared], axis=1, keepdims=True)
    # A sequence of soft edges can still turn too far. Reject the entire
    # fan instead of changing only one side of an otherwise shared corner.
    dot = (normals[fan].reshape(t.shape) * flat[:, None]).sum(2)
    shared[fan[dot.ravel() <= MIN_DOT]] = False
    shared[blocked] = False
    normals[~shared] = 0
    result[keep] = normals[fan].reshape(t.shape)
    return result
