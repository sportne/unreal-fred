"""Desktop Python, numpy and meshoptimizer==0.2.30a0. See GroundAssets.py."""
import ctypes
import hashlib
import json
from pathlib import Path

import numpy as np
from meshoptimizer.simplifier import simplify_with_attributes, SIMPLIFY_LOCK_BORDER, SIMPLIFY_ERROR_ABSOLUTE


W = Path(__file__).resolve().parents[3] / 'Saved/Horizon/ground'
DT = np.dtype([('s', 'i4'), ('xyz', 'f4', (3, 3))])


def boundary(tri):
    # Count directed unpaired edges after welding exact XYZ across material seams.
    v = tri.astype(np.int64)
    a, b = v.ravel(), v[:, [1, 2, 0]].ravel()
    edges = (np.minimum(a, b) << 32) | np.maximum(a, b)
    ids, index, count = np.unique(edges, return_inverse=True, return_counts=True)
    net = np.bincount(index, np.where(a < b, 1, -1)).astype(int)
    outside = (net != 0) | (count > 2)
    return np.stack([ids, count, net], axis=1)[outside]


def normal(t):
    a, b, c = np.asarray(t, float).transpose(1, 0, 2)
    return np.cross(b-a, c-a)


def reduce(rows, kind, slots):
    corners = np.empty((len(rows)*3, 4), 'f4')
    corners[:, :3] = rows['xyz'].reshape(-1, 3)
    corners[:, 3] = rows['s'].repeat(3)
    corners[corners == 0] = 0
    # Distinct material copies of an edge can collapse in tandem. Every
    # surviving vertex is an original corner, in place, in the same material.
    unique, first, inv = np.unique(corners.view('V16').ravel(), return_index=True, return_inverse=True)
    ids = inv.astype('u4')
    before = ids.reshape(-1, 3)
    pts = unique.view('f4').reshape(-1, 4)
    xyz = pts[:, :3].copy()
    slot = pts[:, 3].astype(int)
    weld = np.unique(xyz.view('V12').ravel(), return_inverse=True)[1]
    locked = np.zeros(len(pts), 'u1')
    city = kind == 'city'
    if city:
        # Keep palette UV encodings, paving overlays and stripes unchanged.
        protect = ['Palette' in s or 'Stripe' in s or 'Asphalt' in s for s in slots]
        locked[np.array(protect)[slot]] = 1
    else:
        # Some original slivers have zero or flipped projected area.
        bad = before[normal(rows['xyz'])[:, 2] >= 0].copy()
        locked[bad] = 1
    out = np.empty_like(ids)
    attr = np.zeros((len(xyz), 1), 'f4')
    # QEM targets are in cm, not guarantees on the maximum vertical error.
    error = {'road': .02, 'city': 4., 'terrain': 4., 'backdrop': 8.}[kind]
    for _ in range(12):
        count = simplify_with_attributes(out, ids, xyz, attr, np.zeros(1, 'f4'), vertex_lock=locked,
            target_index_count=0, target_error=ctypes.c_float(error),
            options=SIMPLIFY_LOCK_BORDER | SIMPLIFY_ERROR_ABSOLUTE)
        after = out[:count].reshape(-1, 3)
        if city:
            break
        fail = after[normal(xyz[after])[:, 2] >= 0]
        if np.array_equal(fail, bad):
            break
        if not len(fail) or len(fail) < len(bad):
            return
        # Restart from the original. Freeze two adjacent rings wherever
        # the 3D simplifier would introduce a fold into a heightfield.
        locked[fail] = 1
        for j in range(2):
            locked[before[locked[before].any(1)]] = 1
    else:
        return
    saved = len(before)-len(after)
    if saved < (24 if city else 250) or saved < (.04 if kind == 'road' else .08) * len(before):
        return
    if not np.array_equal(boundary(weld[before]), boundary(weld[after])):
        return
    assert not np.any(np.ptp(slot[after], axis=1))
    if set(slot[after[:, 0]]) != set(rows['s']):
        return
    # Keep unchanged triangles with all original corner data. For each new
    # triangle supply the three source corner indices to the UE importer.
    unchanged, i, j = np.intersect1d(before.view('V12').ravel(), after.view('V12').ravel(),
                                    return_indices=True)
    drop = np.ones(len(before), bool)
    drop[i] = False
    add = np.ones(len(after), bool)
    add[j] = False
    patch = first[after[add]].astype('<i4')
    if city and any(protect[s] for s in rows['s'][drop]):
        return
    if (np.linalg.norm(normal(xyz[after[add]]), axis=1) == 0).any():
        return
    return np.flatnonzero(drop).astype('<i4'), patch


def main():
    rows = json.loads((W / 'inventory.json').read_bytes())
    result = {}
    for key, row in rows.items():
        if row['faces'] < 1000:
            continue
        kind = ('city' if 'Surface' in key else 'road' if '_road_' in key
                else 'backdrop' if key.startswith('R8gDistant') else 'terrain')
        src = np.fromfile(W / (key + '.bin'), dtype=DT)
        assert row['geometry'] == hashlib.sha256(src).hexdigest()
        if kind == 'backdrop':
            # This layer must stay clear of water and roads above it.
            continue
        if kind == 'city':
            # Isolate the decorative solids from asphalt and paint.
            parts = []
            for i, name in enumerate(row['slots']):
                if not any(tag in name for tag in ('Brick', 'Stone', 'Marble', 'Patina', 'Limestone',
                                                    'SiteSlab', 'sidewalk', 'Curb')):
                    continue
                selected = np.flatnonzero(src['s'] == i)
                if len(selected) < 64:
                    continue
                part = reduce(src[selected], kind, row['slots'])
                if part is not None:
                    d, p = part
                    parts.append((selected[d], selected[p // 3]*3 + p % 3))
            if not parts:
                continue
            treatment = [np.concatenate(a).astype('<i4') for a in zip(*parts)]
            if len(treatment[0]) - len(treatment[1]) < max(400, .10 * len(src)):
                continue
        else:
            treatment = reduce(src, kind, row['slots'])
        if treatment is None:
            continue
        drop, patch = treatment
        if kind == 'road':
            from GroundCheck import safe_parts
            drop, patch = safe_parts(src['xyz'], drop, patch)
            if len(drop) - len(patch) < 200:
                continue
            pos = np.unique(np.ascontiguousarray(src['xyz']).reshape(-1, 3).view('V12').ravel(),
                            return_inverse=True)[1]
            assert np.array_equal(boundary(pos.reshape(-1, 3)[drop]), boundary(pos[patch]))
        drop.tofile(W / (key + '.drop'))
        patch.tofile(W / (key + '.patch'))
        result[key] = dict(kind=kind, after=len(src)-len(drop)+len(patch), before=len(src),
                           add=len(patch), remove=len(drop))
        print(key, result[key], flush=True)
    (W / 'plan.json').write_text(json.dumps(result, indent=2))
    lines = ['// Generated by GroundReduce.py from the installed source meshes.']
    for key, r in sorted(result.items()):
        lines.append('    { TEXT("%s"), %d, %d, %d },' % (rows[key]['path'], r['before'], r['after'],
                     ['terrain', 'road', 'city'].index(r['kind'])))
    Path(__file__).with_name('GroundList.inl').write_text('\n'.join(lines)+'\n')


if __name__ == '__main__':
    main()
