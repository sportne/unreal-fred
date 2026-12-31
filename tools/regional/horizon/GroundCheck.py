"""Check the geometry reloaded by UE, plus height excursions on changed asphalt."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys

import numpy as np


W = Path(__file__).resolve().parents[3] / 'Saved/Horizon/ground'
DT = np.dtype([('s', 'i4'), ('xyz', 'f4', (3, 3))])


def cross(a, b):
    return a[..., 0]*b[..., 1] - a[..., 1]*b[..., 0]


def inside(points, triangles):
    a, b, c = triangles.transpose(1, 0, 2)
    e, f, d = b-a, c-a, points-a
    area = cross(e, f)
    assert np.all(area < 0)
    u, v = cross(d, f)/area, cross(e, d)/area
    match = (u >= -1.e-9) & (v >= -1.e-9) & (u+v <= 1+1.e-9)
    return match, (d[:, 2] - u*e[:, 2] - v*f[:, 2])


def pairs(left, right):
    def bins(triangles):
        cells = defaultdict(list)
        q = np.floor(triangles[:, :, :2] / 750).astype(int)
        for i, ((x, y), (a, b)) in enumerate(zip(q.min(1), q.max(1))):
            for u in range(x, a+1):
                for v in range(y, b+1):
                    cells[u, v].append(i)
        return cells
    a, b = bins(left), bins(right)
    return np.array(list({(i, j) for cell in a.keys() & b.keys() for i in a[cell] for j in b[cell]})).T


def road_height(old, new):
    # Piecewise linear height differences are extreme at vertices of the
    # overlay, including proper edge crossings missed by a vertex-only test.
    oi, ni = pairs(old, new)
    a, b = old[oi], new[ni]
    delta = []
    unsafe = np.zeros(len(a), bool)
    def record(match, heights):
        delta.append(heights[match])
        unsafe[:] |= match & (np.abs(heights) > .20)
    for i in range(3):
        record(*inside(b[:, i], a))
        match, heights = inside(a[:, i], b)
        record(match, -heights)
        origin = a[:, i]
        x = a[:, (i+1)%3]-origin
        for j in range(3):
            y = b[:, (j+1)%3]-b[:, j]
            q = b[:, j]-origin
            denom = cross(x, y)
            denom[denom == 0] = np.nan
            t, u = cross(q, y)/denom, cross(q, x)/denom
            match = (t >= 0) & (t <= 1) & (u >= 0) & (u <= 1)
            record(match, q[:, 2]+u*y[:, 2]-t*x[:, 2])
    values = np.concatenate(delta)
    return (float(values.min()), float(values.max())), oi[unsafe], ni[unsafe]


def safe_parts(xyz, drop, patch):
    # Restore whole connected replacements with more than 2 mm excursion.
    # Also keep the original at ambiguous stacked decks. Group across both
    # triangulations so a rejected collapse cannot cut through a shared edge.
    old, new = xyz[drop], xyz.reshape(-1, 3)[patch]
    _, a, b = road_height(old.astype(float), new.astype(float))
    all_faces = np.concatenate([old, new])
    ids = np.unique(all_faces.reshape(-1, 3).view('V12').ravel(), return_inverse=True)[1].reshape(-1, 3)
    tri = ids.astype(np.int64)
    u, v = tri, tri[:, [1, 2, 0]]
    edges = (np.minimum(u, v) << 32) | np.maximum(u, v)
    flat = np.unique(edges, return_inverse=True)[1].reshape(-1, 3)
    bad = np.zeros(len(tri), bool)
    bad[a] = bad[len(old)+b] = True
    active = np.zeros(flat.max()+1, bool)
    while True:
        count = bad.sum()
        active[flat[bad]] = True
        bad |= active[flat].any(axis=1)
        if bad.sum() == count:
            break
    return drop[~bad[:len(old)]], patch[~bad[len(old):]]


def test_overlay():
    # Same four corners, diagonals crossing 5 mm apart at the centre.
    p = np.array([[0, 0, 0], [0, 100, 0], [100, 100, 1], [100, 0, 0]], dtype=float)
    old = p[[[0, 1, 2], [0, 2, 3]]]
    new = p[[[0, 1, 3], [1, 2, 3]]]
    assert road_height(old, new)[0] == (-.5, 0.)
    assert road_height(new, old)[0] == (0., .5)
    assert road_height(old, old)[0] == (0., 0.)
    # Ambiguous stacked surfaces are rejected even when unchanged.
    decks = np.concatenate([old, old + [0., 0., 600.]])
    assert road_height(decks, decks)[0] == (-600., 600.)


def canonical(rows):
    result = rows.copy()
    xyz = result['xyz']
    xyz[xyz == 0] = 0
    idx = np.lexsort(xyz.transpose(2, 0, 1))[:, 0]
    xyz[:] = xyz[np.arange(len(xyz))[:, None], (idx[:, None] + np.arange(3)) % 3]
    return np.sort(result.view('V40'))


def validate(render):
    plan = json.loads((W / 'plan.json').read_bytes())
    if render:
        hashes = json.loads((W / 'verify.json').read_bytes())
        assert hashes == json.loads((W / 'build.json').read_bytes()) and plan.keys() == hashes.keys()
    total, roads = 0, {}
    for key, row in plan.items():
        if not render and row['kind'] != 'road':
            continue
        src = np.fromfile(W / (key + '.bin'), DT)
        drop = np.fromfile(W / (key + '.drop'), '<i4')
        corners = np.fromfile(W / (key + '.patch'), '<i4').reshape(-1, 3)
        patch = np.empty(len(corners), DT)
        patch['s'] = src['s'][corners[:, 0] // 3]
        patch['xyz'] = src['xyz'].reshape(-1, 3)[corners]
        if row['kind'] == 'road':
            roads[key], oi, ni = road_height(src['xyz'][drop].astype(float), patch['xyz'].astype(float))
            assert not len(oi) and not len(ni), (key, roads[key])
            print(key, roads[key])
        if render:
            target = np.concatenate((np.delete(src, drop), patch))
            actual = np.fromfile(W / (key + '.render'), DT)
            assert len(actual) == len(target) == row['after']
            assert np.array_equal(canonical(target), canonical(actual)), key
            total += len(actual)
    if render:
        (W / 'checked.json').write_text(json.dumps(dict(triangles=total, road_delta_cm=roads,
            assets=hashes, inl=hashlib.sha256(Path(__file__).with_name('GroundList.inl').read_bytes()).hexdigest()),
            indent=2))
        print('Matched %d rendered triangles on %d assets' % (total, len(hashes)))


if __name__ == '__main__':
    assert __debug__
    test_overlay()
    if '--test' not in sys.argv:
        validate('--roads-only' not in sys.argv)
