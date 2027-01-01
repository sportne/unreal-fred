"""Prepare sparse R18 riverbank shading in Saved/R18Light. No position writes.

Run with python -B tools/regional/r18/bank_light.py after river/banks.py.
Each <I9f record addresses a source triangle (new order for remeshed beds).
Zero corner vectors leave the existing shading alone.
"""

from hashlib import sha256
import json
import re

from build import GEO, LEDGES, RIVER, ROOT, STONE_SLOTS, enu, local, np, read
import shapely as sh


OUT = ROOT / "Saved/R18Light"
RECORD = np.dtype([("face", "<u4"), ("normal", "<f4", (3, 3))])
RADIUS = 0.01  # metres in ENZ


def surfaces():
    original = read(GEO / "index.json")
    for label, row in read(RIVER / "geo/index.json").items():
        bed = re.fullmatch(r"SM_WP_C(1|2|315|320|321)_riverbed_block", label)
        if not (
            bed
            or re.fullmatch(r"SM_WP_C(1|2|315|321)_terrain_block", label)
            or re.fullmatch(r"R8gTerrain_C320_\d+", label)
        ):
            continue
        triangles = enu(RIVER / "geo", row)
        if bed:
            assert row["remesh"] and sum(n for _, n in row["slots"]) == len(triangles)
            edited = ground = np.ones(len(triangles), bool)
        else:
            donor = original[label]
            before = enu(GEO, donor)
            assert np.array_equal(before[:, :, :2], triangles[:, :, :2])
            # Match the actual edited faces identified by build.patches.
            edited = (
                local(before, donor["origin"])[:, :, 2] != local(triangles, donor["origin"])[:, :, 2]
            ).any(1)
            assert donor["materials"][0].startswith("/Game/RegionalGround/MI_Ground_")
            ground = np.repeat(*np.array(donor["indices"]).T) == 0
        a, b, c = triangles.transpose(1, 0, 2)
        up = np.cross(b - a, c - a)[:, 2] > 0
        assert edited.any() and (ground & up)[edited].all(), label
        ids = np.flatnonzero(ground & up)
        yield label, ids, triangles[ids], edited[ids]


def groups(triangles):
    """Share shading across asset seams and tiny bevels, without welding geometry."""
    points, inverse = np.unique(triangles.reshape(-1, 3), axis=0, return_inverse=True)
    xy = sh.points(points[:, :2])
    i, j = sh.STRtree(xy).query(xy, predicate="dwithin", distance=RADIUS)
    # The spatial index is 2D. Avoid joining different elevations.
    close = (i < j) & (np.linalg.norm(points[i] - points[j], axis=1) <= RADIUS)
    i, j = i[close], j[close]
    parent = np.arange(len(points))
    while np.any(parent[i] != parent[j]):
        left, right = parent[i], parent[j]
        np.minimum.at(parent, np.maximum(left, right), np.minimum(left, right))
        parent = parent[parent]
    return parent[inverse.reshape(-1, 3)]


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def shade(triangles, edited):
    group = groups(triangles)
    selected = np.zeros(group.max() + 1, bool)
    selected[group[edited]] = True
    # Include the entire fan at the bank crest, even when the next triangle
    # inland was never moved. Only write the corners that touch the edit.
    touch = selected[group]
    faces = touch.any(1)
    g = group[faces]
    t = triangles[faces]
    u = np.roll(t, -1, axis=1) - t
    v = np.roll(t, 1, axis=1) - t
    cross = np.cross(u[:, 0], v[:, 0])
    area2 = np.linalg.norm(cross, axis=1)
    angles = np.arctan2(area2[:, None], np.sum(u * v, axis=2))
    normals = np.zeros((len(selected), 3))
    flat = cross / area2[:, None]
    np.add.at(normals, g, angles[:, :, None] * flat[:, None])
    normals[~selected] = 0
    normals[selected] = unit(normals[selected])

    # Subtle one-ring blend across narrow fans of the original clipped grid.
    # Count each distinct neighbour once regardless of triangle density.
    edges = np.stack((g, np.roll(g, -1, axis=1)), axis=2).reshape(-1, 2)
    both = selected[edges].all(1) & (edges[:, 0] != edges[:, 1])
    a, b = np.unique(np.sort(edges[both], axis=1), axis=0).T
    adjacent = np.zeros_like(normals)
    np.add.at(adjacent, a, normals[b])
    np.add.at(adjacent, b, normals[a])
    blend = adjacent[:, 2] > 0
    normals[blend] = unit(0.75 * normals[blend] + 0.25 * unit(adjacent[blend]))

    # Some clipped bevels stand almost vertical opposite the surrounding
    # slope. Tilt the whole shared normal towards up just enough to keep
    # it in every incident face's positive hemisphere, with 5% headroom.
    corners = normals[g]
    horizontal = np.sum(corners[:, :, :2] * flat[:, None, :2], axis=2)
    vertical = corners[:, :, 2] * flat[:, None, 2]
    back = touch[faces] & (horizontal + vertical <= 0)
    scale = np.ones(len(normals))
    np.minimum.at(scale, g[back], -0.95 * vertical[back] / horizontal[back])
    adjust = scale < 1
    normals[adjust, :2] *= scale[adjust, None]
    normals[adjust] = unit(normals[adjust])
    facing = np.sum(normals[g].astype("<f4") * flat[:, None], axis=2)
    assert (facing[touch[faces]] > 0).all()
    assert np.isfinite(normals).all() and (normals[selected, 2] > 0).all()
    # Reflect the finished ENZ normals to Unreal east, south, up.
    return (normals * [1, -1, 1]).astype("<f4")[group]


def rock_light(triangles, slots):
    """Share angle-weighted normals across the stone crowns and wet skirts."""
    # Unlike the open banks, ledges can turn past vertical. Join exact
    # corners only so a chip near another rock retains its own silhouette.
    ids = np.flatnonzero(np.repeat([m.endswith(STONE_SLOTS) for m, _ in slots], [n for _, n in slots]))
    t = triangles[ids]
    points, corners = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
    corners = corners.reshape(-1, 3)
    u = np.roll(t, -1, axis=1) - t
    v = np.roll(t, 1, axis=1) - t
    cross = np.cross(u[:, 0], v[:, 0])
    angles = np.arctan2(np.linalg.norm(cross, axis=1)[:, None], (u * v).sum(2))
    flat = unit(cross)
    normals = np.zeros_like(points, dtype=float)
    np.add.at(normals, corners, angles[:, :, None] * flat[:, None])
    smooth = unit(normals)[corners]
    assert np.isfinite(smooth).all() and ((smooth * flat[:, None]).sum(2) > 0).all()
    records = np.empty(len(ids), dtype=RECORD)
    records["face"], records["normal"] = ids, smooth * [1, -1, 1]
    key = "Shore_" + LEDGES
    path = OUT / (key + ".bin")
    raw = records.tobytes()
    path.write_bytes(raw)
    return {key: dict(file=path.name, sha=sha256(raw).hexdigest(),
                      geometry=sha256(triangles.astype("<f8", copy=False).tobytes()).hexdigest())}


def generate():
    inputs = list(surfaces())
    normals = shade(
        np.concatenate([t for _, _, t, _ in inputs]), np.concatenate([e for _, _, _, e in inputs])
    )
    OUT.mkdir(exist_ok=True)
    assert RECORD.itemsize == 40
    offset, index = 0, {}
    for label, ids, _, edited in inputs:
        vectors = normals[offset : offset + len(ids)]
        offset += len(ids)
        lengths = np.linalg.norm(vectors, axis=2)
        assert np.allclose(lengths[edited], 1)
        assert np.allclose(lengths[lengths > 0], 1)
        keep = lengths.any(1)
        records = np.empty(keep.sum(), dtype=RECORD)
        records["face"], records["normal"] = ids[keep], vectors[keep]
        path = OUT / (label + ".bin")
        raw = records.tobytes()
        path.write_bytes(raw)
        index[label] = dict(file=path.name, sha=sha256(raw).hexdigest())
        print(label, int(edited.sum()), "edited,", len(records), "addressed")
    assert offset == len(normals)
    extra = RIVER / "extra"
    shore = read(extra / "index.json")[LEDGES]
    index.update(rock_light(enu(extra, shore), shore["slots"]))
    (OUT / "index.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    assert __debug__
    generate()
