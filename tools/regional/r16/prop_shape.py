"""Measurements of the actual rendered triangles. All input positions in cm."""
import hashlib
import math
import struct


def paint(mask, xy, uv, alpha):
    """Project one leaf triangle. Same nearest alpha test as trees/intermediate.py."""
    (x, y), (b, c), (d, e) = xy
    b, c, d, e = b-x, c-y, d-x, e-y
    det = b*e - c*d
    if abs(det) < 1e-10:
        return
    (s, t), (sb, tb), (sd, td) = uv
    # Fixed world grid, independent of the reduced mesh bounds.
    for j in range(math.floor(min(y, y+c, y+e)), math.ceil(max(y, y+c, y+e))):
        for i in range(math.floor(min(x, x+b, x+d)), math.ceil(max(x, x+b, x+d))):
            if (i, j) in mask:
                continue
            rx, ry = i+.5-x, j+.5-y
            u, v = (rx*e-ry*d)/det, (ry*b-rx*c)/det
            if min(u, v, 1-u-v) >= 0:
                a = int((s+(sb-s)*u+(sd-s)*v)*1024) % 1024
                h = int((t+(tb-t)*u+(td-t)*v)*1024) % 1024
                if alpha[1024*h+a] >= 85:
                    mask.add((i, j))


def measure(faces, tree, alpha):
    """Hash the full corner stream and check shapes independently of section counts."""
    signature = hashlib.sha256()
    points = [[] for _ in range(2 if tree else 3)]
    masks = [set(), set(), set()] if tree else []
    cuts = {90: [], 160: []}
    for slot, xyz, uv, normals in faces:
        signature.update(bytes([slot]))
        for vector in (*xyz, *uv, *normals):
            signature.update(struct.pack("<" + "f"*len(vector), *vector))
        points[slot].extend(xyz)
        if slot == 0:
            for p, q in zip(xyz, xyz[1:] + xyz[:1]):
                for z, hits in cuts.items():
                    if min(p[2], q[2]) <= z < max(p[2], q[2]):
                        k = (z-p[2])/(q[2]-p[2])
                        hits.append([p[a]+k*(q[a]-p[a]) for a in (0, 1)])
        elif tree:
            for mask, (a, b) in zip(masks, ((0, 2), (1, 2), (0, 1))):
                paint(mask, [(p[a]/5, p[b]/5) for p in xyz], uv[:3], alpha)

    def box(vertices):
        assert vertices, "Missing section or stem"
        return [[min(axis), max(axis)] for axis in zip(*vertices)]

    report = dict(corners_sha256=signature.hexdigest(), triangles=[len(v)//3 for v in points],
                  bounds=[box(v) for v in points], stem=[box(v) for v in cuts.values()],
                  leaf_pixels=[len(m) for m in masks])
    return report, masks


def check_shape(near, level, candidate):
    source, full = near
    reduced, masks = candidate
    # Sample two horizontal cuts through the upright stem or shaft.
    for original, actual in zip(source["stem"], reduced["stem"]):
        for (lo, hi), (a, b) in zip(original, actual):
            assert max(abs(lo-a), abs(hi-b)) < .33*(hi-lo), (original, actual)
    if full:
        ratios = [len(m)/len(f) for f, m in zip(full, masks)]
        overlap = [len(f & m)/len(f) for f, m in zip(full, masks)]
        reduced.update(leaf_ratio=ratios, leaf_overlap=overlap)
        # Reject a collapsed crown. Smaller differences need matched in-game views.
        assert min(ratios) >= (.70 if level == 1 else .60) and max(ratios) <= 1.35, reduced
        assert min(overlap) >= (.50 if level == 1 else .40), reduced
    else:
        # Four open panes and an independently shaded opal bulb.
        assert reduced["triangles"][1] == 8 and reduced["triangles"][2] >= 16, reduced
        for slot, tolerance in ((1, .25), (2, 1.5)):
            for old, new in zip(source["bounds"][slot], reduced["bounds"][slot]):
                assert math.dist(old, new) <= tolerance, (slot, old, new)
