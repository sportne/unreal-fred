"""R8f. Reduce only the two internal longitudinal edges of regional curb runs.

Inputs are UE triangle soups in local centimetres (xyz, uv, mat). Return a
subset of source triangle IDs plus replacement triangles for rendering. Keep
collision on the original surface. Project-specific material slots and UV
scales come from phase4roads/regional_geo.py.
"""
import argparse
from collections import Counter, defaultdict
import json
from math import hypot
from pathlib import Path

import numpy as np


# Never extend these tolerances by repeatedly collapsing an already-reduced run.
# Every new chord must pass the checks against *all* original samples along it.
XY_CM, Z_CM, STATION_CM = .05, .10, .10
MAX_SPAN_CM = 650
SCALE = {1: 150, 2: 200}


def normal(a, b, c):
    x, y, z = b[0]-a[0], b[1]-a[1], b[2]-a[2]
    u, v, w = c[0]-a[0], c[1]-a[1], c[2]-a[2]
    return y*w-z*v, z*u-x*w, x*v-y*u


def fits(points, station, start, end, samples):
    x, y, z = points[start]
    a, b, c = points[end]
    dx, dy = a-x, b-y
    span2 = dx*dx+dy*dy
    if not 0 < span2 <= MAX_SPAN_CM**2:
        return False
    for idx in samples:
        i, j, k = points[idx]
        t = ((i-x)*dx+(j-y)*dy)/span2
        if not (0 < t < 1 and hypot(i-x-t*dx, j-y-t*dy) <= XY_CM
                and abs(k-z-t*(c-z)) <= Z_CM
                and abs(station[idx]-station[start]-t*(station[end]-station[start])) <= STATION_CM):
            return False
    return True


def valid(p, uv, material, reference):
    # The source is a heightfield. Reject inversions, slivers and new gradients
    # exceeding the road generator limits. Enforce the original metric UV range.
    a, b, c = p
    nx, ny, nz = normal(a, b, c)
    if nz * reference[2] <= 0 or abs(nz) < .1:
        return False
    if hypot(nx, ny) > abs(nz)*(5 if material == 1 else .175):
        return False
    if (nx*reference[0]+ny*reference[1]+nz*reference[2]) < .9986*hypot(nx, ny, nz):
        return False
    x, y, u, v = b[0]-a[0], b[1]-a[1], c[0]-a[0], c[1]-a[1]
    s, t, q = uv
    r, h, l, m = t[0]-s[0], t[1]-s[1], q[0]-s[0], q[1]-s[1]
    k = SCALE[material]/nz
    a, b, c, d = (v*r-y*l)*k, (v*h-y*m)*k, (x*l-u*r)*k, (x*m-u*h)*k
    # Half the sum and difference give the two singular values.
    total, delta = hypot(a+d, b-c), hypot(a-d, b+c)
    return total+delta <= 2.52 and total-delta >= 1.58

def reduce(xyz, uv, mat):
    source = np.flatnonzero((mat == 1) | (mat == 2))
    mats = mat[source].tolist()
    coords = uv[source].tolist()
    original = xyz[source].astype('float64')
    vectors = original[:, 1:] - original[:, :1]
    normals = np.cross(vectors[:, 0], vectors[:, 1])
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1.e-20)
    refs = normals.tolist()

    # Weld only bit-identical coordinates. UVs encode distance along the road
    # and offset from its edge. Exclude projected UV fallback, seams, end caps,
    # all perimeter vertices and all junctions that touch another material.
    positions, inverse = np.unique(xyz.reshape(-1, 3), axis=0, return_inverse=True)
    points = positions.tolist()
    ids = inverse.reshape(-1, 3)
    faces = ids[source].tolist()
    blocked = set(ids[(mat != 1) & (mat != 2)].ravel().tolist())
    ridge, station, attributes = {}, {}, {}
    incident = defaultdict(set)
    for i, face in enumerate(faces):
        m = mats[i]
        for v, t in zip(face, coords[i]):
            distance = (1-t[1])*SCALE[m]
            kind = 30 if abs(distance-30) < 1 else 33.5 if abs(distance-33.5) < 1 else 0
            s = t[0]*SCALE[m]
            if (not kind or ridge.setdefault(v, kind) != kind
                    or abs(station.setdefault(v, s)-s) > .03
                    or attributes.setdefault((v, m), t) != t):
                blocked.add(v)
            incident[v].add(i)

    def neighbors(v):
        return {w for i in incident[v] for w in faces[i] if w != v}

    def ends(v):
        around = neighbors(v)
        # No boundary, duplicate face, or branching ridge.
        if len(around) != len(incident[v]):
            return ()
        legs = [w for w in around if w not in blocked and ridge[w] == ridge[v]]
        if len(legs) != 2:
            return ()
        return sorted(legs, key=lambda w: (abs(station[w]-station[v]), w))

    def collapse(v, w):
        common = incident[v] & incident[w]
        if len(common) != 2:
            return False
        # The missing edge must have exactly one opposite vertex on each side.
        if len(neighbors(v) & neighbors(w)) != 2:
            return False
        edits = []
        for i in incident[v] - common:
            if (w, mats[i]) not in attributes:
                return False
            f, t = faces[i].copy(), coords[i].copy()
            k = f.index(v)
            f[k], t[k] = w, attributes[w, mats[i]]
            if not valid([points[j] for j in f], t, mats[i], refs[i]):
                return False
            edits.append((i, f, t))
        for i in common:
            for j in faces[i]:
                incident[j].remove(i)
            faces[i] = None
        for i, f, t in edits:
            faces[i], coords[i] = f, t
            incident[w].add(i)
        del incident[v]
        return True

    queue = []
    for v in sorted(ridge.keys()-blocked):
        legs = ends(v)
        if legs:
            queue.append((abs(station[legs[0]]-station[v]), v))

    history = {}
    for _, v in sorted(queue):
        legs = ends(v)
        if not legs:
            continue
        a, b = legs
        left, right, chord = sorted((a,v)), sorted((v,b)), sorted((a,b))
        left, right, chord = tuple(left), tuple(right), tuple(chord)
        samples = [v] + history.get(left, []) + history.get(right, [])
        if not fits(points, station, a, b, samples):
            continue
        if collapse(v, a) or collapse(v, b):
            history.pop(left, None)
            history.pop(right, None)
            history[chord] = samples

    live = np.array([i for i, f in enumerate(faces) if f is not None], dtype=int)
    dst = np.array([faces[i] for i in live], dtype=int)
    untouched = (ids[source[live]] == dst).all(axis=1)
    keep = np.ones(len(mat), dtype=bool)
    keep[source] = False
    keep[source[live[untouched]]] = True
    changes = live[~untouched]
    out = dict(keep=np.flatnonzero(keep).astype('int32'),
               xyz=positions[dst[~untouched]],
               uv=np.array([coords[i] for i in changes], dtype='float32').reshape(-1, 3, 2),
               mat=mat[source[changes]].astype('int32'))
    return out, history, positions, station, ids[source], dst


def boundary(faces):
    # Include preexisting non-manifold edges as well as the directed perimeter.
    edges = np.column_stack((faces.ravel(), np.roll(faces, -1, axis=1).ravel()))
    keys = np.min(edges, axis=1)*2**32 + np.max(edges, axis=1)
    _, back, counts = np.unique(keys, return_inverse=True, return_counts=True)
    return Counter(map(tuple, edges[counts[back] != 2].tolist()))


def run(path):
    with np.load(path) as src:
        xyz, uv, mat = src['xyz'], src['uv'], src['mat']
    assert xyz.dtype == np.float32 and uv.dtype == np.float32
    out, history, positions, station, before, after = reduce(xyz, uv, mat)
    assert boundary(before) == boundary(after)
    assert len(before) - len(after) == 2*sum(map(len, history.values()))
    assert np.array_equal(np.unique(before), np.union1d(after, [v for s in history.values() for v in s]))
    assert not set(np.unique(after)).intersection(v for s in history.values() for v in s)
    p, a, b = np.array([(v, x, y) for (x,y), samples in history.items() for v in samples],
                       dtype=int).reshape(-1, 3).T
    points = positions.astype('float64')
    line, delta = points[b]-points[a], points[p]-points[a]
    t = (line[:,:2]*delta[:,:2]).sum(1) / (line[:,:2]**2).sum(1)
    err = delta-line*t[:,None]
    xy = np.linalg.norm(err[:,:2], axis=1).max(initial=0)
    z = np.abs(err[:,2]).max(initial=0)
    assert xy <= XY_CM and z <= Z_CM
    report = dict(source=np.bincount(mat).tolist(),
                  result=np.bincount(np.r_[mat[out['keep']], out['mat']]).tolist(),
                  keep=len(out['keep']), replace=len(out['mat']), removed=len(p),
                  max_xy_mm=float(xy*10), max_z_mm=float(z*10))
    print(path.stem, report, flush=True)
    dest = path.with_name('reduce'+path.name)
    dest.with_suffix('.json').write_text(json.dumps(report, indent=2))
    np.savez(dest, **out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dumps', nargs='+', type=Path)
    for path in parser.parse_args().dumps:
        run(path)
